"""Observability: structured logging, per-run traces and reporting."""

from __future__ import annotations

import json
import typing as t
from datetime import datetime, timezone

from ..core.steps import State

__all__ = ["render_report", "export_record", "log"]


def log(level: str = "info", message: str = "") -> None:
    """Emit a structured JSON line."""
    print(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "level": level, "message": message}))


def render_report(s: State) -> str:
    """Print the run's report: summary, timeline and failures."""
    outcome = s.state.get("step", "")
    lines = [
        "=" * 60,
        "WORK SIMULATOR REPORT",
        "=" * 60,
        f"run id      : {s.run_id}",
        f"objective   : {s.objective}",
        f"constraints : {', '.join(str(c) for c in s.constraints) or 'none'}",
        f"outcome     : {outcome}",
        "-" * 60,
        "TIMELINE",
        "-" * 60,
    ]

    for entry in (s.log or []):
        step = entry.get("step")
        payload = entry.get("payload") or {}
        detail = ""
        if isinstance(payload, dict):
            for key in sorted(payload):
                value = payload[key]
                if isinstance(value, list):
                    detail += f"  {key}: " + ", ".join(str(x) for x in value) + "\n"
                elif isinstance(value, dict):
                    detail += f"  {key}:\n    " + "\n    ".join(
                        f"{k}: {v}" for k, v in sorted(value.items())
                    ) + "\n"
                else:
                    detail += f"  {key}: {value}\n"
        lines.append(f"{step:<10} {detail}")

    if s.failures:
        lines.extend(["-" * 60, "FAILURES", "-" * 60])
        for f in s.failures:
            lines.append(
                f"  {f.get('step', '?')}  {f.get('error', str(f))}"
            )

    lines.append("=" * 60)
    return "\n".join(lines)


def export_record(s: State) -> str:
    """Export the full record as a self-describing JSON document."""
    from ..core.run import serialize_state

    return serialize_state(s)