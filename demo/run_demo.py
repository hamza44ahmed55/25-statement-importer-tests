#!/usr/bin/env python3
"""The lesson, run rather than asserted: 100% coverage is not correctness.

It runs the lossy importer's tests under the coverage tool in this repository,
prints the number, and then imports a statement that contains the case the tests
never asked about: a row with no description. The row disappears, no problem is
recorded, and the coverage number does not move.
"""

from __future__ import annotations

import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tinycover import Coverage  # noqa: E402
from demo.lossy import import_rows  # noqa: E402


def run_tests() -> unittest.result.TestResult:
    loader = unittest.TestLoader()
    suite = loader.discover(os.path.dirname(os.path.abspath(__file__)), pattern="test_lossy.py")
    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0)
    return runner.run(suite)


def main() -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with Coverage([os.path.join(root, "demo", "lossy.py")]) as coverage:
        result = run_tests()
    report = coverage.report()

    print("tests:      %d run, %d failed" % (result.testsRun, len(result.failures) + len(result.errors)))
    print(report.text())
    print()

    statement = [
        {"description": "Coffee", "amount": -1250},
        {"description": "", "amount": -30000},
        {"description": "Salary", "amount": 500000},
    ]
    kept = import_rows(statement)
    lost = len(statement) - len(kept)
    print(f"the statement has {len(statement)} rows; the importer kept {len(kept)} and lost {lost}")
    print("no problem was recorded for the lost row, and the coverage number above did not move.")
    print()
    print("That is the whole lesson: coverage says which lines ran, not which rows were handled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
