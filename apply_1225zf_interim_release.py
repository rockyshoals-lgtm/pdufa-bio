# -*- coding: utf-8 -*-
"""apply_1225zf_interim_release.py -- record interim data released before two readout windows closed (idempotent).

Upkeep red team (2026-12-25): a passed-window label beside a trial whose company released interim data before the
window closed should say so, with the date and the release linked (readout_interim.py). Both rows read at source today:

- JSPR readout_jspr_2026-10-15 (NCT06162728, BEACON, briquilimab in chronic spontaneous urticaria, primary completion
  Jul 8, 2026): Jasper's GlobeNewswire release of Jan 8, 2026 reports updated BEACON data.
- RYTM readout_rytm_2026-10-15 (NCT06772597, Phase 2 open-label setmelanotide in Prader-Willi syndrome, 52 weeks,
  primary completion Nov 3, 2026): Rhythm's Jun 13, 2026 release (filed as exhibit 99.1 to its 8-K) presents interim
  six-month data and says "The 52-week trial remains ongoing". The release names no NCT; ClinicalTrials.gov lists
  NCT06772597 as Rhythm's only Phase 2 open-label setmelanotide trial in Prader-Willi syndrome, 52 weeks of dosing.

Upkeep red team, second pass (2026-12-25): two rows I had marked "Results released" (#942) overstate what the company
released. One moves from _d.resolution to _d.interim_release, with a /corrections entry, and leaves
readout_reported_manual.json:

- CRDF readout_crdf_2026-11-15 (NCT06106308, CRDF-004, registry primary completion Apr 16, 2027, estimated): Cardiff's
  Jun 2, 2026 ASCO release reports "Data Highlights from the ongoing Phase 2 trial (Data cut: March 18, 2026)".
(Precision's Nov 5, 2026 DSMB release for DTIL's FUNCTION-DMD row stays a sponsor release: upkeep's red team read it as
the guided "Initial safety data", which the Nov 3 release had targeted for year-end 2026.)

Then re-runs apply_1225zd_screener_marks so /screener's DATA carries the same words (patched in place).
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CHECKED = "2026-12-25"
ROWS = {
    "readout_jspr_2026-10-15": {
        "date": "2026-01-08",
        "url": "https://www.globenewswire.com/news-release/2026/01/08/3215192/0/en/Jasper-Therapeutics-Reports-Positive-"
               "Updated-Data-from-Briquilimab-Studies-in-Chronic-Spontaneous-Urticaria.html",
        "headline": "Jasper Therapeutics Reports Positive Updated Data from Briquilimab Studies in Chronic Spontaneous "
                    "Urticaria",
        "checked": CHECKED,
    },
    "readout_rytm_2026-10-15": {
        "date": "2026-06-13",
        "url": "https://www.sec.gov/Archives/edgar/data/0001649904/000162828026043170/ex991rytmprpwsatendo2026.htm",
        "headline": "Rhythm Pharmaceuticals Presents Positive Interim Six-month Data from Phase 2 Trial of Setmelanotide "
                    "in Patients with Prader-Willi Syndrome (PWS) at ENDO 2026",
        "quote": "The 52-week trial remains ongoing, and 17 patients remain on active therapy as of June 12, 2026.",
        "source": "Rhythm release, Boston, Jun 13, 2026 (exhibit 99.1 to its Form 8-K)",
        "checked": CHECKED,
    },
}


MOVE = {
    "readout_crdf_2026-11-15": "Cardiff release (GlobeNewswire, San Diego, Jun 2, 2026; read on BioSpace's copy), naming "
                               "NCT06106308 (CRDF-004): \u201cData Highlights from the ongoing Phase 2 trial (Data cut: "
                               "March 18, 2026)\u201d",
}
CORR = os.path.join(HERE, "_corrections.json")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
ENTRIES = [
    {"date": "2026-12-25", "page": "/ticker/CRDF",
     "was": ("Cardiff Oncology's CRDF-004 trial of onvansertib in first-line RAS-mutated colorectal cancer "
             "(NCT06106308), whose registry primary completion is Apr 16, 2027, was marked \u201cResults released Jun 2, "
             "2026\u201d, and the onvansertib page and /readouts listed it as reported on that day."),
     "now": ("Interim data released Jun 2, 2026: Cardiff's ASCO release reports data from \u201cthe ongoing Phase 2 "
             "trial (Data cut: March 18, 2026)\u201d. The trial's April 2027 window is still open."),
     "source": ("Cardiff Oncology press release, Jun 2, 2026 (GlobeNewswire; BioSpace copy): https://www.biospace.com/"
                "press-releases/cardiff-oncology-announces-presentation-of-positive-results-from-its-randomized-"
                "controlled-phase-2-trial-of-onvansertib-in-first-line-ras-mutated-mcrc-at-the-2026-asco-annual-meeting; "
                "ClinicalTrials.gov NCT06106308")},
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    for r in rows:
        d = r.get("_d") or {}
        res = d.get("resolution") or {}
        if r.get("id") in MOVE and res.get("state") == "sponsor_release":
            d["interim_release"] = {"date": res["date"], "url": res["url"], "headline": res.get("headline"),
                                    "basis": MOVE[r["id"]], "checked": CHECKED,
                                    "was_resolution": "sponsor_release (marked results released; moved 2026-12-25)"}
            del d["resolution"]
            n += 1
        want = ROWS.get(r.get("id"))
        if want and (r.get("_d") or {}).get("interim_release") != want:
            r.setdefault("_d", {})["interim_release"] = dict(want)
            n += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print(f"{n} interim release(s) recorded")
    craw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(craw)
    m = 0
    for e in ENTRIES:
        if not any(x.get("page") == e["page"] and x.get("date") == e["date"] and "Interim data released" in x.get("now", "")
                   for x in cor["entries"]):
            cor["entries"].append(e)
            m += 1
    if m:
        io.open(CORR, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
    print(f"{m} /corrections entr(ies) added")
    mraw = io.open(MANUAL, encoding="utf-8").read()
    man = json.loads(mraw)
    keep = [e for e in man["reported"] if e.get("id") not in MOVE]
    if len(keep) != len(man["reported"]):
        print(f"{len(man['reported']) - len(keep)} reported entr(ies) dropped for rows now interim")
        man["reported"] = keep
        io.open(MANUAL, "w", encoding="utf-8").write(
            json.dumps(man, indent=1, ensure_ascii=mraw.isascii()) + ("\n" if mraw.endswith("\n") else ""))
    import apply_1225zd_screener_marks
    apply_1225zd_screener_marks.main()


if __name__ == "__main__":
    main()
