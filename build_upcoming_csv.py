# -*- coding: utf-8 -*-
"""build_upcoming_csv.py -- /calendar/upcoming-pdufa.csv, the open FDA goal dates as a spreadsheet (2026-12-06).

One row per open PDUFA goal (Upcoming / Under review / Awaiting) and per upcoming FDA advisory committee meeting,
with exactly what the calendar pages already show: ticker, company, drug, the goal day or the stated window, the
application type and filed indication (only where the publish gate holds a source sentence for them), the primary
source and the pdufa.bio page. A goal known only to a month, quarter or year gets an empty goal_date and its window,
never an invented day. It is free and small on purpose; the paid API keeps the full dataset and history.

build_calendar_feed.py calls this on every rebuild and links the file from the /calendar subscribe box.

    python build_upcoming_csv.py
"""
import csv
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
OUT = os.path.join(SITE, "calendar", "upcoming-pdufa.csv")
URL = "/calendar/upcoming-pdufa.csv"
BASE = "https://www.pdufa.bio"
OPEN = ("upcoming", "under review", "awaiting")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
COLUMNS = ["event", "ticker", "company", "drug", "goal_date", "date_precision", "window", "status",
           "application_type", "filed_for", "source_url", "pdufa_bio_page", "verified_at"]

sys.path.insert(0, HERE)


def eastern_today():
    try:
        from site_dates import eastern_today as et
        return et()
    except Exception:  # noqa: BLE001
        return (dt.datetime.utcnow() - dt.timedelta(hours=5)).date()


def load_rows():
    src = io.open(DATASET, encoding="utf-8").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def window_label(d, dp):
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(d or "")):
        return ""
    y, m = int(d[:4]), int(d[5:7])
    if dp == "month":
        return f"{MONTHS[m - 1]} {y}"
    if dp == "quarter":
        return f"Q{(m - 1) // 3 + 1} {y}"
    if dp == "year":
        return str(y)
    return ""


def records(rows, today):
    import app_type_labels as APL
    out = []
    for r in rows:
        typ, st = r.get("type"), str(r.get("st") or "").strip().lower()
        d, dp = str(r.get("d") or "")[:10], r.get("dp") or "day"
        dd = r.get("_d") or {}
        if typ == "PDUFA" and st in OPEN:
            pass
        elif typ == "AdComm" and st not in ("held", "cancelled", "canceled") and d >= today.isoformat():
            pass
        else:
            continue
        at, fi = APL.fields(dd)
        page = str(r.get("url") or "")
        out.append({
            "event": "PDUFA goal date" if typ == "PDUFA" else "FDA advisory committee",
            "ticker": r.get("t") or "",
            "company": r.get("company") or "",
            "drug": r.get("name") or "",
            "goal_date": d if dp == "day" else "",
            "date_precision": dp,
            "window": window_label(d, dp),
            # the calendar marks a passed goal with no announced decision "Awaiting"; say the same here
            "status": ("Awaiting decision (goal date passed)" if typ == "PDUFA" and dp == "day" and d < today.isoformat()
                       else r.get("st") or ""),
            "application_type": at or "",
            "filed_for": fi or "",
            "source_url": dd.get("evidence_source_url") or dd.get("source_url") or "",
            "pdufa_bio_page": (BASE + page) if page.startswith("/") else "",
            "verified_at": dd.get("verified_at") or "",
        })
    out.sort(key=lambda x: (x["goal_date"] or x["window"][-4:] + "-99", x["ticker"]))
    return out


def render(recs):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\r\n")
    w.writeheader()
    for x in recs:
        # a cell that starts with = + - @ is a formula to a spreadsheet; none of ours should, but never let one run
        w.writerow({k: ("'" + v if isinstance(v, str) and v and v[0] in "=+-@" else v) for k, v in x.items()})
    return buf.getvalue()


def main():
    recs = records(load_rows(), eastern_today())
    body = render(recs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    old = io.open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != body:
        io.open(OUT, "w", encoding="utf-8", newline="").write(body)
    print(f"{URL}: {len(recs)} upcoming row(s){'' if old != body else ' (unchanged)'}")
    return len(recs)


if __name__ == "__main__":
    main()
