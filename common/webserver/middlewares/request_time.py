from time import time
from typing import Any

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class ProcessRequestTimeMiddleware(BaseHTTPMiddleware):
    """A custom middleware for logging how long a request has taken."""

    async def dispatch(self, request: Request, call_next: Any):
        """Automatically adding "X-Process-Time" for each request to
        properly manage how long a method takes to process."""
        start_time = time()
        response = await call_next(request)
        process_time = time() - start_time
        response.headers["X-Process-Time"] = str(process_time)

        # Logging request duration, assuming over 5 seconds is a long time:
        if process_time > 5:
            # Use the logger from the app instance
            request.app.logger.warning(f"Request {request.url} took {process_time:.2f} seconds.")

        return response
