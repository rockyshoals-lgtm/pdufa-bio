# -*- coding: utf-8 -*-
"""apply_1222f_drop_stale_runup_blocks.py -- take the stale "Run-up so far, this catalyst" box off ticker hubs.

The price feed behind build_stock_runup.py stopped refreshing; every box quoted the 2026-11-09 close with an
"N of 120 sessions elapsed, M to go" count taken from that date, so hubs counted down to decisions already made
(CYTK, TEVA, VNDA, SMMT) or past due with no action (SVRA). build_stock_runup.py now draws the box only for an
undecided catalyst dated today or later with a close from the last 3 sessions. This removes the boxes already
published, in place, so nothing else on the hubs changes. A hub left with no decision history loses the whole
block, exactly as the builder would. Idempotent.
"""
import glob, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
BEGIN, END = "<!--STOCKRUNUP:BEGIN-->", "<!--STOCKRUNUP:END-->"
LIVE = re.compile(r'<div style="background:var\(--card\);border:1px solid var\(--line\);border-radius:12px;'
                  r'padding:14px 16px;margin:0 0 14px"><div style="[^"]*">Run-up so far, this catalyst</div>'
                  r'.*?the day before the decision was -?[0-9.]+%\.</div></div>', re.S)

n = emptied = 0
for p in sorted(glob.glob(os.path.join(HERE, "pdufa_site_src", "ticker", "*", "index.html"))):
    doc = open(p, encoding="utf-8").read()
    if BEGIN not in doc or "Run-up so far, this catalyst" not in doc:
        continue
    head, rest = doc.split(BEGIN, 1)
    block, tail = rest.split(END, 1)
    block, k = LIVE.subn("", block, count=1)
    assert k == 1, p
    if "<table" not in block:                       # nothing left but the heading and the method note
        doc = head + tail
        emptied += 1
    else:
        doc = head + BEGIN + block + END + tail
    assert "Run-up so far, this catalyst" not in doc, p
    open(p, "w", encoding="utf-8").write(doc)
    n += 1
print(f"stale run-up boxes removed: {n} hub(s), {emptied} with no history left lost the whole block")
