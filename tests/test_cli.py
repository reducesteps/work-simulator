"""Tests for the command line entry point."""

import json
import unittest
from pathlib import Path


def run_cli(*argv):
    from sim.cli import main

    out = []
    old = Path("stdout")
    import sys, io

    buf = io.StringIO()
    sys.stdout = buf
    try:
        return main(list(argv))
    finally:
        sys.stdout = old


class TestCli(unittest.TestCase):
    def test_run_prints_a_report(self):
        code = run_cli("run", "do the work")
        self.assertEqual(code, 0)

    def test_replay_reads_a_record(self):
        record = json.dumps({"run_id": "abc", "objective": "work", "state": {"step": "report"}})
        path = Path("record.json")
        path.write_text(record)
        try:
            self.assertEqual(run_cli("replay", str(path)), 0)
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()