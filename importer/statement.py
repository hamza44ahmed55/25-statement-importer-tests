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
    direction: str = "asc"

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


def _direction(rows: list) -> str:
    """Which way the file runs, oldest first or newest first.

    A statement's balance column always means "the balance after this row". Oldest
    first, a row's balance is the one above plus that row's amount; newest first,
    it is the one above minus the amount *above*. A zero amount satisfies one of
    the two readings trivially, so it is never allowed to decide on its own: the
    first pair that can only be read one way settles it.
    """
    previous = None
    for item in rows:
        if isinstance(item, Problem) or item.balance is None:
            continue
        if previous is not None:
            oldest_first = item.piastres != 0 and item.balance == previous.balance + item.piastres
            newest_first = previous.piastres != 0 and item.balance == previous.balance - previous.piastres
            if oldest_first and not newest_first:
                return "asc"
            if newest_first and not oldest_first:
                return "desc"
        previous = item
    return "asc"


def read_statement(text: str, order: str | None = None, row_order: str | None = None, source: str = "(text)") -> Result:
    """Read the whole file. Every row is either imported or explained.

    `order` settles 03/04/2027, `row_order` ("asc" or "desc") settles whether the
    file runs oldest first; without it the balance column is asked.
    """
    if row_order is not None and row_order not in ("asc", "desc"):
        raise StatementProblem(f"row order {row_order!r} is neither asc nor desc")
    if not text or not text.strip():
        raise StatementProblem(f"{source} is empty")
    if text.startswith("\ufeff"):
        text = text[1:]

    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise StatementProblem(f"{source} has no rows")

    header = [cell.strip() for cell in rows[0]]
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

    widest = max([index for index in result.columns.values()] + [0])
    parsed: list = []

    for number, cells in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in cells):
            result.skipped_blank += 1
            continue
        if len(cells) <= widest:
            parsed.append(Problem(number, f"the row has {len(cells)} cells and the widest column needs {widest + 1}"))
            continue
        if len(cells) > len(header):
            parsed.append(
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
            parsed.append(Problem(number, str(problem)))
            continue

        try:
            if amount_at is not None:
                piastres = parse_amount(cells[amount_at])
            else:
                debit = cells[debit_at].strip() if debit_at is not None else ""
                credit = cells[credit_at].strip() if credit_at is not None else ""
                if debit and credit:
                    parsed.append(Problem(number, "the row has both a debit and a credit"))
                    continue
                if not debit and not credit:
                    parsed.append(Problem(number, "the row has neither a debit nor a credit"))
                    continue
                piastres = -parse_amount(debit) if debit else parse_amount(credit)
        except NumberProblem as problem:
            parsed.append(Problem(number, str(problem)))
            continue

        description = cells[description_at].strip() if description_at is not None else ""
        balance = None
        if balance_at is not None:
            raw = cells[balance_at].strip()
            if raw:
                try:
                    balance = parse_amount(raw)
                except NumberProblem as problem:
                    parsed.append(Problem(number, f"the balance: {problem}"))
                    continue

        parsed.append(Transaction(number, when, description, piastres, balance))

    direction = row_order or _direction(parsed)
    result.direction = direction

    # The balance column always means "the balance after this row". Oldest first,
    # that is the row above plus this row's amount; newest first, it is the row
    # below plus this row's amount, so a newest-first file is checked backwards
    # and reported in the order it was written.
    walking = list(reversed(parsed)) if direction == "desc" else list(parsed)

    seen: dict[tuple, int] = {}
    accepted: dict[int, Transaction] = {}
    refused: list[Problem] = []
    previous_balance: int | None = None

    for item in walking:
        if isinstance(item, Problem):
            refused.append(item)
            continue

        key = (item.when, item.description, item.piastres)
        repeats = seen.get(key)
        if repeats is None:
            seen[key] = item.line
        else:
            result.duplicates.append(item.line)

        if item.balance is not None and previous_balance is not None:
            expected = previous_balance + item.piastres
            if item.balance != expected:
                reason = (
                    f"the running balance does not add up: {format_piastres(previous_balance)} plus "
                    f"{format_piastres(item.piastres)} is not {format_piastres(item.balance)}"
                )
                if repeats is not None:
                    reason += f", and this row repeats line {repeats}"
                refused.append(Problem(item.line, reason))
                previous_balance = item.balance
                continue
        if item.balance is not None:
            previous_balance = item.balance

        accepted[item.line] = item

    result.transactions = [accepted[line] for line in sorted(accepted)]
    result.duplicates.sort()
    result.problems = sorted(refused, key=lambda problem: problem.line)
    return result
