"""Task intake: free text in, structured plan out."""

from __future__ import annotations

import sys
import typing as t

from ..core.steps import State, parse_objective_lines
from .transcribe import transcribe_audio

__all__ = ["intake", "make_state", "parse_prompt", "plan_object"]


def parse_prompt(text: t.Any, constraints: list[t.Any] | None = None) -> tuple[str, list[t.Any]]:
    """Turn free text into an objective plus a list of constraints.

    Returns (objective, constraints). Anything the prompt sets as a hard limit is
    captured in constraints so downstream steps can honour it.
    """
    if text is None or not str(text).strip():
        raise ValueError("intake: no objective given")

    objective = str(text).strip()

    constraints = list(constraints or [])
    for line in objective.splitlines():
        stripped = line.strip()
        if len(stripped) < 5:
            continue
        head, _, rest = stripped.partition(":")
        if not rest and head.lower().startswith(("never ", "must ", "limit ", "deadline ", "before ")):
            # "must be under 50 words" -> "be under 50 words"
            constraint = head.strip()
            for prefix in ("never ", "must ", "limit ", "deadline ", "before "):
                if constraint.startswith(prefix):
                    constraint = constraint[len(prefix) :]
                    break
            constraints.append(constraint)
            continue

        # "deadline is friday" / "keep it under fifty words"
        if rest:
            constraints.append(rest.strip())

    return objective, constraints


def make_state(objective: t.Any, constraints: list[t.Any] | None = None) -> State:
    """Build the initial state from an objective."""
    from ..core.run import run as _run

    objective, constraints = parse_prompt(objective, constraints)
    return _run(objective=objective, constraints=constraints)


def plan_object(
    text: t.Any = None,
    constraints: list[t.Any] | None = None,
    audio: str | None = None,
) -> dict[str, t.Any]:
    """Build the JSON plan the engine consumes.

    The plan carries the objective, the constraints taken from the prompt, the
    ordered steps derived from it and the exit conditions. It is serialisable, so
    a run can be inspected or replayed from the plan alone.
    """
    objective, constraints = parse_prompt(text, constraints)
    return {
        "objective": objective,
        "constraints": list(constraints),
        "steps": parse_objective_lines(objective),
        "exit_conditions": ["state.step == report"],
    }


def intake(
    objective: t.Any = None,
    constraints: list[t.Any] | None = None,
    audio: str | None = None,
) -> dict[str, t.Any]:
    """Run intake over a prompt, optionally transcribing an attached voice note first."""
    if audio is not None:
        transcript = transcribe_audio(audio)
        if transcript is None:
            print(f"note: no transcriber available for {audio!r}; running on the raw text", file=sys.stderr)
        else:
            objective, constraints = parse_prompt(transcript, constraints)

    constraints = constraints or []

    return plan_object(objective, constraints, audio=audio)