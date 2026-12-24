# -*- coding: utf-8 -*-
"""apply_1223f_dec31_readouts.py -- six readouts guided for 2026 that the companies reported Dec 21-22, 2026.

OMW 2026-12-23 (Eastern): the 23 readout rows whose guided window ends Dec 31, 2026 were checked against company
releases. Six were read on the company's own release (or the newswire's copy of it) and go Reported here, each with a
sponsor_release resolution and a readout_reported_manual.json entry in the release's own words:

  INCY  ruxolitinib cream TRuE-HS1 / TRuE-HS2 Phase 3 (HS)   Business Wire, Dec 21, 2026, 4:30 PM EST (after the close)
  BIOA  BGE-102 QUELL-CV Phase 2                              GlobeNewswire, Dec 22, 2026, 07:00 ET
  CGEM  CLN-978 multi-dose autoimmune data                    GlobeNewswire, Dec 22, 2026, 07:00 ET
  ALZN  AL001 MGH brain imaging study                         PR Newswire, Dec 21, 2026, 08:26 ET
  VRTX  VX-670 GALILEO Phase 1/2 interim                      Business Wire, Dec 21, 2026, 4:02 PM EST (after the close)

Red team 2026-12-24 (upkeep thread): the Vertex row linked BioSpace's copy; it now links Vertex's own release on Business
Wire (news.vrtx.com refused the read). Incyte and Vertex released after the 4 PM ET close on Dec 21, so their entries
carry released_after_close and build_readout_results.py measures the reaction on the next session's close against the
Dec 21 close, not on Dec 21's own close.
  NVS   ianalumab VAYHIT1 Phase 3 (1L ITP)                    Novartis media release, Dec 21, 2026 (no time printed)

MediciNova (COMBAT-ALS) and Protara (THRIVE-3) also reported, but their newswire pages could not be read from here;
they wait for the next run. Outcome words: "primary endpoint not met" only where the company says so (Novartis); the
rest are "reported", with no verdict beyond the company's sentence. Idempotent. Facts only, not investment advice.
RULE 1: dates and times as the releases print them.

    python apply_1223f_dec31_readouts.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = eastern_today().isoformat()

R = [
    dict(id="readout_incy_2026-12-31-ruxolitini", t="INCY", drug="ruxolitinib cream (Opzelura)", date="2026-12-21",
         outcome="reported",
         head="Incyte Reports Topline Results from Phase 3 TRuE-HS Program Evaluating Ruxolitinib Cream (Opzelura®) in "
              "Patients with Hidradenitis Suppurativa",
         url="https://www.businesswire.com/news/home/20261221740139/en/Incyte-Reports-Topline-Results-from-Phase-3-"
             "TRuE-HS-Program-Evaluating-Ruxolitinib-Cream-Opzelura-in-Patients-with-Hidradenitis-Suppurativa",
         quote="In TRuE-HS2, statistical significance was not met on the primary endpoint",
         when=("Business Wire, December 21, 2026, 4:30 PM EST (time as StockTitan's copy prints it; Business Wire's page "
               "prints none), after the 4:00 PM ET close"),
         after_close=True,
         extra="Per Incyte, the HiSCR75 primary endpoint was met in TRuE-HS1"),
    dict(id="readout_bioa_2026-12-31", t="BIOA", drug="BGE-102", date="2026-12-22", outcome="reported",
         head="BioAge Reports Positive Topline Phase 2 QUELL-CV Results for BGE-102, Demonstrating Deep and Sustained "
              "Reductions in Inflammation and Supporting Best-in-Class Potential",
         url="https://www.globenewswire.com/news-release/2026/12/22/3425842/0/en/bioage-reports-positive-topline-phase-2-"
             "quell-cv-results-for-bge-102-demonstrating-deep-and-sustained-reductions-in-inflammation-and-supporting-"
             "best-in-class-potential.html",
         quote="Median hsCRP reductions from baseline at Week 12 were 71% (30 mg), 78% (60 mg), and 71% (90 mg)",
         when="GlobeNewswire, December 22, 2026, 07:00 ET", extra=""),
    dict(id="readout_cgem_2026-12-31", t="CGEM", drug="CLN-978", date="2026-12-22", outcome="reported",
         head="Cullinan Therapeutics Showcases Deep and Durable Clinical Responses Across Three Autoimmune Diseases with "
              "CD19 T Cell Engager CLN-978",
         url="https://www.globenewswire.com/news-release/2026/12/22/3425857/0/en/cullinan-therapeutics-showcases-deep-"
             "and-durable-clinical-responses-across-three-autoimmune-diseases-with-cd19-t-cell-engager-cln-978.html",
         quote="all five patients receiving multiple doses of CLN-978 (20 µg MAD) experienced clinical benefit",
         when="GlobeNewswire, December 22, 2026, 07:00 ET", extra=""),
    dict(id="readout_alzn_2026-08-31", t="ALZN", drug="AL001", date="2026-12-21", outcome="reported",
         head="Alzamend Neuro Announces Full Data from Massachusetts General Hospital Brain Imaging Study: AL001 "
              "Bioequivalent to Lithium Carbonate in the Blood, with Favorable Trends in Brain Lithium Delivery",
         url="https://www.prnewswire.com/news-releases/alzamend-neuro-announces-full-data-from-massachusetts-general-"
             "hospital-brain-imaging-study-al001-bioequivalent-to-lithium-carbonate-in-the-blood-with-favorable-trends-"
             "in-brain-lithium-delivery-302972775.html",
         quote="Peak lithium concentration was numerically higher with AL001 in the whole brain (by about 11%)",
         when="PR Newswire, December 21, 2026, 08:26 ET", extra=""),
    dict(id="readout_vrtx_2026-12-31", t="VRTX", drug="VX-670", date="2026-12-21", outcome="reported",
         head="Vertex Provides Update on Phase 1/2 GALILEO Study of VX-670 in Myotonic Dystrophy Type 1",
         url="https://www.businesswire.com/news/home/20261221109635/en/Vertex-Provides-Update-on-Phase-12-GALILEO-"
             "Study-of-VX-670-in-Myotonic-Dystrophy-Type-1",
         quote="treatment with VX-670 at 12 mg/kg resulted in 24.5% mean splicing correction compared to baseline at Day 15",
         when=("Vertex release on Business Wire (BOSTON), December 21, 2026, 4:02 PM EST (time as StockTitan's copy prints "
               "it; Business Wire's page prints none), after the 4:00 PM ET close"),
         after_close=True,
         extra="Vertex says it expects to provide an update in the second half of 2027"),
    dict(id="readout_nvs_2026-12-31", t="NVS", drug="ianalumab (VAY736)", date="2026-12-21",
         outcome="primary endpoint not met",
         head="Novartis provides update on Phase III VAYHIT1 study of ianalumab in first-line immune thrombocytopenia",
         url="https://www.novartis.com/news/media-releases/novartis-provides-update-phase-iii-vayhit1-study-ianalumab-"
             "first-line-immune-thrombocytopenia",
         quote="The results numerically favored ianalumab but did not reach statistical significance.",
         when="Novartis media release, December 21, 2026 (no time printed)", extra=""),
]


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    have = {m["id"] for m in man["reported"]}
    n = nm = 0
    for f in R:
        r = by.get(f["id"])
        assert r is not None and r["t"] == f["t"] and r.get("type") == "Readout", f["id"]
        res = {"state": "sponsor_release", "date": f["date"], "headline": f["head"], "url": f["url"], "quote": f["quote"],
               "checked": DAY, "reviewed": DAY,
               "basis": f"read by hand {DAY}: {f['when']}; the release reports this trial and says “{f['quote']}”"}
        old = (r.get("_d") or {}).get("resolution") or {}
        if not (old.get("state") == "sponsor_release" and old.get("date") == f["date"] and old.get("reviewed")
                and old.get("url") == f["url"] and old.get("basis") == res["basis"]):
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {f['id']}: resolution -> sponsor_release {f['date']}")
        summ = (f"{r.get('company') or f['t']} reported this readout on {f['date']}: “{f['head']}” ({f['when']}). "
                f"Per the company, “{f['quote']}”" + (f"; {f['extra']}." if f["extra"] else "."))
        ent = {"id": f["id"], "t": f["t"], "drug": f["drug"], "reported_date": f["date"],
               "outcome": f["outcome"], "summary": summ, "source_url": f["url"],
               "guided_window": r["d"], "note": f"OMW {DAY}: Dec 31 guided-window check"}
        if f.get("after_close"):
            ent["released_after_close"] = True
        cur = next((m for m in man["reported"] if m["id"] == f["id"]), None)
        if cur is None:
            man["reported"].append(ent)
            nm += 1
        elif "Dec 31 guided-window check" in str(cur.get("note")) and {k: v for k, v in cur.items() if k != "note"} != {
                k: v for k, v in ent.items() if k != "note"}:
            cur.clear()
            cur.update(ent)
            nm += 1
    if dry:
        print(f"--dry-run: {n} resolutions, {nm} reported")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nm:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} resolutions, {nm} reported")
    return 0


if __name__ == "__main__":
    sys.exit(main())
