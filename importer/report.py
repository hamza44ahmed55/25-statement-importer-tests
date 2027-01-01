"""What to do with an import: a summary for a person, a CSV for a spreadsheet."""

from __future__ import annotations

import csv
import io

from .numbers import format_piastres
from .statement import Result

DANGEROUS_START = ("=", "+", "-", "@", "\t", "\r", "\n")


def safe(cell: str) -> str:
    """Text that came out of the statement, made safe for a spreadsheet."""
    if cell.startswith(DANGEROUS_START):
        return "'" + cell
    return cell


def summary(result: Result) -> str:
    lines = [
        f"rows read          {'newest first' if result.direction == 'desc' else 'oldest first'}",
        f"rows imported      {len(result.transactions)}",
        f"rows refused       {len(result.problems)}",
        f"blank lines        {result.skipped_blank}",
        f"duplicates flagged {len(result.duplicates)}",
        f"money in           {format_piastres(result.money_in)}",
        f"money out          {format_piastres(result.money_out)}",
        f"net                {format_piastres(result.total)}",
    ]
    if result.problems:
        lines.append("")
        lines.append("every refused row, and why:")
        for problem in result.problems:
            lines.append(f"  line {problem.line}: {problem.reason}")
    if result.duplicates:
        lines.append("")
        lines.append(f"rows that repeat an earlier row exactly: {', '.join(str(line) for line in result.duplicates)}")
    return "\n".join(lines)


def write_csv(path: str, result: Result) -> None:
    fields = ["line", "date", "description", "amount", "balance", "status", "reason"]
    with io.open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for transaction in result.transactions:
            writer.writerow(
                {
                    "line": transaction.line,
                    "date": transaction.when.isoformat(),
                    "description": safe(transaction.description),
                    "amount": format_piastres(transaction.piastres),
                    "balance": "" if transaction.balance is None else format_piastres(transaction.balance),
                    "status": "imported",
                    "reason": "",
                }
            )
        for problem in result.problems:
            writer.writerow(
                {
                    "line": problem.line,
                    "date": "",
                    "description": "",
                    "amount": "",
                    "balance": "",
                    "status": "refused",
                    "reason": safe(problem.reason),
                }
            )
