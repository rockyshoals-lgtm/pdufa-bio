# -*- coding: utf-8 -*-
"""apply_1230c_cogt_extension.py -- Cogent's bezuclastinib (NonAdvSM, SUMMIT) goal date moved from December 30, 2026 to March 30, 2027.

Source (RULE 1: dates as printed by the company):
  * Cogent Biosciences 8-K, Item 8.01, date of report December 29, 2026, signed December 30, 2026, SEC accession
    0001193125-26-514026, read on SEC.gov 2026-12-30: "On December 29, 2026, the U.S. Food and Drug Administration"
    informed Cogent that the "target action date of December 30, 2026 for its New Drug Application" "for bezuclastinib
    in patients with NonAdvanced Systemic Mastocytosis" "has been extended by three months to allow Cogent and the FDA to
    establish a REMS program." "The PDUFA target action date is now March 30, 2027."
The row keeps its id (as pdufa_cort_2026-12-17 did) and gains prior_pdufa_date and date_history, which
build_date_changes.py (/pdufa-date-changes) and inject_goal_date_moves.py read. The Dec 7 "expects to be extended"
caveat is replaced by the 8-K's own words, and its calendar tag is dropped: the extension it anticipated has happened.
Not a CRL and not a decision.

Idempotent. Facts only; not investment advice.

    python apply_1230c_cogt_extension.py [--dry-run]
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
RID = "pdufa_cogt_2026-12-30"
OLD, NEW, CHANGED = "2026-12-30", "2027-03-30", "2026-12-29"
URL = "https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm"
QUOTE = "The PDUFA target action date is now March 30, 2027."
WHY = ("On December 29, 2026 the FDA informed Cogent that the December 30, 2026 target action date for its NDA for "
       "bezuclastinib in NonAdvanced Systemic Mastocytosis has been extended by three months to allow Cogent and the FDA "
       "to establish a REMS program (Cogent 8-K, December 30, 2026).")
CAVEAT = ("On December 29, 2026, the FDA informed Cogent that the target action date of December 30, 2026 for its New "
          "Drug Application for bezuclastinib in patients with NonAdvanced Systemic Mastocytosis has been extended by "
          "three months to allow Cogent and the FDA to establish a REMS program. The PDUFA target action date is now "
          "March 30, 2027.")


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    a, b = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[a:b])
    r = next(x for x in rows if x.get("id") == RID)
    d = r.setdefault("_d", {})
    if r.get("d") == NEW and d.get("prior_pdufa_date") == OLD:
        print("COGT already moved; nothing to do")
        return 0
    if r.get("d") != OLD or r.get("st") != "Upcoming":
        print(f"COGT row is {r.get('d')} {r.get('st')}, not {OLD} Upcoming; not touched")
        return 1
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    first_url = d.get("source_url")
    r["d"] = NEW
    r["ua"] = now
    if r.get("dm"):
        r["dm"] = NEW[:7]
    d.update({
        "prior_pdufa_date": OLD,
        "date_provenance": URL,
        "date_history": [
            {"date": OLD, "url": first_url, "note": "PDUFA target action date before the extension, as stated in the row's earlier Cogent source"},
            {"date": NEW, "changed": CHANGED, "url": URL, "why": WHY},
        ],
        "source": "Cogent Biosciences 8-K, December 30, 2026 (SEC.gov)",
        "source_url": URL,
        "source_quote": QUOTE,
        "source_note": "Extension read in Cogent's 8-K on SEC.gov 2026-12-30; the date is the sponsor's own statement.",
        "sponsor_caveat": CAVEAT,
        "sponsor_caveat_source": "Cogent 8-K, December 30, 2026",
        "sponsor_caveat_url": URL,
        "sponsor_caveat_date": "2026-12-30",
        "sponsor_caveat_checked": "2026-12-30",
    })
    # The Dec 7 calendar tag ("Cogent expects this PDUFA date to be extended") goes: the extension has happened, and
    # inject_goal_date_moves.py shows the move on the calendar row. Without a cal tag, date_caveat() adds no
    # "expects ... extended" note to the new date.
    d.pop("sponsor_caveat_cal", None)
    if DRY:
        print(json.dumps(r, indent=1)[:3000])
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(src[:a] + json.dumps(rows, indent=1, ensure_ascii=False) + src[b:])
    checks_path = os.path.join(HERE, "_date_checks.json")
    before = json.load(io.open(checks_path, encoding="utf-8")).get("checks", {}).get(RID)
    subprocess.run([sys.executable, os.path.join(HERE, "record_date_check.py"), RID, "FIXED", URL,
                    f"Goal date moved {OLD} -> {NEW}: Cogent 8-K (Dec 30, 2026) states the FDA extended the target "
                    f"action date by three months to March 30, 2027."], check=True)
    # record_date_check.py replaces a same-day entry whole; keep the earlier checks as its prior chain
    led = json.load(io.open(checks_path, encoding="utf-8"))
    e = led.get("checks", {}).get(RID)
    if before and e and e.get("verdict") == "FIXED" and "prior" not in e:
        e["prior"] = before
        io.open(checks_path, "w", encoding="utf-8").write(json.dumps(led, indent=1, ensure_ascii=False) + "\n")
    print(f"COGT bezuclastinib: goal date {OLD} -> {NEW}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
