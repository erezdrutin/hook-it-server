from typing import Any

from aiohttp import ClientConnectorError, ClientResponseError
from loguru import logger as loguru_logger
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_fixed

from common.async_http_client.consts import ASYNC_HTTP_REQUEST_TIMEOUT, ASYNC_HTTP_RETRY_COUNT, ASYNC_HTTP_RETRY_DELAY
from common.async_http_client.exceptions import AsyncHTTPClientErrorType, AsyncHTTPClientException
from common.async_http_client.models import HttpRequestType, SessionObjectModel
from common.async_http_client.session import SessionManager
from common.models import T


def retry_exception_condition(exception: BaseException) -> bool:
    return isinstance(exception, AsyncHTTPClientException) and exception.error_type in (
        AsyncHTTPClientErrorType.TIMEOUT,
        AsyncHTTPClientErrorType.CONNECTION_ERROR,
    )


class AsyncHTTPClient:
    def __init__(self, base_url: str, session_object: SessionObjectModel, timeout: float = ASYNC_HTTP_REQUEST_TIMEOUT):
        self.base_url = base_url
        self.session_object = session_object
        self.timeout = timeout

    async def handle_request(self, method: HttpRequestType, endpoint: str, **kwargs) -> Any:
        async with SessionManager.get_or_create_client_semaphore(session_object=self.session_object):
            url = f"{self.base_url}{endpoint}"
            session_client = SessionManager.get_or_create_client_session(session_object=self.session_object)
            try:
                # We're skipping headers on purpose (normally headers will be auth-related)
                loguru_logger.info(
                    f"{method.value} {url} | kwargs={ {k: v for k, v in kwargs.items() if k != 'headers'} }"
                )
                response = await session_client.request(method=method.value, url=url, timeout=self.timeout, **kwargs)
                response.raise_for_status()
                return await response.json()
            except TimeoutError as exc:
                raise AsyncHTTPClientException(AsyncHTTPClientErrorType.TIMEOUT, exc)
            except ClientResponseError as exc:
                if exc.status == AsyncHTTPClientErrorType.NOT_FOUND.status:
                    raise AsyncHTTPClientException(AsyncHTTPClientErrorType.NOT_FOUND, exc)
                raise AsyncHTTPClientException(AsyncHTTPClientErrorType.SERVER_ERROR, exc)
            except ClientConnectorError as exc:
                raise AsyncHTTPClientException(AsyncHTTPClientErrorType.CONNECTION_ERROR, exc)

    @retry(
        stop=stop_after_attempt(ASYNC_HTTP_RETRY_COUNT),
        wait=wait_fixed(ASYNC_HTTP_RETRY_DELAY),
        reraise=True,
        retry=retry_if_exception(retry_exception_condition),
    )
    async def make_request(self, method: HttpRequestType, endpoint: str, **kwargs) -> Any:
        return await self.handle_request(method=method, endpoint=endpoint, **kwargs)

    @retry(
        stop=stop_after_attempt(ASYNC_HTTP_RETRY_COUNT),
        wait=wait_fixed(ASYNC_HTTP_RETRY_DELAY),
        reraise=True,
        retry=retry_if_exception(retry_exception_condition),
    )
    async def request_to_model(self, method: HttpRequestType, endpoint: str, model: type[T], **kwargs) -> Any:
        response = await self.handle_request(method=method, endpoint=endpoint, **kwargs)
        return model.parse_obj(response)
