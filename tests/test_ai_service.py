import httpx
import pytest

from app.core.config import Settings
from app.services.ai_service import AIService


@pytest.mark.asyncio
async def test_ai_without_key_returns_fallback():
    result = await AIService(Settings(openai_api_key="")).analyze("Hello", "request-id")
    assert result.source == "fallback"
    assert result.category.value == "other"


@pytest.mark.asyncio
async def test_ai_provider_error_returns_fallback(monkeypatch):
    settings = Settings(openai_api_key="test-key")

    async def fail(*args, **kwargs):
        raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(httpx.AsyncClient, "post", fail)
    result = await AIService(settings).analyze("Hello", "request-id")
    assert result.source == "fallback"


@pytest.mark.asyncio
async def test_ai_success_uses_structured_response(monkeypatch):
    settings = Settings(openai_api_key="test-key")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "output": [
                    {
                        "content": [
                            {
                                "type": "output_text",
                                "text": (
                                    '{"category":"job_offer","sentiment":"positive",'
                                    '"summary":"Job offer","suggested_reply":"Thank you"}'
                                ),
                            }
                        ]
                    }
                ]
            }

    async def succeed(*args, **kwargs):
        captured["url"] = str(args[1])
        captured["payload"] = kwargs["json"]
        return FakeResponse()

    monkeypatch.setattr(httpx.AsyncClient, "post", succeed)
    result = await AIService(settings).analyze("We have a job", "request-id")
    assert result.source == "openai"
    assert result.category.value == "job_offer"
    assert captured["url"] == "https://api.openai.com/v1/responses"
    assert captured["payload"]["text"]["format"]["type"] == "json_schema"
