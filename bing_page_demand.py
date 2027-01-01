# -*- coding: utf-8 -*-
"""bing_page_demand.py -- which of our pages Bing shows searchers, for the daily Google request list (2026-12-31).

Bing holds about 2,900 of our 3,040 pages and Google 247, so Bing's page report is the best measure we have of what
people would find on Google if the page were there. build_google_request_list.py offers the pages with 50 or more
impressions that Google has not indexed, most impressions first. Reads GetPageStats (Bing Webmaster API, read-only,
the same key and endpoint as bing_rank_report.py), sums the last 90 days per page and rewrites _bing_page_demand.json.

Advisory: no key, an API error or an empty answer leaves the file as it is and exits 0. Nothing is submitted.
"""
import datetime as dt
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bing_rank_report as B  # noqa: E402
from site_dates import eastern_today  # noqa: E402

OUT = os.path.join(HERE, "_bing_page_demand.json")
DAYS, KEEP = 90, 400


def summarise(rows, today):
    """[{path, impressions, clicks}] over the last DAYS days, most impressions first. Only our own www pages."""
    since, tot = (today - dt.timedelta(days=DAYS)).isoformat(), {}
    for r in rows:
        m = re.match(r"https://www\.pdufa\.bio(/[^?#]*)?$", str(r.get("Query") or r.get("Page") or ""))
        day = B.wcf_date(r.get("Date"))
        if not m or not re.match(r"\d{4}-\d\d-\d\d$", day) or day < since:
            continue
        p = (m.group(1) or "/").rstrip("/") or "/"
        o = tot.setdefault(p, {"path": p, "impressions": 0, "clicks": 0})
        o["impressions"] += int(r.get("Impressions") or 0)
        o["clicks"] += int(r.get("Clicks") or 0)
    return sorted((o for o in tot.values() if o["impressions"]), key=lambda o: (-o["impressions"], o["path"]))[:KEEP]


def main():
    key = os.environ.get("BING_WEBMASTER_API_KEY", "").strip()
    if not key:
        print("bing page demand: no key here, file kept as it is")
        return 0
    try:
        rows = B.call("GetPageStats", key, B.SITE) or []
    except Exception as e:  # noqa: BLE001 -- never print the exception text: the request address holds the key
        print(f"bing page demand: Bing API failed ({type(e).__name__}), file kept as it is")
        return 0
    today = eastern_today()
    pages = summarise(rows, today)
    if len(pages) < 20:
        print(f"bing page demand: only {len(pages)} pages in the answer ({len(rows)} rows), file kept as it is")
        return 0
    doc = json.load(io.open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    doc.update(as_of=today.isoformat(), window=f"{(today - dt.timedelta(days=DAYS)).isoformat()} to {today.isoformat()}",
               source="Bing Webmaster API, GetPageStats", pages=pages)
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(doc, indent=1) + "\n")
    print(f"bing page demand: {len(pages)} pages, {sum(p['impressions'] for p in pages):,} impressions in {DAYS} days")
    return 0


if __name__ == "__main__":
    sys.exit(main())
