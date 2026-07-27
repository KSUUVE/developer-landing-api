from app.core.exceptions import EmailDeliveryError
from app.models.contact import ContactRequest, ContactResponse
from app.repositories.metrics_repository import MetricsRepository
from app.services.ai_service import AIService
from app.services.email_service import EmailService


class ContactService:
    def __init__(
        self,
        ai_service: AIService,
        email_service: EmailService,
        metrics: MetricsRepository,
    ) -> None:
        self.ai_service = ai_service
        self.email_service = email_service
        self.metrics = metrics

    async def submit(self, contact: ContactRequest, request_id: str) -> ContactResponse:
        analysis = await self.ai_service.analyze(contact.comment, request_id)
        try:
            await self.email_service.send_contact_emails(contact, analysis, request_id)
        except EmailDeliveryError:
            self.metrics.record_failure()
            raise
        self.metrics.record_success(analysis)
        return ContactResponse(request_id=request_id, ai=analysis)
