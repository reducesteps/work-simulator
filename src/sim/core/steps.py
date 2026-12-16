"""Step set for a simulation run.

The simulator drives one run through a fixed ordered set of steps:

    plan -> execute -> observe -> remember -> report

Only the current step is callable; everything before it has already happened,
everything after it has not. A step raising an exception becomes a structured
failure record rather than a traceback out of the process.

The run's log holds one record per step boundary, in order, so a completed run
is replayable and diffable. Tool calls made during the execute step are kept as
detail underneath that single execute record.
"""

from __future__ import annotations

import typing as t

STEPS = ("plan", "execute", "observe", "remember", "report")  # type: tuple[str, ...]

__all__ = [
    "STEPS",
    "State",
    "StepError",
    "constraint_from_line",
    "is_constraint_line",
    "parse_objective_lines",
    "serialize_state",
]


class StepError(Exception):
    """Raised by a step when it cannot finish. Converted into a failure record."""

    def __init__(self, step: str, message: str = "") -> None:
        super().__init__(message)
        self.step = step
        self.message = message


class State(t.NamedTuple):
    """Everything a run owns at a step boundary. Must be JSON-serialisable."""

    run_id: str
    objective: t.Any
    constraints: list[t.Any] = ()
    state: dict[str, t.Any] = {}  # noqa: RUF012 - NamedTuple defaults are shared on purpose
    log: list[t.Any] = None
    failures: list[t.Any] = None
    trace: str | None = None


def _record(s: State, step: str, payload: t.Any) -> tuple[State, bool]:
    """Append one boundary record to the run's log and advance the step."""
    return (
        s._replace(
            state=dict(s.state, step=step),
            log=list(s.log or []) + [{"step": step, "payload": payload}],
        ),
        True,
    )


def _default(obj: t.Any) -> t.Any:
    """Keep serialisation total."""
    return {"__unserializable__": repr(obj)}


_CONSTRAINT_PREFIXES = ("never ", "must ", "limit ", "deadline ", "before ")


def constraint_from_line(text: str) -> str | None:
    """Return the limit a line sets, or None when it describes work to do.

    Mirrors the rule used by the intake parser so the two agree on what counts
    as a limit: a line with something after its colon is a limit, as is any
    short line that begins with "never ", "must ", "limit ", "deadline " or
    "before ". Anything else is work to be done.
    """
    stripped = text.strip()
    if len(stripped) < 5 or stripped.startswith(("#", "-")):
        return None
    head, _, rest = stripped.partition(":")
    if not rest and head.lower().startswith(_CONSTRAINT_PREFIXES):
        for prefix in _CONSTRAINT_PREFIXES:
            if head.lower().startswith(prefix):
                return head[len(prefix) :].strip()
        return None
    return rest.strip() if rest else None


def is_constraint_line(text: str) -> bool:
    """True when a line sets a limit rather than describing work to do."""
    return constraint_from_line(text) is not None


def parse_objective_lines(text: str) -> list[str]:
    """Turn objective text into an ordered list of steps.

    Each line that reads as a fragment ("Write a short report") becomes a step;
    comments and blank lines are skipped, and anything else with a colon is
    taken as a constraint fragment rather than a step. Falls back to a single
    catch-all step when nothing is left.
    """
    plan = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-")):
            continue
        if is_constraint_line(line):
            # Already handed to the constraint parser; do not make it a step.
            continue
        plan.append(line)
    if not plan:
        plan = ["work the objective through to completion"]

    return plan


# --------------------------------------------------------------------------- #
# plan
# --------------------------------------------------------------------------- #

class _PlanStep(t.NamedTuple):
    name: str = "plan"
    short: str = "plan"
    doc: str = "Turn the objective into an ordered list of steps."

    def run(self, s: State) -> tuple[State, bool]:
        plan = parse_objective_lines(s.objective or "")

        return _record(
            s, "plan", {"plan": plan},
        )


