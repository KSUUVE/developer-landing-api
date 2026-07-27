from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.exceptions import RateLimitExceeded
from app.repositories.json_store import JsonStore


class RateLimitRepository:
    def __init__(self, path: Path, limit: int, window_seconds: int) -> None:
        self.store = JsonStore(path, dict)
        self.limit = limit
        self.window_seconds = window_seconds

    def consume(self, client_ip: str) -> None:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=self.window_seconds)

        def operation(data: dict[str, list[str]]) -> None:
            timestamps = [
                datetime.fromisoformat(item)
                for item in data.get(client_ip, [])
                if datetime.fromisoformat(item) > cutoff
            ]
            if len(timestamps) >= self.limit:
                retry_after = max(
                    1,
                    int(
                        (
                            timestamps[0] + timedelta(seconds=self.window_seconds) - now
                        ).total_seconds()
                    ),
                )
                raise RateLimitExceeded(retry_after)
            timestamps.append(now)
            data[client_ip] = [item.isoformat() for item in timestamps]

        self.store.update(operation)
