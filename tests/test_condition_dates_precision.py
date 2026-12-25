# -*- coding: utf-8 -*-
"""CI guard (2026-12-25, upkeep red team on #955): a /condition page prints each catalyst's date at the precision its
source gave. It printed a quarter, half or year row's keyed last day as a single day (Denali's Q1 2027 readout as
"2027-03-31", BridgeBio's "late 2027/early 2028" as "2028-12-31"), a day no company named.

Fails when a row printed "TK · YYYY-MM-DD" on a condition page matches a dataset row of that ticker and day whose
precision is not day. PLANT=1 prints one such row and must fail.

    python tests/test_condition_dates_precision.py
"""
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
ROW = re.compile(r'<div class="t">([A-Z0-9.\-]+) &middot; (\d{4}-\d{2}-\d{2})</div>')


def main():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    loose, exact = {}, set()
    for r in json.loads(src[src.index("["):src.rindex("]") + 1]):
        k = (str(r.get("t") or "").upper(), str(r.get("d") or "")[:10])
        if str(r.get("dp") or "day") != "day":
            loose.setdefault(k, []).append(r.get("id"))
        else:
            exact.add(k)
    loose = {k: v for k, v in loose.items() if k not in exact}   # a day row of the same ticker and day prints that day
    pages = {p: io.open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(SITE, "condition", "*", "index.html"))}
    if os.environ.get("PLANT") and loose and pages:
        (tk, day), _ = next(iter(loose.items()))
        p = next(iter(pages))
        pages[p] += f'<div class="t">{tk} &middot; {day}</div>'
    bad = []
    for p, doc in sorted(pages.items()):
        for tk, day in ROW.findall(doc):
            if (tk, day) in loose:
                bad.append(f"/condition/{os.path.basename(os.path.dirname(p))}: {tk} {day} printed as a day, but "
                           f"{loose[(tk, day)][0]} is not day precision")
    if bad:
        print(f"FAIL -- {len(bad)} condition-page date(s) invent a day:")
        for b in bad[:20]:
            print("  " + b)
        print("  fix: python build_condition_pages.py")
        sys.exit(1)
    print(f"OK -- {len(pages)} condition pages print every date at its source's precision.")


if __name__ == "__main__":
    main()
