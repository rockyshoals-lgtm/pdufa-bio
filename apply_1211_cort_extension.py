# -*- coding: utf-8 -*-
"""apply_1211_cort_extension.py -- Corcept's relacorilant goal date moved from December 17, 2026 to March 17, 2027.

Found 2026-12-11 (Eastern) by the sponsor-feed watch (issue #635); pdufa.bio still counted down to December 17.

Source (RULE 1: dates as printed by the company):
  * Corcept release, "Corcept Receives Extension of FDA Review Period for Its New Drug Application for Relacorilant
    to Treat Patients with Hypercortisolism", REDWOOD CITY, Calif., Dec. 11, 2026, read on Corcept's investor site
    2026-12-11: the FDA "extended the Prescription Drug User Fee Act (PDUFA) target action date for [the NDA] ... by
    90 days, to March 17, 2027", saying "it needed additional time to complete its review", after "detailed negotiations regarding
    relacorilant's product label". The original date was December 17 (2026).
The row keeps its id (as pdufa_vrtx_2026-11-30 did) and gains the date_history that inject_goal_date_moves.py shows on
the event page and the calendar row.

Idempotent. Facts only; not investment advice.

    python apply_1211_cort_extension.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DRY = "--dry-run" in sys.argv
RID = "pdufa_cort_2026-12-17"
OLD, NEW, CHANGED = "2026-12-17", "2027-03-17", "2026-12-11"
URL = ("https://ir.corcept.com/news-releases/news-release-details/corcept-receives-extension-fda-review-period-its-"
       "new-drug")
QUOTE = ("extended the Prescription Drug User Fee Act (PDUFA) target action date for Corcept\u2019s New Drug Application "
         "(NDA) for relacorilant to treat patients with hypercortisolism by 90 days, to March 17, 2027")
WHY = ("The FDA told Corcept it needed additional time to complete its review, while the two were in detailed "
       "negotiations on relacorilant's product label, and extended the target action date by 90 days; Corcept's release of "
       "December 11, 2026 states the new date is March 17, 2027.")


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    a, b = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[a:b])
    r = next(x for x in rows if x.get("id") == RID)
    d = r.setdefault("_d", {})
    if r.get("d") == NEW and d.get("prior_pdufa_date") == OLD:
        print("CORT already moved; nothing to do")
        return 0
    if r.get("d") != OLD or r.get("st") != "Upcoming":
        print(f"CORT row is {r.get('d')} {r.get('st')}, not {OLD} Upcoming; not touched")
        return 1
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    r["d"] = NEW
    r["ua"] = now
    if r.get("dm"):
        r["dm"] = NEW[:7]
    d.update({
        "prior_pdufa_date": OLD,
        "date_provenance": URL,
        "date_history": [
            {"date": OLD, "changed": "2026-07-29", "url": d.get("source_url"),
             "note": "original PDUFA target action date (resubmission)"},
            {"date": NEW, "changed": CHANGED, "url": URL, "why": WHY},
        ],
        "source": "Corcept release, December 11, 2026 (Corcept investor site)",
        "source_url": URL,
        "source_quote": QUOTE,
        "source_note": "Extension found 2026-12-11 by the sponsor-feed watch; the date is the sponsor's own statement.",
        "review": "Corcept resubmitted the NDA for relacorilant in hypercortisolism (Cushing's syndrome) in June 2026, "
                  "after a December 2025 CRL. On December 11, 2026 Corcept said the FDA extended the PDUFA target "
                  "action date by 90 days, from December 17, 2026 to March 17, 2027, saying it needed additional "
                  "time to complete its review while negotiations on the product label were under way.",
    })
    if DRY:
        print(json.dumps(r, indent=1)[:2500])
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(src[:a] + json.dumps(rows, indent=1) + src[b:])
    subprocess.run([sys.executable, os.path.join(HERE, "record_date_check.py"), RID, "FIXED", URL,
                    f"Goal date moved {OLD} -> {NEW}: Corcept release 2026-12-11 states the FDA extended the PDUFA "
                    f"target action date by 90 days, to March 17, 2027."], check=True)
    print(f"CORT relacorilant: goal date {OLD} -> {NEW}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
