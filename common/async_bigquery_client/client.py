from typing import Any

import pandas as pd
import pandas_gbq
from aiohttp import ClientConnectionError, ClientError, ClientPayloadError
from gcloud.aio.bigquery import Job, query_response_to_dict
from google.api_core.exceptions import GoogleAPIError, RetryError, ServerError
from loguru import logger as loguru_logger
from pandas_gbq.exceptions import GenericGBQException
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_random

from common.async_bigquery_client.consts import (
    ASYNC_BIGQUERY_RETRY_WAIT_MAX,
    ASYNC_BIGQUERY_RETRY_WAIT_MIN,
    ASYNC_QUERY_TIMEOUT,
    DEFAULT_QUERY_CONFIG,
    JOB_REFERENCE_FIELD,
    PAGE_TOKEN_FIELD,
    QUERY_RESULTS_CHUNK_SIZE,
    STOP_AFTER_ATTEMPT,
)
from common.async_bigquery_client.exceptions import AsyncBigQueryException
from common.async_http_client.models import SessionObjectModel
from common.async_http_client.session import SessionManager
from common.models import T

BQ_RETRY_QUERY_ERR_TYPES = (ClientError, ServerError, ClientConnectionError, ClientPayloadError, RetryError)
BQ_RETRY_WRITE_ERR_TYPES = (GenericGBQException, GoogleAPIError)


class AsyncBigQueryClient:
    def __init__(self, project_id: str, session_object: SessionObjectModel):
        self.project_id = project_id
        self.session_object = session_object

    @retry(
        retry=retry_if_exception_type(BQ_RETRY_QUERY_ERR_TYPES),
        wait=wait_random(min=ASYNC_BIGQUERY_RETRY_WAIT_MIN, max=ASYNC_BIGQUERY_RETRY_WAIT_MAX),
        stop=stop_after_attempt(STOP_AFTER_ATTEMPT),
    )
    async def run_query(
        self, query: str, job_config: dict[str, Any] | None = None, timeout: int = ASYNC_QUERY_TIMEOUT
    ) -> list[dict[str, Any]]:
        try:
            client_session = SessionManager.get_or_create_client_session(session_object=self.session_object)
            query_job = Job(project=self.project_id, session=client_session)
            response = await query_job.query(
                query_request={"query": query, **DEFAULT_QUERY_CONFIG, **(job_config or {})}, timeout=timeout
            )
            params = {
                "jobId": response.get(JOB_REFERENCE_FIELD, {}).get("jobId"),
                "projectId": self.project_id,
                "max_results": QUERY_RESULTS_CHUNK_SIZE,
                "location": response.get(JOB_REFERENCE_FIELD, {}).get("location"),
            }

            results = []
            page = await query_job.get_query_results(session=client_session, timeout=timeout, params=params)
            results.extend(query_response_to_dict(page))

            # if we get a page token it means that we haven't fetched all results yet:
            while PAGE_TOKEN_FIELD in page:
                params[PAGE_TOKEN_FIELD] = page[PAGE_TOKEN_FIELD]
                page = await query_job.get_query_results(session=client_session, timeout=timeout, params=params)
                results.extend(query_response_to_dict(page))

            return results
        except Exception as err:
            loguru_logger.error(f"Error running query: {err}")
            raise AsyncBigQueryException(exception=err)

    async def run_query_to_models(
        self, query: str, model: type[T], job_config: dict[str, Any] | None = None, timeout: int = ASYNC_QUERY_TIMEOUT
    ) -> list[T]:
        res = await self.run_query(query=query, job_config=job_config, timeout=timeout)
        return [model.parse_obj(row) for row in res]

    @retry(
        retry=retry_if_exception_type(BQ_RETRY_WRITE_ERR_TYPES),
        wait=wait_random(min=ASYNC_BIGQUERY_RETRY_WAIT_MIN, max=ASYNC_BIGQUERY_RETRY_WAIT_MAX),
        stop=stop_after_attempt(STOP_AFTER_ATTEMPT),
    )
    async def write_df_to_table(self, pandas_df: pd.DataFrame, dataset_name: str, table_name: str) -> None:
        if not isinstance(pandas_df, pd.DataFrame):
            raise TypeError(f"Expected a pandas.DataFrame, but got {type(pandas_df).__name__}")
        if not (dataset_name and table_name):
            raise ValueError("Dataset name and table name must be provided")
        if pandas_df.empty:
            return
        table_path = f"{dataset_name}.{table_name}"
        try:
            pandas_gbq.to_gbq(pandas_df, table_path, project_id=self.project_id, if_exists="append")
        except Exception as err:
            loguru_logger.error(f"Bigquery write to table {table_path} failed: {err}")
            raise AsyncBigQueryException(exception=err)
