"""Tests that give demo/lossy.py full coverage and never notice the lost row."""

import unittest

from demo.lossy import import_rows


class LossyTests(unittest.TestCase):
    def test_a_row_with_a_description_is_kept(self):
        rows = [{"description": "Coffee", "amount": -1250}]
        self.assertEqual(len(import_rows(rows)), 1)

    def test_a_row_without_a_description_is_skipped(self):
        rows = [{"description": "", "amount": -1250}]
        self.assertEqual(import_rows(rows), [])


if __name__ == "__main__":
    unittest.main()
