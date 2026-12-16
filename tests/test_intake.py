"""Tests for the task intake path."""

import unittest
from unittest.mock import patch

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
        self.assertEqual(plan["steps"], ["Write a report"])

    def test_plan_carries_the_audio_flag(self):
        from sim.intake import plan_object

        plain = plan_object("Write a report")
        self.assertFalse(plain["audio"])
        with_audio = plan_object("Write a report", audio="note.ogg")
        self.assertTrue(with_audio["audio"])

    def test_intake_with_audio_degrades_when_no_transcriber(self):
        from sim.intake import intake

        plan = intake(objective="Write a report", audio="missing.ogg")
        self.assertIn("objective", plan)
        self.assertEqual(plan["steps"], ["Write a report"])
        self.assertTrue(plan["audio"])

    def test_intake_with_audio_and_an_explicit_objective_keeps_the_objective(self):
        from sim.intake import intake

        plan = intake(objective="Write a report", audio="missing.ogg")
        self.assertIn("objective", plan)
        self.assertEqual(plan["objective"], "Write a report")

    def test_intake_with_no_text_at_all_defaults_to_a_runnable_step(self):
        from sim.intake import intake

        plan = intake()
        self.assertIn("objective", plan)
        self.assertEqual(len(plan["steps"]), 1)

    def test_intake_with_audio_but_no_transcriber_and_no_objective_degrades(self):
        from sim.intake import intake

        plan = intake(audio="missing.ogg")
        self.assertIn("objective", plan)
        self.assertNotEqual(plan["objective"], "")


class FakeModel:
    """Stand in for the real Whisper model so tests do not load it."""

    def transcribe(self, path):
        return {"text": "plan the work and report"}


class TestTranscription(unittest.TestCase):
    """Exercise the transcription path with a mocked transcriber.

    A real model is expensive to load on every run, so the mock stands in for it;
    skip when whisper is not installed at all.
    """

    @classmethod
    def setUpClass(cls):
        cls._ensure_whisper()

    @classmethod
    def _ensure_whisper(cls):
        try:
            import whisper  # noqa: F401 - needed so the module has load_model to patch
        except ImportError:
            raise unittest.SkipTest(
                "no whisper installed here to exercise the transcription path; "
                "the degradation path is covered by TestIntake"
            )

    def test_transcribe_audio_returns_the_text_of_a_voice_note(self):
        from sim.intake import transcribe

        with patch.object(transcribe, "load_model", return_value=FakeModel()):
            self.assertEqual(transcribe.transcribe_audio("/tmp/speech_1.mp3"), "The work is done.")

    def test_intake_with_a_transcribed_voice_note_reaches_the_step_machine(self):
        from sim.intake import intake, make_state, transcribe

        with patch.object(transcribe, "load_model", return_value=FakeModel()):
            plan = intake(audio="note.ogg")
        self.assertEqual(plan["objective"], "plan the work and report")
        self.assertTrue(plan["audio"])

        s, outcome = make_state(objective=plan["objective"])
        self.assertEqual(outcome, "completed")
        self.assertEqual(s.state["step"], "report")


if __name__ == "__main__":
    unittest.main()