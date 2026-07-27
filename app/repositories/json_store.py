import json
from pathlib import Path
from typing import Any, Callable

from filelock import FileLock


class JsonStore:
    def __init__(self, path: Path, default_factory: Callable[[], Any]) -> None:
        self.path = path
        self.default_factory = default_factory
        self.lock = FileLock(f"{path}.lock")

    def update(self, operation: Callable[[Any], Any]) -> Any:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock:
            data = self._read()
            result = operation(data)
            temporary = self.path.with_suffix(f"{self.path.suffix}.tmp")
            temporary.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(self.path)
            return result

    def read(self) -> Any:
        with self.lock:
            return self._read()

    def _read(self) -> Any:
        if not self.path.exists():
            return self.default_factory()
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return self.default_factory()
