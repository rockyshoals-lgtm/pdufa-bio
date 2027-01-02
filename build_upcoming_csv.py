# -*- coding: utf-8 -*-
"""build_upcoming_csv.py -- /calendar/upcoming-pdufa.csv, the open FDA goal dates as a spreadsheet (2026-12-06).

One row per open PDUFA goal (Upcoming / Under review / Awaiting) and per upcoming FDA advisory committee meeting:
ticker, company, drug, the goal day or the window the source states, status, the application type and filed indication
(only where the publish gate holds a source sentence for them), the source of the date, the source of those two labels,
and the pdufa.bio page. A goal known only to a month, quarter or year gets an empty date and its window, never an
invented day; a goal the sponsor has not announced (the dataset's goal_date "not announced", whose `d` is only a sort
key) gets neither. It is free and small on purpose; the paid API keeps the full dataset and history.

build_calendar_feed.py calls this on every rebuild and links the file from the /calendar subscribe box;
inject_copy_markdown.py builds each event page's Markdown note from the same records. The rebuild runs both again
after quarantine, and pins "today" for the whole run with PDUFA_ET_DATE so a run that crosses midnight Eastern cannot
disagree with itself.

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
COLUMNS = ["event", "ticker", "company", "drug", "date", "date_precision", "window", "status",
           "application_type", "filed_for", "date_source_url", "label_source_url", "labels_checked_at",
           "pdufa_bio_page"]

sys.path.insert(0, HERE)


def eastern_today():
    pin = os.environ.get("PDUFA_ET_DATE", "")
    if re.match(r"^\d{4}-\d{2}-\d{2}$", pin):
        return dt.date.fromisoformat(pin)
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


def window_end(d, dp):
    """Last day of the stated window (month, quarter or year), or None."""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(d or "")) or dp not in ("month", "quarter", "year"):
        return None
    y, m = int(d[:4]), int(d[5:7])
    last = {"month": m, "quarter": ((m - 1) // 3 + 1) * 3, "year": 12}[dp]
    nxt = dt.date(y + 1, 1, 1) if last == 12 else dt.date(y, last + 1, 1)
    return nxt - dt.timedelta(days=1)


def https(u):
    u = str(u or "").strip()
    return u if re.match(r"^https://[^\s<>\"]+$", u) else ""


def records(rows, today):
    import app_type_labels as APL
    import goal_wording as GW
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
        na = typ == "PDUFA" and str(dd.get("goal_date") or "").strip().lower() == "not announced"
        if na:
            dp = "not_announced"
        status = r.get("st") or ""
        if typ == "PDUFA" and dp == "day" and d < today.isoformat():
            # the calendar marks a passed goal with no announced decision "Awaiting"; say the same here
            status = "Awaiting decision (goal date passed)"
        elif typ == "PDUFA" and window_end(d, dp) and window_end(d, dp) < today:
            status = "Awaiting decision (stated window passed)"
        src = https(dd.get("source_url")) or (https(r.get("url")) if not page.startswith("/") else "")
        out.append({
            "event": "PDUFA goal date" if typ == "PDUFA" else "FDA advisory committee",
            "ticker": r.get("t") or "",
            "company": r.get("company") or "",
            "drug": r.get("name") or "",
            "date": d if dp == "day" else "",
            "date_precision": dp,
            "window": window_label(d, dp),
            "status": status,
            "application_type": at or "",
            "filed_for": fi or "",
            "date_source_url": src,
            # the publish gate reads the label quotes from evidence_source_url when set, else from the date source
            "label_source_url": (https(dd.get("evidence_source_url")) or src) if (at or fi) else "",
            "labels_checked_at": str(dd.get("verified_at") or "")[:10] if (at or fi) else "",
            "pdufa_bio_page": (BASE + page) if page.startswith("/") else "",
            # 2027-01-02 (OMW): "FDA decision expected by {day}, per {company}" when the company only said it expects
            # a decision by that day (goal_wording.py); not a CSV column, read by the page builders.
            "_expected_by": (GW.label(r) or "") if typ == "PDUFA" else "",
            # 2027-01-02 (outside audit, Day 28): a sourced sentence that replaces "The company has given this window,
            # not a day." where the company's documents say more than that (argenx: a day on a slide, untied to an
            # indication). Not a CSV column.
            "_window_note": str(dd.get("window_note_public") or "") if typ == "PDUFA" and dp != "day" else "",
            "_sort": d,
        })
    # undated goals after dated ones; ties broken by ticker then drug so the order never depends on the dataset's
    out.sort(key=lambda x: (x["date_precision"] == "not_announced", x.pop("_sort") or "9999", x["ticker"], x["drug"]))
    return out


def render(recs):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    for x in recs:
        # a cell that starts with = + - @ is a formula to a spreadsheet; none of ours should, but never let one run
        w.writerow({k: ("'" + v if isinstance(v, str) and v and v[0] in "=+-@\t\r" else v) for k, v in x.items()})
    return buf.getvalue()


def main():
    recs = records(load_rows(), eastern_today())
    body = render(recs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # utf-8-sig: Excel on Windows reads a BOM-less file as the local code page and garbles ® ’ é
    old = io.open(OUT, encoding="utf-8-sig", newline="").read() if os.path.exists(OUT) else None
    if old != body:
        io.open(OUT, "w", encoding="utf-8-sig", newline="").write(body)
    print(f"{URL}: {len(recs)} upcoming row(s){'' if old != body else ' (unchanged)'}")
    return len(recs)


if __name__ == "__main__":
    main()
