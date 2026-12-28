# -*- coding: utf-8 -*-
"""CI guard: the "Pivotal trial" line on open /pdufa event pages (2026-12-28).

Fails if a record in _pivotal_results.json lacks a trial, a company, a quote, an https URL or an ISO date, or names a
row the dataset does not hold; if an open row's page lacks its line, carries two, or shows a quote, URL or date that
is not the stored record's; if a record's table_note holds quotation marks or a dash other than a hyphen, or its page
does not show it exactly once in the line; if a record in `rows` is also in `skipped`; or if any page shows a pivotal
line with no record behind it.

    python tests/test_pivotal_results.py      (PLANT=q edits one shown quote and must FAIL)
"""
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_upcoming_csv as U  # noqa: E402
import inject_goal_date_facts as G  # noqa: E402

LINE = re.compile(r'<p data-gdf="pivotal"[^>]*>(.*?)</p>', re.S)
QUOTE = re.compile(r"\u201c(.*?)\u201d", re.S)
HREF = re.compile(r'<a href="([^"]+)" rel="noopener">Source</a>')
TNOTE = re.compile(r'<span data-gdf="table">(.*?)</span>', re.S)


def main():
    bad = []
    doc = json.load(io.open(G.PIVOTAL, encoding="utf-8"))
    recs = {}
    ids = {r.get("id") for r in U.load_rows()}
    for r in doc["rows"]:
        k = r.get("row_id")
        if k in recs:
            bad.append(f"{k}: two records")
        recs[k] = r
        if k not in ids:
            bad.append(f"{k}: not a dataset row id")
        if not str(r.get("trial") or "").strip() or not str(r.get("company") or "").strip():
            bad.append(f"{k}: record lacks the trial or the company")
        if not r.get("quotes") or not all(str(q).strip() for q in r["quotes"]):
            bad.append(f"{k}: record has no quote")
        if not re.match(r"^https://[^\s<>\"]+$", str(r.get("url") or "")):
            bad.append(f"{k}: record lacks an https source URL")
        tn = r.get("table_note")
        if tn is not None and (not str(tn).strip() or re.search("[\u201c\u201d\u2013\u2014\"]", str(tn))):
            bad.append(f"{k}: table_note is empty or holds quotation marks or a dash")
        try:
            dt.date.fromisoformat(str(r.get("date")))
        except ValueError:
            bad.append(f"{k}: record date {r.get('date')!r} is not YYYY-MM-DD")
    for sk in doc.get("skipped") or []:
        if sk.get("row_id") in recs:
            bad.append(f"{sk.get('row_id')}: listed both as a row and as skipped")
        if not str(sk.get("why") or "").strip():
            bad.append(f"{sk.get('row_id')}: skipped without a reason")
    pages = G.open_rows(U.eastern_today())
    plant = os.environ.get("PLANT") == "q"
    shown = 0
    for f in sorted(glob.glob(os.path.join(G.SITE, "pdufa", "*", "index.html"))):
        rel = os.path.relpath(f, G.SITE)
        s = io.open(f, encoding="utf-8", errors="replace").read()
        lines = LINE.findall(s)
        row = pages.get(f, (None, None))[1]
        rec = recs.get(row.get("id")) if row else None
        if not rec:
            if lines:
                bad.append(f"{rel}: pivotal line with no record in _pivotal_results.json (or the event is closed)")
            continue
        if len(lines) != 1:
            bad.append(f"{rel}: {len(lines)} pivotal line(s) for {rec['row_id']}, want 1 (python inject_goal_date_facts.py)")
            continue
        shown += 1
        txt = html.unescape(lines[0])
        qs = QUOTE.findall(txt)
        if plant is True and qs:
            qs[0] = qs[0] + " x"
            plant = "done"
        if qs != list(rec["quotes"]):
            bad.append(f"{rel}: quotes on the page differ from the stored record")
        for q in qs:
            if not any(q in rq for rq in rec["quotes"]):
                bad.append(f"{rel}: quote {q[:60]!r} is not in the stored record")
        hrefs = HREF.findall(lines[0])
        if [html.unescape(h) for h in hrefs] != [rec["url"]]:
            bad.append(f"{rel}: source link is not the stored record's URL")
        tns = [html.unescape(t) for t in TNOTE.findall(lines[0])]
        if tns != ([rec["table_note"]] if rec.get("table_note") else []):
            bad.append(f"{rel}: table note on the page differs from the stored record")
        d = dt.date.fromisoformat(rec["date"])
        if f"{G.MONTHS[d.month - 1]} {d.day}, {d.year}" not in txt or not txt.startswith("<b>Pivotal trial:</b> "):
            bad.append(f"{rel}: line lacks the 'Pivotal trial:' label or the release date")
    if plant is True:
        bad.append("PLANT=q found no pivotal line to plant on")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print(f"PASS: {shown} pivotal trial line(s), each quoting its stored record with its source URL and date")
    return 0


def test_pivotal_results():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
