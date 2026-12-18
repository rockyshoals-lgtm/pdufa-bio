# -*- coding: utf-8 -*-
"""CI guard for the weekly accuracy sweep (recheck_upcoming_dates.py --sweep, 2026-12-18).

  1. The sweep picks open PDUFA goals and guided readouts due in 31-400 days that were not checked in the last
     6 days; the daily run keeps 0-30 days. Decided rows and rows checked this week are left alone.
  2. It runs at most once every 6 days, and on the builds in between it lists again, with its marker, every row
     it left for a person that is still open, at the same date, and not re-read since.
  3. A row it held drops off the list once it is re-read (a newer ledger entry) or its date or status changes.
  4. Every run, gated or not, ends with the "confirmed automatically" tally the workflow looks for.

    python tests/test_weekly_sweep.py
"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import recheck_upcoming_dates as R  # noqa: E402

TODAY = dt.date(2026, 12, 18)
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)


def row(i, days, typ="PDUFA", st="Upcoming", t="AAA"):
    return {"id": i, "t": t, "type": typ, "st": st, "d": (TODAY + dt.timedelta(days=days)).isoformat(), "_d": {}}


ROWS = [
    row("near", 10), row("edge30", 30), row("edge31", 31), row("mid", 120), row("far", 400), row("beyond", 401),
    row("decided", 90, st="Decided"), row("readout", 200, typ="Readout", st="Guided"),
    row("readout_rep", 200, typ="Readout", st="Reported"), row("fresh", 90), row("stale", 90), row("never", 95),
]
LEDGER = {
    "fresh": {"checked": (TODAY - dt.timedelta(days=3)).isoformat()},
    "stale": {"checked": (TODAY - dt.timedelta(days=40)).isoformat()},
    "mid": {"checked": (TODAY - dt.timedelta(days=10)).isoformat()},
}

# 1. selection
daily = {r["id"] for r in R.due_rows(ROWS, LEDGER, TODAY)}
sweep = R.due_rows(ROWS, LEDGER, TODAY, window=R.SWEEP_WINDOW, min_days=R.WINDOW_DAYS + 1)
ids = {r["id"] for r in sweep}
check(daily == {"near", "edge30"}, f"daily window changed: {sorted(daily)}")
check(ids == {"edge31", "mid", "far", "readout", "stale", "never"}, f"sweep picked {sorted(ids)}")
check(not ids & daily, "a row is in both the daily run and the sweep")
sweep.sort(key=lambda r: ((LEDGER.get(r["id"]) or {}).get("checked") or "", r["d"], r["id"]))
order = [r["id"] for r in sweep]
check(order.index("stale") < order.index("mid"), f"least recently checked is not first: {order}")
check(all(order.index(x) < order.index("stale") for x in ("edge31", "never", "far", "readout")),
      f"never-checked rows are not read first: {order}")

# 2-3. held rows
held = [{"id": "mid", "t": "AAA", "d": ROWS[3]["d"], "why": "a newer filing names this drug"},
        {"id": "stale", "t": "AAA", "d": "2027-01-01", "why": "date since changed"},
        {"id": "decided", "t": "AAA", "d": ROWS[6]["d"], "why": "since decided"},
        {"id": "readout", "t": "AAA", "d": ROWS[7]["d"], "why": "source unreadable"},
        {"id": "gone", "t": "AAA", "d": "2027-03-01", "why": "row removed"}]
led2 = dict(LEDGER, readout={"checked": "2026-12-16"})
still = [h["id"] for h in R.held_still_open(held, ROWS, led2, "2026-12-15")]
check(still == ["mid"], f"held rows still listed: {still} (want only the unchanged, un-reread one)")
still = [h["id"] for h in R.held_still_open(held, ROWS, LEDGER, "2026-12-15")]
check(still == ["mid", "readout"], f"held rows without a re-read: {still}")


# 2 and 4: the gate, end to end on a copy (no network: a gated run reads nothing)
def run(args, ledger):
    d = tempfile.mkdtemp()
    ds, lp = os.path.join(d, "data.js"), os.path.join(d, "checks.json")
    io.open(ds, "w", encoding="utf-8").write("const D = " + json.dumps(ROWS) + ";\n")
    io.open(lp, "w", encoding="utf-8").write(json.dumps(ledger))
    old = (R.DATASET, R.LEDGER, sys.argv)
    R.DATASET, R.LEDGER, sys.argv = ds, lp, ["recheck_upcoming_dates.py"] + args
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = R.main()
    finally:
        R.DATASET, R.LEDGER, sys.argv = old
    return rc, out.getvalue(), json.load(io.open(lp, encoding="utf-8"))


gated = {"checks": dict(LEDGER), "sweep": {"last": "2026-12-15", "held": held}}
rc, out, after = run(["--sweep", "--today", TODAY.isoformat()], gated)
check(rc == 0, f"gated sweep exit {rc}")
check("confirmed automatically" in out, "gated sweep lacks the tally line the workflow greps for")
check(R.SWEEP_MARK in out and "  mid [AAA]" in out, "gated sweep did not list the still-open held row with its marker")
check("readout [AAA]" in out and "decided [AAA]" not in out and "gone [AAA]" not in out,
      "gated sweep listed a settled row or dropped an open one")
check(after == gated, "a gated sweep changed the ledger")

quiet = {"checks": dict(LEDGER), "sweep": {"last": "2026-12-15", "held": []}}
rc, out, _ = run(["--sweep", "--today", TODAY.isoformat()], quiet)
check(R.SWEEP_MARK not in out and "confirmed automatically" in out, "a gated sweep with nothing held raised its marker")

rc, out, _ = run(["--sweep", "--dry-run", "--budget", "-1", "--today", "2026-12-21"], quiet)   # day 6: due again
check("last run 2026-12-15" not in out and "weekly sweep: 6 open date(s)" in out and "6 row(s) left" in out,
      "the sweep did not run again after 6 days, or started a row past its time budget")

if FAILS:
    print("FAIL -- weekly sweep:")
    for f in FAILS:
        print("  " + f)
    sys.exit(1)
print("OK -- weekly sweep: reads open dates 31-400 days out, least recently checked first, at most every 6 days, "
      "and keeps listing the rows it left for a person until each is re-read.")
