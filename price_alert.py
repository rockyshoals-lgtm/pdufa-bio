# -*- coding: utf-8 -*-
"""price_alert.py -- one PRICES issue, updated in place, that speaks up only when the cause changes (2026-12-31).

From Dec 10 to Dec 30, 2026 the price step opened 19 PRICES issues, each @-mentioning David, because the step
deduped on the exact title and the title listed every missing ticker: any change in the list (a ticker added,
decided or reordered) opened a new issue and sent a new email. The cause was the same every time: FMP refused every
call with 429 once the plan's 150 GB per rolling 30 days was used up ("Bandwidth Limit Reach").

Now:
  * polygon_enrich.py writes _price_missing.json with "cause": "feed_refused" (FMP refused calls for over a minute,
    or no ticker got data at all) or "symbols" (the feed works, but some tickers got nothing).
  * `python price_alert.py --failed` (price step failed) keeps ONE open issue titled TITLE. It edits that issue's
    body in place (no notification). It comments with an @-mention only when the cause is new (none open, or a
    different cause than last time) or, for "symbols", when a ticker is missing that was not missing before.
    Any other open PRICES issue is closed as a duplicate of it.
  * `python price_alert.py --ok` (price step passed) closes the open PRICES issue(s) with one plain comment.
  * `python price_alert.py --self-test` checks the decision logic offline.
Never fails the run: every gh error is printed as a warning.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = "PRICES: price data not refreshed (one issue, updated in place)"
MARK = "<!-- prices-alert cause={cause} missing={missing} -->"
MARK_RE = re.compile(r"<!-- prices-alert cause=(\S*) missing=(\S*) -->")
WHO = "@rockyshoals-lgtm"


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode:
        print(f"::warning::gh {' '.join(args[:2])} failed: {r.stderr.strip()[:300]}")
    return r.stdout


def open_issues():
    out = gh("issue", "list", "--state", "open", "--search", "PRICES: in:title", "--limit", "100",
             "--json", "number,title,body,createdAt")
    try:
        rows = json.loads(out or "[]")
    except ValueError:
        return []
    return sorted([i for i in rows if str(i.get("title", "")).startswith("PRICES:")],
                  key=lambda i: i.get("createdAt") or "", reverse=True)


def parse(body):
    m = MARK_RE.search(body or "")
    if not m:
        return None, []
    return (m.group(1) or None), [t for t in m.group(2).split(",") if t]


def body_for(cause, missing, today):
    mk = MARK.format(cause=cause, missing=",".join(missing))
    if cause == "feed_refused":
        why = ("FMP refused the price step's calls (HTTP 429 for over a minute, or no ticker got any data). That is "
               "what FMP returns once the plan's bandwidth for the previous 30 days is used up (\"Bandwidth Limit "
               "Reach\"); FMP counts bandwidth over a rolling 30 days, so it frees up gradually as older use ages out. "
               "pdufa.bio's own rebuilds read about 15 MB a run, a small share of the 150 GB plan, so check the FMP "
               "dashboard for what else uses the same key.")
        ask = "Nothing to fix in pdufa.bio while this is the cause; it closes itself when prices refresh."
    else:
        why = ("FMP answered, but these forward tickers got no price or market cap from FMP or its fallbacks.")
        ask = "Fix the symbol, or add the ticker to _price_no_feed.json with a reason."
    return (f"{mk}\n**Last checked {today} (US Eastern).** {why}\n\n"
            f"{len(missing)} forward ticker(s) kept their previous price and market cap, each still showing the day "
            f"it is from, and the site deployed: {', '.join(missing) or '(none named)'}.\n\n{ask}\n\n"
            "This issue is edited in place on every run. It comments (and mentions you) only when the cause changes "
            "or, for a symbol problem, when a new ticker goes missing.")


def decide(cause, missing, prev):
    """(alert, reason). prev is None (no open issue) or (prev_cause, prev_missing)."""
    if prev is None:
        return True, "new"
    pc, pm = prev
    if pc != cause:
        return True, "cause changed"
    if cause == "symbols":
        new = sorted(set(missing) - set(pm))
        if new:
            return True, "newly missing: " + ", ".join(new)
    return False, "same cause"


def failed(today):
    try:
        j = json.load(open(os.path.join(HERE, "_price_missing.json"), encoding="utf-8"))
    except (OSError, ValueError):
        j = {}
    missing = list(j.get("missing") or [])
    cause = j.get("cause") or ("feed_refused" if not missing else "symbols")
    issues = open_issues()
    keep = next((i for i in issues if i.get("title") == TITLE), None) or (issues[0] if issues else None)
    body = body_for(cause, missing, today)
    if keep is None:
        lead = (f"{WHO} " if cause == "symbols" else "")
        gh("issue", "create", "--title", TITLE, "--body", lead + body)
        print(f"PRICES: opened one issue ({cause}, {len(missing)} ticker(s))")
    else:
        pc, pm = parse(keep.get("body"))
        if pc is None:
            # an issue from the old alert (no marker): its cause was always the FMP refusal; adopt it quietly
            alert, why = (cause != "feed_refused"), "first run of the one-issue alert"
        else:
            alert, why = decide(cause, missing, (pc, pm))
        n = str(keep["number"])
        gh("issue", "edit", n, "--title", TITLE, "--body", body)
        if alert:
            gh("issue", "comment", n, "--body", f"{WHO} The price alert changed ({why}). See the issue text for what "
                                                 "to do.")
        print(f"PRICES: #{n} updated in place ({cause}, {len(missing)} ticker(s)); "
              f"{'alerted: ' + why if alert else 'no notification'}")
    for i in issues:
        if keep is not None and i["number"] == keep["number"]:
            continue
        gh("issue", "close", str(i["number"]), "--comment",
           f"Closed as a duplicate: the price alert is now one issue updated in place"
           + (f" (#{keep['number']})." if keep is not None else "."))


def ok(today):
    for i in open_issues():
        gh("issue", "close", str(i["number"]), "--comment", f"Prices refreshed on {today} (US Eastern). Closing.")
        print(f"PRICES: closed #{i['number']}, prices refreshed")


def self_test():
    assert decide("feed_refused", ["A", "B"], None) == (True, "new")
    assert decide("feed_refused", ["A", "C"], ("feed_refused", ["A", "B"]))[0] is False   # list change, same cause
    assert decide("symbols", ["X"], ("feed_refused", ["A"]))[0] is True                     # cause changed
    assert decide("symbols", ["X", "Y"], ("symbols", ["X"])) == (True, "newly missing: Y")
    assert decide("symbols", ["X"], ("symbols", ["X", "Y"]))[0] is False                    # one fixed: quiet
    b = body_for("feed_refused", ["A", "B"], "2026-12-31")
    assert parse(b) == ("feed_refused", ["A", "B"]) and WHO not in b
    assert parse("old body without a marker") == (None, [])
    print("price_alert self-test: OK")


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--failed", action="store_true")
    g.add_argument("--ok", action="store_true")
    g.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    sys.path.insert(0, HERE)
    try:
        from site_dates import eastern_today
        today = eastern_today().isoformat()
    except Exception:  # noqa: BLE001
        today = dt.date.today().isoformat()
    (failed if a.failed else ok)(today)
    return 0


if __name__ == "__main__":
    sys.exit(main())
