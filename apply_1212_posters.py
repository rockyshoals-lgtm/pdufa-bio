# -*- coding: utf-8 -*-
"""apply_1212_posters.py -- OMW 2026-12-11/12 (ET): three passed congress readouts the site still showed as
"Scheduled date passed, no company results release found".

  readout_cgon_2026-12-04-cretostimo  CG Oncology, cretostimogene BOND-003 Cohort P 12-month update, SUO 2026 poster
      323, Fri Dec 4, 2026, 1:15-2:15 p.m. PT (= 4:15-5:15 p.m. ET). CG Oncology's Congress Hub links the poster PDF.
      Its Dec 4 press release covers PIVOT-006 and CORE-008 Cohort CX, not Cohort P.
  readout_bctx_2026-12-11-briaimt     BriaCell, Bria-ABC Phase 3 (arms pooled, blinded), prior checkpoint inhibitor
      exposure, SABCS 2026 poster P5-13-20, Fri Dec 11, 2026, 12:30-2:00 PM CST (= 1:30-3:00 PM ET).
  readout_bctx_2026-12-11-briaimt-2   BriaCell, Bria-ABC lesion responses by metastatic site, SABCS 2026 poster
      P5-10-11, same session. BriaCell reported both analyses in its Dec 11, 2026, 07:30 ET release (GlobeNewswire) "BriaCell
      Highlights 24-Month Phase 2 Response and New Phase 3 Clinical Analyses at SABCS 2026", so both rows go
      Reported on Dec 11 with that release as the source (found by the red team; first pass missed it).

The CG Oncology poster gets the apply_1209_sweep.py convention: resolution sponsor_release, kind "presentation",
served as "Company-posted presentation DATE". The BriaCell rows get a plain sponsor_release resolution plus a
readout_reported_manual.json entry (outcome "reported": the analyses pool both arms, blinded, and BriaCell says the
lesion findings "cannot be attributed to Bria-IMT", so no verdict is given). One /corrections entry each.

Idempotent. Facts only, not investment advice. RULE 1: times as the companies state them, Eastern given beside them.

    python apply_1212_posters.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2026-12-11"  # ET day of the check (UTC was already Dec 12)

POSTERS = {
    "readout_cgon_2026-12-04-cretostimo": {
        "t": "CGON",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-12-04",
        "headline": ("Updated Results From BOND-003 Cohort P: A Multi-National, Single-Arm Study of Intravesical "
                     "Cretostimogene Grenadenorepvec for Treatment of High-Risk BCG-Unresponsive NMIBC With "
                     "High-Grade Ta/T1 Without CIS (SUO 2026 poster)"),
        "url": "https://cgoncology.com/wp-content/uploads/2026/12/SUO_2026_BOND-003_Cohort_P_12-Month_Poster.pdf",
        "page": "https://cgoncology.com/abstracts-and-presentations/",
        "quote": "Encouraging HG-EFS was observed in both HG Ta and higher-risk HG T1 disease",
        "note": ("Poster 323, Dec 4, 2026, 1:15-2:15 p.m. PT (4:15-5:15 p.m. ET), SUO 2026, San Diego. Posted on CG "
                 "Oncology's Congress Hub. The poster gives 12-month high-grade event-free survival of 65.8% (95% CI "
                 "51.3%-77.0%) with 55 patients in the efficacy population. CG Oncology's Dec 4 press release covers PIVOT-006 "
                 "and CORE-008 Cohort CX, not this poster."),
        "corr_was": ("CG Oncology's BOND-003 Cohort P poster at SUO 2026 (Dec 4) showed as “Scheduled date passed” "
                     "with no company results release found."),
        "corr_now": ("Shown as a company-posted presentation of Dec 4, 2026, linking the poster CG Oncology posted on "
                     "its Congress Hub, with the poster's own conclusion."),
        "corr_src": ("CG Oncology Congress Hub, “SUO 2026 – BOND-003 Cohort P 12-Month Poster” "
                     "(https://cgoncology.com/abstracts-and-presentations/)"),
    },
}

BRIA_URL = ("https://www.globenewswire.com/news-release/2026/12/11/3419853/0/en/"
            "briacell-highlights-24-month-phase-2-response-and-new-phase-3-clinical-analyses-at-sabcs-2026.html")
BRIA_HEAD = "BriaCell Highlights 24-Month Phase 2 Response and New Phase 3 Clinical Analyses at SABCS® 2026"
BRIA_SRC = f"BriaCell press release, GlobeNewswire, December 11, 2026, 07:30 ET ({BRIA_URL})"

RELEASES = {
    "readout_bctx_2026-12-11-briaimt": {
        "t": "BCTX", "drug": "Bria-IMT", "date": "2026-12-11",
        "quote": "Median progression-free survival was 2.3 versus 3.1 months",
        "what": "prior checkpoint inhibitor exposure analysis (SABCS 2026 poster P5-13-20)",
        "corr_was": ("BriaCell's Bria-ABC poster P5-13-20 at SABCS 2026 (Dec 11) showed as “Scheduled date passed” "
                     "with no company results release found."),
        "corr_now": ("Reported Dec 11, 2026: BriaCell's release gives median overall survival of 8.2 months in "
                     "patients with prior checkpoint inhibitor therapy versus 14.1 months without, in a pooled, blinded "
                     "Phase 3 analysis that does not compare Bria-IMT with control."),
    },
    "readout_bctx_2026-12-11-briaimt-2": {
        "t": "BCTX", "drug": "Bria-IMT", "date": "2026-12-11",
        "quote": ("lesion shrinkage of any magnitude occurred in 42.4% of lung lesions and 41.3% of lymph node "
                  "lesions"),
        "what": "lesion responses by metastatic site (SABCS 2026 poster P5-10-11)",
        "corr_was": ("BriaCell's Bria-ABC poster P5-10-11 at SABCS 2026 (Dec 11) showed as “Scheduled date passed” "
                     "with no company results release found."),
        "corr_now": ("Reported Dec 11, 2026: BriaCell's release says lesion shrinkage of any size occurred in 42.4% of "
                     "lung and 41.3% of lymph node lesions versus 35.2% of liver lesions, and that because treatment "
                     "groups were pooled the findings cannot be attributed to Bria-IMT."),
    },
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, f in POSTERS.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout" and r.get("d") == f["date"], rid
        res = {k: v for k, v in f.items() if k != "t" and not k.startswith("corr_")}
        res.update({"checked": DAY, "reviewed": DAY,
                    "basis": "company's own posting of the presentation, read by hand and by an independent red team"})
        if (r.get("_d") or {}).get("resolution") != res:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> sponsor_release (presentation) {f['date']}")
        else:
            print(f"  {rid}: already current")
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    have_man = {m["id"] for m in man["reported"]}
    nm = 0
    for rid, f in RELEASES.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout" and r.get("d") == f["date"], rid
        res = {"state": "sponsor_release", "date": f["date"], "headline": BRIA_HEAD, "url": BRIA_URL,
               "checked": DAY, "reviewed": DAY,
               "basis": (f"read by hand {DAY} and by an independent red team: the release reports the {f['what']} "
                         f"and says “{f['quote']}”; pooled, blinded Phase 3 data, no verdict given")}
        if (r.get("_d") or {}).get("resolution") != res:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> sponsor_release {f['date']}")
        if rid not in have_man:
            man["reported"].append({"id": rid, "t": f["t"], "drug": f["drug"], "reported_date": f["date"],
                                    "outcome": "reported",
                                    "summary": (f"BriaCell Therapeutics reported the {f['what']} on {f['date']}: "
                                                f"“{f['quote']}” (pooled, blinded Phase 3 Bria-ABC data; company "
                                                "press release “" + BRIA_HEAD + "”)."),
                                    "source_url": BRIA_URL, "guided_window": f["date"],
                                    "note": f"OMW {DAY}: red-teamed against the release and the poster"})
            nm += 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    adds = [(f, f["corr_src"]) for f in POSTERS.values()] + [(f, BRIA_SRC) for f in RELEASES.values()]
    for f, source in adds:
        key = (DAY, f"/ticker/{f['t']}", f["corr_was"])
        if key not in have:
            corr["entries"].append({"date": DAY, "page": key[1], "was": f["corr_was"], "now": f["corr_now"],
                                    "source": source})
            nc += 1
    if a.dry_run:
        print(f"--dry-run: nothing written ({n} resolutions, {nm} reported, {nc} corrections)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nm:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} resolutions, {nm} reported, {nc} corrections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
