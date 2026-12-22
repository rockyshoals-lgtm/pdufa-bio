# -*- coding: utf-8 -*-
"""apply_1222h_chart_session_dates.py -- the dates under older decision charts are trading sessions, not weekdays.

2026-12-22, found while checking PR 786. 289 decision pages carry a chart drawn by runup_2020plus_rebuild/regen_charts.py.
Its closes are right (the run-up cache, keyed by session offset), but it dated each offset by counting weekdays and never
skipped a market holiday, so the T-120 start and most run-up highs and lows were dated up to 11 days late (33 named a day the
market was shut). Read against the dated closes in _chart_pxcache.json and conf_study/px_fmp.json, the holiday-aware date
carries the printed close wherever both files hold the day on the same price basis.
Two Telix captions called the chart's first close T-120, though Telix's US shares had traded for 85 and 110 sessions.
Two captions also printed the high as $100.xx where the close is $120.xx (NVS-2025-06-18, BNTX-2025-08-27).

Only the caption, its aria-label and the start label change (the phone copy of the chart is redrawn from the desktop one by
phone_charts.py); the line itself is untouched. A page is touched only
when every date in its caption is the weekday-count one, so charts dated from real closes are left alone. Idempotent.
Facts only.
"""
import datetime as dt
import glob
import json
import os
import re

import numpy as np

from nyse_sessions import session_date
from phone_charts import wrap_phone_charts

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = json.load(open(os.path.join(HERE, "runup_2020plus_rebuild", "t120_2020plus.json"), encoding="utf-8"))
CAP = re.compile(r"T-\d+ \((\d+/\d+/\d\d)\) through T\+(\d)\. Run-up high \$([\d.]+) on (\d+/\d+/\d\d), "
                 r"low \$([\d.]+) on (\d+/\d+/\d\d)")


TLX = (85, 110)      # sessions from Telix's first US close on file (Nov 14, 2024) to each decision


def fmt(d):
    return f"{d.month}/{d.day}/{d:%y}"


def expected(slug):
    """(weekday-count caption tuple, session caption tuple) for a decision page, or None."""
    tk, y, m, d = slug.rsplit("-", 3)
    day = f"{y}-{m}-{d}"
    path = {int(k): v for k, v in (CACHE.get(f"{tk}|{day}", {}).get("path") or {}).items() if v is not None}
    pre = {k: v for k, v in path.items() if k <= -1}
    if len(pre) < 5:
        return None
    hi, lo = max(pre.values()), min(pre.values())
    offs = (min(path), min(k for k, v in pre.items() if v == hi), min(k for k, v in pre.items() if v == lo))
    old = [fmt(dt.date.fromisoformat(str(np.busday_offset(day, o, roll="backward")))) for o in offs]
    new = [fmt(session_date(day, o)) for o in offs]
    return old, new, f"{hi:g}", f"{lo:g}"


def main():
    pages = moved = prices = 0
    for p in sorted(glob.glob(os.path.join(HERE, "pdufa_site_src", "fda-decision", "*", "index.html"))):
        doc = open(p, encoding="utf-8").read()
        m = CAP.search(doc)
        e = expected(os.path.basename(os.path.dirname(p))) if m else None
        if not e:
            continue
        old, new, hi, lo = e
        if [m[1], m[4], m[6]] != old or old == new or m[5] != lo:
            continue
        cap = (f"T-120 ({new[0]}) through T+{m[2]}. Run-up high ${hi} on {new[1]}, low ${lo} on {new[2]}")
        out = doc.replace(m[0], cap)
        label = f'font-family="system-ui">{old[0]}</text>'
        assert out.count(label) == 1, p
        out = out.replace(label, label.replace(old[0], new[0]))
        if m[3] != hi:
            out = out.replace(f">${m[3]}</text>", f">${hi}</text>")
            prices += 1
        out = wrap_phone_charts(out)                 # the phone SVG carries its own start and high labels
        moved += old[1:] != new[1:]
        open(p, "w", encoding="utf-8", newline="").write(out)
        pages += 1
    print(f"decision charts re-dated: {pages} ({moved} with a high or low on another day; {prices} high(s) corrected)")

    for slug, n in (("TLX-2025-03-21", TLX[0]), ("TLX-2025-04-28", TLX[1])):
        p = os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")
        doc = open(p, encoding="utf-8").read()
        out = doc.replace("T-120 (11/14/24) through", f"T-{n} (11/14/24) through").replace("(T-120 to T-1)", f"(T-{n} to T-1)")
        if out != doc:
            open(p, "w", encoding="utf-8", newline="").write(out)
            print(f"{slug}: the chart starts at T-{n}")

    q = os.path.join(HERE, "_corrections.json")
    raw = open(q, encoding="utf-8").read()
    d = json.loads(raw)
    if pages and not any("counted weekdays" in x.get("now", "") for x in d["entries"]):
        d["entries"].append({
            "date": "2026-12-22",
            "page": "/decisions",
            "was": (f"The caption under the run-up chart on {pages} decision pages dated the T-120 start, and on {moved} of "
                    "them the run-up high or low, up to 11 days late. Vanda's Bysanti page, for example, dated its "
                    "$8.82 high January 5, 2026. The Novartis page of June 18, 2025 and the BioNTech page of August 27, "
                    "2025 also printed the high as $100.77 and $100.54."),
            "now": ("Each date is the trading session of the close it names. The old dates counted weekdays without "
                    "skipping market holidays; the closes, the chart lines and the run-up figures were not affected. The "
                    "two highs read $120.77 and $120.54."),
            "source": "The daily closes behind each chart, read against the NYSE's published market holidays, December 22, 2026",
        })
        open(q, "w", encoding="utf-8", newline="").write(
            json.dumps(d, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
        print("_corrections.json: 1 entry added")


if __name__ == "__main__":
    main()
