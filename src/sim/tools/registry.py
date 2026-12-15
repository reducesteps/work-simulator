"""Tool definitions. Each tool runs in its own sandboxed subprocess."""

from __future__ import annotations

import os
import typing as t

__all__ = ["TOOLS"]


class _Tool(t.NamedTuple):
    name: str
    args: t.List[str] = None
    timeout: int = 60
    fn: t.Callable[[], t.Any] = None


def _write_tool() -> t.Dict[str, t.Any]:
    """Write a file inside the tool's own sandbox directory."""
    path = os.path.join(os.environ["SANDBOX"], "out.txt")
    with open(path, "w") as f:
        f.write("written by the work simulator\n")
    return {"path": path, "exists": os.path.exists(path)}


def _read_tool() -> t.Dict[str, t.Any]:
    """List the files inside the tool's own sandbox directory."""
    names = sorted(os.listdir(os.environ["SANDBOX"]))
    return {"files": names}


def _count_tool() -> t.Dict[str, t.Any]:
    """Count the lines in every file inside the tool's own sandbox directory."""
    counts = {}  # type: t.Dict[str, int]
    for name in os.listdir(os.environ["SANDBOX"]):
        with open(os.path.join(os.environ["SANDBOX"], name), "rb") as f:
            counts[name] = sum(1 for line in f if line.strip())
    return {"counts": counts}


TOOLS = {
    "write": _Tool(name="write", fn=_write_tool),
    "read": _Tool(name="read", fn=_read_tool),
    "count": _Tool(name="count", fn=_count_tool),
}