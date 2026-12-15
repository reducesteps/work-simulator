"""Command line entry point for the work simulator."""

from __future__ import annotations

import argparse
import json
import typing as t
import uuid
from types import SimpleNamespace

from .core.run import run as _run
from .report import export_record, render_report

__all__ = ["main"]


def main(argv: t.Optional[t.List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="work-simulator", description="Simulate work end to end.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="run the simulator on an objective")
    p_run.add_argument("objective", nargs="?", help="the work to simulate")
    p_run.add_argument("--constraints", action="append", default=None, help="a hard limit")
    p_run.add_argument("--seed", help="fixed seed for a reproducible run")
    p_run.add_argument("-v", "--verbose", action="store_true")
    p_run.add_argument("-q", "--quiet", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_replay = sub.add_parser("replay", help="replay a recorded state file")
    p_replay.add_argument("file", help="path to an exported JSON record")
    p_replay.add_argument("-v", "--verbose", action="store_true")
    p_replay.set_defaults(func=cmd_replay)

    args = parser.parse_args(argv)
    return args.func(args)


def cmd_run(args: argparse.Namespace) -> int:
    objective = args.objective or "work through the assigned objective to completion"
    constraints = args.constraints or []

    s, outcome = _run(objective=objective, constraints=constraints)

    if args.verbose and not args.quiet:
        print(render_report(s))

    print(export_record(s))
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    with open(args.file) as f:
        record = json.load(f)

    s = _reconstruct(record)
    if args.verbose:
        print(render_report(s))
    print(export_record(s))
    return 0


def _reconstruct(record: t.Dict[str, t.Any]) -> SimpleNamespace:
    """Rebuild the state from a serialized document."""
    return SimpleNamespace(
        run_id=record.get("run_id"),
        objective=record.get("objective"),
        constraints=record.get("constraints", []),
        state=record.get("state", {}),
        log=record.get("log") or [],
        failures=record.get("failures") or [],
        trace=record.get("trace"),
    )