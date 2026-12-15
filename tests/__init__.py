"""Tests for the work simulator."""

import unittest


def main(argv=None):
    loader = unittest.TestLoader()
    suite = loader.discover("/home/agent/work/work-simulator/tests", pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    main()