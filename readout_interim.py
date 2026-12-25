# -*- coding: utf-8 -*-
"""readout_interim.py -- interim data a company released before a readout's window closed (one owner).

WHY (2026-12-25, upkeep red team): Jasper's BEACON row (NCT06162728, briquilimab in chronic spontaneous urticaria)
read "Window passed, no topline announced" on every surface. That is true of its registry window (primary completion
Jul 8, 2026), but Jasper had released updated BEACON data on Jan 8, 2026, and no surface said so. A reader who knows
the January release would take the label as wrong.

The fact lives at _d.interim_release ({"date": "YYYY-MM-DD", "url": "https://...", "headline": ..., "checked": ...}),
not inside _d.resolution, because resolve_past_readouts.py rewrites a no-topline resolution on every re-check. Every
surface that prints a passed-window label prints this beside it, with the date and, where the surface can carry a
link, the release linked: the ticker hubs, /readouts, the readout month pages, the calendar feeds and /screener.
A row whose result is already released (sponsor_release) needs no interim note. Guard: tests/test_readout_interim.py.
"""
import re


def interim(d):
    """{"date", "url"} when the row records interim data released before its window closed, else None."""
    x = (d or {}).get("interim_release") or {}
    date, url = str(x.get("date") or ""), str(x.get("url") or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not url.startswith("https://"):
        return None
    if ((d or {}).get("resolution") or {}).get("state") == "sponsor_release":
        return None
    return {"date": date, "url": url}


def words(d, fmt):
    """'interim data released Jan 8, 2026' (fmt renders the day), or '' when there is none."""
    x = interim(d)
    return f"interim data released {fmt(x['date'])}" if x else ""
