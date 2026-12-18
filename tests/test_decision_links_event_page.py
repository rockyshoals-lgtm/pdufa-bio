# -*- coding: utf-8 -*-
"""A decision page links back to the PDUFA date page of the same application.

SEO thread 2026-12-08: decided /pdufa/ pages drop off the calendar and every date list, and 16 of them (GSK-bepirovirsen,
RHHBY-enspryng, SRRK-apitegromab, ...) had no internal link left but the HTML /sitemap, so Google left them
"Discovered - currently not indexed". link_decision_event_page.py puts an EVLINK line on each decision page that an
event page's decided banner (DECBAN) names. This asserts the render both ways:

  1. every event page with a DECBAN, its own canonical and no noindex is linked from the decision page its banner names;
  2. every EVLINK link lands on an existing event page whose banner names that same decision page.

Proven 2026-12-08: 0 -> removed the EVLINK line from /fda-decision/GSK-2026-10-20 -> 1 -> restored -> 0; and
0 -> pointed one EVLINK href at /pdufa/AZN-enhertu on the GSK page -> 1 -> restored -> 0.
"""
import glob
import io
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
BASE = "https://www.pdufa.bio"
DECBAN = re.compile(r'<!--DECBAN:BEGIN-->.*?href="/fda-decision/([A-Z.]{1,8}-\d{4}-\d{2}-\d{2})".*?<!--DECBAN:END-->',
                    re.S)
EVLINK = re.compile(r"<!--EVLINK:BEGIN-->(.*?)<!--EVLINK:END-->", re.S)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')
NOINDEX = re.compile(r'<meta[^>]+name="robots"[^>]+content="[^"]*noindex', re.I)


def _read(p):
    return io.open(p, encoding="utf-8", errors="replace").read()


def test_decision_links_event_page():
    banner_of = {}
    want = {}
    for p in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = _read(p)
        m = DECBAN.search(doc)
        if not m:
            continue
        path = "/pdufa/" + os.path.basename(os.path.dirname(p))
        banner_of[path] = m.group(1)
        c = CANON.search(doc)
        if c and c.group(1).rstrip("/") == BASE + path and not NOINDEX.search(doc[:20000]):
            want.setdefault(m.group(1), set()).add(path)
    assert want, "no decided event pages found -- the banner injector did not run or its marker changed"
    bad = []
    for slug, paths in sorted(want.items()):
        dp = os.path.join(SITE, "fda-decision", slug, "index.html")
        if not os.path.exists(dp):
            continue
        m = EVLINK.search(_read(dp))
        have = set(re.findall(r'href="(/pdufa/[^"]+)"', m.group(1))) if m else set()
        for path in sorted(paths - have):
            bad.append(f"/fda-decision/{slug} does not link its PDUFA date page {path}")
    for dp in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(dp))
        m = EVLINK.search(_read(dp))
        if not m:
            continue
        for path in re.findall(r'href="(/pdufa/[^"]+)"', m.group(1)):
            if banner_of.get(path) != slug:
                bad.append(f"/fda-decision/{slug} links {path}, whose banner names "
                           f"{banner_of.get(path) or 'no decision'}")
    assert not bad, f"{len(bad)} decision/event back-link problem(s):\n  " + "\n  ".join(bad[:20])


if __name__ == "__main__":
    test_decision_links_event_page()
    print("OK")
