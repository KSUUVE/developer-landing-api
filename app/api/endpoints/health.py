from fastapi import APIRouter, Request


router = APIRouter(tags=["system"])


@router.get("/health")
async def health(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "status": "ok",
        "version": settings.app_version,
        "ai_configured": settings.ai_configured,
        "email_configured": settings.email_configured,
    }
