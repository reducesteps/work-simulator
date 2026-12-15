"""Tests for the sandboxed tool layer."""

import os
import tempfile
import unittest

from sim.tools import ToolError, run_tool_set, _sandbox_dir


class TestTools(unittest.TestCase):
    def setUp(self):
        self.workspace = _sandbox_dir()

    def test_write_is_isolated(self):
        result = run_tool_set([("write", None)], sandbox=self.workspace)
        self.assertEqual(result["write"]["exists"], True)

    def test_read_sees_only_the_sandbox(self):
        before = run_tool_set([("read", None)], sandbox=self.workspace)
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


if __name__ == "__main__":
    unittest.main()