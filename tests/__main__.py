"""Run the simulator's unit tests."""

import sys
import unittest

sys.path.insert(0, "/home/agent/work/work-simulator/src")


def main(argv=None):
    loader = unittest.TestLoader()
    suite = loader.discover("/home/agent/work/work-simulator/tests", pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    main()