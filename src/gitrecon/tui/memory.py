"""What was answered last, per command and task."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Memory:
    """Last answers per command and task, so a repeated run is a couple of enters."""

    path: Path
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}

    def get(self, kind: str, name: str) -> dict[str, Any]:
        return dict(self.data.get(kind, {}).get(name, {}))

    def put(self, kind: str, name: str, value: dict[str, Any]) -> None:
        self.data.setdefault(kind, {})[name] = value
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(self.data, indent=1, ensure_ascii=False), encoding="utf-8"
            )
        except OSError:
            pass  # a read-only data dir must not break the menu
