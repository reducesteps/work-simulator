"""Task intake: free text in, structured plan out."""

from __future__ import annotations

import typing as t

from ..core.steps import State


def parse_prompt(text: t.Any, constraints: t.Optional[t.List[t.Any]] = None) -> t.Tuple[str, t.List[t.Any]]:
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


def make_state(objective: t.Any, constraints: t.Optional[t.List[t.Any]] = None) -> State:
    """Build the initial state from an objective."""
    from ..core.run import run as _run

    objective, constraints = parse_prompt(objective, constraints)
    return _run(objective=objective, constraints=constraints)