# -*- coding: utf-8 -*-
"""test_crl_after.py -- CI guard for /crl/after and crl-after.csv (build_crl_after.py, data in _crl_after.json).

Promises kept:
  1. every row quotes at least one primary source: non-empty quote text, an https address, a source name and a date
  2. no row for a company without a US-traded ticker: the ticker has a /ticker hub on this site and is not on the
     NOT_LISTED list; the row's own CRL decision page exists, is a CRL page and is dated 2025-01-01 or later
  3. the page and the CSV carry exactly the JSON's rows (same count, same decision pages)
  4. every linked /pdufa page and later /fda-decision page exists
  5. day counts appear only where both dates are in the row, and match the dates
  6. the row's text written by us (drug, company, note, basis) has no em or en dash

A 2025+ CRL decision page that has no row is printed as a warning (the OMW sweep adds it), not a failure, so a new
CRL page never blocks the rebuild.

    python tests/test_crl_after.py
"""
import csv
import datetime as dt
import glob
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
DATA = os.path.join(HERE, "_crl_after.json")
PAGE = os.path.join(SITE, "crl", "after", "index.html")
CSVP = os.path.join(SITE, "crl", "data", "crl-after.csv")
STATUSES = {"approved", "goal_date", "resubmitted", "dispute", "meeting", "planned", "no_timing",
            "not_resubmitting", "no_update"}
# tickers of companies with no US-traded shares (private, or listed abroad only with no US ticker): never a row
NOT_LISTED = set()
DASH = re.compile(r"[\u2013\u2014]")


def is_crl_page(slug):
    p = os.path.join(SITE, "fda-decision", slug, "index.html")
    if not os.path.exists(p):
        return None
    doc = io.open(p, encoding="utf-8", errors="replace").read()
    t = re.search(r"<title>(.*?)</title>", doc, re.S)
    return bool((t and "CRL" in t.group(1)) or "COMPLETE RESPONSE LETTER" in doc)


def main():
    bad = []
    raw = json.load(io.open(DATA, encoding="utf-8"))
    rows = raw["rows"]
    slugs = [r["slug"] for r in rows]
    if len(set(slugs)) != len(slugs):
        bad.append("duplicate decision pages in _crl_after.json")
    for r in rows:
        s = r["slug"]
        if r.get("status") not in STATUSES:
            bad.append(f"{s}: unknown status {r.get('status')!r}")
        qs = r.get("quotes") or []
        if not qs:
            bad.append(f"{s}: no source quote")
        for q in qs:
            if not str(q.get("text") or "").strip():
                bad.append(f"{s}: empty quote")
            if not str(q.get("url") or "").startswith("https://"):
                bad.append(f"{s}: quote without an https source address")
            if not q.get("source") or not re.match(r"\d{4}-\d{2}-\d{2}$", str(q.get("date") or "")):
                bad.append(f"{s}: quote without a source name or date")
        t = r.get("ticker") or ""
        if not t or t in NOT_LISTED or not os.path.exists(os.path.join(SITE, "ticker", t, "index.html")):
            bad.append(f"{s}: ticker {t!r} is not a US-traded company on this site")
        ok = is_crl_page(s)
        if ok is None:
            bad.append(f"{s}: decision page missing")
        elif not ok:
            bad.append(f"{s}: decision page is not a CRL page")
        m = re.search(r"(\d{4}-\d{2}-\d{2})$", s)
        if not m or m.group(1) < "2025-01-01" or r["crl_date"] < "2025-01-01":
            bad.append(f"{s}: dated before 2025")
        if r.get("pdufa_page") and not os.path.exists(os.path.join(SITE, "pdufa", r["pdufa_page"], "index.html")):
            bad.append(f"{s}: linked /pdufa/{r['pdufa_page']} does not exist")
        if r.get("later_page") and not os.path.exists(os.path.join(SITE, "fda-decision", r["later_page"], "index.html")):
            bad.append(f"{s}: linked /fda-decision/{r['later_page']} does not exist")
        if r["status"] == "approved" and not r.get("approved_on"):
            bad.append(f"{s}: approved with no approval date")
        for k in ("drug", "company", "note", "crl_basis", "goal", "application"):
            if DASH.search(str(r.get(k) or "")):
                bad.append(f"{s}: dash in {k}")

    # page
    if not os.path.exists(PAGE):
        bad.append("/crl/after missing: run build_crl_after.py")
    else:
        doc = io.open(PAGE, encoding="utf-8").read()
        on_page = re.findall(r'data-crl-row="([^"]+)"', doc)
        if len(on_page) != len(rows) or set(on_page) != set(slugs):
            bad.append(f"/crl/after shows {len(on_page)} rows, _crl_after.json has {len(rows)}")
        for r in rows:
            for q in r["quotes"]:
                if q["url"].replace("&", "&amp;") not in doc:
                    bad.append(f"{r['slug']}: source address not on the page")
        for p in set(re.findall(r'href="/pdufa/([^"#?]+)"', doc)):
            if not os.path.exists(os.path.join(SITE, "pdufa", p, "index.html")):
                bad.append(f"/crl/after links /pdufa/{p}, which does not exist")

    # CSV
    if not os.path.exists(CSVP):
        bad.append("crl-after.csv missing: run build_crl_after.py")
    else:
        with io.open(CSVP, encoding="utf-8", newline="") as f:
            data = list(csv.DictReader(f))
        if len(data) != len(rows):
            bad.append(f"crl-after.csv has {len(data)} rows, _crl_after.json has {len(rows)}")
        by = {r["slug"]: r for r in rows}
        for c in data:
            s = c["decision_page"].rsplit("/", 1)[-1]
            r = by.get(s)
            if not r:
                bad.append(f"crl-after.csv row {s} is not in the JSON")
                continue
            if not c["latest_quote"] or not c["latest_quote_url"].startswith("https://"):
                bad.append(f"crl-after.csv {s}: no quote or source address")
            for col, k in (("days_crl_to_resubmission", "resubmitted_on"), ("days_crl_to_approval", "approved_on")):
                if r.get(k):
                    want = (dt.date.fromisoformat(r[k]) - dt.date.fromisoformat(r["crl_date"])).days
                    if c[col] != str(want):
                        bad.append(f"crl-after.csv {s}: {col} {c[col]!r}, dates give {want}")
                elif c[col]:
                    bad.append(f"crl-after.csv {s}: {col} given without a sourced {k}")

    # coverage (warning only)
    missing = []
    for p in glob.glob(os.path.join(SITE, "fda-decision", "*-202[5-9]-*", "index.html")):
        s = os.path.basename(os.path.dirname(p))
        if s not in slugs and is_crl_page(s):
            missing.append(s)
    if missing:
        print("WARNING: CRL decision pages dated 2025+ with no /crl/after row yet: " + ", ".join(sorted(missing)))

    if bad:
        print("FAIL test_crl_after:\n  " + "\n  ".join(bad))
        return 1
    print(f"OK test_crl_after: {len(rows)} rows, each quoted with a source address; page and CSV match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
