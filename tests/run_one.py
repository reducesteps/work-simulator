"""Run one test module in its own process."""

import sys
import unittest

sys.path.insert(0, "/home/agent/work/work-simulator/src")


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "test_core_run"
    module = __import__(name, fromlist=["*"])

    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(module)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    main()