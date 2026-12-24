# -*- coding: utf-8 -*-
"""test_decision_pages_trading_days.py -- a decision page is keyed to a day the US market traded (2026-12-23).

/fda-decision/REGN-2025-04-20 sat on the EYLEA HD review's target date, a Sunday (Easter), and said the CRL was received
and announced that day. The FDA's letter was dated April 17, 2025 and Regeneron announced it on April 18, Good Friday.
A decision page's address is TICKER-YYYY-MM-DD, one page per ticker and day, keyed to the first US trading day on or
after the public news (GSK-2025-02-18, AXGN-2025-12-04, RHHBY-2025-10-20, REGN-2025-04-21). Two decisions of one
company that are public on the same closed-market day can then land on the same next session; this guard makes such a
clash fail loudly instead of one page silently taking another day.

What this holds:
  * no /fda-decision page is keyed to a weekend or NYSE holiday, except the pages listed in KNOWN below (each predates
    this guard and is listed for review; the list may only shrink);
  * where a page's key facts give an Announced day, that day is on or before the page's day, and no more than four
    calendar days before it (a weekend plus a holiday); a page keyed to the FDA's own action day (its FDA decision date
    is the page's day, as MLYS-2026-12-18: FDA Dec 18, company Dec 21) may have a later Announced day;
  * the retired REGN-2025-04-20 address redirects to REGN-2025-04-21.
"""
import datetime as dt
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from sync_decision_runup_chip import nyse_closed  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
SLUG = re.compile(r"^([A-Z]+)-(\d{4}-\d{2}-\d{2})$")
ANN = re.compile(r'<span>Announced</span><b>\s*(\d{4}-\d{2}-\d{2})')
FDA = re.compile(r'<span>FDA decision date</span><b>\s*(\d{4}-\d{2}-\d{2})')
# Pages keyed to a closed-market day before this guard existed. Review each; never add to this list.
# 2026-12-24: ALVO, BIIB, MRNA and PHAR moved to their first trading day (apply_1224b_closed_day_pages.py). Regeneron's
# and Sanofi's Good Friday Dupixent pages stay (REGN-2025-04-21 is the EYLEA HD page); SMMT-2026-11-15 waits for its
# PDUFA row's dcd (the page key) to be split from the announcement day the builders read it as.
KNOWN = {"REGN-2025-04-18", "SMMT-2026-11-15", "SNY-2025-04-18"}


def main():
    bad = []
    pages = sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html")))
    seen = set()
    for p in pages:
        slug = os.path.basename(os.path.dirname(p))
        m = SLUG.match(slug)
        if not m:
            continue
        seen.add(slug)
        day = m.group(2)
        if nyse_closed(day) and slug not in KNOWN:
            bad.append(f"{slug}: keyed to {day}, a day the US market was closed; use the first trading day on or "
                       "after the public news, and say the announcement day in key facts")
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        a, f = ANN.search(doc), FDA.search(doc)
        if a:
            gap = (dt.date.fromisoformat(day) - dt.date.fromisoformat(a.group(1))).days
            if gap < 0 and f and f.group(1) == day:
                continue
            if gap < 0 or gap > 4:
                bad.append(f"{slug}: Announced {a.group(1)} is {gap} day(s) from the page's day {day}")
    stale = sorted(KNOWN - {s for s in seen if nyse_closed(SLUG.match(s).group(2))})
    if stale:
        bad.append(f"KNOWN lists pages that no longer sit on a closed-market day; remove them: {stale}")
    v = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    if not any(r.get("source") == "/fda-decision/REGN-2025-04-20" and r.get("destination") == "/fda-decision/REGN-2025-04-21"
               for r in v.get("redirects", [])):
        bad.append("/fda-decision/REGN-2025-04-20 does not redirect to /fda-decision/REGN-2025-04-21")
    if bad:
        print(f"FAIL test_decision_pages_trading_days: {len(bad)} problem(s)")
        for b in bad[:40]:
            print("  " + b)
        return 1
    print(f"PASS test_decision_pages_trading_days: {len(seen)} decision pages on trading days or known; announced days consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