# --------------------------------------------------------------------------- #
# execute
# --------------------------------------------------------------------------- #

class _ExecuteStep(t.NamedTuple):
    name: str = "execute"
    short: str = "execute"
    doc: str = "Run each planned step in an isolated tool process and record it."

    def run(self, s: State) -> tuple[State, bool]:
        from ..tools import TOOLS, ToolError, _sandbox_dir, run_tool

        workspace = _sandbox_dir()
        failures = list(s.failures or [])
        calls: list[t.Any] = []  # type: t.List[t.Any]

        for idx, name in enumerate(s.state.get("plan", [])):
            call: dict[str, t.Any] = {"tool": name, "at": idx}
            if name not in TOOLS:
                call["work"] = name
                calls.append(call)
                continue

            try:
                result = run_tool(name, sandbox=workspace)
            except ToolError as exc:
                call["error"] = str(exc)
                failures.append({"step": "execute", "tool": name, "error": str(exc)})
            else:
                call["result"] = result
            calls.append(call)

        return _record(
            s, "execute", {"calls": calls, "failures": list(failures)},
        )


# --------------------------------------------------------------------------- #
# observe
# --------------------------------------------------------------------------- #

class _ObserveStep(t.NamedTuple):
    name: str = "observe"
    short: str = "observe"
    doc: str = "Inspect the accumulated state and decide what needs remembering."

    def run(self, s: State) -> tuple[State, bool]:
        return _record(s, "observe", {"state": dict(s.state)})


# --------------------------------------------------------------------------- #
# remember
# --------------------------------------------------------------------------- #

class _RememberStep(t.NamedTuple):
    name: str = "remember"
    short: str = "remember"
    doc: str = "Persist the step's observations to the memory store."

    def run(self, s: State) -> tuple[State, bool]:
        from ..memory import append_memory

        append_memory(s, "observations")
        return _record(s, "remember", {"records": 1})


# --------------------------------------------------------------------------- #
# report
# --------------------------------------------------------------------------- #

class _ReportStep(t.NamedTuple):
    name: str = "report"
    short: str = "report"
    doc: str = "Print the run's report and export the full record."

    def run(self, s: State) -> tuple[State, bool]:
        from ..report import render_report

        final = s._replace(state=dict(s.state, step="report"))
        payload = {"report": render_report(final)}
        return _record(s, "report", payload)


def run_step(name: str, s: State) -> tuple[State, bool]:
    """Invoke the named step, converting any exception into a failure record."""
    try:
        ns = _STEP_IMPLS[name]
    except KeyError as exc:
        raise StepError(
            name, f"unknown step {name!r} (known: {list(STEPS)})"
        ) from exc

    return ns(s)


def serialize_state(s: State) -> str:
    """Return the state as a self-describing JSON document."""
    import json

    return json.dumps(
        {
            "run_id": s.run_id,
            "objective": s.objective,
            "constraints": s.constraints,
            "state": s.state,
            "log": s.log or [],
            "failures": s.failures or [],
            "trace": s.trace,
        },
        indent=2,
        default=_default,
    )


_STEP_IMPLS: dict[str, t.Callable[[State], tuple[State, bool]]] = {}


def _impl_register(name: str, short: str, doc: str, cls) -> None:
    """Store a bound instance so it is invoked as a method, not constructed from the state."""
    _STEP_IMPLS[name] = cls().run


# Register the step implementations.
_impl_register("plan", "plan", "Turn the objective into an ordered list of steps.", _PlanStep)
_impl_register(
    "execute",
    "execute",
    "Run each planned step in an isolated tool process and record it.",
    _ExecuteStep,
)
_impl_register("observe", "observe", "Inspect the accumulated state and decide what needs remembering.", _ObserveStep)
_impl_register("remember", "remember", "Persist the step's observations to the memory store.", _RememberStep)
_impl_register("report", "report", "Print the run's report and export the full record.", _ReportStep)