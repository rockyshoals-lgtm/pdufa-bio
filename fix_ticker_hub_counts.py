# -*- coding: utf-8 -*-
"""fix_ticker_hub_counts.py -- a /ticker hub's decision count must equal the decision rows it shows.

2026-11-30. The 2026-11-26 retirement of 76 held decision pages (7044ef63: 69 that recorded no FDA action, 7 filed
under the wrong company) took their rows off the /ticker hubs but left the counts. 29 hubs still said "1 past FDA
decision" (GLPG, GLSI, PHIO, RNAZ: 2) over an "FDA decision history (1)" heading with no row under it, and the meta
description added "Source document and measured run-up on every one." /ticker/IONI, I-ON Digital Corp., still
claimed a past FDA decision though the one it had was Ionis's Dawnzera approval (NDA 219407), now on IONS. No builder
rewrites those hubs (build_ticker_hubs.py builds only tickers with a current catalyst, decision or readout), so the
2026-11-18 repair (apply_1118d_stale_hub_rows.py) did not reach them: it ran once, for six named slugs.

This runs on every rebuild, after the last writer of a hub's body and before fix_meta_lengths.py (which builds the
description from the hub's own summary line). It touches only a hub whose heading or summary count differs from the
/fda-decision rows the hub renders, and corrects the heading, the summary line, the description and the JSON-LD count
(the same corrections apply_1118d_stale_hub_rows.fix_counts makes, counted over the history section only). A hub left
with no row loses the heading and says "no past FDA decision on file", or "no FDA decision page on file" where its
run-up table lists decisions from the study's 2020 to 2024 research set. tests/test_ticker_hub_decision_count.py fails the rebuild if any hub's count and rows still differ.
Idempotent. Facts only, not investment advice.

    python fix_ticker_hub_counts.py [--dry-run]
"""
import argparse
import glob
import io
import os
import re

import json

from apply_1118d_stale_hub_rows import HIST, PAST, DESC

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
HEAD = re.compile(r'<h2>FDA decision history \((\d+)\)</h2>')
SUB = re.compile(r'<div class="sub">[^<]*?(\d+) past FDA decisions?</div>')
ROW = re.compile(r'<a class="row" href="/fda-decision/[^"]+"')
END = re.compile(r'<h2|<a class="cta"|<!--TICKERFAQ:BEGIN-->')
# GLPG, PRTC and VALN have no decision page but one decision in the run-up study's 2020 to 2024 research set, which
# the page's run-up table shows: "no past FDA decision on file" would contradict that table, so a hub with such a
# table says it has no decision page, and the table's note no longer points at a history section that is not there.
STUDY = re.compile(r'FDA decisions in the run-up study \(n=[1-9]')
# Sarepta and 33 other hubs built with no decision page say "0 past FDA decisions" over a run-up table of real ones
ZERO_D = re.compile(r'(?:No past FDA decision on file|0 past FDA decisions)\.'
                    r'(?=(?: Source document and measured run-up on every one\.)?")')      # description, og, twitter
ZERO_S = re.compile(r'(?:no past FDA decision on file|0 past FDA decisions)(?=</div>)')    # the summary line
ABOVE = re.compile(r', so the decision history above does not list (it|them)\.')


LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
DCOUNT = re.compile(r'(\d+) past FDA decisions?\.(?=(?: Source document and measured run-up on every one\.)?")')


def rows_of(doc):
    """The /fda-decision rows the history section renders (0 without a heading)."""
    h = HEAD.search(doc)
    if not h:
        return 0
    rest = doc[h.end():]
    e = END.search(rest)
    return len(ROW.findall(rest[:e.start()] if e else rest))


def counts(doc):
    """(heading count or None, summary count or None, decision rows the history section renders)."""
    h, s = HEAD.search(doc), SUB.search(doc)
    return (int(h.group(1)) if h else None), (int(s.group(1)) if s else None), rows_of(doc)


def ld_lists(doc):
    """(numberOfItems, length of itemListElement) of every JSON-LD ItemList; unreadable JSON counts as a fault."""
    out = []
    for m in LD.finditer(doc):
        try:
            j = json.loads(m.group(2))
        except Exception:  # noqa: BLE001
            out.append((None, -1))
            continue
        for node in j.get("@graph", []) if isinstance(j, dict) else []:
            if isinstance(node, dict) and node.get("@type") == "ItemList":
                out.append((node.get("numberOfItems"), len(node.get("itemListElement") or [])))
    return out


def wrong(doc):
    """True when any count the hub states (heading, summary, meta/og/twitter descriptions, JSON-LD) disagrees with the
    rows it renders."""
    h, s, rows = counts(doc)
    return ((h is not None and h != rows) or (s is not None and s != rows)
            or any(int(n) != rows for n in DCOUNT.findall(doc))
            or any(n != k for n, k in ld_lists(doc)))


def fix_counts(doc):
    """apply_1118d_stale_hub_rows.fix_counts, with the rows counted over the history section only."""
    rows = rows_of(doc)
    doc = HIST.sub(f'<h2>FDA decision history ({rows})</h2>' if rows else '', doc, 1)
    doc = PAST.sub(f'{rows} past FDA decision{"s" if rows != 1 else ""}' if rows else 'no past FDA decision on file',
                   doc, 1)
    doc = DESC.sub(lambda m: (f'{rows} past FDA decision{"s" if rows != 1 else ""}.' + (m.group(2) or "")) if rows
                   else 'No past FDA decision on file.', doc)

    def ld(m):
        try:
            j = json.loads(m.group(2))
        except Exception:  # noqa: BLE001
            return m.group(0)
        changed = False
        for node in j.get("@graph", []) if isinstance(j, dict) else []:
            if isinstance(node, dict) and node.get("@type") == "ItemList":
                n = len(node.get("itemListElement") or [])
                if node.get("numberOfItems") != n:
                    node["numberOfItems"] = n
                    changed = True
        return m.group(1) + json.dumps(j) + m.group(3) if changed else m.group(0)
    return LD.sub(ld, doc)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--site", default=SITE)
    a = ap.parse_args(argv)
    changed = []
    for p in sorted(glob.glob(os.path.join(a.site, "ticker", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        new = fix_counts(doc) if wrong(doc) else doc
        # every hub, not only a miscounted one: build_stock_runup.py rewrites the table note on each rebuild
        if not HEAD.search(new) and STUDY.search(new) and 'Linked dates have a page' not in new:
            new = ZERO_D.sub("No FDA decision page on file.", new)      # a following "every one" sentence is kept
            new = ZERO_S.sub("no FDA decision page on file", new)
            new = ABOVE.sub(lambda m: ", so " + ("it has" if m.group(1) == "it" else "they have")
                            + " no decision page here.", new)
        if new != doc:
            changed.append(os.path.basename(os.path.dirname(p)))
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8", newline="").write(new)
    print(f"ticker hub counts: {len(changed)} hub(s) {'would be ' if a.dry_run else ''}corrected"
          f"{': ' + ' '.join(changed) if changed else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
