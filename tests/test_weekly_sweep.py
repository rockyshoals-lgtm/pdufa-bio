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
check(R.SWEEP_MARK in out and "  HELD mid [AAA]" in out, "gated sweep did not list the still-open held row with its marker")
check("HELD readout [AAA]" in out and "decided [AAA]" not in out and "gone [AAA]" not in out,
      "gated sweep listed a settled row or dropped an open one")
check(after == gated, "a gated sweep changed the ledger")

quiet = {"checks": dict(LEDGER), "sweep": {"last": "2026-12-15", "held": []}}
rc, out, _ = run(["--sweep", "--today", TODAY.isoformat()], quiet)
check(R.SWEEP_MARK not in out and "confirmed automatically" in out, "a gated sweep with nothing held raised its marker")

rc, out, _ = run(["--sweep", "--dry-run", "--budget", "-1", "--today", "2026-12-21"], quiet)   # day 6: due again
check("last run 2026-12-15" not in out and "weekly sweep: 6 open date(s)" in out and "6 row(s) left" in out,
      "the sweep did not run again after 6 days, or started a row past its time budget")


# --list-only (the late-evening build) reads nothing and still lists held rows, even with no sweep yet run
rc, out, after = run(["--sweep", "--list-only", "--today", TODAY.isoformat()], {"checks": dict(LEDGER), "sweep": {"held": held, "held_since": "2026-12-15"}})
check(rc == 0 and "  HELD mid [AAA]" in out and "confirmed automatically" in out and after.get("sweep", {}).get("held") == held,
      "--list-only did not list the held rows, or changed the ledger")
rc, out, _ = run(["--sweep", "--list-only", "--today", TODAY.isoformat()], {"checks": {}})
check(rc == 0 and R.SWEEP_MARK not in out and "confirmed automatically" in out, "--list-only with nothing held misbehaved")

# 5. End to end with the network stubbed: what the sweep writes and whom it raises.
QUOTE = "The FDA has assigned a PDUFA target action date of March 3, 2027 for the application."
PAGE = "<html><body><p>" + QUOTE + "</p></body></html>"


def prow(i, days, name):
    r = row(i, days, t="BBB")
    r["name"] = name
    r["_d"] = {"source_url": "https://example.com/" + i, "source_quote": QUOTE}
    return r


E2E = [prow("ok_row", 60, "Zorvatinib"), prow("sig_row", 70, "Quelmastat"), prow("gone_row", 80, "Pravelinostat"),
       prow("dark_row", 90, "Tomuvarsen"), prow("blocked_row", 100, "Velostide")]


def stub_run(args, ledger, rows=E2E, edgar=None, page=None):
    """edgar(row) -> list of filings or raises; page(url) -> html or raises."""
    saved = (R.get, R.cik_for, R.newer_filings, R._CIK_FAILED[:])
    R.get = lambda url, *a, **k: (page or (lambda u: PAGE))(url)
    R.cik_for = lambda t: 1234
    R.newer_filings = lambda r, cik, since, today: (edgar or (lambda rr: []))(r)
    global ROWS
    old_rows, ROWS = ROWS, rows
    try:
        return run(args, ledger)
    finally:
        ROWS = old_rows
        R.get, R.cik_for, R.newer_filings = saved[:3]
        R._CIK_FAILED[:] = saved[3]


def edgar_mix(r):
    if r["id"] == "sig_row":
        return [("2026-12-10", "https://www.sec.gov/x.htm", "Quelmastat: the FDA extended the review by three months.")]
    if r["id"] == "dark_row":
        raise RuntimeError("EDGAR 503")
    return []


def page_blocked(u):
    return "<p>Checking your browser before accessing this site.</p>" if u.endswith("blocked_row") else page_mix(u)


def page_mix(u):
    if u.endswith("gone_row"):
        return "<p>Pravelinostat: an updated page that no longer gives the March date, nothing quoted.</p>"
    if u.endswith("dark_row"):
        return "<p>Checking your browser before accessing this site.</p>"      # a block page, not the company's
    return PAGE


rc, out, led = stub_run(["--sweep", "--today", TODAY.isoformat()], {"checks": {}}, edgar=edgar_mix, page=page_blocked)
c = led["checks"]
check(set(c) == {"ok_row"}, f"the sweep wrote ledger entries for {sorted(c)} (want only the confirmed row)")
e = c.get("ok_row") or {}
check(e.get("verdict") == "CONFIRMED" and e.get("by") == R.BY and e.get("sig") and e.get("checked") == TODAY.isoformat(),
      f"confirmed entry is incomplete: {e}")
