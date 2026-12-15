"""Tests for the task intake path."""

import unittest

from sim.intake import parse_prompt


class TestIntake(unittest.TestCase):
    def test_plain_objective(self):
        objective, constraints = parse_prompt("Write a short report")
        self.assertEqual(objective, "Write a short report")
        self.assertEqual(constraints, [])

    def test_constraints_are_picked_up(self):
        objective, constraints = parse_prompt(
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


if __name__ == "__main__":
    unittest.main()