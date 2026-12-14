# -*- coding: utf-8 -*-
"""fix_event_descriptions.py -- 2026-12-14 (OMW, search pass): repair clipped meta descriptions on upcoming
/pdufa/ event pages.

build_pdufa_event_pages.py is write-once, and its Dec 11 event_desc() fix only reached pages written after that day.
Older upcoming pages still carry the old cut, which shows in Bing and Google results and in AI answers as a broken
sentence, e.g. /pdufa/HNSBF-imlifidase "... (Highly sensitized patients awaiting kidney transplantation). Date,
company and indication, each." and /pdufa/BMY-reblozyl-mf "(... receiving red blood cell t)".

For every upcoming PDUFA row whose page still has one of the builder's own description shapes ("TK's FDA PDUFA target is
..." or "TK PDUFA date ..."), this rewrites the description (and the og: and twitter: copies that carry the same text) with the builder's
current event_desc() from the same row fields. A hand-written or decided-page description has another shape and is
never touched. Day-precision rows only: when_text() prints a quarter as its last month
("June 2027" for Q2), which would claim more than the source. Nothing new is asserted: ticker, date, drug and indication come from the row, as before.
Idempotent.

    python fix_event_descriptions.py [--dry-run]
"""
import argparse
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_pdufa_event_pages import event_desc, when_text  # noqa: E402
from build_drug_pages import clean_name  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
TAGS = (r'<meta name="description" content="', r'<meta property="og:description" content="',
        r'<meta name="twitter:description" content="')


def want_desc(r):
    tk = str(r.get("t", "")).upper()
    drug = clean_name(r.get("name")) or str(r.get("name", "")).strip()
    ind = (r.get("_d") or {}).get("indication") or ""
    human, _ = when_text(str(r.get("d", "")), str(r.get("dp") or "day"))
    return tk, event_desc(tk, human, drug.split("(")[0].strip(), ind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    n = 0
    for r in rows:
        u = str(r.get("url") or "")
        if r.get("type") != "PDUFA" or not u.startswith("/pdufa/") or r.get("st") not in ("Upcoming", "Guided") or (r.get("dp") or "day") != "day":
            continue
        slug = u.strip("/").split("/", 1)[1]
        p = os.path.join(SITE, "pdufa", slug, "index.html")
        if not os.path.exists(p):
            continue
        tk, new_d = want_desc(r)
        body = io.open(p, encoding="utf-8").read()
        m = re.search(re.escape(TAGS[0]) + r'([^"]*)"', body)
        if not m:
            continue
        old = html.unescape(m.group(1))
        # only the builder's own shape; anything else was written by hand or by a later pass
        if not old.startswith((f"{tk}'s FDA PDUFA target is ", f"{tk} PDUFA date ")) or old == new_d:
            continue
        old_e, new_e = m.group(1), html.escape(new_d, quote=True)
        out = body
        for t in TAGS:
            out = out.replace(t + old_e + '"', t + new_e + '"')
        if out != body:
            n += 1
            print(f"  /pdufa/{slug}:\n    was: {old}\n    now: {new_d}")
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8", newline="").write(out)
    print(f"{'--dry-run: ' if a.dry_run else ''}{n} event page description(s) repaired")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
