"""Tiny JSON-file store with an exclusive lock.

Good enough for a local demo: one file, human-readable, no database.
The lock keeps a read-modify-write from tearing if two requests overlap.
"""

import json
from pathlib import Path
from typing import Any, Callable

import fcntl


class JsonStore:
    def __init__(self, path: Path, default: dict[str, Any]) -> None:
        self.path = path
        self.default = default

    def ensure(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps(self.default, indent=2) + "\n")

    def read(self) -> dict[str, Any]:
        self.ensure()
        with self.path.open("r", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_SH)
            try:
                return json.load(handle)
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    def update(self, mutator: Callable[[dict[str, Any]], Any]) -> Any:
        """Run mutator on the document and write it back. Returns mutator's result."""
        self.ensure()
        with self.path.open("r+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                data = json.load(handle)
                result = mutator(data)
                handle.seek(0)
                json.dump(data, handle, indent=2)
                handle.write("\n")
                handle.truncate()
                return result
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
