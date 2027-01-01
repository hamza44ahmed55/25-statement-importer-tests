"""The summary a person reads and the CSV a spreadsheet opens."""

import io
import os
import tempfile
import unittest

from importer.report import safe, summary, write_csv
from importer.statement import read_statement

STATEMENT = """date,description,amount,balance
2027-01-02,=SUM(A1),-12.50,987.50
2027-01-03,Salary,5000.00,5987.50
2027-01-04,Broken,ten,5987.50
"""


class SummaryTests(unittest.TestCase):
    def test_the_counts_and_the_totals_are_there(self):
        text = summary(read_statement(STATEMENT))
        self.assertIn("rows imported      2", text)
        self.assertIn("rows refused       1", text)
        self.assertIn("money in           5,000.00", text)
        self.assertIn("net                4,987.50", text)

    def test_every_refused_row_is_named_with_its_line(self):
        text = summary(read_statement(STATEMENT))
        self.assertIn("line 4", text)


class CsvTests(unittest.TestCase):
    def test_text_from_the_statement_cannot_become_a_spreadsheet_formula(self):
        self.assertEqual(safe("=SUM(A1)"), "'=SUM(A1)")
        self.assertEqual(safe("@A1"), "'@A1")
        self.assertEqual(safe("Coffee"), "Coffee")

    def test_the_report_has_a_row_for_imported_and_refused_rows(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "report.csv")
        write_csv(path, read_statement(STATEMENT))
        with io.open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("line,date,description,amount,balance,status,reason", text)
        self.assertIn("imported", text)
        self.assertIn("refused", text)
        self.assertIn("'=SUM(A1)", text)


if __name__ == "__main__":
    unittest.main()
