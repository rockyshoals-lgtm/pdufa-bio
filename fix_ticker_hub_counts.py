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
with apply_1118d_stale_hub_rows.fix_counts. A hub left with no row loses the heading and says "no past FDA decision
on file". tests/test_ticker_hub_decision_count.py fails the rebuild if any hub's count and rows still differ.
Idempotent. Facts only, not investment advice.

    python fix_ticker_hub_counts.py [--dry-run]
"""
import argparse
import glob
import io
import os
import re

from apply_1118d_stale_hub_rows import fix_counts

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
ZERO_D = re.compile(r'(?:No past FDA decision on file|0 past FDA decisions)\.(?=")')       # description, og, twitter
ZERO_S = re.compile(r'(?:no past FDA decision on file|0 past FDA decisions)(?=</div>)')    # the summary line
ABOVE = re.compile(r', so the decision history above does not list (it|them)\.')


def counts(doc):
    """(heading count or None, summary count or None, decision rows the history section renders)."""
    h, s = HEAD.search(doc), SUB.search(doc)
    rows = 0
    if h:
        rest = doc[h.end():]
        e = END.search(rest)
        rows = len(ROW.findall(rest[:e.start()] if e else rest))
    return (int(h.group(1)) if h else None), (int(s.group(1)) if s else None), rows


def wrong(doc):
    h, s, rows = counts(doc)
    return (h is not None and h != rows) or (s is not None and s != rows)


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
        if not HEAD.search(new) and STUDY.search(new):
            new = ZERO_D.sub("No FDA decision page on file.", new)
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
