"""Reading a statement export row by row, and saying what happened to every row.

The rule this module is built around: a row that is not imported is a row the
person has to know about. Nothing is skipped silently. Every row ends up either
as a transaction or as a problem with its line number and the reason.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date

from .dates import DateProblem, parse_date
from .numbers import NumberProblem, format_piastres, parse_amount

DATE_NAMES = ("date", "value date", "transaction date", "التاريخ")
DESCRIPTION_NAMES = ("description", "details", "narrative", "reference", "البيان")
AMOUNT_NAMES = ("amount", "value", "المبلغ")
DEBIT_NAMES = ("debit", "withdrawal", "مدين")
CREDIT_NAMES = ("credit", "deposit", "دائن")
BALANCE_NAMES = ("balance", "running balance", "الرصيد")


@dataclass(frozen=True)
class Transaction:
    line: int
    when: date
    description: str
    piastres: int
    balance: int | None


@dataclass(frozen=True)
class Problem:
    line: int
    reason: str


@dataclass
class Result:
    transactions: list[Transaction] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    skipped_blank: int = 0
    columns: dict[str, int] = field(default_factory=dict)
    duplicates: list[int] = field(default_factory=list)

    @property
    def rows_seen(self) -> int:
        return len(self.transactions) + len(self.problems)

    @property
    def total(self) -> int:
        return sum(transaction.piastres for transaction in self.transactions)

    @property
    def money_in(self) -> int:
        return sum(t.piastres for t in self.transactions if t.piastres > 0)

    @property
    def money_out(self) -> int:
        return sum(t.piastres for t in self.transactions if t.piastres < 0)


class StatementProblem(Exception):
    """Something about the file itself, before any row is read."""


def _find(header: list[str], names) -> int | None:
    for index, cell in enumerate(header):
        if cell.strip().lower() in names:
            return index
    return None


def read_statement(text: str, order: str | None = None, source: str = "(text)") -> Result:
    """Read the whole file. Every row is either imported or explained."""
    if not text or not text.strip():
        raise StatementProblem(f"{source} is empty")

    if text.startswith("\ufeff"):
        text = text[1:]
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise StatementProblem(f"{source} has no rows")

    header = [cell.strip() for cell in rows[0]]
    lowered = [cell.lower() for cell in header]
    date_at = _find(header, DATE_NAMES)
    amount_at = _find(header, AMOUNT_NAMES)
    debit_at = _find(header, DEBIT_NAMES)
    credit_at = _find(header, CREDIT_NAMES)
    description_at = _find(header, DESCRIPTION_NAMES)
    balance_at = _find(header, BALANCE_NAMES)

    if date_at is None:
        raise StatementProblem(
            f"{source} has no date column; its columns are {', '.join(repr(c) for c in header)}"
        )
    if amount_at is None and debit_at is None and credit_at is None:
        raise StatementProblem(
            f"{source} has no amount, debit or credit column; its columns are {', '.join(repr(c) for c in header)}"
        )

    result = Result(columns={
        name: index
        for name, index in [
            ("date", date_at),
            ("description", description_at),
            ("amount", amount_at),
            ("debit", debit_at),
            ("credit", credit_at),
            ("balance", balance_at),
        ]
        if index is not None
    })

    seen: dict[tuple, int] = {}
    previous_balance: int | None = None
    widest = max([index for index in result.columns.values()] + [0])

    for number, cells in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in cells):
            result.skipped_blank += 1
            continue
        if len(cells) <= widest:
            result.problems.append(
                Problem(number, f"the row has {len(cells)} cells and the widest column needs {widest + 1}")
            )
            continue
        if len(cells) > len(header):
            result.problems.append(
                Problem(
                    number,
                    f"the row has {len(cells)} cells and the header has {len(header)}; "
                    f"the extra cells would be dropped, so the row is refused instead",
                )
            )
            continue

        try:
            when = parse_date(cells[date_at], order)
        except DateProblem as problem:
            result.problems.append(Problem(number, str(problem)))
            continue

        try:
            if amount_at is not None:
                piastres = parse_amount(cells[amount_at])
            else:
                debit = cells[debit_at].strip() if debit_at is not None else ""
                credit = cells[credit_at].strip() if credit_at is not None else ""
                if debit and credit:
                    result.problems.append(Problem(number, "the row has both a debit and a credit"))
                    continue
                if not debit and not credit:
                    result.problems.append(Problem(number, "the row has neither a debit nor a credit"))
                    continue
                piastres = -parse_amount(debit) if debit else parse_amount(credit)
        except NumberProblem as problem:
            result.problems.append(Problem(number, str(problem)))
            continue

        description = cells[description_at].strip() if description_at is not None else ""
        balance = None
        if balance_at is not None:
            raw = cells[balance_at].strip()
            if raw:
                try:
                    balance = parse_amount(raw)
                except NumberProblem as problem:
                    result.problems.append(Problem(number, f"the balance: {problem}"))
                    continue

        key = (when, description, piastres)
        repeats = seen.get(key)
        if repeats is not None:
            result.duplicates.append(number)
        else:
            seen[key] = number

        if balance is not None and previous_balance is not None:
            if balance != previous_balance + piastres:
                reason = (
                    f"the running balance does not add up: {format_piastres(previous_balance)} plus "
                    f"{format_piastres(piastres)} is not {format_piastres(balance)}"
                )
                if repeats is not None:
                    reason += f", and this row repeats line {repeats}"
                result.problems.append(Problem(number, reason))
                continue
        if balance is not None:
            previous_balance = balance

        result.transactions.append(Transaction(number, when, description, piastres, balance))

    return result
