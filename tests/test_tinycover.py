"""The coverage tool itself: does it see the lines and branches that ran."""

import os
import unittest

from tinycover import Coverage

HERE = os.path.abspath(__file__)


def never_called():
    return 1


def one_way(flag):
    if flag:
        return "yes"
    return "no"


def both_ways():
    one_way(True)
    one_way(False)


def choose(flag):
    if flag:
        return "yes"
    else:
        return "no"


class LineCoverageTests(unittest.TestCase):
    def measure(self, work):
        with Coverage([HERE]) as coverage:
            work()
        return coverage.report().files[HERE]

    def test_a_line_that_ran_is_covered_and_one_that_did_not_is_missing(self):
        coverage = self.measure(lambda: one_way(True))
        self.assertIn(one_way.__code__.co_firstlineno + 1, coverage.executed)
        self.assertIn(never_called.__code__.co_firstlineno + 1, coverage.missing)

    def test_the_percentage_is_lines_covered_over_lines_that_count(self):
        coverage = self.measure(lambda: both_ways())
        self.assertGreater(coverage.line_percent, 0)
        self.assertLess(coverage.line_percent, 100)
        self.assertTrue(coverage.missing)

    def test_branches_are_counted_separately_from_lines(self):
        only_one_way = self.measure(lambda: choose(True))
        both = self.measure(lambda: (both_ways(), choose(True), choose(False)))
        self.assertEqual(len(only_one_way.branches), 3)
        self.assertEqual(only_one_way.covered_branches, 1)
        self.assertLess(only_one_way.branch_percent, 100)
        self.assertEqual(both.branch_percent, 100)

    def test_a_threshold_below_the_number_passes_and_above_it_fails(self):
        with Coverage([HERE]) as coverage:
            both_ways()
        self.assertIsNone(coverage.check(1).failed_under)
        self.assertIsNotNone(coverage.check(100).failed_under)

    def test_files_outside_the_roots_are_not_measured(self):
        with Coverage([os.path.join(os.path.dirname(HERE), "tinycover")]) as coverage:
            one_way(True)
        self.assertEqual(coverage.report().files, {})


if __name__ == "__main__":
    unittest.main()
