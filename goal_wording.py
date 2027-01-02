# -*- coding: utf-8 -*-
"""goal_wording.py -- one owner for the words used for a day the company says only that the FDA is expected to
decide by (OMW 2027-01-02, red team on PR 1109/1110).

Genentech and Roche write "The FDA is expected to make a decision on approval by January 10, 2027"; Verastem writes
"an FDA decision by February 7, 2027". Neither calls the day a PDUFA date, goal date or target action date. The day
is kept (it is the company's own day), but the pages say what the company said: "FDA decision expected by January 10,
2027, per Genentech", not "PDUFA date" or "the FDA's goal date".

expected_by(row) answers for an OPEN day-precision PDUFA row whose date source is such a line and states no goal
wording. Decided rows are not handled here: their Verified line, margins and the decision-timing study are a separate
question (see the OMW notes of 2027-01-02).
"""
import re

EXPECTED_BY = re.compile(
    r"\b(?:expected|anticipated)\b[^.]{0,80}\b(?:decision|action|approval)\b[^.]{0,60}\bby\b"
    r"|\bFDA decision\b[^.]{0,80}\bby\b", re.I)
GOAL_WORDS = re.compile(r"PDUFA|goal|target action|action date|user fee|target date", re.I)
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
MON3 = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _who(src):
    """'Genentech press release 2026-09-09' -> 'Genentech'; 'Verastem 8-K 2026-11-05 (...)' -> 'Verastem'."""
    s = str(src or "").strip()
    m = re.match(r"(.+?)\s+(?:press release|media release|8-K|6-K|10-Q|10-K|20-F|release|investor)\b", s, re.I)
    return (m.group(1) if m else s.split(" ")[0]).strip() or "the company"


def expected_by(row):
    """{'who', 'quote', 'day'} for an open, day-precision PDUFA row sourced only to an expected-by line, else None."""
    if not row or row.get("type") != "PDUFA" or str(row.get("st") or "") == "Decided":
        return None
    if str(row.get("dp") or "day") != "day":
        return None
    d = row.get("_d") or {}
    if d.get("goal_unsourced"):
        return None
    quotes = [str(d.get(k) or "") for k in ("source_quote", "date_quote", "goal_source_quote")]
    quotes = [q for q in quotes if q]
    if not quotes or any(GOAL_WORDS.search(q) for q in quotes):
        return None
    if not EXPECTED_BY.search(quotes[0]):
        return None
    return {"who": _who(d.get("source")), "quote": quotes[0], "day": str(row.get("d") or "")[:10]}


def long_day(iso):
    y, m, d = (int(x) for x in iso[:10].split("-"))
    return f"{MON[m]} {d}, {y}"


def short_day(iso):
    y, m, d = (int(x) for x in iso[:10].split("-"))
    return f"{MON3[m]} {d}, {y}"


def label(row):
    """'FDA decision expected by January 10, 2027, per Genentech' or None."""
    x = expected_by(row)
    return f"FDA decision expected by {long_day(x['day'])}, per {x['who']}" if x else None
