# -*- coding: utf-8 -*-
"""apply_1201d_nvs_split_correction.py -- /corrections entry for Novartis's RECHARGE outcome (split result).

From the Dec 1, 2026 00:16 ET build until the fix, /ticker/NVS badged the remibrutinib RECHARGE-1/-2 readout
"Reported · Did not meet primary endpoint": sync_readout_outcomes.py took the first phrase it found in the review
("did not meet its primary endpoint", RECHARGE-1) and overwrote the outcome written against Novartis's release.
Novartis's release of Nov 30, 2026 says "RECHARGE-2 met its primary endpoint" and RECHARGE-1 did not. The row's
outcome is restored and the sync now keeps a hand-written outcome when a review states both
(tests/test_sync_outcome_split.py). Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CORR = {
    "date": "2026-12-01",
    "page": "/ticker/NVS",
    "was": ("Novartis's Phase III RECHARGE-1 and RECHARGE-2 readout of remibrutinib (Rhapsido) in hidradenitis "
            "suppurativa was badged “Did not meet primary endpoint”."),
    "now": ("Badged “RECHARGE-2 met primary endpoint; RECHARGE-1 did not”, as Novartis reported it. An "
            "automatic step had reduced the split result to its second half; it now keeps both."),
    "source": "Novartis media release, Nov 30, 2026 (novartis.com)",
}


def main():
    p = os.path.join(HERE, "_corrections.json")
    c = json.load(io.open(p, encoding="utf-8"))
    if any(e.get("page") == CORR["page"] and e.get("source") == CORR["source"] for e in c["entries"]):
        print("already recorded")
        return
    c["entries"].append(CORR)
    io.open(p, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    print("correction added")


if __name__ == "__main__":
    main()
