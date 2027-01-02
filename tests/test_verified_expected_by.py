# -*- coding: utf-8 -*-
"""CI guard (OMW 2027-01-02): a decision page does not call a company's "expected to decide by {month}" a goal month.

Genentech said only that the FDA "is expected to make a decision on approval by November 2026" (Gazyva pMN) and
"by December 2026" (Gazyva SLE). That names no goal date or goal month, and a decision "by" a month can come
before it. Fails when a decided month-precision row whose source_quote is such a line, with no goal wording,
has a Verified line that says "Goal month", or lacks "Decision expected by {Month} {Year}".
Plant: PLANT_EXPECTED_BY=1 pretends RHHBY-2026-12-04's line says "Goal month December 2026" and must FAIL.

    python tests/test_verified_expected_by.py
"""
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
EXPECTED_BY = re.compile(r"\b(?:expected|anticipated)\b[^.]{0,80}\b(?:decision|action|approval)\b[^.]{0,40}\b(?:by|in)\b", re.I)
GOAL_WORDS = re.compile(r"PDUFA|goal|target action|action date|user fee|target date", re.I)
MUST_COVER = {"RHHBY-2026-12-04", "RHHBY-2026-11-13"}


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    fails, seen = [], set()
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st")) != "Decided" or str(r.get("dp")) != "month" or not r.get("dcd"):
            continue
        d = r.get("_d") or {}
        sq = str(d.get("source_quote") or "")
        if not EXPECTED_BY.search(sq) or GOAL_WORDS.search(sq):
            continue
        slug = f"{str(r.get('t') or '').upper()}-{str(r['dcd'])[:10]}"
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        if not os.path.exists(p):
            continue
        m = re.search(r"<!--VERIFIED:BEGIN-->(.*?)<!--VERIFIED:END-->", io.open(p, encoding="utf-8").read(), re.S)
        if not m:
            continue
        seen.add(slug)
        txt = html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
        if os.environ.get("PLANT_EXPECTED_BY") == "1" and slug == "RHHBY-2026-12-04":
            txt = txt.replace("Decision expected by December 2026, no goal date stated", "Goal month December 2026, no day stated")
        y, mo = (int(x) for x in str(r["d"])[:7].split("-"))
        if re.search(r"Goal month", txt):
            fails.append(f"/fda-decision/{slug}: calls the company's expected-by month a goal month")
        if f"Decision expected by {MON[mo]} {y}" not in txt:
            fails.append(f"/fda-decision/{slug}: line lacks 'Decision expected by {MON[mo]} {y}'")
    for s in sorted(MUST_COVER - seen):
        fails.append(f"/fda-decision/{s}: expected-by row no longer checked (row or page changed)")
    if fails:
        print("FAIL test_verified_expected_by:\n  " + "\n  ".join(fails))
        sys.exit(1)
    print(f"OK test_verified_expected_by: {len(seen)} decision page(s) state the company's expected-by month, none call it a goal month")


if __name__ == "__main__":
    main()
