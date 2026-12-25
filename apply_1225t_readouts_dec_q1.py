# -*- coding: utf-8 -*-
"""apply_1225t_readouts_dec_q1.py -- readout rows whose windows end by June 30, 2027, checked at their sources.

OMW 2026-12-25 (read 2026-12-25 UTC; dates as the sources print them, RULE 1). All 120 readout rows the site shows as
upcoming with a window ending by 2027-03-31 (23 ending Dec 31, 2026, 96 in Jan-Mar 2027, and one whose window had
passed), and the 136 ending April-June 2027, were read against the sponsor's newest release or filing, or the ClinicalTrials.gov record. 110 and 133 held as they
stood; Bristol Myers Squibb delocamten ("2026") was confirmed on the SEC copy of BMS's Oct 29, 2026 deck, which it now
cites (apply_1225u_readouts_h2.py). Here:

Reported (sponsor_release, with a readout_reported_manual.json entry in the release's own words):
  MRNA mRNA-3927 Paramount registrational study (propionic acidemia): GlobeNewswire, December 24, 2026 11:12 ET.
  DTIL PBGENE-DMD FUNCTION-DMD initial safety data: Precision BioSciences 8-K exhibit, November 5, 2026 (positive DSMB
       safety review, first patient through week eight; "safety and efficacy updates ... throughout 2027").
Stopped (company_stopped):
  IMMP eftilagimod alfa AIPAC-003 (NCT05747794): registry status Terminated, "Sponsor Decision"; primary completion
       2026-04-30, study completion 2026-06-30, no results posted. The row showed a window that ended April 30, 2026.
Reported, also: CRDF onvansertib CRDF-004 (NCT06106308, the Estimated row dated by the registry's April 2027 primary
       completion): Cardiff presented the randomized Phase 2 results on June 2, 2026 (ASCO) and says the trial
       "achieved its primary goal of selecting the efficacious and safe dose" (August 11, 2026).
Corrected:
  RARE DTX301 Enh3ance H1 2027: the first primary endpoint (Week 36) was reported Mar 12, 2026; the H1 2027 readout is
       the second primary endpoint (Ultragenyx, Nov 3, 2026). The row now names it.
  AZN  TROPION-Lung08: the appendix says "non-squamous NSCLC"; the indication now says so.
  DNLI zafinofusp alfa "additional data at a medical congress", Q1 2027: Denali's December 7, 2026 release (8-K
       EX-99.1) names the congress, WORLDSymposium 2027, Jan. 31-Feb. 4; the row now cites it. Window unchanged.
  TECX TX45 APEX topline: "Topline results are expected by the end of January 2027" (8-K, Nov 5, 2026); the row was
       labelled year precision. It is now a January 2027 window (month), same last day.
  Indications from the sponsor's own source: HRMY BP-205 Phase 1b ("sleep-deprived healthy volunteer data", Q3 2026
       deck), IBIO IBIO-600 ("adults with overweight and obesity", June 2, 2026 release), MSLE BASECAMP (forazapadin
       "in 53 ambulatory boys with DMD", Nov 12, 2026), OLMA OPERA-01 ("second- and third-line metastatic breast
       cancer", Nov 10, 2026; its quote is now verbatim).
Idempotent. Facts only, not investment advice.

    python apply_1225t_readouts_dec_q1.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2026-12-25"

REPORTED = [
    dict(id="readout_mrna_2026-12-31", t="MRNA", drug="mRNA-3927", date="2026-12-24", outcome="reported",
         head="Moderna and Recordati Announce Positive Results from Pivotal Study of mRNA-3927 in Propionic Acidemia",
         url="https://www.globenewswire.com/news-release/2026/12/24/3427316/0/en/moderna-and-recordati-announce-positive-"
             "results-from-pivotal-study-of-mrna-3927-in-propionic-acidemia.html",
         quote="mRNA-3927 demonstrated statistically significant and clinically meaningful reductions",
         when="GlobeNewswire, December 24, 2026, 11:12 ET",
         extra="per the release, the annualized rate of metabolic decompensation events fell 54% and PA-related "
               "hospitalizations 52% against participants' own pretreatment period (Paramount, P101 Part 2)"),
    dict(id="readout_dtil_2026-12-31", t="DTIL", drug="PBGENE-DMD", date="2026-11-05", outcome="reported",
         head="Precision BioSciences Announces Positive DSMB Safety Review Supporting Additional PBGENE-DMD Dosing in "
              "Phase 1/2 FUNCTION-DMD Study",
         url="https://www.sec.gov/Archives/edgar/data/1357874/000162828026070542/ex993dmddsmbsafetyreview11.htm",
         quote="No serious adverse events or adverse events of special interest were reported in the first patient "
               "through week eight.",
         when="Precision BioSciences release (8-K exhibit 99.3), Durham, N.C., November 5, 2026 (no time printed)",
         extra="the company says it expects to provide safety and efficacy updates from FUNCTION-DMD throughout 2027"),
    dict(id="readout_crdf_2026-11-15", t="CRDF", drug="onvansertib", date="2026-06-02", outcome="reported",
         head="Cardiff Oncology Announces Presentation of Positive Results from its Randomized, Controlled Phase 2 Trial "
              "of Onvansertib in First-Line RAS-Mutated mCRC at the 2026 ASCO Annual Meeting",
         url="https://www.biospace.com/press-releases/cardiff-oncology-announces-presentation-of-positive-results-from-"
             "its-randomized-controlled-phase-2-trial-of-onvansertib-in-first-line-ras-mutated-mcrc-at-the-2026-asco-"
             "annual-meeting",
         quote="confirmed objective response rate of 72.2% (13/18), compared with 42.1% (8/19) for FOLFIRI/bev alone",
         when=("Cardiff Oncology release (GlobeNewswire, San Diego, June 2, 2026, no time printed; read on BioSpace's "
               "copy), which names NCT06106308 (CRDF-004)"),
         extra=("Cardiff's August 11, 2026 release says the trial \u201cachieved its primary goal of selecting the "
                "efficacious and safe dose of onvansertib plus SoC regimen\u201d; ClinicalTrials.gov still lists primary "
                "completion in April 2027")),
]
STOPPED = {
    "readout_immp_2026-10-15": {
        "state": "company_stopped", "date": "2026-06-30",
        "url": "https://clinicaltrials.gov/study/NCT05747794",
        "quote": "Sponsor Decision",
        "basis": ("read 2026-12-25: ClinicalTrials.gov lists NCT05747794 (AIPAC-003) as Terminated, why stopped "
                  "\"Sponsor Decision\", primary completion 2026-04-30 (actual), study completion 2026-06-30, no results "
                  "posted; Immutep's quarterly activities report of October 29, 2026 says the trial closed effective "
                  "30 June 2026"),
        "checked": DAY, "reviewed": DAY},
}
DNLI_URL = "https://www.sec.gov/Archives/edgar/data/0001714899/000171489926000123/ex9912026pressrelease12726.htm"
EDITS = {
    "readout_dnli_2027-03-31": {"source": "Denali Therapeutics 8-K, December 7, 2026 (EX-99.1)",
                                "source_url": DNLI_URL,
                                "source_quote": ("Detailed results from the study will be presented at WORLD Symposium "
                                                 "\u2122 2027, held Jan. 31-Feb. 4 in San Diego, California.")},
    "readout_hrmy_2027-03-31": {"indication": "Sleep-deprived healthy volunteers (Phase 1b)"},
    "readout_ibio_2027-03-31": {"indication": "Adults with overweight and obesity"},
    "readout_msle_2026-09-30": {"indication": "Duchenne muscular dystrophy (DMD)"},
    "readout_azn_2027-06-30-datopotama-2": {"indication": "1L PD-L1 >=50% non-squamous NSCLC"},
    "readout_olma_2026-06-15": {"indication": "ER+/HER2- metastatic breast cancer (second and third line)",
                                "source_quote": ("On track to announce top-line data from the pivotal Phase 3 OPERA-01 "
                                                 "trial in the first quarter of 2027")},
}


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = nm = 0
    for f in REPORTED:
        r = by[f["id"]]
        assert r["t"] == f["t"] and r.get("type") == "Readout", f["id"]
        res = {"state": "sponsor_release", "date": f["date"], "headline": f["head"], "url": f["url"],
               "quote": f["quote"], "checked": DAY, "reviewed": DAY,
               "basis": f"read by hand {DAY}: {f['when']}; the release reports this trial and says \u201c{f['quote']}\u201d"}
        if r.setdefault("_d", {}).get("resolution") != res:
            r["_d"]["resolution"] = res
            n += 1
        summ = (f"{r.get('company') or f['t']} reported this readout on {f['date']}: \u201c{f['head']}\u201d "
                f"({f['when']}). Per the company, \u201c{f['quote']}\u201d" + (f"; {f['extra']}." if f["extra"] else ""))
        ent = {"id": f["id"], "t": f["t"], "drug": f["drug"], "reported_date": f["date"], "outcome": f["outcome"],
               "summary": summ, "source_url": f["url"], "guided_window": r["d"],
               "note": f"OMW {DAY}: windows ending by March 31, 2027 checked"}
        cur = next((m for m in man["reported"] if m["id"] == f["id"]), None)
        if cur is None:
            man["reported"].append(ent)
            nm += 1
        elif cur != ent:
            cur.clear()
            cur.update(ent)
            nm += 1
    for rid, res in STOPPED.items():
        r = by[rid]
        if r.setdefault("_d", {}).get("resolution") != res:
            r["_d"]["resolution"] = res
            n += 1
    for rid, kv in EDITS.items():
        d = by[rid].setdefault("_d", {})
        for k, v in kv.items():
            if d.get(k) != v:
                d[k] = v
                n += 1
    r = by["readout_rare_2027-06-30"]
    nm_new = ("DTX301 (avalotcagene ontaparvovec) Enh3ance (Phase 3) second primary endpoint data (ammonia scavenger and "
              "dietary management reduction)")
    if r.get("name") != nm_new:
        r["name"] = nm_new
        r["_d"]["source_quote"] = ("to evaluate the second primary endpoint of the reduction in the use of ammonia "
                                   "scavengers and dietary management. ... Data are expected in the first half of 2027.")
        n += 1
    r = by["readout_tecx_2027-01-31"]
    if r.get("dp") != "month":
        r["_d"].setdefault("date_history", []).append(
            {"date": "2027-01-15", "changed": DAY,
             "why": "Tectonic's 8-K of Nov 5, 2026: \u201cTopline results are expected by the end of January 2027.\u201d "
                    "The row was labelled year precision; it is a January 2027 window, same last day."})
        r["d"], r["dp"] = "2027-01-15", "month"
        n += 1
    print(f"{n} change(s), {nm} reported entr(ies)")
    if dry:
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nm:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
