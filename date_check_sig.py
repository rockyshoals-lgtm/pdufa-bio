# -*- coding: utf-8 -*-
"""date_check_sig.py -- a fingerprint of what a date re-check verified, so an aging check can hold one
row instead of the whole site.

WHY (2026-12-18, David: automate upkeep "so we can use less Claude credits")
tests/test_date_checks_current.py blocks the rebuild when an imminent date was not re-read in 30 days.
Blocking stops every page from updating, yet the row it is about stays live exactly as it was (the live
site is the last green build). So a freeze never took a stale row down; it only froze the other ~4,000
pages until a person re-read the source. Run 50280098590 (2026-12-18) froze the site on four rows whose
checks simply aged out.

Each ledger entry now stores `sig`: this fingerprint of the row as it stood when it was checked. A row
whose current fingerprint equals its entry's `sig` is unchanged since a person or the re-check read its
source, so the guard reports it (and the re-check raises it for a person) but lets the rest of the site
deploy. A row whose date, status, name, quote or source changed since its check has no matching `sig`
and still blocks, exactly as before.
"""
import hashlib
import json

# Everything a row says is fingerprinted EXCEPT these, which change with prices, the run-up study, the
# clock or our own red-team bookkeeping, never with what the sponsor or the FDA said about the date. A
# blocklist on purpose (red team 2026-12-18): a field added later is covered by default, and printed date
# labels (guided_label, guided_window, guided_precision, date_quote, meeting_dates, dm) are all in.
SKIP_TOP = {"ua", "cap"}
SKIP_D = {"runup_summary", "runup_note", "market_cap_usd", "cash_runway_months", "days_to_decision",
          "cohort_n", "cohort_move_median_pct", "cohort_move_p25_pct", "cohort_move_p75_pct",
          "red_team", "verified_at"}
# registry (ClinicalTrials.gov status) is fingerprinted, but its own "checked" day changes every run
SKIP_NESTED = {"registry": {"checked"}}


def row_sig(row):
    """sha256 (16 hex) of the row minus the SKIP_TOP / SKIP_D fields."""
    core = {k: v for k, v in row.items() if k not in SKIP_TOP and k != "_d"}
    core["_d"] = {k: ({kk: vv for kk, vv in v.items() if kk not in SKIP_NESTED[k]}
                      if k in SKIP_NESTED and isinstance(v, dict) else v)
                  for k, v in (row.get("_d") or {}).items() if k not in SKIP_D}
    return hashlib.sha256(json.dumps(core, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def self_test():
    a = {"id": "x", "type": "PDUFA", "st": "Upcoming", "d": "2026-12-30", "dp": "day", "name": "N",
         "ua": "2026-12-17T00:00:00Z", "_d": {"source_quote": "PDUFA date of December 30, 2026",
                                               "market_cap_usd": 1.0}}
    b = json.loads(json.dumps(a))
    b["ua"] = "2026-12-18T00:00:00Z"
    b["_d"]["market_cap_usd"] = 2.0
    c = json.loads(json.dumps(a))
    c["d"] = "2027-03-30"
    e = json.loads(json.dumps(a))
    e["_d"]["source_quote"] = "PDUFA date of March 30, 2027"
    f = json.loads(json.dumps(a))
    f["_d"]["guided_label"] = "first half of 2031"       # a printed label the row never had before
    g = json.loads(json.dumps(a))
    g["dm"] = "2027-03"
    h = json.loads(json.dumps(a))
    h["_d"]["registry"] = {"overall_status": "RECRUITING", "checked": "2026-12-17"}
    i = json.loads(json.dumps(h))
    i["_d"]["registry"]["checked"] = "2026-12-18"
    k = json.loads(json.dumps(h))
    k["_d"]["registry"]["overall_status"] = "TERMINATED"
    return (row_sig(a) == row_sig(b) and row_sig(h) == row_sig(i)
            and len({row_sig(x) for x in (a, c, e, f, g, h, k)}) == 7)


if __name__ == "__main__":
    print("OK" if self_test() else "SELF-TEST FAILED")
