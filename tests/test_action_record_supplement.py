# -*- coding: utf-8 -*-
"""A row's FDA action record names the supplement that Drugs@FDA lists for that letter (2026-12-20).

One FDA letter can approve several supplements of the same application. The record must name the one Drugs@FDA lists
as the approval (the efficacy supplement in _fda_approvals_months.json), not a labeling supplement approved in the
same letter: Foundayo's 12/11/2026 letter is S-002 (type 2 diabetes) with S-008, and Winrevair's 09/21/2026 letter is
S-012 (HYPERION) with S-016 and S-017; both records once named the last one.

    python tests/test_action_record_supplement.py        PLANT=wrong makes it fail on purpose
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = io.open(os.path.join(ROOT, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8").read()
rows = json.loads(src[src.index("["):src.rindex("]") + 1])
cache = json.load(io.open(os.path.join(ROOT, "_fda_approvals_months.json"), encoding="utf-8"))
by_letter = {}
for v in cache.values():
    for x in (v.get("items") or []) if isinstance(v, dict) else []:
        if x.get("letter"):
            by_letter.setdefault(x["letter"], set()).add((re.sub(r"\D", "", x.get("app", "")), x.get("sub", "")))
if os.environ.get("PLANT") == "wrong":
    for r in rows:
        if r["id"] == "pdufa_lly_2026-12-11_foundayo_t2d":
            r["_d"]["fda_action_record"] = "NDA 220934 S-008"
bad, checked = [], 0
for r in rows:
    d = r.get("_d") or {}
    m = re.fullmatch(r"(NDA|BLA) (\d+) S-(\d+)", str(d.get("fda_action_record") or ""))
    subs = by_letter.get(str(d.get("fda_action_source_url") or ""))
    if not m or not subs:
        continue
    mine = {s for a, s in subs if a == m.group(2)}
    if not mine:
        continue
    checked += 1
    if f"SUPPL-{int(m.group(3))}" not in mine:
        bad.append(f"{r['id']}: record {d['fda_action_record']}, Drugs@FDA lists {sorted(mine)} for that letter")
if bad:
    print(f"FAIL test_action_record_supplement: {len(bad)} record(s) name another supplement of the letter")
    print("\n".join("  " + b for b in bad))
    sys.exit(1)
assert checked >= 2, checked
print(f"OK test_action_record_supplement: {checked} supplement record(s) match Drugs@FDA's listing for their letter")
