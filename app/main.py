import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import EmailDeliveryError, RateLimitExceeded
from app.core.logging import configure_logging
from app.middleware.request_context import RequestContextMiddleware
from app.repositories.metrics_repository import MetricsRepository
from app.repositories.rate_limit_repository import RateLimitRepository
from app.services.ai_service import AIService
from app.services.contact_service import ContactService
from app.services.email_service import EmailService


settings = get_settings()
configure_logging(settings)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.app_debug,
)
app.state.settings = settings
app.state.metrics = MetricsRepository(settings.data_dir / "metrics.json")
app.state.rate_limiter = RateLimitRepository(
    settings.data_dir / "rate_limits.json",
    settings.rate_limit_requests,
    settings.rate_limit_window_seconds,
)
app.state.contact_service = ContactService(
    AIService(settings),
    EmailService(settings),
    app.state.metrics,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Request-ID", "X-Metrics-Key"],
)
app.add_middleware(RequestContextMiddleware)
app.include_router(api_router)
frontend_dir = settings.data_dir.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def landing_page():
        return FileResponse(frontend_dir / "index.html")


def error_body(request: Request, message: str, details=None) -> dict:
    body = {
        "success": False,
        "error": message,
        "request_id": getattr(request.state, "request_id", None),
    }
    if details is not None:
        body["details"] = details
    return body


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    invalid_json = any(error.get("type") == "json_invalid" for error in exc.errors())
    return JSONResponse(
        status_code=400 if invalid_json else 422,
        content=error_body(
            request,
            "Malformed JSON" if invalid_json else "Validation failed",
            exc.errors(),
        ),
    )


@app.exception_handler(RateLimitExceeded)
async def rate_limit_error(request: Request, exc: RateLimitExceeded):
    request.app.state.metrics.record_rate_limit()
    return JSONResponse(
        status_code=429,
        headers={"Retry-After": str(exc.retry_after)},
        content=error_body(request, "Too many requests"),
    )


@app.exception_handler(EmailDeliveryError)
async def email_error(request: Request, exc: EmailDeliveryError):
    logger.error("request_id=%s smtp_error", request.state.request_id)
    return JSONResponse(
        status_code=503,
        content=error_body(request, str(exc)),
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(request, str(exc.detail)),
    )


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    logger.exception(
        "request_id=%s unexpected_error", getattr(request.state, "request_id", None)
    )
    return JSONResponse(
        status_code=500,
        content=error_body(request, "Internal server error"),
    )
