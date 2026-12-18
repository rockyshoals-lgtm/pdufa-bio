# -*- coding: utf-8 -*-
"""apply_1213_audit_names.py -- OMW 2026-12-13 (ET): checks from an outside audit, each read at the company source.

  pdufa_camrf_2026-12-18  Camurus CAM2029: the event page showed only the code. Camurus calls it Oclaiz in its
      US NDA releases of 9 Jan and 10 Jun 2026 (its 17 Jul 2026 release for the current review says only CAM2029), and
      Oczyesa in the EU (EC decision 30 Jun 2025) and UK (MHRA approval announced 28 Aug 2025).
  GILD anito-cel (Dec 23): Kite released 18-month iMMagine-1 results at ASH 2026 on Dec 12 (Business Wire) and
      restated the Dec 23, 2026 target action date. The audit's "100% manufacturing success" is a different study
      (GEM-AnitoFIRST); iMMagine-1's figure is 98%.

Shown on the event page as "Other names" and "Latest company data" (build_pdufa_event_pages.py). Idempotent.
Facts only, not investment advice.

    python apply_1213_audit_names.py [--dry-run]
"""
import argparse
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")

FIELDS = {
    "pdufa_camrf_2026-12-18": {
        "other_names": ("Oclaiz (name Camurus used for the US NDA in its Jan 9 and Jun 10, 2026 releases; its Jul 17, 2026 "
                        "release for this review uses only CAM2029); Oczyesa (EU and UK name)"),
        "other_names_source": [
            "https://news.cision.com/camurus-ab/r/camurus-announces-fda-acceptance-of-nda-resubmission-for-oclaiz--for-the-treatment-of-acromegaly,c4290495",
            "https://www.camurus.com/media/press-releases/2025/camurus-oczyesa-receives-marketing-authorization-for-treatment-of-acromegaly-in-the-eu/",
            "https://www.camurus.com/media/press-releases/2025/camurus-announces-approval-of-oczyesa-for-the-treatment-of-acromegaly-in-the-uk/",
            "https://news.cision.com/camurus-ab/r/camurus-provides-regulatory-update-on-the-us-nda-for-cam2029--oclaiz--in-acromegaly,c4361507",
            "https://www.camurus.com/media/press-releases/2026/camurus-nda-resubmission-for-cam2029-in-acromegaly-accepted-for-review-by-the-us-fda/",
        ],
        "other_names_quote": "Oclaiz™ (CAM2029), octreotide extended-release injection",
    },
}
GILD_ID = None  # resolved by ticker + date below
GILD = {
    "latest_data": ("ASH 2026, Dec 12: iMMagine-1 results with a minimum follow-up of 18 months; anito-cel was "
                    "successfully manufactured for 98% of patients (Kite release, Dec 12, 2026)"),
    "latest_data_source": "https://www.businesswire.com/news/home/20261211145322/en/",
    "latest_data_quote": "Anito-cel was successfully manufactured for 98% of patients.",
    "latest_data_checked": "2026-12-13",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    g = [r for r in rows if r.get("t") == "GILD" and r.get("type") == "PDUFA" and r.get("d") == "2026-12-23"]
    assert len(g) == 1, g
    todo = dict(FIELDS)
    todo[g[0]["id"]] = GILD
    n = 0
    for rid, f in todo.items():
        r = by.get(rid)
        assert r is not None, rid
        d = r.setdefault("_d", {})
        for k, v in f.items():
            if d.get(k) != v:
                d[k] = v
                n += 1
        print(f"  {rid}: {', '.join(f)}")
    if a.dry_run or not n:
        print(f"{'--dry-run: ' if a.dry_run else ''}{n} field(s) to change")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"done: {n} field(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
