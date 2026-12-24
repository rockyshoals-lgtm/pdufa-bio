# -*- coding: utf-8 -*-
"""CI guard: a ticker hub's decision history names the day the decision page says was announced (OMW 2026-12-24).

A decision page's slug is the first US trading day on or after the news; its "Announced" key fact keeps the release's
own day. /ticker/GSK listed Penmenvy as "Feb 14, 2025 (announced Feb 18, 2025)" for GSK's Saturday Feb 15 release, and
moving pages to their first trading day (PRs 821, 841) would have done the same on five more hubs.

Fails when a hub row linking /fda-decision/{key} carries "(announced <day>)" or "(announced; no public FDA record of the
day)" next to a day other than the decision page's Announced day, or omits "(announced <day>)" where the FDA's day and
the announcement differ.

    python tests/test_ticker_history_announced.py
"""
import datetime
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from announced_day import announced_iso  # noqa: E402

ROW = re.compile(r'href="/fda-decision/([A-Z]{1,6}-\d{4}-\d{2}-\d{2})"[^>]*>(?:(?!</a>).)*?'
                 r'([A-Z][a-z]{2} \d{1,2}, \d{4}) <small[^>]*>\(announced([^)]*)\)</small>', re.S)


def iso(s):
    return datetime.datetime.strptime(s.strip(), "%b %d, %Y").date().isoformat()


def main():
    fails, n = [], 0
    for p in sorted(glob.glob(os.path.join(SITE, "ticker", "*", "index.html"))):
        tk = os.path.basename(os.path.dirname(p))
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        for key, shown, tail in ROW.findall(doc):
            dp = os.path.join(SITE, "fda-decision", key, "index.html")
            if not os.path.exists(dp):
                continue
            ann = announced_iso(io.open(dp, encoding="utf-8", errors="replace").read(), key[-10:])
            n += 1
            tail = tail.strip()
            if tail.startswith(";"):          # "(announced; no public FDA record of the day)": the shown day is it
                if iso(shown) != ann:
                    fails.append(f"/ticker/{tk}: {key} shown as announced {shown}; its page says {ann}")
            elif tail and iso(tail) != ann:
                fails.append(f"/ticker/{tk}: {key} says (announced {tail}); its page says {ann}")
    if fails:
        print(f"FAIL -- {len(fails)} hub decision row(s) name an announcement day their decision page does not:")
        for f in fails[:40]:
            print("  " + f)
        return 1
    print(f"OK -- {n} hub decision rows name the announcement day their decision page gives.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
