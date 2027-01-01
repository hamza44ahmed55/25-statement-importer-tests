"""The whole file: every row imported or explained, and nothing dropped quietly."""

import unittest

from importer.statement import StatementProblem, read_statement

CLEAN = """date,description,amount,balance
2027-01-02,Coffee,-12.50,987.50
2027-01-03,Salary,5000.00,5987.50
"""


class ReadingTests(unittest.TestCase):
    def test_a_clean_statement_is_read(self):
        result = read_statement(CLEAN)
        self.assertEqual(len(result.transactions), 2)
        self.assertEqual(result.problems, [])
        self.assertEqual(result.total, 498750)
        self.assertEqual(result.money_in, 500000)
        self.assertEqual(result.money_out, -1250)

    def test_debit_and_credit_columns_are_read(self):
        text = "date,description,debit,credit\n2027-01-02,Coffee,12.50,\n2027-01-03,Salary,,5000.00\n"
        result = read_statement(text)
        self.assertEqual([t.piastres for t in result.transactions], [-1250, 500000])

    def test_a_row_with_both_debit_and_credit_is_refused(self):
        text = "date,description,debit,credit\n2027-01-02,Coffee,12.50,5000.00\n"
        result = read_statement(text)
        self.assertEqual(result.transactions, [])
        self.assertIn("both a debit and a credit", result.problems[0].reason)

    def test_a_row_with_neither_debit_nor_credit_is_refused(self):
        text = "date,description,debit,credit\n2027-01-02,Coffee,,\n"
        result = read_statement(text)
        self.assertIn("neither", result.problems[0].reason)

    def test_a_bad_date_is_explained_with_its_line(self):
        text = CLEAN + "not-a-date,Thing,10,5997.50\n"
        result = read_statement(text)
        self.assertEqual(result.problems[0].line, 4)
        self.assertIn("is not a date", result.problems[0].reason)

    def test_a_bad_amount_is_explained_with_its_line(self):
        text = CLEAN + "2027-01-04,Thing,ten,5997.50\n"
        result = read_statement(text)
        self.assertEqual(result.problems[0].line, 4)
        self.assertIn("is not an amount", result.problems[0].reason)

    def test_a_short_row_is_refused_rather_than_read_off_the_end(self):
        text = CLEAN + "2027-01-04\n"
        result = read_statement(text)
        self.assertIn("cells", result.problems[0].reason)

    def test_a_newest_first_statement_is_read_in_its_own_direction(self):
        text = (
            "date,description,amount,balance\n"
            "2027-01-05,Latest,-25.00,975.00\n"
            "2027-01-04,Middle,-25.00,1000.00\n"
            "2027-01-03,Earliest,1000.00,1025.00\n"
        )
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 3, [p.reason for p in result.problems])
        self.assertEqual(result.problems, [])
        self.assertEqual(result.total, 95000)

    def test_a_real_break_is_still_caught_in_an_oldest_first_statement(self):
        text = "date,description,amount,balance\n2027-01-02,Coffee,-12.50,987.50\n2027-01-03,Tea,-12.50,900.00\n"
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 1)
        self.assertIn("running balance", result.problems[0].reason)

    def test_a_real_break_is_still_caught_in_a_newest_first_statement(self):
        text = (
            "date,description,amount,balance\n"
            "2027-01-05,Latest,-25.00,975.00\n"
            "2027-01-04,Middle,-25.00,1000.00\n"
            "2027-01-03,Broken,1000.00,900.00\n"
        )
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 2)
        self.assertIn("running balance", result.problems[0].reason)

    def test_the_row_order_can_be_stated_instead_of_inferred(self):
        text = (
            "date,description,amount,balance\n"
            "2027-01-05,Latest,-25.00,975.00\n"
            "2027-01-04,Middle,-25.00,1000.00\n"
            "2027-01-03,Earliest,1000.00,1025.00\n"
        )
        self.assertEqual(len(read_statement(text, row_order="desc").transactions), 3)
        self.assertEqual(len(read_statement(text, row_order="asc").transactions), 1)

    def test_a_zero_amount_does_not_decide_the_direction(self):
        # A zero amount fits "oldest first" by doing nothing, so it must not be the
        # row that settles the direction. Here the newest-first reading is the only
        # one that works, and the zero row is part of the chain.
        text = (
            "date,description,amount,balance\n"
            "2027-01-05,Latest,-25.00,1000.00\n"
            "2027-01-04,No change,0.00,1025.00\n"
            "2027-01-03,Earliest,1000.00,1025.00\n"
        )
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 3, [p.reason for p in result.problems])
        self.assertEqual(result.problems, [])
        self.assertEqual(result.total, 97500)

    def test_a_running_balance_that_does_not_add_up_is_refused(self):
        text = "date,description,amount,balance\n2027-01-02,Coffee,-12.50,987.50\n2027-01-03,Tea,-12.50,900.00\n"
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 1)
        self.assertIn("running balance", result.problems[0].reason)
        self.assertIn("987.50", result.problems[0].reason)

    def test_a_repeated_row_is_flagged_not_dropped(self):
        text = "date,description,amount\n2027-01-02,Coffee,-12.50\n2027-01-02,Coffee,-12.50\n"
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 2)
        self.assertEqual(result.duplicates, [3])

    def test_a_repeated_row_that_also_breaks_the_balance_says_both(self):
        text = "date,description,amount,balance\n2027-01-02,Coffee,-12.50,987.50\n2027-01-02,Coffee,-12.50,987.50\n"
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 1)
        self.assertEqual(result.duplicates, [3])
        self.assertIn("repeats line 2", result.problems[0].reason)

    def test_a_byte_order_mark_does_not_hide_the_header(self):
        result = read_statement("\ufeff" + CLEAN)
        self.assertEqual(len(result.transactions), 2)

    def test_a_row_with_more_cells_than_the_header_is_refused_not_trimmed(self):
        text = CLEAN + "2027-01-04,Tea,-5.00,5982.50,EXTRA\n"
        result = read_statement(text)
        self.assertEqual(len(result.transactions), 2)
        self.assertIn("extra cells", result.problems[0].reason)

    def test_blank_lines_are_counted_not_called_problems(self):
        result = read_statement(CLEAN + "\n,\n")
        self.assertEqual(result.skipped_blank, 2)
        self.assertEqual(result.problems, [])

    def test_every_row_ends_up_somewhere(self):
        text = CLEAN + "not-a-date,Thing,10,1\n2027-01-04,Thing,ten,1\n\n"
        result = read_statement(text)
        self.assertEqual(result.rows_seen + result.skipped_blank, 5)


class RefusalTests(unittest.TestCase):
    def test_an_empty_file(self):
        with self.assertRaises(StatementProblem):
            read_statement("")

    def test_a_file_with_no_date_column(self):
        with self.assertRaises(StatementProblem) as caught:
            read_statement("description,amount\nCoffee,-12.50\n")
        self.assertIn("no date column", str(caught.exception))

    def test_a_file_with_no_amount_column(self):
        with self.assertRaises(StatementProblem) as caught:
            read_statement("date,description\n2027-01-02,Coffee\n")
        self.assertIn("no amount, debit or credit", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
