"""Dates, and the refusal to guess an ambiguous day and month."""

import datetime as dt
import unittest

from importer.dates import DateProblem, parse_date


class ParseTests(unittest.TestCase):
    def test_iso_dates(self):
        self.assertEqual(parse_date("2027-03-04"), dt.date(2027, 3, 4))

    def test_slashed_and_dotted_dates_with_a_stated_order(self):
        self.assertEqual(parse_date("04/03/2027", "dmy"), dt.date(2027, 3, 4))
        self.assertEqual(parse_date("04/03/2027", "mdy"), dt.date(2027, 4, 3))
        self.assertEqual(parse_date("4.3.27", "dmy"), dt.date(2027, 3, 4))

    def test_a_number_above_twelve_settles_the_order(self):
        self.assertEqual(parse_date("25/03/2027"), dt.date(2027, 3, 25))
        self.assertEqual(parse_date("03/25/2027"), dt.date(2027, 3, 25))

    def test_an_ambiguous_date_is_refused_rather_than_guessed(self):
        with self.assertRaises(DateProblem) as caught:
            parse_date("03/04/2027")
        message = str(caught.exception)
        self.assertIn("could be", message)
        self.assertIn("dmy or mdy", message)

    def test_a_date_that_does_not_exist(self):
        with self.assertRaises(DateProblem) as caught:
            parse_date("31/02/2027", "dmy")
        self.assertIn("not a real date", str(caught.exception))

    def test_rubbish(self):
        for text in ["", "  ", "yesterday", "2027-13-01"]:
            with self.subTest(text=text):
                with self.assertRaises(DateProblem):
                    parse_date(text)


if __name__ == "__main__":
    unittest.main()
