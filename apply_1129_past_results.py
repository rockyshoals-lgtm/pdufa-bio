# -*- coding: utf-8 -*-
"""apply_1129_past_results.py -- readouts the companies already reported that the site never listed.

David 2026-11-29 ("OMW"): keep mining company-stated readouts, red team, merge, check live. The sweep of
companies with PDUFA rows but no readout rows found 9 results releases since August; the red team re-opened
each release page and the press-release feed. 8 CONFIRMED, 1 DROP (ZYME HERIZON-GEA-01: the results release
is sponsor Jazz's, not Zymeworks').

Input: odin_cowork_dropbox/2026-11-29_past_results.json. Each CONFIRMED row becomes one
readout_reported_manual.json entry (rendered by build_readout_results.py), like the MRK and ABOS entries that
also have no guided row. outcome is "reported": no outcome is inferred from a headline. The summary quotes the
release headline verbatim. Dates are the companies' own (Eastern) calendar dates (RULE 1).

Batch n1 (Takeda, Otsuka, Bayer, Merck KGaA): PAST_RESULTS_FILE=2026-11-29_readout_mine_n1.json. FIX rows take
the red team's corrected fields (rt_fix); rows that are not "reported" are left to apply_1126_readout_mine.py.

Idempotent: an entry already present (same id) is left as it is. Facts only, not investment advice.

    python apply_1129_past_results.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
MINE = os.path.join(HERE, "odin_cowork_dropbox", os.environ.get("PAST_RESULTS_FILE", "2026-11-29_past_results.json"))

# The name the company used on the release itself (ACHV's release went out as Achieve Life Sciences).
NAME = {"ACHV": "Achieve Life Sciences", "AQST": "Aquestive Therapeutics", "CAPR": "Capricor Therapeutics",
        "ETON": "Eton Pharmaceuticals", "LNTH": "Lantheus", "MLYS": "Mineralys Therapeutics",
        "VRDN": "Viridian Therapeutics", "ZYME": "Zymeworks",
        # batch n1 (2026-11-29): large companies with no readout rows yet
        "TAK": "Takeda", "OTSKY": "Otsuka", "BAYRY": "Bayer", "MKKGY": "Merck KGaA, Darmstadt, Germany",
        "JAZZ": "Jazz Pharmaceuticals"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    recs = json.load(io.open(MINE, encoding="utf-8"))["rows"]
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    have = {m["id"] for m in man["reported"]}
    added, skipped = [], []
    for r in recs:
        if r.get("rt_verdict") not in ("CONFIRMED", "FIX"):
            skipped.append(f"{r.get('rid')} {r.get('ticker')}: {r.get('rt_verdict')}")
            continue
        if r.get("status") != "reported":
            continue  # upcoming rows go through apply_1126_readout_mine.py
        r = dict(r, **(r.get("rt_fix") or {}))  # FIX: field values the red team read from the page
        tk = str(r["ticker"]).upper()
        d = str(r["reported_date"])[:10]
        url = r.get("reported_url")
        head = r.get("reported_headline")
        if not (d and url and head and url.startswith("https://")):
            skipped.append(f"{r.get('rid')} {tk}: missing date, url or headline")
            continue
        rid = f"readout_{tk.lower()}_{d}"
        if rid in have:
            skipped.append(f"{rid}: already listed")
            continue
        man["reported"].append({
            "id": rid, "t": tk, "drug": r.get("drug"), "reported_date": d, "outcome": "reported",
            "summary": f"{NAME.get(tk, r.get('company'))} reported this readout on {d}: “{head}” "
                       f"(company press release).",
            "source_url": url, "guided_window": "",
            "trial": r.get("trial"), "indication": r.get("indication"),
            "note": "past-results sweep 2026-11-29: the company reported before the site listed a readout; "
                    "red-teamed against the release page and the press-release feed",
        })
        have.add(rid)
        added.append(f"{rid}: {head[:80]}")
    print(f"added: {len(added)}")
    for x in added:
        print("   " + x)
    print(f"skipped: {len(skipped)}")
    for x in skipped:
        print("   " + x)
    if a.dry_run:
        print("dry run: nothing written")
        return 0
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
