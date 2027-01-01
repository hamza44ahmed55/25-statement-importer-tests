#!/usr/bin/env python3
"""Read a bank statement export and say what happened to every row."""

from __future__ import annotations

import argparse
import io
import sys

from importer.report import summary, write_csv
from importer.statement import StatementProblem, read_statement


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="run_statement.py", description="Import a statement without losing a row.")
    parser.add_argument("path")
    parser.add_argument("--date-order", choices=["dmy", "mdy"], help="which way the file writes 03/04/2027")
    parser.add_argument(
        "--order",
        choices=["asc", "desc"],
        help="rows run oldest first (asc) or newest first (desc); read from the balance column when left out",
    )
    parser.add_argument("--csv-out", dest="csv_out")
    parser.add_argument("--quiet", action="store_true", help="only the summary counts, not every row")
    args = parser.parse_args(argv)

    try:
        with io.open(args.path, encoding="utf-8-sig") as handle:
            text = handle.read()
    except FileNotFoundError:
        print(f"there is no file at {args.path}", file=sys.stderr)
        return 2
    except (OSError, UnicodeDecodeError) as error:
        print(f"{args.path} could not be read: {error}", file=sys.stderr)
        return 2

    try:
        result = read_statement(text, order=args.date_order, row_order=args.order, source=args.path)
    except StatementProblem as problem:
        print(f"could not read the statement: {problem}", file=sys.stderr)
        return 2

    print(summary(result))
    if not args.quiet:
        print("")
        print("imported:")
        for transaction in result.transactions:
            print(
                f"  line {transaction.line:>3}  {transaction.when.isoformat()}  "
                f"{transaction.piastres / 100:>12,.2f}  {transaction.description[:40]}"
            )
    if args.csv_out:
        write_csv(args.csv_out, result)
        print(f"\nreport written to {args.csv_out}")
    return 0 if not result.problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
