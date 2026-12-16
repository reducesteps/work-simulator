"""Tests for the task intake path."""

import unittest

from sim.intake import parse_prompt


class TestIntake(unittest.TestCase):
    def test_plain_objective(self):
        objective, constraints = parse_prompt("Write a short report")
        self.assertEqual(objective, "Write a short report")
        self.assertEqual(constraints, [])

    def test_constraints_are_picked_up(self):
        _, constraints = parse_prompt(
            "Write a report\n"
            "must be under 50 words\n"
            "deadline is friday",
        )
        self.assertEqual(len(constraints), 2)
        self.assertIn("be under 50 words", constraints)
        self.assertIn("is friday", constraints)

    def test_empty_objective_raises(self):
        with self.assertRaises(ValueError):
            parse_prompt(None)


    def test_plan_is_json_with_the_objective_and_constraints(self):
        from sim.intake import plan_object

        plan = plan_object("Write a report\nmust be under 50 words:")
        self.assertEqual(plan["objective"], "Write a report\nmust be under 50 words:")
        self.assertIn("be under 50 words", plan["constraints"])
        self.assertEqual(len(plan["steps"]), 1)

    def test_intake_with_audio_degrades_when_no_transcriber(self):
        from sim.intake import intake

        plan = intake(objective="Write a report", audio="missing.ogg")
        self.assertIn("objective", plan)
        self.assertEqual(plan["steps"], ["work the objective through to completion"])


if __name__ == "__main__":
    unittest.main()