# قارئ كشف الحساب · Statement importer

A bank's CSV export has eleven rows. The import says "done", the spreadsheet has
ten, and nobody notices until the month does not reconcile. The missing row was
blank in one column, or had a date in a format the parser did not expect, and the
code did what a loop does with a row it cannot read: it moved on.

**The idea:** a row that is not imported is a row the person has to know about, so
every row ends up either as a transaction or as a problem with its line number and
the reason — and the tool that measures the tests says out loud that 100% coverage
would not have caught the lost row. The same importer sits behind any statement
import, bookkeeping tool, expense app or reconciliation script.

**Live page:** https://hamza44ahmed55.github.io/25-statement-importer-tests/

## What it does

```bash
# read a statement and say what happened to every row
python3 run_statement.py examples/statement-synthetic.csv --date-order dmy

# the same, for a bank that writes the newest transaction at the top
python3 run_statement.py examples/statement-newest-first.csv

# the same, with a spreadsheet report of what was imported and what was refused
python3 run_statement.py examples/statement-synthetic.csv --date-order dmy --csv-out report.csv

# the lesson, run rather than asserted
python3 demo/run_demo.py
```

```
rows read          oldest first
rows imported      5
rows refused       1
blank lines        0
duplicates flagged 0
money in           5,000.00
money out          -575.00
net                4,425.00

every refused row, and why:
  line 7: 'not-a-number' is not an amount: 'not-a-number' is not a number
```

Exit codes: `0` every row was imported, `1` at least one row was refused, `2` the
file itself could not be read.

## What it accepts, and what it refuses

- **Amounts** as banks write them: `1,234.56`, `(1,234.56)` for a debit,
  `1234.56 DR`, `1234.56 CR`, and Arabic-Indic digits. A third decimal place is
  refused rather than rounded.
- **Dates** as `2027-03-04`, `04/03/2027` and `4.3.27`. `03/04/2027` is refused
  with a question, because it is the third of April in Egypt and the fourth of
  March in the United States, and `--date-order dmy|mdy` answers it once for the
  file.
- **Debit and credit columns** as an alternative to a single amount, with a row
  that has both, or neither, refused.
- **A running balance**, when the statement has one: every row's balance must fit
  the row above it, and the first row that breaks it is refused with its line
  instead of being passed over. The file's own direction is read from the
  statement, so a bank that lists the newest transaction first is not told its
  balance is wrong (see below).
- **A repeated row** is flagged and named, not silently dropped.
- **A header it cannot understand** is refused with the columns it did find.

Nothing is skipped in silence: `rows imported + rows refused + blank lines` always
equals the number of rows in the file, and a test checks exactly that.

## Oldest first, or newest first

Banks disagree about which end of the file is the top. A balance column means "the
balance after this row", so in an oldest-first file each row's balance is the one
above plus that row's amount, and in a newest-first file it is the one above minus
the amount above. Reading a newest-first file as if it were oldest-first refuses
every row: the arithmetic is right, the direction is wrong, and the person is told
their correct statement does not add up.

So the importer settles the direction before it checks anything, from the first
pair of rows that can only be read one way. A zero amount satisfies one of the two
readings by doing nothing, so it is never allowed to decide on its own. When no
pair settles it, the file is read oldest first. `--order asc|desc` states it
instead, for a statement that carries no balance column at all.

```bash
python3 run_statement.py examples/statement-newest-first.csv             # reads newest first: 3 imported
python3 run_statement.py examples/statement-newest-first.csv --order asc # forced the wrong way: 1 imported, 2 refused
```

A genuinely broken balance is still refused in either direction, and a test checks
each way round. One broken row does not take its neighbours with it: the next row
is judged against the balance that row prints.

## Why 100% coverage is not proof of correctness

`tinycover/` is a coverage tool written here, in the standard library: it records
the lines that ran with `sys.settrace`, and works out the branches with `ast`, so
it can say which `if`, `for` and `try` never took one of their ways.

`demo/` is the argument for why that number is not the answer. It holds an
importer built to lose any row with no description, and two tests that give it
**100% line coverage and 100% branch coverage**. Both tests pass. Then
`python3 demo/run_demo.py` runs a statement with three rows, of which one has no
description, and prints:

```
lossy.py                          100.0%   100.0%   none
the statement has 3 rows; the importer kept 2 and lost 1
```

The coverage number did not move, because the line that dropped the row ran
perfectly. Coverage measures the lines that ran, not the rows that were handled.
That is why this importer gives every row an ending, and why the tests here check
what came out rather than which lines went in.

## The tests

```bash
python3 -m unittest discover -s tests -t .     # 47 tests
node tests/test_statement_js.js                # 20 checks on the page's own copy
```

The page carries its own copy of the importer so it runs without the tool, and its
checks include the row-count property above, so the two cannot drift apart
quietly. Every reason the page can show exists twice, in English word for word as
the tool prints it and in Arabic for the person reading the page, and a check
compares the English one against the tool's own sentence.

## Your statements stay on your device

The importer reads a file you choose and writes a report next to it. Nothing is
uploaded, there is no telemetry, and the page does the same work in the browser
without sending anything anywhere. Every example in this repository is invented:
`examples/statement-synthetic.csv`, `examples/statement-newest-first.csv` and the
rows on the page use made-up names and amounts, never a real statement.

## What this is not

It does not talk to a bank, categorise spending, or work out tax. It reads a file
that is already on your machine and tells you, row by row, what it could and could
not read.

MIT licensed.
