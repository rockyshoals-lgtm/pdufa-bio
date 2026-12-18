# -*- coding: utf-8 -*-
"""check_readouts_reported.py -- which passed readout windows still need a person.

Until 2026-12-18 this listed EVERY readout whose window closed last month (37 lines on 12-18) under the
marker "READOUT NEEDS VERIFICATION", although 33 of them were already Reported with a sourced day and the
rest were resolved by resolve_past_readouts.py or reviewed by hand. The daily review issue therefore asked
for 37 checks when none was needed, and a reader could not see the one that was.

It now prints the marker only for a row a person still has to look at, over EVERY past window (not only
last month, so an older row cannot fall out of view):

  - st Reported with no source URL on the row;
  - st Guided/Estimated whose window passed with no resolution recorded at all (the resolver did not run on
    it, or found nothing it could state);
  - a sponsor release found by the resolver and not yet reviewed by hand (the outcome is never summarised by
    code; a person reads the release);
  - "No topline as of {date}" whose last automatic check is more than STALE_DAYS old (the daily re-check has
    stopped landing), whose search read 0 releases, or that no person has read yet: an automatic no-topline is
    shown once, in the month after its window, as the old list did; a hand-reviewed one comes back after
    REVIEWED_STALE_DAYS, because the resolver never re-checks reviewed rows;
  - results posted on ClinicalTrials.gov with no sponsor search run; any other status, or a row the check
    cannot read (a bad row is shown, never dropped).

Everything else is counted, not listed: Reported with a result source, a resolution reviewed by hand, a
STOPPED registry status (served "... per registry", ruling of 2026-10-03), and no-topline rows the resolver
re-checks every day. A COMPLETED/ACTUAL registry row is not settled by that alone (red team 2026-12-18).
Advisory only (feeds the daily review issue); it never publishes anything. RULE 1: windows are calendar
months; "today" is the Eastern date. Facts only, not investment advice.

    python check_readouts_reported.py [--today YYYY-MM-DD]
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
STALE_DAYS = 7
MARK = "READOUT NEEDS VERIFICATION"


def _today():
    try:
        sys.path.insert(0, HERE)
        from site_dates import eastern_today  # noqa: E402
        return eastern_today()
    except Exception:  # noqa: BLE001
        return dt.date.today()


STOPPED = ("TERMINATED", "WITHDRAWN", "SUSPENDED")
REVIEWED_STALE_DAYS = 30


def window(r):
    """The calendar month the window ends in, as resolve_past_readouts.past_window() reads it (d first)."""
    ym = str(r.get("d") or "")[:7]
    if not re.match(r"^\d{4}-\d{2}$", ym):
        ym = str(r.get("dm") or "")
    return ym if re.match(r"^\d{4}-\d{2}$", ym) else None


def _searched(res):
    m = re.match(r"\s*(\d+)\s+sponsor press release", str(res.get("searched") or ""))
    return int(m.group(1)) if m else None


def classify(r, today):
    """('closed'|'open', why). Only past-window readout rows are passed in.

    Order matters (red team 2026-12-18): an unread sponsor release is shown first, whatever else the row
    carries; only a STOPPED registry status (the resolver's own skip list) settles a row on its own; a
    COMPLETED/ACTUAL registry row goes on to its resolution; a no-topline date that has stopped moving comes
    back to a person even after a hand review."""
    d = r.get("_d") if isinstance(r.get("_d"), dict) else {}
    st = str(r.get("st") or "")
    res = d.get("resolution") if isinstance(d.get("resolution"), dict) else {}
    reg = d.get("registry") if isinstance(d.get("registry"), dict) else {}
    if st == "Reported":
        if str(d.get("reported_source_url") or d.get("source_url") or "").startswith("http"):
            return "closed", "reported with a source"
        return "open", "Reported but no result source on the row"
    if st not in ("Guided", "Estimated"):
        return "open", f"unexpected status {st or 'blank'} on a passed readout"
    state = res.get("state")
    if state == "sponsor_release" and not res.get("reviewed"):
        return "open", (f"sponsor release {res.get('date')} found, not yet read by a person: "
                        f"{str(res.get('headline') or '')[:90]}")
    if str(reg.get("overall_status") or "").upper() in STOPPED:
        return "closed", "stopped per registry (served as such, ruling 2026-10-03)"
    if state == "no_topline":
        try:
            age = (today - dt.date.fromisoformat(str(res.get("checked"))[:10])).days
        except ValueError:
            return "open", "no topline, with no valid date for the last check"
        if res.get("reviewed"):
            if age > REVIEWED_STALE_DAYS:
                return "open", (f"no topline as of {res.get('checked')} (reviewed by hand; {age} days old and the "
                                f"resolver does not re-check reviewed rows)")
            return "closed", "no topline, reviewed by hand"
        if age > STALE_DAYS:
            return "open", f"no topline, last checked {res.get('checked')} ({age} days ago; the daily re-check has stopped)"
        n = _searched(res)
        if n is not None and n < 1:
            return "open", "no topline, but the search read 0 sponsor press releases"
        if window(r) == (today.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m"):
            return "open", (f"no topline found automatically ({res.get('searched') or 'search not recorded'}); "
                            f"never read by a person, shown once in the month after the window")
        return "closed", "no topline, re-checked daily"
    if res.get("reviewed"):
        return "closed", "resolution reviewed by hand"
    if state == "results_posted_registry":
        return "open", f"results posted on ClinicalTrials.gov {res.get('date')}; the sponsor search has not run"
    return "open", "window passed with no resolution recorded"


def run(rows, today):
    cur = today.strftime("%Y-%m")
    closed, opened = {}, []
    for r in rows:
        try:
            if not isinstance(r, dict) or r.get("type") != "Readout" or not r.get("t"):
                continue
            ym = window(r)
            if not ym:
                if str(r.get("st") or "") in ("Guided", "Estimated"):
                    opened.append(("?", str(r.get("t")), str(r.get("name") or "")[:50], str(r.get("id")),
                                   "no readable window date"))
                continue
            if ym >= cur:
                continue
            kind, why = classify(r, today)
        except Exception as e:  # noqa: BLE001  a bad row is shown, never dropped
            kind, why, ym = "open", f"check failed on this row ({type(e).__name__})", "?"
        if kind == "open":
            opened.append((ym, str(r.get("t")), str(r.get("name") or "")[:50], str(r.get("id")), why))
        else:
            closed[why] = closed.get(why, 0) + 1
    return closed, sorted(opened)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else _today()
    try:
        src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
        rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
        closed, opened = run(rows, today)
    except Exception as e:  # noqa: BLE001  never let a crash empty the review section
        print(f"  {MARK}  (all)  the readout check itself failed: {type(e).__name__}: {e}")
        return 0
    n_closed = sum(closed.values())
    print(f"Passed readout windows: {n_closed} need nothing ("
          + "; ".join(f"{v} {k}" for k, v in sorted(closed.items(), key=lambda x: -x[1])) + ")")
    if opened:
        print(f"*** {len(opened)} passed readout(s) need a person (read the sponsor's own release, then record "
              f"the outcome or mark the resolution reviewed): ***")
        for ym, t, name, rid, why in opened:
            print(f"  {MARK}  {t}  ({ym})  {name}  [{rid}]  {why}")
    else:
        print("No passed readout needs a person today.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
