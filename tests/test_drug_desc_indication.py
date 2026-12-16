# -*- coding: utf-8 -*-
"""CI guard: a /drug description that names an indication names the right one.

2026-12-16 (OMW item 7, Bing): build_drug_pages.py replaced the filler "Catalyst history we track." with
"Indication: X." -- X being the indication of the row the description's first sentence dates (the pending PDUFA,
the decision on record, or the next catalyst), never one borrowed from another row. A date paired with the wrong
use is a false snippet, so for every drug page with that clause this checks:
  * og:description equals the description, and it fits 160 characters as written;
  * X is an indication the dataset (or the page body) carries for that drug;
  * "FDA PDUFA date <day>." pairs with X: a dataset PDUFA row on that day carries X. (Red team: /drug/encaleret
    borrowed a Phase 3 readout's indication for a PDUFA row that had none; the builder no longer borrows.)
"""
import datetime as dt
import glob
import html
import io
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().rstrip(".")


def _rows():
    raw = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(re.search(r"export default (\[.*\])", raw, re.S).group(1))
    man = os.path.join(HERE, "_drug_pages_manual.json")      # rows build_drug_pages.py adds by hand
    if os.path.isfile(man):
        m = json.load(io.open(man, encoding="utf-8"))
        rows += m if isinstance(m, list) else m.get("rows", [])
    return rows


def check(pages=None, rows=None):
    rows = _rows() if rows is None else rows
    by_ind = {}
    for r in rows:
        i = _norm((r.get("_d") or {}).get("indication"))
        if i:
            by_ind.setdefault(i, []).append(r)
    bad, n = [], 0
    for p in (pages if pages is not None else glob.glob(os.path.join(SITE, "drug", "*", "index.html"))):
        s = io.open(p, encoding="utf-8").read()
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not m or "Indication: " not in m.group(1):
            continue
        n += 1
        raw = m.group(1)
        slug = os.path.basename(os.path.dirname(p))
        og = re.search(r'<meta property="og:description" content="([^"]*)"', s)
        if not og or og.group(1) != raw:
            bad.append((slug, "og:description differs"))
        if len(raw) > 160:
            bad.append((slug, f"{len(raw)} characters"))
        d = html.unescape(raw)
        mi = re.search(r" Indication: (.+?)\.(?: For | Facts only\.|$)", d)
        if not mi:
            bad.append((slug, "unparsed indication clause")); continue
        ind = _norm(mi.group(1))
        body = html.unescape(s.split("</head>", 1)[-1])
        if ind not in by_ind and ind not in body:
            bad.append((slug, f"indication not on record: {ind}")); continue
        mp = re.search(r"FDA PDUFA date (" + "|".join(MONTHS) + r") (\d{1,2}), (\d{4})\.", d)
        if mp:
            day = dt.date(int(mp.group(3)), MONTHS.index(mp.group(1)) + 1, int(mp.group(2))).isoformat()
            ok = any(str(r.get("type") or "").upper() == "PDUFA" and str(r.get("d") or "")[:10] == day
                     for r in by_ind.get(ind, []))
            if not ok:
                bad.append((slug, f"no PDUFA row on {day} carries {ind}"))
    return n, bad


def test_drug_desc_indication():
    n, bad = check()
    assert n > 0, "no drug description names an indication"
    assert not bad, bad[:20]


if __name__ == "__main__":
    n, bad = check()
    print(n, "pages;", len(bad), "bad"); print(bad[:20])
