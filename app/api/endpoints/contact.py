from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.dependencies import get_contact_service
from app.models.contact import ContactRequest, ContactResponse
from app.services.contact_service import ContactService


router = APIRouter(tags=["contact"])


@router.post(
    "/contact",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_contact(
    payload: ContactRequest,
    request: Request,
    service: Annotated[ContactService, Depends(get_contact_service)],
) -> ContactResponse:
    request.app.state.rate_limiter.consume(
        request.client.host if request.client else "unknown"
    )
    return await service.submit(payload, request.state.request_id)
