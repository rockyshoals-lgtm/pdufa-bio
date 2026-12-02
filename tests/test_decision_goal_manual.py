# -*- coding: utf-8 -*-
"""Hand-read goal dates (_decision_goal_dates_manual.json) must be complete, sourced, and reach the decision page's
"Verified against" line.

2026-12-01 live check: /fda-decision/SNY-2026-11-18 said "Goal date: none on record" in its Verified line while its
body (corrected the same day) said Sanofi disclosed a Nov 25, 2026 target action date.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def main():
    led = json.load(io.open(os.path.join(HERE, "_decision_goal_dates_manual.json"), encoding="utf-8"))
    bad = []
    for slug, g in led.items():
        if slug.startswith("_"):
            continue
        for k in ("goal", "source_url", "doc_date", "source_type", "quote", "checked"):
            if not g.get(k):
                bad.append(f"{slug}: missing {k}")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(g.get("goal"))):
            bad.append(f"{slug}: goal not a day")
        if str(g.get("doc_date")) > str(g.get("action") or "9999"):
            bad.append(f"{slug}: goal document dated after the action")
        if not str(g.get("source_url", "")).startswith("https://"):
            bad.append(f"{slug}: source not https")
        import apply_goal_mine as A  # 2026-12-02: the quote itself must state the goal day
        if re.match(r"^\d{4}-\d{2}-\d{2}$", str(g.get("goal"))) and not A.quote_names(g.get("quote") or "", g["goal"]):
            bad.append(f"{slug}: quote does not name the goal date")
        page = os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")
        if not os.path.exists(page):
            bad.append(f"{slug}: no decision page")
            continue
        # read the page's own Verified block: census_goal() is reached only for pages with no dataset row, so a
        # check on the function alone would pass while the page still said "none on record" (review of PR 476)
        import inject_verified_against as V
        doc = io.open(page, encoding="utf-8").read()
        m = re.search(r"<!--VERIFIED:BEGIN-->(.*?)<!--VERIFIED:END-->", doc, re.S)
        want = f"Goal date {V.pretty(g['goal'])}"
        if not m or want not in m.group(1):
            bad.append(f"{slug}: page's Verified line lacks '{want}'")
    assert not bad, "\n".join(bad)
    print(f"OK -- {sum(1 for k in led if not k.startswith('_'))} hand-read goal date(s) sourced and on their pages.")


if __name__ == "__main__":
    main()
