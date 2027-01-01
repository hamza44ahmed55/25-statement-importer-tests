"""Amounts from a statement export, as whole piastres, or a reason they are not.

Bank exports are not one format. The same amount turns up as 1,234.56, as
(1,234.56) for an overdraft, as 1234.56 DR, and in Arabic-Indic digits on an
Arabic-language export. All of that is the same number; what is not the same
number is a value this module cannot read exactly, and that is refused with a
reason instead of being guessed at.
"""

from __future__ import annotations

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
PERSIAN = "۰۱۲۳۴۵۶۷۸۹"
TRANSLATION = {ord(character): str(index) for index, character in enumerate(ARABIC_INDIC)}
TRANSLATION.update({ord(character): str(index) for index, character in enumerate(PERSIAN)})

CREDIT_WORDS = ("CR", "CRDT", "DEPOSIT", "دائن")
DEBIT_WORDS = ("DR", "DBT", "WITHDRAWAL", "مدين")


class NumberProblem(Exception):
    """Why this cell is not an amount, in a sentence for the person."""


def parse_amount(text) -> int:
    """Return whole piastres, with the sign the statement means."""
    if text is None:
        raise NumberProblem("there is no amount")
    cleaned = (
        str(text)
        .translate(TRANSLATION)
        .replace("\u066b", ".")
        .replace("\u00a0", " ")
        .strip()
    )
    if not cleaned:
        raise NumberProblem("the amount is empty")

    negative = False
    upper = cleaned.upper()
    for word in CREDIT_WORDS:
        if upper.endswith(word.strip()):
            cleaned = cleaned[: len(cleaned) - len(word.strip())].strip()
            upper = cleaned.upper()
    for word in DEBIT_WORDS:
        if upper.endswith(word.strip()):
            cleaned = cleaned[: len(cleaned) - len(word.strip())].strip()
            negative = True
            break

    if cleaned.startswith("(") and cleaned.endswith(")"):
        negative = not negative
        cleaned = cleaned[1:-1].strip()
    if cleaned.startswith("-"):
        negative = not negative
        cleaned = cleaned[1:].strip()
    elif cleaned.startswith("+"):
        cleaned = cleaned[1:].strip()

    cleaned = cleaned.replace(",", "").replace(" ", "")
    if not cleaned:
        raise NumberProblem("the amount is empty")
    if cleaned.count(".") > 1:
        raise NumberProblem(f"{text!r} has more than one decimal point")
    whole, _, fraction = cleaned.partition(".")
    if whole and not whole.isdigit():
        raise NumberProblem(f"{text!r} is not an amount: {whole!r} is not a number")
    if fraction and not fraction.isdigit():
        raise NumberProblem(f"{text!r} is not an amount: {fraction!r} is not a number")
    if len(fraction) > 2:
        raise NumberProblem(f"{text!r} has {len(fraction)} decimal places; a statement is written to two")

    piastres = int(whole or "0") * 100 + int((fraction or "0").ljust(2, "0"))
    return -piastres if negative else piastres


def format_piastres(piastres: int) -> str:
    sign = "-" if piastres < 0 else ""
    value = abs(int(piastres))
    pounds, rest = divmod(value, 100)
    return f"{sign}{pounds:,}.{rest:02d}"
