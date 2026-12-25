# -*- coding: utf-8 -*-
"""inject_same_day_decisions.py -- the "Also decided this day" block on a decision page that carries a second decision.

2026-12-25 (OMW; pattern agreed with the upkeep red team). The archive is keyed one decision per ticker-day: every
/fda-decision/{TICKER}-{DAY} page, the run-up study and the arch join in build_drug_pages.py read that key. When one
company announces two FDA decisions on the same day (AbbVie, May 27, 2026: LINZESS's supplement and DECNUPAZ's first
approval), the second decision lives on the first one's page instead of under a suffixed key that 60-odd slug parsers
would miss: one share-price move per ticker-day is also all the price data can honestly show.

The second decision is an entry in _same_day_decisions.json, NOT a dataset row: some 31 scripts resolve "the row this
decision page stands for" by url or by (ticker, day), and a dataset row would hand them its facts for the page's own
decision (upkeep red team, 2026-12-25: link_fda_label_record put DECNUPAZ's BLA on the LINZESS page). Each entry gives
  page      the decision page that holds it ("ABBV-2026-05-27")
  anchor    the block's id on that page ("also-decnupaz"); /drug pages link to it
and the facts the block states: brand, inn, indication, app_number, fda_action_date, letter (the FDA's letter),
announcement / announcement_url / announcement_dateline. Readers: this script, build_drug_pages.py (the drug's own page),
build_fda_letters_hub.py (one row per FDA action) and the approvals ledger.

The block sits between <!--SAMEDAY:BEGIN--> and <!--SAMEDAY:END-->, just above the page's legal footer, and is
rewritten whole on every run, so it is idempotent. tests/test_same_day_decisions.py fails when a row names a page that
lacks its block, or the block lacks its anchor, brand or letter.

    python inject_same_day_decisions.py [--dry-run]
Facts only; not investment advice.
"""
import argparse
import datetime as dt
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
SITE = os.path.join(HERE, "pdufa_site_src")
B, E = "<!--SAMEDAY:BEGIN-->", "<!--SAMEDAY:END-->"
A = 'rel="noopener" style="color:#e3ba5e"'


def entries():
    p = os.path.join(HERE, "_same_day_decisions.json")
    return json.load(io.open(p, encoding="utf-8")).get("entries", []) if os.path.exists(p) else []


def pretty(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def esc(s):
    return html.escape(str(s or ""), quote=True)




def block(rs, company):
    parts = []
    for d in rs:
        oc = "approved" if d.get("oc") == "Approved" else "issued a Complete Response Letter for"
        prod = f"{esc(d.get('brand'))} ({esc(d.get('inn'))})" if d.get("inn") else esc(d.get("brand"))
        s = (f'<div id="{esc(d["anchor"])}" style="margin:0 0 10px">'
             f'<p style="margin:0;font-size:14px;line-height:1.6">The FDA also {oc} {prod} on '
             f'{pretty(d["fda_action_date"])}, {esc(d.get("app_number"))} (<a href="{esc(d["letter"])}" {A}>'
             f'FDA letter</a>), for {esc(d.get("indication"))}.')
        if d.get("announcement_url"):
            s += (f' {esc(d.get("announcement_dateline") or d.get("announcement"))} '
                  f'(<a href="{esc(d["announcement_url"])}" {A}>{esc(d.get("announcement"))}</a>).')
        if d.get("goal_unsourced"):
            s += " The company stated no PDUFA goal date for it, so no early or late margin is given."
        s += "</p></div>"
        parts.append(s)
    n = len(rs)
    note = (f'<p class="sub" style="font-size:13px;margin:6px 0 0">{esc(company)}\'s share move that day is shown once, '
            f'above; one day\'s move cannot be split between the {"two" if n == 1 else n + 1} decisions, so the run-up '
            f'study keeps one row for this day.</p>')
    return (B + '<section class="sameday" style="max-width:820px;margin:24px auto 0">'
            '<h2 style="font-size:17px;margin:0 0 6px">Also decided this day</h2>' + "".join(parts) + note
            + "</section>" + E)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    by = {}
    for e in entries():
        by.setdefault(e["page"], []).append(e)
    n = 0
    for slug, rs in sorted(by.items()):
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        if not os.path.exists(p):
            print(f"  WARNING: {slug}: page missing; {len(rs)} same-day row(s) not shown")
            continue
        doc = io.open(p, encoding="utf-8").read()
        blk = block(sorted(rs, key=lambda e: e["id"]), rs[0].get("company") or rs[0]["t"])
        if B in doc:
            new = re.sub(re.escape(B) + r".*?" + re.escape(E), lambda m: blk, doc, count=1, flags=re.S)
        else:
            k = doc.find('<div class="legal">')
            if k < 0:
                print(f"  WARNING: {slug}: no legal footer to place the block above")
                continue
            new = doc[:k] + blk + doc[k:]
        if new != doc:
            n += 1
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
        print(f"  {slug}: {len(rs)} same-day decision(s) {'written' if new != doc else 'already current'}")
    print(f"same-day blocks: {n} page(s) changed")


if __name__ == "__main__":
    main()
