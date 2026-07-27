import json
import logging

import httpx

from app.core.config import Settings
from app.models.ai import AIAnalysis
from app.prompts.contact_analysis import SYSTEM_PROMPT


logger = logging.getLogger(__name__)


class AIService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def analyze(self, comment: str, request_id: str) -> AIAnalysis:
        if not self.settings.ai_configured:
            logger.warning(
                "request_id=%s ai_fallback reason=not_configured", request_id
            )
            return AIAnalysis()
        try:
            payload = {
                "model": self.settings.openai_model,
                "instructions": SYSTEM_PROMPT,
                "input": comment,
                "store": False,
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": "contact_analysis",
                        "strict": True,
                        "schema": {
                            "type": "object",
                            "properties": {
                                "category": {
                                    "type": "string",
                                    "enum": [
                                        "project_request",
                                        "job_offer",
                                        "consultation",
                                        "support",
                                        "spam",
                                        "other",
                                    ],
                                },
                                "sentiment": {
                                    "type": "string",
                                    "enum": ["positive", "neutral", "negative"],
                                },
                                "summary": {"type": "string"},
                                "suggested_reply": {"type": "string"},
                            },
                            "required": [
                                "category",
                                "sentiment",
                                "summary",
                                "suggested_reply",
                            ],
                            "additionalProperties": False,
                        },
                    }
                },
            }
            async with httpx.AsyncClient(
                timeout=self.settings.openai_timeout_seconds
            ) as client:
                response = await client.post(
                    "https://api.openai.com/v1/responses",
                    headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                    json=payload,
                )
                response.raise_for_status()
            content = self._extract_output_text(response.json())
            result = AIAnalysis.model_validate(json.loads(content))
            result.source = "openai"
            return result
        except Exception as exc:
            logger.warning(
                "request_id=%s ai_fallback reason=%s",
                request_id,
                type(exc).__name__,
            )
            return AIAnalysis()

    @staticmethod
    def _extract_output_text(payload: dict) -> str:
        for item in payload.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    return content["text"]
        raise ValueError("OpenAI response has no output_text")
