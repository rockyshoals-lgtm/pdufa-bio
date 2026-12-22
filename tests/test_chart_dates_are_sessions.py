# -*- coding: utf-8 -*-
"""Every date in a decision chart's caption is a trading session, and it is the session of the close it names.

2026-12-22: 289 captions counted weekdays instead of sessions, so 33 dated a close to a market holiday and most of the
rest were a few days late. Three checks: no caption date is a closed day; where the page's closes are the run-up cache's,
each date equals the session its offset stands for; and where a dated close is on file, the close on that date is the
one printed (within 2.5%, since some files are dividend-adjusted)."""
import datetime as dt
import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from apply_1222h_chart_session_dates import CAP, expected  # noqa: E402
from nyse_sessions import is_session  # noqa: E402

px = json.load(open(os.path.join(HERE, "_chart_pxcache.json"), encoding="utf-8"))
fail, n, closed_checked = [], 0, 0


def iso(s):
    return dt.datetime.strptime(s, "%m/%d/%y").date()


for p in sorted(glob.glob(os.path.join(HERE, "pdufa_site_src", "fda-decision", "*", "index.html"))):
    slug = os.path.basename(os.path.dirname(p))
    doc = open(p, encoding="utf-8").read()
    caps = {m.groups() for m in CAP.finditer(doc)}
    if not caps:
        continue
    n += 1
    if len(caps) > 1:
        fail.append(f"{slug}: the caption and the chart's name differ: {sorted(caps)}")
    start, _, hi, hd, lo, ld = sorted(caps)[0]
    for what, s in (("T-120", start), ("high", hd), ("low", ld)):
        if not is_session(iso(s)):
            fail.append(f"{slug}: the {what} date {s} is a day the market was closed")
    # the desktop chart and its phone copy each print the start date and both prices
    svgs = [s for s in re.findall(r"<svg\b.*?</svg>", doc, re.S) if re.search(r">\d+/\d+/\d\d</text>", s)]
    for s in svgs:
        got = re.findall(r">(\d+/\d+/\d\d)</text>", s)
        if got != [start]:
            fail.append(f"{slug}: a chart is labelled {got}, its caption starts {start}")
    e = expected(slug)
    if e and [start, hd, ld] == e[0] and e[0] != e[1]:
        fail.append(f"{slug}: dates count weekdays, not sessions ({e[0]} should be {e[1]})")
    closes = px.get(slug.rsplit("-", 3)[0]) or {}
    for what, v, s in (("high", hi, hd), ("low", lo, ld)):
        c = closes.get(iso(s).isoformat())
        if c:
            closed_checked += 1
            if abs(c / float(v) - 1) > 0.025:
                fail.append(f"{slug}: the {what} ${v} is dated {s}, when the close was ${c}")

if n < 300:
    fail.append(f"only {n} chart captions read (floor 300)")
if fail:
    print(f"FAIL: {len(fail)} chart date(s) are not the session of the close they name:")
    for f in fail[:20]:
        print("  ", f)
    sys.exit(1)
print(f"PASS: {n} decision charts, every date a trading session; {closed_checked} highs and lows match the dated close")
