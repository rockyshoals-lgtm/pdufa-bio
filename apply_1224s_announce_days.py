# -*- coding: utf-8 -*-
"""apply_1224s_announce_days.py -- Mineralys and Gilead decision rows carry their announcement day (OMW 2026-12-24).

Each row's dcd is the FDA's own action day, but the company announced a business day later, so the calendar feeds
(pdufa.ics, calendar.ics and the per-ticker feeds) said only "The FDA acted on ..." with no announcement day.
`_d.announcement_date` (read by build_pdufa_ics.py, build_calendar_feed.py and the other builders since #848) now holds
the release's own date, each read at the company's site on 2026-12-24 (ET):
  * Mineralys, Lohypto (lorundrostat): release dated December 21, 2026, 7:00 a.m. EST; FDA action December 18, 2026.
  * Gilead / Arcellx, ZENDDMYA (anito-cel): release dated December 22, 2026; FDA action December 21, 2026.
The pages already show both days. Idempotent. Facts only.

    python apply_1224s_announce_days.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
FIX = {
    "pdufa_mlys_2026-12-22": ("2026-12-18", "2026-12-21",
                              "https://ir.mineralystx.com/news-events/press-releases/detail/132/fda-approves-mineralys-therapeutics-lohypto"),
    "pdufa_gild_2026-12-23": ("2026-12-21", "2026-12-22",
                              "https://investors.gilead.com/news/news-details/2026/FDA-Approves-ZENDDMYA-anitocabtagene-autoleucel-or-anito-cel-a-Single-Infusion-CAR-T-Cell-Therapy-for-Relapsed-or-Refractory-Multiple-Myeloma/default.aspx"),
}


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    for r in rows:
        if r["id"] in FIX:
            fad, ann, url = FIX[r["id"]]
            dd = r.setdefault("_d", {})
            assert r["dcd"] == fad and str(dd.get("fda_action_date") or "")[:10] == fad, r["id"]
            if dd.get("announcement_date") != ann:
                dd["announcement_date"] = ann
                dd.setdefault("announcement_source_url", url)
                n += 1
                print(f"  {r['id']}: FDA acted {fad}, announced {ann}")
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"done: {n} row(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
