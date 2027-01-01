"""Dates from a statement export, or a refusal when the order is ambiguous.

03/04/2027 is the third of April in Egypt and the fourth of March in the United
States. A statement that is off by months is worse than a statement that says it
cannot tell, so the ambiguous form is refused unless the caller states the order.
"""

from __future__ import annotations

import datetime as _dt
import re

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
PERSIAN = "۰۱۲۳۴۵۶۷۸۹"
TRANSLATION = {ord(character): str(index) for index, character in enumerate(ARABIC_INDIC)}
TRANSLATION.update({ord(character): str(index) for index, character in enumerate(PERSIAN)})

ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
SLASHED = re.compile(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$")
SLASHED_SHORT = re.compile(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{2})$")


class DateProblem(Exception):
    """Why this cell is not a date, in a sentence for the person."""


def parse_date(text, order: str | None = None) -> _dt.date:
    """Return the date, refusing an ambiguous day/month order unless told."""
    if text is None:
        raise DateProblem("there is no date")
    cleaned = str(text).translate(TRANSLATION).strip()
    if not cleaned:
        raise DateProblem("the date is empty")

    match = ISO.match(cleaned)
    if match:
        year, month, day = (int(part) for part in match.groups())
        return _checked(year, month, day, cleaned)

    match = SLASHED.match(cleaned) or SLASHED_SHORT.match(cleaned)
    if match:
        first, second, year = (int(part) for part in match.groups())
        if year < 100:
            year += 2000
        if first > 12 and second > 12:
            raise DateProblem(f"{cleaned!r} has two numbers above 12, so neither can be the month")
        if first > 12:
            return _checked(year, second, first, cleaned)
        if second > 12:
            return _checked(year, first, second, cleaned)
        if first == second:
            return _checked(year, first, second, cleaned)
        if order == "dmy":
            return _checked(year, second, first, cleaned)
        if order == "mdy":
            return _checked(year, first, second, cleaned)
        raise DateProblem(
            f"{cleaned!r} could be the {first} of month {second} or the {second} of month {first}; "
            f"say which order the file uses (dmy or mdy) rather than let the importer guess"
        )

    raise DateProblem(f"{cleaned!r} is not a date this can read; it reads 2027-03-04, 04/03/2027 and 4.3.27")


def _checked(year: int, month: int, day: int, original: str) -> _dt.date:
    try:
        return _dt.date(year, month, day)
    except ValueError as error:
        raise DateProblem(f"{original!r} is not a real date: {error}")
