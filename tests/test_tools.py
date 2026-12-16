"""Tests for the sandboxed tool layer."""

import unittest
from pathlib import Path

from sim.tools import _sandbox_dir, run_tool_set


class TestTools(unittest.TestCase):
    def setUp(self):
        self.workspace = _sandbox_dir()

    def test_write_is_isolated(self):
        result = run_tool_set([("write", None)], sandbox=self.workspace)
        self.assertEqual(result["write"]["exists"], True)

    def test_read_sees_only_the_sandbox(self):
        _ = run_tool_set([("read", None)], sandbox=self.workspace)
        after = run_tool_set([("write", None), ("read", None)], sandbox=self.workspace)
        self.assertIn("out.txt", after["read"]["files"])
        self.assertEqual(after["read"]["files"], ["out.txt"])

    def test_count_reads_every_file(self):
        run_tool_set([("write", None)], sandbox=self.workspace)
        result = run_tool_set([("count", None)], sandbox=self.workspace)
        self.assertEqual(result["count"]["counts"]["out.txt"], 1)

    def test_unknown_tool_raises_a_recorded_error(self):
        result = run_tool_set([("nope", None)])
        self.assertEqual(result["nope"]["__error__"], "unknown tool 'nope'")

    def test_sandbox_escape_is_caught(self):
        # The tool tries to write outside its sandbox; the path is clamped back in.
        parent = Path(self.workspace).parent
        before = set(parent.iterdir())

        result = run_tool_set([("escape", None)], sandbox=self.workspace)
        after = set(parent.iterdir())

        self.assertEqual(result["escape"]["escapes"], 1)
        self.assertEqual(result["escape"]["path"], str(self.workspace))
        self.assertEqual(after, before, "the tool wrote outside its sandbox")