"""The generator's calendar: one place that says which dates the data covers.

By default the data covers 1 October to 30 November 2026, as it always has. Given an end date
(the demo refresh passes today), the window moves by whole months, so every month-start event
(bills, the valuation change, the electoral register) still falls on the 1st, and the daily data
runs on to the end date. A typed-in date in the generator is written as ``D(2026, 11, 3)``: the
same day of the month, moved with the window.
"""
from __future__ import annotations

import calendar
from datetime import date, timedelta

#: The window the generator was written for.
BASE_FIRST, BASE_SECOND = date(2026, 10, 1), date(2026, 11, 1)
BASE_END = date(2026, 11, 30)

#: Whole months the window has moved. Set by :func:`set_end` before generating.
K = 0


def add_months(d: date, k: int) -> date:
    y, m = divmod(d.month - 1 + k, 12)
    y += d.year
    return date(y, m + 1, min(d.day, calendar.monthrange(y, m + 1)[1]))


def set_end(end: date | None) -> tuple[date, date]:
    """Move the window so it ends on ``end``; returns (start, end). None keeps the base window.

    The second month is the month 29 days before the end, so it is always complete or nearly so
    and every planted problem in it has happened by the end date."""
    global K
    if end is None:
        K = 0
        return BASE_FIRST, BASE_END
    second = (end - timedelta(days=29)).replace(day=1)
    K = (second.year - BASE_SECOND.year) * 12 + second.month - BASE_SECOND.month
    return add_months(BASE_FIRST, K), end


def D(y: int, m: int, d: int) -> date:
    """A date the generator names, moved with the window."""
    return add_months(date(y, m, d), K)


def monday_on_or_after(d: date) -> date:
    return d + timedelta(days=(7 - d.weekday()) % 7)


def S(text: str) -> str:
    """A date written as text (``2026-10-01``, ``2026-10-01T06:00:00`` or ``2026-10``), moved with
    the window; anything after the date is kept."""
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return add_months(date.fromisoformat(text[:10]), K).isoformat() + text[10:]
    moved = add_months(date(int(text[:4]), int(text[5:7]), 1), K)
    return f"{moved:%Y-%m}" + text[7:]
