"""Task intake: free text in, structured plan out."""

from __future__ import annotations

import sys
import typing as t

from ..core.steps import State, constraint_from_line, is_constraint_line, parse_objective_lines
from . import transcribe
from .transcribe import transcribe_audio

__all__ = ["intake", "make_state", "parse_prompt", "plan_object", "transcribe"]


def parse_prompt(text: t.Any, constraints: list[t.Any] | None = None) -> tuple[str, list[t.Any]]:
    """Turn free text into an objective plus a list of constraints.

    Returns (objective, constraints). Anything the prompt sets as a hard limit is
    captured in constraints so downstream steps can honour it; lines that describe
    work to be done are left for the step parser.
    """
    if text is None or not str(text).strip():
        raise ValueError("intake: no objective given")

    objective = str(text).strip()

    constraints = list(constraints or [])
    for line in objective.splitlines():
        stripped = line.strip()
        if len(stripped) < 5:
            continue
        if is_constraint_line(stripped):
            constraints.append(constraint_from_line(stripped))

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
    a run can be inspected or replayed from the plan alone. `audio` records how
    the work arrived, so a replay can tell whether it came through transcription.
    """
    objective, constraints = parse_prompt(text, constraints)
    return {
        "objective": objective,
        "constraints": list(constraints),
        "steps": parse_objective_lines(objective),
        "exit_conditions": ["state.step == report"],
        "audio": bool(audio),
    }


def intake(
    objective: t.Any = None,
    constraints: list[t.Any] | None = None,
    audio: str | None = None,
) -> dict[str, t.Any]:
    """Run intake over a prompt, optionally transcribing an attached voice note first.

    An explicit `objective` always wins over whatever the transcript supplies; a
    voice note contributes its parsed constraints as well. When nothing is given at
    all the run still gets a runnable default rather than crashing, so a missing
    transcriber never blocks intake.
    """
    if audio is not None:
        transcript = transcribe_audio(audio)
        if transcript is None:
            print(f"note: no transcriber available for {audio!r}; running on the raw text", file=sys.stderr)
        elif objective is None:
            # No explicit work given yet: the voice note supplies it.
            objective, constraints = parse_prompt(transcript, constraints)

    constraints = list(constraints or [])

    if objective is None:
        # No text at all yet: the engine still has a runnable default rather than a crash.
        print("note: intake has no objective; running the default step", file=sys.stderr)
        objective = "work the objective through to completion"

    return plan_object(objective, constraints, audio=audio is not None)