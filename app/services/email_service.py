import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import Settings
from app.core.exceptions import EmailDeliveryError
from app.models.ai import AIAnalysis
from app.models.contact import ContactRequest


class EmailService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_contact_emails(
        self,
        contact: ContactRequest,
        analysis: AIAnalysis,
        request_id: str,
    ) -> None:
        if not self.settings.email_configured:
            if self.settings.app_env == "production":
                raise EmailDeliveryError("email delivery is not configured")
            return
        try:
            await asyncio.to_thread(self._send_sync, contact, analysis, request_id)
        except (OSError, smtplib.SMTPException) as exc:
            raise EmailDeliveryError("email provider is unavailable") from exc

    def _send_sync(
        self,
        contact: ContactRequest,
        analysis: AIAnalysis,
        request_id: str,
    ) -> None:
        owner = EmailMessage()
        owner["Subject"] = "Новое обращение с сайта"
        owner["From"] = self.settings.smtp_from_email
        owner["To"] = self.settings.owner_email
        owner.set_content(
            f"Имя: {contact.name}\nEmail: {contact.email}\nТелефон: {contact.phone}\n"
            f"Комментарий: {contact.comment}\n\nКатегория: {analysis.category.value}\n"
            f"Тональность: {analysis.sentiment.value}\nAI-резюме: {analysis.summary or '—'}\n"
            f"Request ID: {request_id}"
        )

        user = EmailMessage()
        user["Subject"] = "Ваше обращение получено"
        user["From"] = self.settings.smtp_from_email
        user["To"] = str(contact.email)
        user.set_content(
            f"Здравствуйте, {contact.name}!\n\nСпасибо за обращение. "
            f"Ваше сообщение получено.\n\n{analysis.suggested_reply}"
        )

        with smtplib.SMTP(
            self.settings.smtp_host, self.settings.smtp_port, timeout=10
        ) as smtp:
            if self.settings.smtp_use_tls:
                smtp.starttls()
            if self.settings.smtp_username:
                smtp.login(self.settings.smtp_username, self.settings.smtp_password)
            smtp.send_message(owner)
            smtp.send_message(user)
