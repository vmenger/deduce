"""
Contains logic for parsing dates detected by the date annotators, so that they can be
partially redacted.

De-identification normally removes dates entirely, but for many research and clinical
use cases the month and/or year carry meaning (e.g. seasonality, time between events,
patient age at the time of an event) while the exact day is the identifying part. The
:class:`.DatePrecision` levels allow keeping a coarser version of the date instead of
removing it completely.
"""

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

#: Maps Dutch month names and abbreviations, as matched by the date annotators, to
#: their month number.
MONTH_NAME_TO_NUMBER = {
    "januari": 1,
    "jan": 1,
    "februari": 2,
    "feb": 2,
    "maart": 3,
    "mrt": 3,
    "april": 4,
    "apr": 4,
    "mei": 5,
    "juni": 6,
    "jun": 6,
    "juli": 7,
    "jul": 7,
    "augustus": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "oktober": 10,
    "okt": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

_MONTH_NAMES = "|".join(sorted(MONTH_NAME_TO_NUMBER, key=len, reverse=True))

_SEP = r"[-/\. ]{1,2}"

#: Matches a day-month-year date with a numeric month, e.g. ``24-07-1966``.
_PATTERN_DMY_NUMERIC = re.compile(
    rf"^(?P<day>\d{{1,2}}){_SEP}(?P<month>\d{{1,2}}){_SEP}['`]?(?P<year>\d{{2,4}})$"
)

#: Matches a day-month-year date with a month name, e.g. ``1 augustus 2019``.
_PATTERN_DMY_NAME = re.compile(
    rf"^['`]?(?P<day>\d{{1,2}}){_SEP}(?P<month>{_MONTH_NAMES}){_SEP}"
    rf"['`]?(?P<year>\d{{2,4}})$",
    flags=re.IGNORECASE,
)

#: Matches a year-month-day date with a numeric month, e.g. ``2009-05-31``.
_PATTERN_YMD_NUMERIC = re.compile(
    rf"^['`]?(?P<year>\d{{2,4}}){_SEP}(?P<month>\d{{1,2}}){_SEP}(?P<day>\d{{1,2}})$"
)

#: Matches a year-month-day date with a month name, e.g. ``2011 mei 17``.
_PATTERN_YMD_NAME = re.compile(
    rf"^['`]?(?P<year>\d{{2,4}}){_SEP}(?P<month>{_MONTH_NAMES}){_SEP}"
    rf"(?P<day>\d{{1,2}})$",
    flags=re.IGNORECASE,
)

#: The patterns tried in order. Patterns with a month name are tried first, since a
#: numeric pattern can never match text containing a month name anyway, and ``dmy``
#: before ``ymd``, matching the order in which the annotators are defined.
_PATTERNS = (
    _PATTERN_DMY_NAME,
    _PATTERN_YMD_NAME,
    _PATTERN_DMY_NUMERIC,
    _PATTERN_YMD_NUMERIC,
)


class DatePrecision(str, Enum):
    """
    The precision at which dates are kept when redacting.

    Attributes:
        NONE: Remove the date entirely, replacing it with a numbered tag. This is the
            default, and matches the behaviour of deduce before this option existed.
        YEAR: Keep the year, remove the day and month.
        MONTH: Keep the month and year, remove the day.
        FULL: Keep the date as it is, i.e. do not redact dates at all.
    """

    NONE = "none"
    YEAR = "year"
    MONTH = "month"
    FULL = "full"


@dataclass(frozen=True)
class ParsedDate:
    """
    A date parsed from the text matched by one of the date annotators.

    Attributes:
        day: The day of the month.
        month: The month number, between 1 and 12.
        year: The four-digit year.
    """

    day: int
    month: int
    year: int


def _parse_year(year: str) -> Optional[int]:
    """
    Expand a matched year to four digits.

    Two-digit years are ambiguous. The date annotators only accept four-digit years
    starting with ``19`` or ``20``, so two-digit years are expanded to the same range:
    a value up to and including the current century's two-digit years is read as
    ``20xx``, anything above as ``19xx``.

    Args:
        year: The year as matched in the text, without any leading quote.

    Returns:
        The four-digit year, or ``None`` if it cannot be interpreted.
    """

    if len(year) == 4:
        return int(year) if year[:2] in ("19", "20") else None

    if len(year) == 2:
        value = int(year)
        return 2000 + value if value <= 30 else 1900 + value

    return None


def parse_date(text: str) -> Optional[ParsedDate]:
    """
    Parse the text of a date annotation.

    Accepts the date formats matched by the date annotators that are packaged with
    deduce, in both ``dmy`` and ``ymd`` order, with numeric or named months, and with
    two- or four-digit years.

    Args:
        text: The text of the date annotation, e.g. ``24-07-1966``.

    Returns:
        The parsed date, or ``None`` if the text could not be parsed as a date, or
        describes a date that does not exist.
    """

    text = text.strip()

    for pattern in _PATTERNS:
        match = pattern.match(text)

        if match is None:
            continue

        month_group = match.group("month")

        if month_group.isdigit():
            month = int(month_group)
        else:
            month = MONTH_NAME_TO_NUMBER[month_group.lower()]

        year = _parse_year(match.group("year").lstrip("'`"))

        if year is None:
            continue

        day = int(match.group("day"))

        if not 1 <= month <= 12 or not 1 <= day <= 31:
            continue

        return ParsedDate(day=day, month=month, year=year)

    return None
