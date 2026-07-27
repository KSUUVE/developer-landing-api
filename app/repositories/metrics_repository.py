from pathlib import Path

from app.models.ai import AIAnalysis
from app.repositories.json_store import JsonStore


def default_metrics() -> dict:
    return {
        "total_requests": 0,
        "successful_requests": 0,
        "failed_requests": 0,
        "ai_fallbacks": 0,
        "rate_limit_rejections": 0,
        "categories": {},
    }


class MetricsRepository:
    def __init__(self, path: Path) -> None:
        self.store = JsonStore(path, default_metrics)

    def record_success(self, analysis: AIAnalysis) -> None:
        def operation(data: dict) -> None:
            data["total_requests"] += 1
            data["successful_requests"] += 1
            if analysis.source == "fallback":
                data["ai_fallbacks"] += 1
            category = analysis.category.value
            data["categories"][category] = data["categories"].get(category, 0) + 1

        self.store.update(operation)

    def record_failure(self) -> None:
        def operation(data: dict) -> None:
            data["total_requests"] += 1
            data["failed_requests"] += 1

        self.store.update(operation)

    def record_rate_limit(self) -> None:
        def operation(data: dict) -> None:
            data["rate_limit_rejections"] += 1

        self.store.update(operation)

    def get(self) -> dict:
        return self.store.read()
