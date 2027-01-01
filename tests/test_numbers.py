"""Amounts as a statement writes them."""

import unittest

from importer.numbers import NumberProblem, format_piastres, parse_amount


class ParseTests(unittest.TestCase):
    def test_plain_amounts(self):
        self.assertEqual(parse_amount("1234.56"), 123456)
        self.assertEqual(parse_amount("1234"), 123400)
        self.assertEqual(parse_amount("0.07"), 7)

    def test_thousands_separators(self):
        self.assertEqual(parse_amount("1,234.56"), 123456)

    def test_brackets_are_a_debit(self):
        self.assertEqual(parse_amount("(1,234.56)"), -123456)

    def test_a_minus_sign_is_a_debit(self):
        self.assertEqual(parse_amount("-50"), -5000)

    def test_dr_and_cr(self):
        self.assertEqual(parse_amount("1234.56 DR"), -123456)
        self.assertEqual(parse_amount("1234.56 CR"), 123456)

    def test_arabic_indic_digits(self):
        self.assertEqual(parse_amount("١٢٣٤٫٥٦"), 123456)

    def test_three_decimal_places_are_refused(self):
        with self.assertRaises(NumberProblem) as caught:
            parse_amount("1.234")
        self.assertIn("two", str(caught.exception))

    def test_rubbish_is_refused(self):
        for text in ["", "  ", "abc", "1.2.3", "-", "(50"]:
            with self.subTest(text=text):
                with self.assertRaises(NumberProblem):
                    parse_amount(text)


class FormatTests(unittest.TestCase):
    def test_two_places_and_separators(self):
        self.assertEqual(format_piastres(123456), "1,234.56")
        self.assertEqual(format_piastres(-5000), "-50.00")
        self.assertEqual(format_piastres(7), "0.07")

    def test_round_trip(self):
        for value in [0, 7, 100, -123456, 999999]:
            with self.subTest(value=value):
                self.assertEqual(parse_amount(format_piastres(value)), value)


if __name__ == "__main__":
    unittest.main()
