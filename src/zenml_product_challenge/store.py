"""Tiny local persistence layer for the challenge starter.

This file is intentionally underpowered. Candidates may replace it with SQLite,
extend it, or keep the JSON approach if they make it robust enough.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_STORE_DIR = Path(".kitaru_challenge")


class LocalStore:
    """A minimal JSON-file store used by the starter runtime."""

    def __init__(self, root: Path | str = DEFAULT_STORE_DIR) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def run_path(self, run_id: str) -> Path:
        return self.root / f"{run_id}.json"

    def load_run(self, run_id: str) -> dict[str, Any]:
        path = self.run_path(run_id)
        if not path.exists():
            return {"run_id": run_id, "status": "new", "checkpoints": []}
        return json.loads(path.read_text(encoding="utf-8"))

    def save_run(self, run_id: str, payload: dict[str, Any]) -> None:
        path = self.run_path(run_id)
        path.write_text(
            json.dumps(payload, indent=2, sort_keys=True),
            encoding="utf-8",
        )

    def list_runs(self) -> list[dict[str, Any]]:
        runs: list[dict[str, Any]] = []
        for path in sorted(self.root.glob("*.json")):
            runs.append(json.loads(path.read_text(encoding="utf-8")))
        return runs
