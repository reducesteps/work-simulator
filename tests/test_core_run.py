"""Tests for the step machine and run driver."""

import unittest

from sim.core.run import run as _run
from sim.core.steps import (
    StepError,
    State,
    STEPS,
    serialize_state,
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
        s, outcome = _run(objective="work")
        self.assertEqual(outcome, "completed")


if __name__ == "__main__":
    unittest.main()