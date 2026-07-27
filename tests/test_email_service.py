import pytest
import smtplib

from app.core.config import Settings
from app.core.exceptions import EmailDeliveryError
from app.models.ai import AIAnalysis
from app.models.contact import ContactRequest
from app.services.email_service import EmailService


@pytest.mark.asyncio
async def test_missing_smtp_is_skipped():
    service = EmailService(
        Settings(app_env="production", email_delivery_enabled=True)
    )
    contact = ContactRequest(
        name="Иван",
        phone="+79991234567",
        email="ivan@example.com",
        comment="Тестовое сообщение",
    )

    result = await service.send_contact_emails(
        contact,
        AIAnalysis(),
        "request-id",
    )

    assert result is None


@pytest.mark.asyncio
async def test_smtp_error_is_converted_to_domain_error(monkeypatch):
    settings = Settings(
        app_env="production",
        email_delivery_enabled=True,
        smtp_host="smtp.example.com",
        smtp_from_email="site@example.com",
        owner_email="owner@example.com",
    )
    service = EmailService(settings)
    contact = ContactRequest(
        name="Иван",
        phone="+79991234567",
        email="ivan@example.com",
        comment="Тестовое сообщение",
    )

    class BrokenSMTP:
        def __init__(self, *args, **kwargs):
            raise smtplib.SMTPException("provider unavailable")

    monkeypatch.setattr(smtplib, "SMTP", BrokenSMTP)
    with pytest.raises(EmailDeliveryError, match="email provider is unavailable"):
        await service.send_contact_emails(contact, AIAnalysis(), "request-id")
