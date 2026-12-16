"""Tests for the reporting and export path."""

import json
import sys
import unittest

from sim.core.steps import State
from sim.report import export_record, render_report


class TestReport(unittest.TestCase):
    def test_render_shows_summary_and_timeline(self):
        s = State(run_id="abc", objective="work", state={"step": "report"})
        report = render_report(s)
        self.assertIn("WORK SIMULATOR REPORT", report)
        self.assertIn("run id      : abc", report)
        self.assertIn("objective   : work", report)

    def test_render_shows_failures(self):
        s = State(
            run_id="abc",
            objective="work",
            failures=[{"step": "execute", "error": "boom"}],
        )
        self.assertIn("FAILURES", render_report(s))

    def test_export_is_valid_json(self):
        s = State(run_id="abc", objective="work")
        record = export_record(s)
        parsed = json.loads(record)
        self.assertEqual(parsed["run_id"], "abc")
        self.assertIn("log", parsed)


    def test_log_level_comes_from_the_environment(self):
        from io import StringIO
        from unittest import mock

        from sim.report import log

        buf = StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            with mock.patch.dict("os.environ", {"SIM_LOG_LEVEL": "warn"}):
                log("info", "ignored")
                log("warn", "honoured")
        finally:
            sys.stdout = old

        text = buf.getvalue()
        self.assertNotIn('"level": "info"', text)
        self.assertIn('"level": "warn"', text)


if __name__ == "__main__":
    unittest.main()