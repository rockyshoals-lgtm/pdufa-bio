# -*- coding: utf-8 -*-
"""2026-12-14 (OMW search pass): no upcoming /pdufa/ event page shows a clipped builder description.

Before fix_event_descriptions.py, 25 pages written before the Dec 11 event_desc fix ended on fragments such as
"Date, company and indication, each." or cut a word inside the indication ("red blood cell t)"). Every upcoming page
whose description has the builder's shape must equal what event_desc() writes from its row today.
"""
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from fix_event_descriptions import want_desc  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")


def _rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def test_upcoming_event_descriptions_whole():
    bad = []
    for r in _rows():
        u = str(r.get("url") or "")
        if r.get("type") != "PDUFA" or not u.startswith("/pdufa/") or r.get("st") not in ("Upcoming", "Guided") or (r.get("dp") or "day") != "day":
            continue
        p = os.path.join(SITE, u.strip("/"), "index.html")
        if not os.path.exists(p):
            continue
        m = re.search(r'<meta name="description" content="([^"]*)"', io.open(p, encoding="utf-8").read())
        if not m:
            continue
        cur = html.unescape(m.group(1))
        tk, want = want_desc(r)
        if cur.startswith((f"{tk}'s FDA PDUFA target is ", f"{tk} PDUFA date ")) and cur != want:
            bad.append(f"{u}: {cur!r}")
    assert not bad, "clipped event descriptions:\n" + "\n".join(bad)


def test_no_fragment_tails():
    bad = []
    for r in _rows():
        u = str(r.get("url") or "")
        if r.get("type") != "PDUFA" or not u.startswith("/pdufa/") or r.get("st") not in ("Upcoming", "Guided") or (r.get("dp") or "day") != "day":
            continue
        p = os.path.join(SITE, u.strip("/"), "index.html")
        if not os.path.exists(p):
            continue
        m = re.search(r'<meta name="description" content="([^"]*)"', io.open(p, encoding="utf-8").read())
        if m and re.search(r"(each|each linked|Date, company|and indication)\)?\.$", html.unescape(m.group(1))):
            bad.append(u)
    assert not bad, bad


if __name__ == "__main__":
    test_upcoming_event_descriptions_whole()
    test_no_fragment_tails()
    print("OK -- upcoming event page descriptions are whole")
