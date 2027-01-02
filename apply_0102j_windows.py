# -*- coding: utf-8 -*-
"""apply_0102j_windows.py -- company-stated Phase 3 or pivotal data windows in 2027-2029 that pdufa.bio did not list,
found by an OMW window pass on the Eastern day Jan 2, 2027 (the unopened EDGAR leads in r0102i/win2028.md).

Every source was read with WebFetch on the Eastern day Jan 2, 2027 (the fetch tool served stored copies of the SEC
documents); EDGAR full-text search (efts.sec.gov) found the leads and any newer statement. Quotes are the companies'
own words. RULE 1: the dates are the companies' calendar words; reads ~10:30-12:30 UTC Jan 2, 2027 = 5:30-7:30 AM ET
Jan 2 = 2:30-4:30 AM PT Jan 2. All three companies still trade on Nasdaq; none is a target in acquisitions.json, and
no Form 25 or 15 for them turned up in the full-text searches below.

1. readout_nvcr_2029-06-30-keynote-d58 (NVCR, 2029-H1). Novocure (Nasdaq: NVCR) 8-K exhibit 99.1, filed
   2026-12-03, dateline "BAAR, Switzerland - December 2, 2026":
   https://www.sec.gov/Archives/edgar/data/1645113/000164511326000088/d58lpipr.htm
   Subheadline "Novocure anticipates topline data readout from KEYNOTE D58 in the first half of 2029"; body "Novocure
   anticipates topline data from KEYNOTE D58 will be available in the first half of 2029." Phase 3, randomized,
   double-blind, placebo-controlled; Tumor Treating Fields plus maintenance temozolomide with pembrolizumab or
   placebo, newly diagnosed glioblastoma; 767 patients randomized 2:1; primary endpoint overall survival;
   NCT06556563; collaboration with MSD. The release also plans "a pre-specified interim readout once a
   protocol-defined number of overall survival events has occurred" with timing "dependent on the rate of the
   events" (no date, so no row for it). EDGAR full text "KEYNOTE D58" Dec 3, 2026 to Jan 4, 2027: only this 8-K.
   The site's only other open NVCR readout (readout_nvcr_2027-08-15, NCT05764954, early-stage lung adenocarcinoma)
   is a different trial.

2. readout_oakh_2029-12-31-beacon (OAKH, 2029, "early 2029"). Oak Hill Bio Inc. (Nasdaq: OAKH; the former SPAC
   Research Alliance Corp. III, RACC, CIK 2118032), 424B3 prospectus, "The date of this prospectus is December 30,
   2026": https://www.sec.gov/Archives/edgar/data/2118032/000119312526515362/d110498d424b3.htm
   "We expect initial top-line data in early 2029, and if the trial is successful, an NDA submission in the second
   half of 2029." BEACON: "In June 2026, Legacy OHB initiated BEACON, a pivotal Phase 3 clinical trial evaluating
   rugonersen in pediatric and adult participants with Angelman syndrome, and we are currently enrolling
   participants." Listing: "Our common stock is listed on the Nasdaq Capital Market under the symbol "OAKH"." The
   8-K exhibit 99.4 of Dec 23, 2026 (closing release, "report topline data in early 2029") says the same:
   https://www.sec.gov/Archives/edgar/data/2118032/000119312526508575/d25705dex994.htm
   EDGAR full text "Oak Hill Bio" Dec 1, 2026 to Jan 4, 2027: the 424B3 (Dec 30) is the newest document; Form 4s of
   Dec 29 carry ticker OAKH; EFFECT notices Dec 28 and Dec 30. The one 15-15D (Dec 23) is OHB Pediatrics Ltd., a
   different registrant (CIK 2148593), not Oak Hill Bio. First OAKH row on the site; no rugonersen row on the site
   or on PR 1097's branch.

3. readout_obio_2027-06-30-backbeat (OBIO, 2027-Q2). Orchestra BioMed Holdings, Inc. (Nasdaq: OBIO) 8-K exhibit
   99.1, "NEW HOPE, Pa., Oct. 1, 2026": https://www.sec.gov/Archives/edgar/data/1814114/000110465926112586/tm2626728d1_ex99-1.htm
   Bullet: "Company reiterates prior guidance: primary endpoint data to be submitted for late-breaking presentation
   consideration at a major cardiovascular conference in Q2 2027". Body: "Orchestra BioMed and Medtronic intend to
   submit the BACKBEAT Trial's primary endpoint results for consideration as a late-breaking clinical trial
   presentation at a major cardiovascular conference in the second quarter of 2027." BACKBEAT (NCT06059638):
   global, randomized, double-blind pivotal trial of AVIM Therapy (bioelectronic therapy used with a dual-chamber
   pacemaker) in pacemaker-indicated patients with uncontrolled hypertension; 330 randomized as of Sep 30, 2026.
   The Sep 2026 corporate overview (8-K exhibit 99.1, filed 2026-09-08) says "Targeting primary data readout in Q2
   2027". Newer filings (Nov 5 offering releases, Nov 10 10-Q) give no other timing. First OBIO row on the site.

No /corrections entry: nothing published was wrong (all rows are new). Rejected leads are in the notes file
(r0102j/win2.md).

Idempotent. Facts only, not investment advice.

    python apply_0102j_windows.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"          # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T12:00:00Z"
SWEEP = (f"{DAY}: found by an OMW window pass (EDGAR full-text search, 8-K, 6-K and 424B3, Sep 1, 2026 to Jan 4, "
         "2027); quote, program, timing and date copied from the company's own statement, re-read word for word by a "
         "red-team pass; the ticker still trades (no Form 25 or 15, not a target in acquisitions.json). ")

PRECISION = {"quarter": ("quarter", "quarter"), "half": ("year", "half"), "year": ("year", "year")}


def row(rid, t, company, d, prec, window, label, name, ta, url, form, filed, quote, described, indication,
        program, trial, red, listing, dupkey, source="company guidance (SEC filing)"):
    dp, gp = PRECISION[prec]
    dd = {
        "nct_id": None,
        "indication": indication,
        "market_cap_usd": None,
        "program": program,
        "trial": trial,
        "guided_precision": gp,
        "guided_window": window,
        "guided_label": label,
        "guided_form": form,
        "guided_filed": filed,
        "guidance_text": quote,
        "source_url": url,
        "source": source,
        "readout_described": described,
        "date_quote": quote,
        "red_team": SWEEP + red,
        "date_history": [{"date": d, "note": f"created {DAY} from the company's own statement ({form} {filed})"}],
        "ta_basis": f"indication named in company source: {indication}",
        "listing": listing,
    }
    return dupkey, {"id": rid, "t": t, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout",
                    "ta": ta, "cap": "", "st": "Guided", "url": url, "ua": UA, "_d": dd}


NVCR_URL = "https://www.sec.gov/Archives/edgar/data/1645113/000164511326000088/d58lpipr.htm"
OAKH_URL = "https://www.sec.gov/Archives/edgar/data/2118032/000119312526515362/d110498d424b3.htm"
OBIO_URL = "https://www.sec.gov/Archives/edgar/data/1814114/000110465926112586/tm2626728d1_ex99-1.htm"

ROWS = [
    row("readout_nvcr_2029-06-30-keynote-d58", "NVCR", "NovoCure Limited", "2029-06-30", "half", "2029-H1",
        "first half of 2029", "TTFields + pembrolizumab Phase 3 KEYNOTE D58 topline (newly diagnosed glioblastoma)",
        "Oncology", NVCR_URL, "8-K exhibit 99.1 (KEYNOTE D58 enrollment release)", "2026-12-03",
        "Novocure anticipates topline data from KEYNOTE D58 will be available in the first half of 2029.",
        "topline data", "newly diagnosed glioblastoma",
        "Tumor Treating Fields (TTFields) with maintenance temozolomide, plus pembrolizumab (KEYTRUDA) or placebo",
        "KEYNOTE D58 (Phase 3, randomized, double-blind, placebo-controlled; 767 patients; NCT06556563)",
        "Release dated \u201cDecember 2, 2026\u201d (Baar, Switzerland); its subheadline reads \u201cNovocure anticipates "
        "topline data readout from KEYNOTE D58 in the first half of 2029\u201d. The release says enrollment is "
        "complete (767 patients randomized 2:1), the primary endpoint is overall survival, and the trial runs under "
        "a clinical collaboration with MSD. It also plans \u201ca pre-specified interim readout once a "
        "protocol-defined number of overall survival events has occurred\u201d, timing \u201cdependent on the rate "
        "of the events\u201d: no date, so no row for the interim. EDGAR full text \u201cKEYNOTE D58\u201d Dec 3, 2026 "
        "to Jan 4, 2027: only this 8-K. The open NVCR row readout_nvcr_2027-08-15 (NCT05764954, early-stage lung "
        "adenocarcinoma) is a different trial.",
        "Nasdaq: NVCR (release: \u201cNovocure (Nasdaq: NVCR)\u201d)", "keynote d58"),
    row("readout_oakh_2029-12-31-beacon", "OAKH", "Oak Hill Bio Inc.", "2029-12-31", "year", "2029", "early 2029",
        "rugonersen (OHB-724) Phase 3 BEACON initial topline (Angelman syndrome)", "Rare disease", OAKH_URL,
        "424B3 prospectus (dated December 30, 2026)", "2026-12-30",
        "We expect initial top-line data in early 2029, and if the trial is successful, an NDA submission in the "
        "second half of 2029.",
        "initial top-line data", "Angelman syndrome", "rugonersen (OHB-724), antisense oligonucleotide",
        "BEACON (pivotal Phase 3, pediatric and adult participants; enrolling)",
        "The prospectus says \u201cIn June 2026, Legacy OHB initiated BEACON, a pivotal Phase 3 clinical trial "
        "evaluating rugonersen in pediatric and adult participants with Angelman syndrome, and we are currently "
        "enrolling participants.\u201d The closing release (8-K exhibit 99.4, December 23, 2026: "
        "https://www.sec.gov/Archives/edgar/data/2118032/000119312526508575/d25705dex994.htm) says the same "
        "(\u201ccomplete the Phase 3 BEACON trial, report topline data in early 2029\u201d). Oak Hill Bio is the "
        "former SPAC Research Alliance Corp. III (RACC), CIK 2118032; the merger is closed. EDGAR full text \u201cOak "
        "Hill Bio\u201d Dec 1, 2026 to Jan 4, 2027: the Dec 30 prospectus is the newest document; insider Form 4s of "
        "Dec 29 carry ticker OAKH; the one 15-15D (Dec 23) is OHB Pediatrics Ltd., a different registrant "
        "(CIK 2148593). No rugonersen row on the site.",
        "Nasdaq: OAKH (424B3, December 30, 2026: \u201cOur common stock is listed on the Nasdaq Capital Market under "
        "the symbol \u201cOAKH\u201d.\u201d)", "rugonersen"),
    row("readout_obio_2027-06-30-backbeat", "OBIO", "Orchestra BioMed Holdings, Inc.", "2027-06-30", "quarter",
        "2027-Q2", "Q2 2027",
        "AVIM Therapy pivotal BACKBEAT primary endpoint data (uncontrolled hypertension, pacemaker patients)",
        "Cardiovascular", OBIO_URL, "8-K exhibit 99.1 (BACKBEAT enrollment release)", "2026-10-01",
        "Company reiterates prior guidance: primary endpoint data to be submitted for late-breaking presentation "
        "consideration at a major cardiovascular conference in Q2 2027",
        "primary endpoint data (submitted for late-breaking presentation consideration at a major cardiovascular "
        "conference)", "uncontrolled hypertension in pacemaker-indicated patients",
        "AVIM Therapy (bioelectronic therapy used with a dual-chamber pacemaker; partner Medtronic)",
        "BACKBEAT (global, randomized, double-blind pivotal trial; NCT06059638)",
        "The quote is a highlights bullet of the release dated \u201cOct. 1, 2026\u201d (New Hope, Pa.). The body "
        "says \u201cOrchestra BioMed and Medtronic intend to submit the BACKBEAT Trial\u2019s primary endpoint results "
        "for consideration as a late-breaking clinical trial presentation at a major cardiovascular conference in the "
        "second quarter of 2027.\u201d The window is the company's presentation target; the conference is not named "
        "and acceptance is not assured. 330 patients randomized as of September 30, 2026; primary efficacy endpoint: "
        "change in 24-hour ambulatory systolic blood pressure at three months. The September 2026 corporate overview "
        "(8-K exhibit 99.1, filed 2026-09-08) reads \u201cTargeting primary data readout in Q2 2027\u201d. EDGAR full "
        "text BACKBEAT and AVIM after Oct 1, 2026 (Nov 5 offering releases, Nov 10 10-Q): no other timing.",
        "Nasdaq: OBIO (release: \u201cOrchestra BioMed Holdings, Inc. (Nasdaq: OBIO)\u201d)", "backbeat",
        source="company guidance (SEC filing; device pivotal trial)"),
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    ch = []
    for key, r in ROWS:
        if r["id"] in ids:
            continue
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and key in json.dumps(x).lower()
                       for x in rows), r["id"]
        blob = json.dumps(r, ensure_ascii=False)
        assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, r["id"]
        assert r["d"][:4] in r["_d"]["guidance_text"], r["id"]
        rows.append(json.loads(json.dumps(r)))
        ch.append(f"+ {r['id']}")
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    for x in ch:
        print("  " + x)
    print(f"{len(ch)} change(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
