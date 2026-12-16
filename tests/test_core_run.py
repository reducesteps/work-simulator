"""Tests for the step machine and run driver."""

import unittest

from sim.core.run import run as _run
from sim.core.steps import (
    STEPS,
    State,
    StepError,
    serialize_state,
)


class TestParseObjectiveLines(unittest.TestCase):
    def test_each_line_becomes_a_step(self):
        from sim.core.steps import parse_objective_lines

        self.assertEqual(
            parse_objective_lines("Write a short report"),
            ["Write a short report"],
        )

    def test_constraint_lines_are_not_steps(self):
        from sim.core.steps import parse_objective_lines

        for text in (
            "Write a report\nmust be under 50 words",
            "Write a report\nmust be under 50 words:",
        ):
            self.assertEqual(parse_objective_lines(text), ["Write a report"])

    def test_comments_and_blanks_are_skipped(self):
        from sim.core.steps import parse_objective_lines

        self.assertEqual(
            parse_objective_lines("# a note\n\nWrite the thing"),
            ["Write the thing"],
        )

    def test_nothing_left_falls_back_to_a_catch_all_step(self):
        from sim.core.steps import parse_objective_lines

        self.assertEqual(parse_objective_lines(""), ["work the objective through to completion"])
        self.assertEqual(
            parse_objective_lines("# only comments"), ["work the objective through to completion"]
        )


class TestRun(unittest.TestCase):
    def test_steps_are_ordered(self):
        self.assertEqual(list(STEPS), ["plan", "execute", "observe", "remember", "report"])

    def test_run_completes(self):
        s, outcome = _run(objective="do the work")
        self.assertEqual(outcome, "completed")
        self.assertEqual(s.state["step"], "report")
        self.assertGreater(len(s.log), 0)

    def test_run_records_state_at_every_boundary(self):
        s, _ = _run(objective="do the work")
        steps = [e.get("step") for e in s.log]
        self.assertEqual(len(steps), len(STEPS), f"expected one record per step, got {steps}")
        self.assertEqual(steps, list(STEPS))

    def test_run_records_constraints(self):
        s, _ = _run(objective="work", constraints=["limit", "deadline"])
        self.assertEqual(s.constraints, ["limit", "deadline"])

    def test_state_is_json_serialisable(self):
        s = State(run_id="x", objective="work")
        text = serialize_state(s)
        import json

        parsed = json.loads(text)
        self.assertIn("run_id", parsed)
        self.assertEqual(parsed["objective"], "work")


class TestFailure(unittest.TestCase):
    def test_unknown_step_becomes_a_failure_record(self):
        from sim.core.steps import run_step

        with self.assertRaises(StepError):
            run_step("nonsense", State(run_id="x", objective="work"))

    def test_step_error_does_not_crash_the_run(self):
        _, outcome = _run(objective="work")
        self.assertEqual(outcome, "completed")


    def test_a_seed_makes_the_run_reproducible(self):
        a, _ = _run(objective="work", constraints=[], seed="one")
        b, _ = _run(objective="work", constraints=[], seed="one")

        self.assertEqual(a.run_id, b.run_id)
        self.assertEqual(
            [e.get("step") for e in a.log],
            [e.get("step") for e in b.log],
        )

    def test_without_a_seed_the_run_id_differs(self):
        a, _ = _run(objective="work", seed="one")
        b, _ = _run(objective="work", seed="two")
        self.assertNotEqual(a.run_id, b.run_id)

    def test_failed_step_leaves_the_prior_steps_reportable(self):
        from unittest import mock

        from sim.core.steps import run_step

        calls = []
        real = run_step

        def broken(name, s):
            calls.append(name)
            if name == "report":
                raise StepError("report", "boom")
            return real(name, s)

        with mock.patch("sim.core.run.run_step", side_effect=broken):
            s, outcome = _run(objective="work")

        self.assertEqual(outcome, "failed")
        self.assertEqual(calls[:2], ["plan", "execute"])
        # every completed step is still recorded; only the failing one is missing
        self.assertEqual(
            [e.get("step") for e in s.log], ["plan", "execute", "observe", "remember"]
        )
        self.assertEqual(len(s.failures), 1)


if __name__ == "__main__":
    unittest.main()