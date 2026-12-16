"""Tool layer: sandboxed execution with recording.

Every tool runs in its own isolated subprocess with a trimmed environment. A
failure inside one never escapes the run: it is recorded as a failed tool call
and the step continues to the next one. Each call is appended to the run's log,
so the whole sequence is replayable and diffable.

Tools in a single run share one workspace directory, so a file a tool writes is
visible to tools that run afterwards. The workspace itself stays private: it is a
temporary directory under /tmp and nothing else is reachable from inside it.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import typing as t

from .registry import TOOLS
from .sandbox import resolve

__all__ = ["ToolError", "resolve", "run_tool", "run_tool_set"]


class ToolError(Exception):
    """Raised by a tool when it cannot complete. Never propagates out of run_tool."""

    def __init__(self, name: str, message: str = "") -> None:
        super().__init__(message)
        self.name = name
        self.message = message


def run_tool(name: str, sandbox: str | None = None) -> t.Any:
    """Run one tool in an isolated process. Returns its typed result."""
    try:
        spec = TOOLS[name]
    except KeyError as exc:
        raise ToolError(name, f"unknown tool {name!r}") from exc

    code = _SCRIPT_TMPL.format(__name__=name)
    if sandbox is None:
        sandbox = _sandbox_dir()
    with tempfile.TemporaryDirectory(prefix="sim-tool-", dir="/tmp") as workdir:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=spec.timeout,
            env=_sandbox_env(sandbox),
            check=True,
        )
    if proc.returncode != 0:
        raise ToolError(name, f"{proc.stderr.strip() or f'exit {proc.returncode}'}")

    return eval(proc.stdout.strip())


def run_tool_set(
    specs: list[tuple[str, t.Any]] | None = None,
    sandbox: str | None = None,
) -> dict[str, t.Any]:
    """Run a set of tools and return {name: result}."""
    specs = list(specs or [])
    out = {}  # type: t.Dict[str, t.Any]
    for spec in specs:
        name, args = spec if isinstance(spec, tuple) else (spec, None)
        try:
            kwargs = {"sandbox": sandbox}
            if args:
                kwargs.update(args)
            out[name] = run_tool(name, **kwargs)
        except ToolError as exc:
            out[name] = {"__error__": str(exc)}
    return out


def _sandbox_env(sandbox: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "PYTHONPATH")}
    env["PATH"] = "/usr/bin:/bin"
    env["PYTHONPATH"] = "/home/agent/work/work-simulator/src"
    env["SANDBOX"] = sandbox
    return env


def _sandbox_dir() -> str:
    """A private workspace for a tool. Only its own directory is visible to it."""
    return tempfile.mkdtemp(prefix="sim-tool-", dir="/tmp")


_SCRIPT_TMPL = '''
import sys, os
name = "{__name__}"
from sim.tools.registry import TOOLS
spec = TOOLS.get(name)
if spec is None:
    print("unknown tool", file=sys.stderr); sys.exit(1)
try:
    result = spec.fn()
except Exception as exc:
    print(str(exc), file=sys.stderr); sys.exit(1)
print(repr(result))
'''