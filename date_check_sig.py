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

FIELDS = ("type", "st", "d", "dp", "name")
D_FIELDS = ("source", "source_url", "source_quote", "guidance_url", "guidance_text", "guided_filed")


def row_sig(row):
    """sha256 (16 hex) of the fields a date check verifies: the row's date, precision, status, type and
    name, and its source, quote and guidance. Prices, run-up figures and timestamps are left out."""
    d = row.get("_d") or {}
    core = {k: row.get(k) for k in FIELDS}
    core.update({"_d." + k: d.get(k) for k in D_FIELDS})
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
    return row_sig(a) == row_sig(b) and row_sig(a) != row_sig(c) and row_sig(a) != row_sig(e)


if __name__ == "__main__":
    print("OK" if self_test() else "SELF-TEST FAILED")
