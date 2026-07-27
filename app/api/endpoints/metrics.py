import secrets

from fastapi import APIRouter, Header, HTTPException, Request, status


router = APIRouter(tags=["system"])


@router.get("/metrics")
async def metrics(
    request: Request,
    x_metrics_key: str | None = Header(default=None),
) -> dict:
    expected = request.app.state.settings.metrics_api_key
    if expected and (
        not x_metrics_key or not secrets.compare_digest(x_metrics_key, expected)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid metrics key"
        )
    return request.app.state.metrics.get()
