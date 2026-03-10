from uuid import uuid4

from starlette.types import ASGIApp, Receive, Scope, Send

from common.webserver.logger import request_id_ctx


class RequestIDMiddleware:
    """Pure ASGI middleware that assigns a unique request ID to each HTTP request.

    Uses a context variable so the request_id is visible to all logging
    (including uvicorn's access log, which fires after the app returns).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            request_id = str(uuid4())
            scope.setdefault("state", {})["request_id"] = request_id
            request_id_ctx.set(request_id)

        await self.app(scope, receive, send)
