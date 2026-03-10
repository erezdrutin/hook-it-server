from typing import Any

from common.async_http_client.client import AsyncHTTPClient
from common.async_http_client.models import HttpRequestType, SessionObjectModel
from common.async_slack_client.consts import SLACK_API_BASE_URL, SLACK_POST_MESSAGE_ENDPOINT
from common.async_slack_client.exceptions import AsyncSlackClientException
from common.async_slack_client.models import SlackMessageResponse


class AsyncSlackClient:
    """Async HTTP client for the Slack Web API."""

    def __init__(self, token: str, session_object: SessionObjectModel):
        self._token = token
        self._http = AsyncHTTPClient(base_url=SLACK_API_BASE_URL, session_object=session_object)

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json; charset=utf-8"}

    async def post_message(self, payload: dict[str, Any]) -> SlackMessageResponse:
        """Post a message via chat.postMessage."""
        try:
            data = await self._http.make_request(
                HttpRequestType.POST, SLACK_POST_MESSAGE_ENDPOINT, headers=self._auth_headers(), json=payload
            )
            response = SlackMessageResponse.model_validate(data)
            if not response.ok:
                raise AsyncSlackClientException(f"Slack API error: {response.error or 'Unknown error'}")
            return response
        except AsyncSlackClientException:
            raise
        except Exception as e:
            raise AsyncSlackClientException(f"Failed to post message: {e}", original_exception=e)
