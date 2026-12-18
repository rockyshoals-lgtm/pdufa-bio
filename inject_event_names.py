# -*- coding: utf-8 -*-
"""inject_event_names.py -- 2026-12-13 (OMW, outside audit): per-event PDUFA pages are write-once, so a fact added
to a row after its page was written never reached the page. Two sourced, optional row fields now do:

  _d.other_names  the drug's other names from the company's own releases (Camurus CAM2029: Oclaiz in its US NDA
                  release, Oczyesa in the EU and UK), so a search on a trade name finds the page
  _d.latest_data  one sourced line on the newest company-released data (Kite anito-cel at ASH 2026)

Both render as Key facts rows inside <!--names-v1--> markers, rewritten every run, removed when the field is gone
(while the row still points at its /pdufa/ page; after a decision the dated text stays as written).
Pages are found from the row's own url (/pdufa/<slug>). Facts only, not investment advice.

    python inject_event_names.py [--dry-run]
"""
import argparse
import html
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
OPEN, CLOSE = "<!--names-v1-->", "<!--/names-v1-->"
ANCHOR = '<h2>Key facts</h2><div class="card">'


def block(d):
    rows = [("Other names", d.get("other_names")), ("Latest company data", d.get("latest_data"))]
    inner = "".join(f'<div class="kv"><span>{html.escape(k)}</span><b>{html.escape(str(v))}</b></div>'
                    for k, v in rows if v)
    return OPEN + inner + CLOSE if inner else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    want = {}
    for r in rows:
        u = str(r.get("url") or "")
        if r.get("type") != "PDUFA" or not u.startswith("/pdufa/"):
            continue
        want.setdefault(u.strip("/").split("/", 1)[1], "")
        b = block(r.get("_d") or {})
        if b:
            want[u.strip("/").split("/", 1)[1]] = b
    n = 0
    for slug, b in sorted(want.items()):
        p = os.path.join(SITE, "pdufa", slug, "index.html")
        if not os.path.exists(p):
            continue
        body = io.open(p, encoding="utf-8").read()
        new = re.sub(re.escape(OPEN) + ".*?" + re.escape(CLOSE), "", body, flags=re.S)
        if b:
            if ANCHOR not in new:
                print(f"  /pdufa/{slug}: no Key facts card, skipped")
                continue
            new = new.replace(ANCHOR, ANCHOR + b, 1)
        if new != body:
            n += 1
            print(f"  /pdufa/{slug}: {'updated' if b else 'block removed'}")
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"{'--dry-run: ' if a.dry_run else ''}{n} event page(s) changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
