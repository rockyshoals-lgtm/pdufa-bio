# -*- coding: utf-8 -*-
"""CI guard: the Latest additions box (2026-12-24, build_changes_box.py).

Fails if the home page, /calendar or a /ticker hub that has a Follow strip lacks its one box; if a box carries more
lines than it should, a line without a valid added time (data-r, UTC), a line added in the future, or a link to a
page that does not exist or goes through a redirect; if a box differs from what build_changes_box.py would write from
today's records; if a line restates price, run-up or odds wording; if /lib/changes-box.js sends anything anywhere
but the GA4 event (fetch, XMLHttpRequest, sendBeacon, a cookie or an image beacon); if /privacy does not state the
browser storage; or if the ledger holds an entry that is not a UTC time.

    python tests/test_changes_box.py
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
import build_changes_box as C  # noqa: E402
import build_follow as F  # noqa: E402

SITE = C.SITE
BAD = re.compile(r"run-up|runup|probabilit|\bodds\b|implied vol|share price|stock price|\$\d|\bcash\b", re.I)
ZT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def boxes(doc):
    return C.STRIP.findall(doc)


def main():
    fails = []
    now = dt.datetime.now(C.UTC) + dt.timedelta(minutes=10)
    redir = F.redirects()
    pages = [(os.path.join(SITE, "index.html"), C.N_MAIN), (os.path.join(SITE, "calendar", "index.html"), C.N_MAIN)]
    for p in sorted(glob.glob(os.path.join(SITE, "ticker", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if F.B in doc:
            pages.append((p, C.N_HUB))
    want = {}
    try:
        today = dt.datetime.now(C.UTC).astimezone(C.ET).date()
        items = C.stamp(C.collect(today), dt.datetime.now(C.UTC).replace(microsecond=0), dry=True)
        want = {C.N_MAIN: C.box(items, C.N_MAIN, today), C.N_HUB: C.box(items, C.N_HUB, today)}
    except Exception as e:  # noqa: BLE001
        fails.append(f"build_changes_box.py could not collect today's items: {e}")
    for p, n in pages:
        name = os.path.relpath(p, SITE)
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        found = boxes(doc)
        if len(found) != 1:
            fails.append(f"{name}: {len(found)} Latest additions boxes (want 1)")
            continue
        blk = found[0]
        lis = re.findall(r'<li data-r="([^"]*)">(.*?)</li>', blk, re.S)
        if not 1 <= len(lis) <= n:
            fails.append(f"{name}: {len(lis)} lines (want 1 to {n})")
        for r, body in lis:
            if not ZT.match(r):
                fails.append(f"{name}: line added time {r!r} is not a UTC time")
            elif dt.datetime.fromisoformat(r.replace("Z", "+00:00")) > now:
                fails.append(f"{name}: line added in the future ({r})")
            if BAD.search(re.sub(r"<[^>]+>", " ", body)):
                fails.append(f"{name}: price or odds wording in {body[:80]!r}")
        for h in re.findall(r'href="([^"]+)"', blk):
            u = h.split("#")[0]
            if u in redir:
                fails.append(f"{name}: link {h} goes through a redirect")
            elif u != "/feed" and not F.page_exists(u):
                fails.append(f"{name}: link {h} has no page")
        if want and blk != want.get(n) and STAMPLESS(blk) != STAMPLESS(want.get(n, "")):
            fails.append(f"{name}: box differs from what build_changes_box.py writes from today's records")
    js = io.open(os.path.join(SITE, "lib", "changes-box.js"), encoding="utf-8").read()
    for pat in (r"\bfetch\s*\(", r"XMLHttpRequest", r"sendBeacon", r"document\.cookie", r"new\s+Image"):
        if re.search(pat, js):
            fails.append(f"lib/changes-box.js uses {pat}: the box must send nothing but the GA4 event")
    priv = io.open(os.path.join(SITE, "privacy", "index.html"), encoding="utf-8", errors="replace").read()
    if "pb_lv" not in priv:
        fails.append("/privacy does not state the Latest additions box's browser storage (pb_lv)")
    if os.path.exists(C.SEEN):
        for k, v in json.load(io.open(C.SEEN, encoding="utf-8")).items():
            if not ZT.match(str(v)):
                fails.append(f"_changes_box_seen.json: {k} has {v!r}, not a UTC time")
    for f in fails[:40]:
        print("FAIL", f)
    if fails:
        print(f"Latest additions box: FAIL ({len(fails)})")
        return 1
    print(f"Latest additions box: OK ({len(pages)} pages)")
    return 0


def STAMPLESS(s):  # noqa: N802
    """The box less its as-of date and the times of items first seen this run (the guard runs after the build)."""
    s = re.sub(r"as of [A-Z][a-z]{2} \d{1,2}, \d{4} \(Eastern\)", "", s or "")
    return s


if __name__ == "__main__":
    sys.exit(main())
