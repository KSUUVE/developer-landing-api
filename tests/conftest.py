from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.repositories.metrics_repository import MetricsRepository
from app.repositories.rate_limit_repository import RateLimitRepository
from app.services.ai_service import AIService
from app.services.contact_service import ContactService
from app.services.email_service import EmailService


@pytest.fixture
def client(tmp_path: Path):
    settings = Settings(
        data_dir=tmp_path,
        log_dir=tmp_path,
        openai_api_key="",
        email_delivery_enabled=False,
        rate_limit_requests=5,
        rate_limit_window_seconds=900,
    )
    metrics = MetricsRepository(tmp_path / "metrics.json")
    app.state.settings = settings
    app.state.metrics = metrics
    app.state.rate_limiter = RateLimitRepository(tmp_path / "rate_limits.json", 5, 900)
    app.state.contact_service = ContactService(
        AIService(settings), EmailService(settings), metrics
    )
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def valid_contact():
    return {
        "name": "Иван Петров",
        "phone": "+7 (999) 123-45-67",
        "email": "Ivan@Example.com",
        "comment": "Хотел бы обсудить разработку интернет-магазина.",
    }
