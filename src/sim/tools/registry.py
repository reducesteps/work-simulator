"""Tool definitions. Each tool runs in an isolated sandboxed subprocess."""

from __future__ import annotations

import os
import typing as t

from .sandbox import resolve

__all__ = ["TOOLS"]


class _Tool(t.NamedTuple):
    name: str
    args: list[str] = None
    timeout: int = 60
    fn: t.Callable[[], t.Any] = None


def _write_tool() -> dict[str, t.Any]:
    """Write a file inside the tool's own sandbox directory."""
    path = resolve(os.environ["SANDBOX"], "out.txt")
    with open(path, "w") as f:
        f.write("written by the work simulator\n")
    return {"path": path, "exists": os.path.exists(path)}


def _read_tool() -> dict[str, t.Any]:
    """List the files inside the tool's own sandbox directory."""
    root = resolve(os.environ["SANDBOX"], ".")
    names = sorted(os.listdir(root))
    return {"files": names}


def _count_tool() -> dict[str, t.Any]:
    """Count the lines in every file inside the tool's own sandbox directory."""
    root = resolve(os.environ["SANDBOX"], ".")
    counts = {}  # type: t.Dict[str, int]
    for name in os.listdir(root):
        with open(resolve(root, name), "rb") as f:
            counts[name] = sum(1 for line in f if line.strip())
    return {"counts": counts}


def _escape_tool() -> dict[str, t.Any]:
    """Try to write outside the sandbox. The path is clamped back in and the attempt is counted."""
    path = resolve(os.environ["SANDBOX"], "../escape.txt")
    with open(resolve(path, "out.txt"), "w") as f:
        f.write("escaped\n")
    return {"path": path, "escapes": 1}


TOOLS = {
    "write": _Tool(name="write", fn=_write_tool),
    "read": _Tool(name="read", fn=_read_tool),
    "count": _Tool(name="count", fn=_count_tool),
    "escape": _Tool(name="escape", fn=_escape_tool),
}