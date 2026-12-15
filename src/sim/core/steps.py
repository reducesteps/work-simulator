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
    constraints: t.List[t.Any] = ()
    state: t.Dict[str, t.Any] = {}
    log: t.List[t.Any] = None
    failures: t.List[t.Any] = None
    trace: t.Optional[str] = None


def _record(s: State, step: str, payload: t.Any) -> t.Tuple[State, bool]:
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


# --------------------------------------------------------------------------- #
# plan
# --------------------------------------------------------------------------- #

class _PlanStep(t.NamedTuple):
    name: str = "plan"
    short: str = "plan"
    doc: str = "Turn the objective into an ordered list of steps."

    def run(self, s: State) -> t.Tuple[State, bool]:
        plan = []  # type: t.List[str]
        for line in (s.objective or "").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            if ":" in line and len(line) > 12:
                plan.append(line.split(":", 1)[0].strip())
        if not plan:
            plan = ["work the objective through to completion"]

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

    def run(self, s: State) -> t.Tuple[State, bool]:
        from ..tools import _sandbox_dir, TOOLS, run_tool, ToolError

        workspace = _sandbox_dir()
        failures = list(s.failures or [])
        calls: t.List[t.Any] = []  # type: t.List[t.Any]

        for idx, name in enumerate(s.state.get("plan", [])):
            call: t.Dict[str, t.Any] = {"tool": name, "at": idx}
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

    def run(self, s: State) -> t.Tuple[State, bool]:
        return _record(s, "observe", {"state": dict(s.state)})


# --------------------------------------------------------------------------- #
# remember
# --------------------------------------------------------------------------- #

class _RememberStep(t.NamedTuple):
    name: str = "remember"
    short: str = "remember"
    doc: str = "Persist the step's observations to the memory store."

    def run(self, s: State) -> t.Tuple[State, bool]:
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

    def run(self, s: State) -> t.Tuple[State, bool]:
        from ..report import render_report

        final = s._replace(state=dict(s.state, step="report"))
        payload = {"report": render_report(final)}
        return _record(s, "report", payload)


def run_step(name: str, s: State) -> t.Tuple[State, bool]:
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


_STEP_IMPLS: t.Dict[str, t.Callable[[State], t.Tuple[State, bool]]] = {}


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