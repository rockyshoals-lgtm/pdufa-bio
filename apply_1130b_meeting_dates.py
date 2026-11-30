# -*- coding: utf-8 -*-
"""apply_1130b_meeting_dates.py -- three meeting readouts gain the organizer's dates that sibling rows already carry.

Each row's window is already the meeting (its d is the meeting's last day), and the sponsor names the meeting, but
the row held no organizer source for the days, so /readouts printed only "Dec 2026" (build_guided_readouts
meeting_window needs the range in the row's own sources). The organizer dates were read and red-teamed on
2026-11-29 for the sibling rows readout_tak_2026-12-15 (hematology.org) and readout_atos_2026-12-31 (sabcs.org):

  readout_alny_2026-12-15   Alnylam ALN-6400 Phase 1, "2026 American Society of Hematology (ASH) Annual Meeting"
  readout_kytx_2026-12-15   Kyverna KYSA-8 one-year biomarker data, "presented at ASH 2026"
  readout_atos_2026-12-31-x Atossa, "San Antonio Breast Cancer Symposium (SABCS) in December 2026"

No date moves. Idempotent. Facts only, not investment advice.
    python apply_1130b_meeting_dates.py [--dry-run]
"""
import argparse, io, json, sys

DATASET = "pdufa_site_src/api/v1/dataset.mjs"
DAY = "2026-11-29"
FROM = {"readout_alny_2026-12-15": "readout_tak_2026-12-15", "readout_kytx_2026-12-15": "readout_tak_2026-12-15",
        "readout_atos_2026-12-31-x": "readout_atos_2026-12-31"}
NAMES = {"readout_alny_2026-12-15": "American Society of Hematology (ASH)", "readout_kytx_2026-12-15": "ASH 2026",
         "readout_atos_2026-12-31-x": "SABCS"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    for rid, sib in FROM.items():
        r, s = by[rid], by[sib]
        d, sd = r["_d"], s["_d"]
        assert r.get("st") == "Guided" and d.get("guided_window") == sd.get("guided_window"), rid
        assert r["d"] == s["d"], rid
        assert NAMES[rid] in str(d.get("guidance_text") or ""), f"{rid}: sponsor no longer names the meeting"
        if d.get("meeting_dates") == sd["meeting_dates"]:
            print("already", rid); continue
        d["meeting_dates"], d["meeting_dates_url"] = sd["meeting_dates"], sd["meeting_dates_url"]
        d["red_team"] = (f"{DAY}: organizer's meeting dates taken from {sib}, where they were read on the organizer's "
                         f"site by an independent pass. " + str(d.get("red_team") or ""))[:900]
        print(f"{rid}: meeting_dates <- {sd['meeting_dates']}")
    if not a.dry_run:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])


if __name__ == "__main__":
    sys.exit(main())