held_ids = sorted(h["id"] for h in led["sweep"]["held"])
check(held_ids == ["gone_row", "sig_row"], f"held for a person: {held_ids} (want the signal and the missing quote; "
      "a block page is not a missing quote)")
check(R.SWEEP_MARK in out and "HELD sig_row [BBB]" in out and "HELD gone_row [BBB]" in out, "the marker or a held row is missing")
check("CONFIRMED ok_row" not in out and "1 confirmed automatically" in out, "the sweep printed per-row CONFIRMED lines")
check(led["sweep"].get("last") == TODAY.isoformat(), "one unsearchable row of four stopped the sweep from completing")

# a person's earlier entry is kept under "prior"
person = {"checked": "2026-10-01", "verdict": "CONFIRMED", "source": "https://example.com/p", "by": "David"}
rc, out, led = stub_run(["--sweep", "--today", TODAY.isoformat()], {"checks": {"ok_row": dict(person)}})
check((led["checks"]["ok_row"].get("prior") or {}).get("by") == "David", "a person's earlier entry was not kept")

# a held row survives a budget cut and a failed re-read
prior = {"checks": {}, "sweep": {"last": "2026-12-01", "held": [
    {"id": "sig_row", "t": "BBB", "d": E2E[1]["d"], "why": "a newer filing names this drug"}]}}
rc, out, led = stub_run(["--sweep", "--budget", "-1", "--today", TODAY.isoformat()], json.loads(json.dumps(prior)))
check([h["id"] for h in led["sweep"]["held"]] == ["sig_row"] and "sig_row [BBB]" in out and R.SWEEP_MARK in out,
      "a held row was dropped when the time budget ran out before it")
rc, out, led = stub_run(["--sweep", "--today", TODAY.isoformat()], json.loads(json.dumps(prior)),
                        edgar=lambda r: (_ for _ in ()).throw(RuntimeError("EDGAR down")) if r["id"] == "sig_row" else [])
check("sig_row" in [h["id"] for h in led["sweep"]["held"]] and "sig_row [BBB]" in out,
      "a held row was dropped when its re-read failed")


# an EDGAR outage does not mark the sweep done
def down(r):
    raise RuntimeError("EDGAR down")


rc, out, led = stub_run(["--sweep", "--today", TODAY.isoformat()], {"checks": {}, "sweep": {"last": "2026-12-01"}}, edgar=down)
check(led["sweep"].get("last") == "2026-12-01" and R.SWEEP_MARK in out and not led["checks"],
      "an EDGAR outage advanced the sweep, confirmed a row or raised nothing")
rc, out, led = stub_run(["--sweep", "--today", TODAY.isoformat()], {"checks": {}}, edgar=down)
check("last" not in led["sweep"], "a first sweep during an EDGAR outage was marked done")
check(led["sweep"]["read"] == 4 and led["sweep"]["left"] == len(E2E) - 4, f"an EDGAR outage did not stop the sweep: {led['sweep']}")
pl = {"checks": {"sig_row": {"checked": "2026-11-01"}}, "sweep": {"held": prior["sweep"]["held"], "held_since": "2026-12-01"}}
rc, out, led = stub_run(["--sweep", "--today", TODAY.isoformat()], pl, edgar=down)
check("sig_row [BBB]" in out and [h["id"] for h in led["sweep"]["held"]] == ["sig_row"],
      "a held row checked before it was held vanished after a sweep with no completed run")

# 6. EDGAR: an answer that is not a search result is a failure, never "nothing found"; foreign annual reports count
seen_urls = []
for answer, ok in (('{"hits": {"total": {"value": 0}, "hits": []}}', True), ("{}", False), ('{"error": "busy"}', False),
                   ('{"hits": null}', False)):
    saved = R.get
    R.get = lambda url, *a, **k: (seen_urls.append(url), answer)[1]
    try:
        R.newer_filings(E2E[0], 1234, "2026-12-01", "2026-12-18")
        got = True
    except Exception:
        got = False
    finally:
        R.get = saved
    check(got == ok, f"EDGAR answer {answer} was {'accepted' if got else 'refused'}")
check(seen_urls and all("20-F" in u and "40-F" in u for u in seen_urls), "the EDGAR search leaves out 20-F or 40-F")

if FAILS:
    print("FAIL -- weekly sweep:")
    for f in FAILS:
        print("  " + f)
    sys.exit(1)
print("OK -- weekly sweep: reads open dates 31-400 days out, least recently checked first, at most every 6 days, "
      "and keeps listing the rows it left for a person until each is re-read.")
