# -*- coding: utf-8 -*-
"""CI guard: /conferences/abstract-dates lists exactly the organiser key dates still ahead, and nothing else.

WHY (2026-11-29): the page (build_abstract_dates.py) pulls every meeting's organiser calendar from conferences.json
into one dated list, for searches across meetings ("abstract deadlines 2027"). A list like this goes wrong quietly:
a passed deadline left showing as upcoming, a row dropped, a row pointing at the wrong organiser. So this holds:

  1. the page was built today or yesterday (Eastern), and says so in its lede (data-asof);
  2. its rows are exactly the rows conferences.json gives for that day, group by group in date order, each in the organiser's
     words (no row missing, none extra, no passed date);
  3. every row links an existing /conference page and an organiser page on that meeting's own host;
  4. the FAQPage JSON-LD says what the visible FAQ says, and the release answer starts with the first release row;
  5. the /conferences hub and every meeting page with key dates link the page.

Plants (each must FAIL): PLANT=drop (one row removed), PLANT=stale (the page dated 60 days back).

    python tests/test_abstract_dates_page.py
"""
import datetime as dt
import html
import io
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
import build_abstract_dates as AD  # noqa: E402
from site_dates import eastern_today  # noqa: E402

PAGE = os.path.join(SITE, "conferences", "abstract-dates", "index.html")
ROW = re.compile(r'<div class="ad" data-kind="([a-z_]+)" data-first="(\d{4}-\d\d-\d\d)".*?<span[^>]*>(.*?)</span>.*?'
                 r'<a href="/conference/([^"]+)"[^>]*>(.*?)</a> &middot; (.*?)</div>.*?<a href="([^"]+)" rel="nofollow',
                 re.S)


def host(u):
    h = urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def test_abstract_dates_page():
    plant = os.environ.get("PLANT", "")
    assert os.path.exists(PAGE), "/conferences/abstract-dates is missing; run build_abstract_dates.py"
    doc = io.open(PAGE, encoding="utf-8", errors="replace").read()
    confs = json.load(io.open(os.path.join(HERE, "conferences.json"), encoding="utf-8"))["conferences"]
    if plant == "drop":
        doc = re.sub(r'<div class="ad" .*?</div></div>', "", doc, count=1, flags=re.S)
    if plant == "stale":
        doc = re.sub(r'data-asof="[^"]+"', 'data-asof="'
                     + (eastern_today() - dt.timedelta(days=60)).isoformat() + '"', doc, count=1)
    bad = []

    m = re.search(r'data-asof="(\d{4}-\d\d-\d\d)"', doc)
    asof = dt.date.fromisoformat(m.group(1)) if m else None
    today = eastern_today()
    if not asof or not (today - dt.timedelta(days=1) <= asof <= today):
        bad.append(f"page dated {asof}, not today or yesterday ({today}): a passed date may be showing as upcoming")
        asof = asof or today
    if f'href="{AD.PAGE_URL}"' not in doc:
        bad.append("canonical is not the page's own URL")

    allrows = AD.rows(confs, asof)                       # the page shows them by group, each group in date order
    want = [r for _k, _h, kinds in AD.GROUPS for r in allrows if r["kind"] in kinds]
    got = ROW.findall(doc)
    by_code = {c["code"]: c for c in sorted(confs, key=lambda c: c["start"]) if c.get("key_dates")}
    if len(got) != len(want):
        bad.append(f"{len(got)} rows on the page, {len(want)} in conferences.json for {asof}")
    for i, (w, g) in enumerate(zip(want, got)):
        kind, first, when, sl, tg, what, src = g
        if (kind, first, html.unescape(when), html.unescape(tg), html.unescape(what)) != \
                (w["kind"], w["first"].isoformat(), w["when"], AD.tag(w), w["what"]):
            bad.append(f"row {i + 1}: page {(kind, first, when, tg)} vs data {(w['kind'], w['first'], w['when'], AD.tag(w))}")
            break
        if not os.path.exists(os.path.join(SITE, "conference", sl, "index.html")):
            bad.append(f"row {i + 1}: links /conference/{sl}, which does not exist")
        c = by_code.get(w["code"])
        # 2026-12-27: organiser_hosts names a second organiser-owned host the key dates were read on (DDW: ddw.org,
        # with the row's organiser link on AASLD's DDW 2027 page); tests/test_conference_key_dates.py checks its shape.
        hosts = ({host(c.get("source") or "")} | {host("https://" + h) for h in (c.get("organiser_hosts") or [])
                                                  if isinstance(h, str)}) if c else set()
        if not c or host(html.unescape(src)) not in hosts:
            bad.append(f"row {i + 1}: organiser link {src} is not on {w['code']}'s own host")
        if w["last"] < asof:
            bad.append(f"row {i + 1}: {w['when']} has passed")

    ld = next((json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S)
               if '"FAQPage"' in x), None)
    if not ld:
        bad.append("no FAQPage JSON-LD")
    else:
        vis = html.unescape(doc)
        for q in ld["mainEntity"]:
            if q["name"] not in vis or q["acceptedAnswer"]["text"] not in vis:
                bad.append(f"FAQ JSON-LD {q['name']!r} does not match the visible FAQ")
        rel = next((w for w in want if w["kind"] in ("release", "lba_release")), None)
        qrel = next((q for q in ld["mainEntity"] if "next medical conference abstract release" in q["name"]), None)
        if rel and (not qrel or not qrel["acceptedAnswer"]["text"].startswith(rel["when"])):
            bad.append(f"release FAQ does not start with the next release ({rel['when']})")

    hub = io.open(os.path.join(SITE, "conferences", "index.html"), encoding="utf-8", errors="replace").read()
    if 'href="/conferences/abstract-dates"' not in hub:
        bad.append("/conferences does not link /conferences/abstract-dates")
    # a code's page shows its next edition (build_conference_pages.py); once the edition with key dates has ended and
    # a later one without them is up (ESMO Asia, 2026-12-07), the page has no abstract dates to link to
    today = eastern_today().isoformat()
    nxt = {}
    for c in sorted(confs, key=lambda c: c["start"]):
        if c["end"] >= today and c["code"] not in nxt:
            nxt[c["code"]] = c
    for code, c in by_code.items():
        p = os.path.join(SITE, "conference", AD.slug(code), "index.html")
        if nxt.get(code, c) is not c:
            continue
        if c.get("key_dates_source") and os.path.exists(p) and \
                'href="/conferences/abstract-dates"' not in io.open(p, encoding="utf-8", errors="replace").read():
            bad.append(f"/conference/{AD.slug(code)} does not link /conferences/abstract-dates")
    assert not bad, "abstract dates page:\n  " + "\n  ".join(bad)


if __name__ == "__main__":
    test_abstract_dates_page()
    print("OK")
