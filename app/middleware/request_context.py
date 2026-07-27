import logging
import time
import uuid

from starlette.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


logger = logging.getLogger("http")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        if request.method == "POST" and request.url.path == "/api/contact":
            content_type = (
                request.headers.get("content-type", "").split(";", 1)[0].lower()
            )
            if content_type != "application/json":
                response = JSONResponse(
                    {
                        "success": False,
                        "error": "Content-Type must be application/json",
                        "request_id": request_id,
                    },
                    status_code=400,
                )
                response.headers["X-Request-ID"] = request_id
                logger.info(
                    "request_id=%s method=%s path=%s status=400 duration_ms=0 client_ip=%s",
                    request_id,
                    request.method,
                    request.url.path,
                    request.client.host if request.client else "unknown",
                )
                return response
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - started) * 1000)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%s client_ip=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request.client.host if request.client else "unknown",
        )
        return response
