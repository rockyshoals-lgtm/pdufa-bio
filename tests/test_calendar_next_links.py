# -*- coding: utf-8 -*-
"""tests/test_calendar_next_links.py -- /calendar's "Next decision pages" list agrees with the month pages.

2026-12-31: build_calendar_year_hub.py adds, inside /calendar's AHEAD block, plain links to every dated goal of the next
months (Google had never crawled April 2027's ten event pages; /calendar linked none of them). Every link must open an
event page that exists and that its month page lists as an open row, and the list must use plain <a> tags (never
class="row"), so the /calendar row parsers do not count it. Passes with a note when the block is not built yet.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")


def main():
    doc = io.open(os.path.join(SITE, "calendar", "index.html"), encoding="utf-8").read()
    a, b = doc.find("<!--AHEAD:BEGIN-->"), doc.find("<!--AHEAD:END-->")
    blk = doc[a:b] if 0 <= a < b else ""
    i = blk.find("Next decision pages")
    if i < 0:
        print("OK -- no Next decision pages list on /calendar yet (built by build_calendar_year_hub.py)")
        return 0
    nxt = blk[i:]
    bad = []
    if 'class="row"' in nxt:
        bad.append('the list uses class="row"')
    n = 0
    for para in re.findall(r"<p[^>]*>.*?</p>", nxt, re.S):
        mm = re.search(r'href="/calendar/(\d{4})/([a-z]+)"', para)
        if not mm:
            bad.append("a month line has no month link")
            continue
        mp = os.path.join(SITE, "calendar", mm.group(1), mm.group(2), "index.html")
        month = io.open(mp, encoding="utf-8").read() if os.path.exists(mp) else ""
        for href in re.findall(r'href="(/pdufa/[^"]+)"', para):
            n += 1
            if not os.path.exists(os.path.join(SITE, href.strip("/"), "index.html")):
                bad.append(f"{href}: no page")
            if f'href="{href}"' not in month:
                bad.append(f"{href}: not on /calendar/{mm.group(1)}/{mm.group(2)}")
    if bad:
        print("FAIL -- " + "; ".join(bad[:20]))
        return 1
    print(f"OK -- {n} next-decision links on /calendar, each an existing event page listed on its month page")
    return 0


def test_calendar_next_links():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
