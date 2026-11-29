# -*- coding: utf-8 -*-
"""apply_1129_meeting_windows.py -- three December readouts tightened to the meeting the sponsor named, red-teamed 2026-11-29.

Each row said only "December 2026" (month precision, d = Dec 31). The sponsor names the meeting, and the organizer's
own site gives its dates, so the window narrows to the meeting (same convention as readout_atos_2026-12-31-x):

  readout_atos_2026-12-31  Atossa I-SPY2 (Z)-endoxifen combos. Atossa Nov 10, 2026 release: "select data will be
      presented at SABCS in December 2026". sabcs.org: "San Antonio, December 8-11, 2026". Window Dec 8-11.
  readout_pbyi_2026-12-31  Puma ALISCA-Breast1 (alisertib). Puma 8-K exhibit, Nov 5, 2026: "(San Antonio Breast Cancer
      Symposium, December 2026)". Same SABCS window, Dec 8-11.
  readout_coag_2026-12-31  Hemab sutacimig Phase 2b. Hemab Nov 10, 2026 release: "Updated data for all dosed
      participants will be presented as a poster at the 68th ASH Annual Meeting and Exposition on December 14, 2026."
      Day precision, Dec 14 (inside ASH's Dec 12-15, per hematology.org).

No outcome is inferred. Idempotent. Facts only, not investment advice. RULE 1: calendar dates as printed (meeting local).
    python apply_1129_meeting_windows.py [--dry-run]
"""
import argparse
import io
import json
import sys

DATASET = "pdufa_site_src/api/v1/dataset.mjs"
DAY = "2026-11-29"
SABCS = "https://sabcs.org/"
FIX = {
    "readout_atos_2026-12-31": dict(d="2026-12-11", dp="month", prec="window", win="2026-12-08..2026-12-11",
        label="SABCS, December 8-11, 2026", quote="select data will be presented at SABCS in December 2026",
        meet="sabcs.org states SABCS is December 8-11, 2026, San Antonio", meet_url=SABCS),
    "readout_pbyi_2026-12-31": dict(d="2026-12-11", dp="month", prec="window", win="2026-12-08..2026-12-11",
        label="San Antonio Breast Cancer Symposium, December 8-11, 2026",
        quote="(San Antonio Breast Cancer Symposium, December 2026)",
        meet="sabcs.org states SABCS is December 8-11, 2026, San Antonio", meet_url=SABCS),
    "readout_coag_2026-12-31": dict(d="2026-12-14", dp="day", prec="day", win="2026-12-14",
        label="Monday, December 14, 2026 (poster, 68th ASH Annual Meeting)",
        quote=("Updated data for all dosed participants will be presented as a poster at the 68th ASH Annual Meeting "
               "and Exposition on December 14, 2026."),
        meet="hematology.org: 68th ASH Annual Meeting December 12-15, 2026, New Orleans",
        meet_url="https://www.hematology.org/meetings/annual-meeting"),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    seen = 0
    for r in rows:
        f = FIX.get(r["id"])
        if not f:
            continue
        seen += 1
        d = r.setdefault("_d", {})
        if r["d"] == f["d"] and d.get("guided_window") == f["win"]:
            print("already", r["id"]); continue
        was = f'{r["d"]} ({r["dp"]}, {d.get("guided_label")})'
        r["d"], r["dp"] = f["d"], f["dp"]
        d.update(guided_precision=f["prec"], guided_window=f["win"], guided_label=f["label"], date_quote=f["quote"],
                 meeting_dates=f["meet"], meeting_dates_url=f["meet_url"])
        d.setdefault("date_history", []).append({"date": f["d"], "changed": DAY,
            "why": f"Tightened to the meeting the sponsor named ({f['meet']}). Was {was}."})
        d["red_team"] = (f"{DAY}: sponsor release re-opened and the meeting dates read on the organizer's site by an "
                         f"independent pass. " + str(d.get("red_team") or ""))[:900]
        print(f"{r['id']}: {was} -> {f['d']} {f['win']}")
    assert seen == len(FIX), f"expected {len(FIX)} rows, found {seen}"
    if not a.dry_run:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=True) + src[j:]
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)


if __name__ == "__main__":
    sys.exit(main())
