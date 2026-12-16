"""Driver for one simulation run: plan -> execute -> observe -> remember -> report."""

from __future__ import annotations

import hashlib
import typing as t

from .steps import STEPS, State, StepError, run_step

__all__ = ["State", "run"]


def run(
    objective: t.Any,
    constraints: list[t.Any] | None = None,
    seed: str | None = None,
) -> tuple[State, str]:
    """Run the full step set. Returns (final state, outcome). Outcome is 'completed' or 'failed'.

    `seed` makes a run reproducible: with the same objective, constraints and seed
    the run id (and therefore every log entry) is identical across runs. Without it
    the id is random so two runs of the same input only differ in that one field.
    """
    if constraints is None:
        constraints = []

    s = State(
        run_id=_run_id(objective, constraints, seed),
        objective=objective,
        constraints=constraints,
    )
    failures: list[t.Any] = []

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


def _run_id(objective: t.Any, constraints: list[t.Any], seed: str) -> str:
    """Derive a stable run id from the inputs."""
    digest = hashlib.sha256()
    digest.update(f"wsm:{objective}".encode())
    for c in constraints:
        digest.update(f"{c}".encode())
    if seed is not None:
        digest.update(f":seed:{seed}".encode())
    return digest.hexdigest()[:12]