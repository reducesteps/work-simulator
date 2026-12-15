"""Memory: append-only context per run, persisted to disk."""

from __future__ import annotations

import json
import os
import threading
import typing as t
import uuid

from ..core.steps import State

__all__ = ["MemoryStore", "append_memory", "query_memory"]


class MemoryStore:
    """Append-only store. Nothing overwrites an existing entry."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.RLock()
        self.entries = []
        self.load()

    def load(self) -> None:
        if os.path.exists(self.path):
            with open(self.path) as f:
                self.entries = json.load(f)

    def save(self) -> None:
        with self._lock:
            with open(self.path, "w") as f:
                json.dump(self.entries, f, indent=2)

    def append(self, entry: t.Dict[str, t.Any]) -> None:
        """Append one entry. Never modifies anything already stored."""
        with self._lock:
            self.entries.append({**entry, "id": uuid.uuid4().hex[:8]})
            self.save()

    def query(self, run_id: t.Optional[str] = None, limit: int = 50) -> t.List[t.Any]:
        """Return a bounded, ordered result."""
        rows = [e for e in self.entries if run_id is None or e.get("run_id") == run_id]
        return rows[-limit:]

    def count(self) -> int:
        with self._lock:
            return len(self.entries)


def append_memory(s: State, key: str, value: t.Any = None) -> None:
    """Record one observation for a run."""
    store = MemoryStore(_path())
    store.append({"run_id": s.run_id, "step": s.state.get("step"), "key": key, "value": value})


def query_memory(run_id: t.Optional[str] = None, limit: int = 50) -> t.List[t.Any]:
    """Query the store for a run."""
    return MemoryStore(_path()).query(run_id, limit)


def _path() -> str:
    import os.path as op

    here = op.dirname(op.abspath(__file__))
    return op.join(here, "..", "..", "..", "..", "memory.json")