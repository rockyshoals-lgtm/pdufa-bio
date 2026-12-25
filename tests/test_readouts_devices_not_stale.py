# -*- coding: utf-8 -*-
"""Guard (2026-12-15): /readouts carries no static "Upcoming readouts per month" chart and no intro line that calls
every date a ClinicalTrials.gov estimate; /devices lists no device milestone without an http(s) source or with a
window that has passed (Eastern date). fix_readouts_devices_stale.py enforces both; this fails if either returns.
Also checks the fixer is idempotent on the committed pages."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
import fix_readouts_devices_stale as fx  # noqa: E402
from site_dates import eastern_today  # noqa: E402

bad = []
r = open(fx.READOUTS, encoding="utf-8").read()
if 'aria-label="Upcoming readouts per month"' in r or "Upcoming readouts per month (dated estimates" in r:
    bad.append("/readouts still shows the static 'Upcoming readouts per month' chart")
if "Tap any row for the trial record" in r:
    bad.append("/readouts intro still says every date is a ClinicalTrials.gov estimate")
if fx.fix_readouts(r) != r:
    bad.append("/readouts: fix_readouts_devices_stale.py would still change the page")

d = open(fx.DEVICES, encoding="utf-8").read()
today = eastern_today()
if "Tap any row for the source" in d or "curated device seed" in d:
    bad.append("/devices still promises a source on every row")
if fx.DB not in d:
    bad.append("/devices has no DEVROWS block")
for label, row, href, when in fx.device_rows(d):
    if not re.match(r"https?://", href):
        bad.append(f"/devices row without a source: {label} {when}")
    elif fx.window_passed(when, today):
        bad.append(f"/devices row whose window has passed: {label} {when}")
if fx.fix_devices(d, today)[0] != d:
    bad.append("/devices: fix_readouts_devices_stale.py would still change the page")

# 2026-12-25: the rebuild runs strip_dashes.py (copy step) after the fixer; it must leave every drawn row exactly as
# drawn, or the fixer and the copy step disagree and this guard blocks the run. A range dash must also never become a
# colon inside a company's quoted words.
import collections  # noqa: E402
import strip_dashes  # noqa: E402
for _lab, row in fx.milestone_rows(today):
    plain = row.replace("&mdash;", strip_dashes.EM).replace("&ndash;", strip_dashes.EN)
    if strip_dashes.sweep(plain, collections.Counter()) != plain:
        bad.append(f"/devices milestone row the copy step would rewrite: {row[:160]}")

# The window rule itself.
import datetime as dt  # noqa: E402
t = dt.date(2026, 12, 15)
for lab, want in (("2026-07-21", True), ("H2 2026", False), ("Q2 2026", True), ("Q4 2026", False),
                  ("2026", False), ("2025", True), ("Q2 2027", False), ("November 2026", True),
                  ("2026-11", True), ("2026-12", False), ("Dec 2026 (est.)", False), ("Jun 2026", True),
                  ("1H 2026", True), ("2H 2026", False), ("Mid-2025", True), ("Mid-2027", False)):
    if fx.window_passed(lab, t) != want:
        bad.append(f"window_passed({lab!r}) should be {want}")

if bad:
    print("FAIL --", *bad, sep="\n  ")
    sys.exit(1)
print("OK -- /readouts has no stale chart; /devices lists only sourced, current milestones.")
