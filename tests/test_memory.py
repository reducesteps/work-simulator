"""Tests for the append-only memory store."""

import json
import os
import tempfile
import unittest

from sim.memory import MemoryStore, append_memory


class TestMemory(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "memory.json")
        self.store = MemoryStore(self.path)

    def test_starts_empty(self):
        self.assertEqual(self.store.count(), 0)

    def test_append_is_only_write(self):
        a = {"run_id": "r", "step": "plan"}
        b = {"run_id": "r", "step": "observe"}
        self.store.append(a)
        self.store.append(b)

        with open(self.path) as f:
            rows = json.load(f)
        self.assertEqual([r["step"] for r in rows], ["plan", "observe"])
        self.assertEqual(len(rows), 2)

    def test_query_is_bounded_and_ordered(self):
        for i in range(50):
            self.store.append({"run_id": "r", "step": "step%d" % i})
        rows = self.store.query(run_id="r", limit=3)
        self.assertLessEqual(len(rows), 3)
        self.assertEqual([r["step"] for r in rows], ["step47", "step48", "step49"])

        all_rows = self.store.query(run_id="r")
        self.assertEqual(len(all_rows), 50)
        self.assertEqual([r["step"] for r in all_rows], ["step%d" % i for i in range(50)])

    def test_persistence_across_restart(self):
        a = {"run_id": "r", "step": "plan"}
        b = {"run_id": "r", "step": "observe"}
        self.store.append(a)
        self.store.append(b)
        fresh = MemoryStore(self.path)
        self.assertEqual(fresh.count(), 2)
        self.assertEqual([r["step"] for r in fresh.query()], ["plan", "observe"])


if __name__ == "__main__":
    unittest.main()