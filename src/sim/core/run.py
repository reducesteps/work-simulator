"""Driver for one simulation run: plan -> execute -> observe -> remember -> report."""

from __future__ import annotations

import typing as t
import uuid

from .steps import State, StepError, STEPS, run_step, serialize_state

__all__ = ["run", "State"]


def run(objective: t.Any, constraints: t.Optional[t.List[t.Any]] = None) -> t.Tuple[State, str]:
    """Run the full step set. Returns (final state, outcome). Outcome is 'completed' or 'failed'."""
    if constraints is None:
        constraints = []

    s = State(run_id=uuid.uuid4().hex[:12], objective=objective, constraints=constraints)
    failures: t.List[t.Any] = []

    for name in STEPS:
        try:
            new_s, done = run_step(name, s)
        except StepError as exc:
            failures.append({"step": name, "error": str(exc)})
            return s._replace(failures=failures), "failed"

        if not isinstance(new_s, State):
            raise StepError(name, f"step {name} did not return a State")

        if not done:
            return new_s, "incomplete"

        s = new_s

    return s, "completed"