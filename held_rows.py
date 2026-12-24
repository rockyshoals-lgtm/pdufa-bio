# -*- coding: utf-8 -*-
"""held_rows.py -- one definition of a HELD readout row, shared by every page that lists readouts (OMW 2026-12-24).

A readout row is held when a newer company disclosure puts its guided timing in doubt without withdrawing it: a full
clinical hold that pauses dosing, a data milestone the company stopped listing, a partner's program that was closed.
The row stays in the dataset so its history is kept, but no page may show it as on track. Mark it with

    _d.held = {"date": "YYYY-MM-DD", "reason": "<plain words, under ~90 characters>", "url": "https://<the filing>"}

and every builder that lists readouts treats it the same way (review of #852, #855 and #858, which had to remove rows
because a HELD mark in _date_checks.json reached no page):
  * ticker hubs show the row with a "Held" badge naming the reason and date, linking the filing, and do not count it
    as upcoming (build_ticker_hubs.py);
  * drug pages show it with the same badge and leave it out of "next catalyst" (build_drug_pages.py);
  * /readouts lists it under its own note, not as an upcoming readout (build_guided_readouts.py);
  * the screener carries it as status "Held" (sync_screener_data.py);
  * the ticker FAQ schema and the calendar feeds leave it out of upcoming catalysts (build_ticker_faq.py,
    build_calendar_feed.py).
Guard: tests/test_held_rows.py. Facts only.
"""
import re

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December"]


def held(r):
    """The row's held record {date, reason, url} if it is validly held, else None."""
    h = ((r or {}).get("_d") or {}).get("held")
    if not isinstance(h, dict):
        return None
    if not (_DAY.match(str(h.get("date") or "")) and str(h.get("reason") or "").strip()
            and str(h.get("url") or "").startswith("https://")):
        return None
    return h


def human(iso):
    y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return f"{_MON[m - 1]} {d}, {y}"


def held_label(r):
    """'Held: <reason> (December 9, 2026)', or '' for a row that is not held."""
    h = held(r)
    if not h:
        return ""
    return f"Held: {str(h['reason']).strip().rstrip('.')} ({human(h['date'])})"
