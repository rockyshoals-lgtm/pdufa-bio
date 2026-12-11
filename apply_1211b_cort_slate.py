# -*- coding: utf-8 -*-
"""apply_1211b_cort_slate.py -- move Corcept's relacorilant (Cushing's) entry on the homepage/calendar SLATE in
api/data.js from 2026-12-17 to 2027-03-17, matching pdufa_cort_2026-12-17 in dataset.mjs (moved by
apply_1211_cort_extension.py, PR 642). The rebuild's calendar guards (test_calendar_two_sources and friends)
blocked the 2026-12-11 run because data.js still carried the old date.

Source: Corcept release "Corcept Receives Extension of FDA Review Period for its New Drug Application for
Relacorilant" on ir.corcept.com (read 2026-12-11).

Idempotent. Facts only; not investment advice.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATAJS = os.path.join(HERE, "pdufa_site_src", "api", "data.js")
OLD, NEW = "2026-12-17", "2027-03-17"
DRY = "--dry-run" in sys.argv

s_ = io.open(DATAJS, encoding="utf-8").read()
k = s_.find("const SLATE=") + len("const SLATE=")
slate, end = json.JSONDecoder().raw_decode(s_[k:])
hit = [c for c in slate["catalysts"] if c.get("ticker") == "CORT" and str(c.get("drug", "")).startswith("Relacorilant")]
if len(hit) != 1:
    print(f"expected one CORT relacorilant slate entry, found {len(hit)}; not touched")
    sys.exit(1)
c = hit[0]
if c["date"] == NEW:
    print("CORT slate entry already on", NEW)
elif c["date"] != OLD:
    print("CORT slate entry is on", c["date"], "not", OLD, "; not touched")
    sys.exit(1)
else:
    c["date"] = NEW
    c["t_minus"] = (dt.date.fromisoformat(NEW) - dt.date.fromisoformat(slate.get("as_of") or dt.date.today().isoformat())).days
    slate["catalysts"].sort(key=lambda x: str(x.get("date") or "9999"))
    if not DRY:
        io.open(DATAJS, "w", encoding="utf-8").write(s_[:k] + json.dumps(slate, ensure_ascii=False, separators=(",", ":")) + s_[k + end:])
    print(("would move" if DRY else "moved"), "CORT slate entry", OLD, "->", NEW, "t_minus", c["t_minus"])


# The calendar pages' reconciler leaves the old Dec 17 row in place ("ambiguous match": the row text shares one
# token with the dataset name), so drop that one row from the two pages that carry it. ensure_calendar_rows adds
# the 2027-03-17 row to /calendar/2027/march in the rebuild.
import re  # noqa: E402

ROW = re.compile(r'<a class="row" href="/pdufa/CORT-relacorilant"><div class="t">CORT &middot; 2026-12-17</div>'
                 r'.*?</a>', re.S)
for rel in ("calendar/index.html", "calendar/2026/december/index.html"):
    p = os.path.join(HERE, "pdufa_site_src", rel)
    h = io.open(p, encoding="utf-8").read()
    found = ROW.findall(h)
    if not found:
        print(rel, ": no Dec 17 CORT row (already removed)")
        continue
    assert len(found) == 1 and found[0].count("<a ") == 1, (rel, len(found))
    if not DRY:
        io.open(p, "w", encoding="utf-8").write(ROW.sub("", h, count=1))
    print(rel, ": Dec 17 CORT row", "would be removed" if DRY else "removed")
