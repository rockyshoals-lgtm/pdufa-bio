# -*- coding: utf-8 -*-
"""apply_0102g_readouts.py -- company-stated readouts pdufa.bio did not list: four leads from the deals tracker
(handoff/build-2027/leads.md) and three 2028 windows found in SEC filings (OMW, Eastern day Jan 2, 2027).

Every source was read with WebFetch on the Eastern day Jan 2, 2027 (the fetch tool served stored copies); EDGAR
full-text search (efts.sec.gov) was used to find newer statements. Quotes are the companies' own words.
ClinicalTrials.gov records (registry connector, same day) are context only; the window is always the company's.
RULE 1: dates are the companies' calendar words; read ~06:00-07:20 UTC Jan 2, 2027 = 1:00-2:20 AM ET Jan 2 =
10:00-11:20 PM PT Jan 1.

Added (guided, company windows):
1. readout_gsk_2027-12-31-ozureprubart (GSK plc, NYSE: GSK). Ozureprubart (ex-RAPT, RPT904) Phase IIb prestIgE,
   monotherapy, food allergy. GSK release "GSK completes acquisition of RAPT Therapeutics" (London, 3 March 2026):
   https://www.gsk.com/en-gb/media/press-releases/gsk-completes-acquisition-of-rapt-therapeutics/
   "Data from the phase IIb trial (prestIgE) assessing use of ozureprubart as monotherapy is expected in 2027".
   Year 2027. EDGAR full text "ozureprubart" Jun 1, 2026 to Jan 4, 2027: GSK's Q2 (Jul 28) and Q3 (Oct 28) 6-K
   results releases name the programme but give no other timing. Registry NCT07220811 (Phase 2b RPT904 monotherapy,
   IgE-mediated food allergy; Active, not recruiting; enrollment 110; primary completion 2027-03-16 estimated).
2. readout_ipsey_2027-12-31-navtemadlin (Ipsen; Euronext Paris: IPN; sponsored Level I ADR: IPSEY, OTC, the same
   US listing the site already uses for Ipsen decision pages and earnings rows, as UCBJY for UCB). Navtemadlin
   Phase III POIESIS, myelofibrosis. Ipsen release "Ipsen to acquire Kartos Therapeutics..." (29 June 2026):
   https://www.ipsen.com/?p=107294
   "Top-line data from the ongoing Phase III registrational trial POIESIS is expected in 2027". Year 2027. The
   acquisition closed Aug 21, 2026 (acquisitions.json). Ipsen's nine-month sales release (Paris, 22 October 2026)
   repeats it: "We also look forward to the Phase III readout of navtemadlin in myelofibrosis next year."
   Registry NCT06479135 (Phase 3; Active, not recruiting; sponsor "Kartos Therapeutics, Inc., an Ipsen company";
   enrollment 748; primary completion 2027-09-10 estimated).
3. readout_lsta_2027-12-31-tydal (Lisata Therapeutics, Nasdaq: LSTA). MAR001 Phase 2b TYDAL-TIMI 78 Part B, severe
   hypertriglyceridemia (the second Marea study; the site lists only MAR002). 8-K exhibit 99.1 (company
   presentation, December 2026, filed Dec 7, 2026):
   https://www.sec.gov/Archives/edgar/data/320017/000114036126047090/ef20087204_ex99-1.htm
   "Next: TYDAL-TIMI 78 Part B topline data Q4 2027". Q4 2027. The Sep 17, 2026 release (8-K ex99.1) said of the
   MAR001/005 Phase 2b and the MAR002 Phase 2: "Both studies are expected to report topline data in the fourth
   quarter of 2027." Lisata still trades on Nasdaq as LSTA (1-for-15 reverse split effective Nov 23, 2026, same
   symbol, 8-K ex99.1 Nov 19, 2026); the Kuva Labs deal ended (acquisitions.json).
4. readout_tars_2028-12-31-comfort (Tarsus Pharmaceuticals, Nasdaq: TARS). IRX-101 Phase 3 Comfort, ocular
   antiseptic for patients receiving intravitreal injections. 8-K exhibit 99.1 (Irvine, Calif., November 3, 2026):
   https://www.sec.gov/Archives/edgar/data/1819790/000181979026000074/exhibit991tarsus1132026.htm
   "IRX-101: Plan to initiate the Phase 3 Comfort study evaluating an investigational ocular antiseptic for
   patients receiving intravitreal injections in the first half of 2027, with topline results expected in 2028."
   Year 2028. The study is planned to start in 1H 2027. EDGAR full text "IRX-101" Nov 4, 2026 to Jan 4, 2027: no
   hits (no newer timing).
5. readout_ifrx_2028-12-31-izicopan-aav (InflaRx N.V., Nasdaq: IFRX). Izicopan, two Phase 2 trials in
   ANCA-associated vasculitis planned to begin in 2027. 6-K exhibit 99.1 (Jena, Germany, November 3, 2026,
   Capital Markets Day):
   https://www.sec.gov/Archives/edgar/data/1708688/000114036126041828/ef20054802_ex99-1.htm
   "InflaRx intends to begin two Phase 2 trials in 2027, with first data readout anticipated in 2028". Year 2028.
   The same release says of the open-label Phase 2 (glucocorticoid replacement) study: "First data from this
   open-label study are expected in 2028." Not the aHUS/IgAN pilots or the China bridging study (not Phase 2/3),
   and not Staidson's BDB-001 Phase 3 in China (partner's trial).
6. readout_opth_2028-12-31-opti101 (Optimi Health Corp., Nasdaq: OPTH). OPTI-101 Phase 2b, major depressive
   disorder. 6-K exhibit 99.1 (Vancouver, British Columbia, Nov. 18, 2026):
   https://www.sec.gov/Archives/edgar/data/2027329/000117184326007543/exh_991.htm
   "Enrollment and dosing are expected to begin in Q1 2027, with topline data expected in 2028." Year 2028. The
   annual information form (6-K exhibit 99.3, December 29, 2026) repeats "topline data expected in 2028" and lists
   Nasdaq: OPTH (CSE trading expected to end Dec 29, 2026). The release says the amended Phase 2b protocol is still
   under Health Canada review.

Added (reported):
7. NOT ADDED HERE (duplicate of the FB102-301 row in apply_0102g_results.py): readout_argx_2026-12-31-fb102 (argenx SE, Euronext & Nasdaq: ARGX). FB102 Phase 2, celiac disease. Guided by
   argenx's Aug 27, 2026 release ("A Phase 2 celiac disease study has been initiated with data expected in the
   second half of 2026."; https://argenx.com/news/2026/press-release-3352029), never listed on the site, and
   reported on October 8, 2026, 7:00 AM CET as printed (Amsterdam was on CEST, UTC+2: 1:00 AM ET, before the US
   open): 6-K exhibit 99.1,
   https://www.sec.gov/Archives/edgar/data/1697862/000110465926114491/tm2627263d1_ex99-1.htm
   "argenx Announces Positive Topline Results from Phase 2 Study of FB102 in Celiac Disease". Stored the way the
   site stores results reported before it listed the readout (apply_1126 new_reported rows, e.g.
   readout_canf_2026-10-26): st Reported on the release day, plus a readout_reported_manual.json entry.

No /corrections entry: nothing published was wrong (all rows are new). Rejected leads and read-only filings are in
the notes file (r0102g/readouts.md).

Idempotent. Facts only, not investment advice.

    python apply_0102g_readouts.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DRY = "--dry-run" in sys.argv
DAY = "2027-01-02"          # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T07:20:00Z"
SWEEP = (f"{DAY}: found by an OMW sweep (deals-tracker leads and EDGAR full-text search, Sep 1, 2026 to Jan 4, "
         "2027); quote, program, timing and date copied from the company's own statement. ")

PRECISION = {"quarter": ("quarter", "quarter"), "half": ("year", "half"), "year": ("year", "year")}


def row(rid, t, company, d, prec, window, label, name, ta, url, form, filed, quote, described, indication,
        program, trial, red, listing, registry=None, source="company guidance (SEC filing)", extra=None):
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
    if registry:
        dd["registry_context"] = dict(registry, checked=DAY,
                                      note="context only; the row's window is the company's statement")
    dd.update(extra or {})
    return {"id": rid, "t": t, "company": company, "d": d, "dp": dp, "name": name, "type": "Readout", "ta": ta,
            "cap": "", "st": "Guided", "url": url, "ua": UA, "_d": dd}


GSK_URL = "https://www.gsk.com/en-gb/media/press-releases/gsk-completes-acquisition-of-rapt-therapeutics/"
IPSEN_URL = "https://www.ipsen.com/?p=107294"
LSTA_URL = "https://www.sec.gov/Archives/edgar/data/320017/000114036126047090/ef20087204_ex99-1.htm"
TARS_URL = "https://www.sec.gov/Archives/edgar/data/1819790/000181979026000074/exhibit991tarsus1132026.htm"
IFRX_URL = "https://www.sec.gov/Archives/edgar/data/1708688/000114036126041828/ef20054802_ex99-1.htm"
OPTH_URL = "https://www.sec.gov/Archives/edgar/data/2027329/000117184326007543/exh_991.htm"
ARGX_URL = "https://www.sec.gov/Archives/edgar/data/1697862/000110465926114491/tm2627263d1_ex99-1.htm"
ARGX_GUIDE_URL = "https://argenx.com/news/2026/press-release-3352029"

ROWS = [
    row("readout_gsk_2027-12-31-ozureprubart", "GSK", "GSK plc", "2027-12-31", "year", "2027", "in 2027",
        "ozureprubart Phase IIb prestIgE monotherapy data (food allergy)", "Immunology", GSK_URL,
        "press release (completion of RAPT Therapeutics acquisition)", "2026-03-03",
        "Data from the phase IIb trial (prestIgE) assessing use of ozureprubart as monotherapy is expected in 2027",
        "phase IIb data (monotherapy)", "IgE-mediated food allergy (prophylactic protection against food allergens)",
        "ozureprubart (RPT904)", "prestIgE (Phase IIb, NCT07220811)",
        "GSK's release (\u201cIssued: London, UK\u201d, 3 March 2026) says ozureprubart is \u201ccurrently in phase IIb "
        "clinical development for prophylactic protection against food allergens\u201d and that phase III trials are "
        "to follow. EDGAR full-text search for ozureprubart, Jun 1, 2026 to Jan 4, 2027: GSK's Q2 2026 (6-K Jul 28) "
        "and Q3 2026 (6-K Oct 28) results releases name the programme (RAPT acquisition) with no other timing. "
        f"ClinicalTrials.gov NCT07220811 (read {DAY}): Phase 2b RPT904 monotherapy in IgE-mediated food allergy, "
        "Active, not recruiting, sponsor RAPT Therapeutics (a member of the GSK plc group), enrollment 110, primary "
        "completion 2027-03-16 (estimated).",
        "NYSE: GSK (ADS); London Stock Exchange: GSK",
        {"nct": "NCT07220811", "phase": "PHASE2", "sponsor": "RAPT Therapeutics, Inc., a member of the GSK plc group "
         "of companies", "status": "ACTIVE_NOT_RECRUITING", "pcd": "2027-03-16"},
        source="company guidance (company release)"),
    row("readout_ipsey_2027-12-31-navtemadlin", "IPSEY", "Ipsen", "2027-12-31", "year", "2027", "in 2027",
        "navtemadlin Phase III POIESIS top-line data (myelofibrosis)", "Hematology", IPSEN_URL,
        "press release (agreement to acquire Kartos Therapeutics)", "2026-06-29",
        "Top-line data from the ongoing Phase III registrational trial POIESIS is expected in 2027",
        "top-line data", "myelofibrosis (add-on to ruxolitinib)", "navtemadlin (MDM2 inhibitor)",
        "POIESIS (Phase III, NCT06479135)",
        "Ipsen's release of 29 June 2026 describes POIESIS as a global Phase III trial \u201cdesigned to enroll >600 "
        "patients\u201d of add-on navtemadlin with ruxolitinib; the Kartos acquisition closed Aug 21, 2026 "
        "(acquisitions.json). Ipsen's nine-month 2026 sales release (Paris, 22 October 2026) repeats the timing: "
        "\u201cWe also look forward to the Phase III readout of navtemadlin in myelofibrosis next year.\u201d Ipsen "
        "files no SEC reports (Level I ADR); the site already lists IPSEY for Ipsen decisions and earnings. "
        f"ClinicalTrials.gov NCT06479135 (read {DAY}): Phase 3, Active, not recruiting, sponsor Kartos Therapeutics "
        "(an Ipsen company), enrollment 748, primary completion 2027-09-10 (estimated).",
        "Euronext Paris: IPN; ADR: IPSEY, a sponsored Level I ADR traded over the counter (Ipsen release, June 29, "
        "2026: \u201cIpsen (Euronext: IPN; ADR: IPSEY)\u201d)",
        {"nct": "NCT06479135", "phase": "PHASE3", "sponsor": "Kartos Therapeutics, Inc., an Ipsen company",
         "status": "ACTIVE_NOT_RECRUITING", "pcd": "2027-09-10"},
        source="company guidance (company release)"),
    row("readout_lsta_2027-12-31-tydal", "LSTA", "LISATA THERAPEUTICS, INC.", "2027-12-31", "quarter", "2027-Q4",
        "Q4 2027", "MAR001 Phase 2b TYDAL-TIMI 78 Part B topline (severe hypertriglyceridemia)", "Cardiovascular",
        LSTA_URL, "8-K exhibit 99.1 (company presentation, December 2026)", "2026-12-07",
        "Next: TYDAL-TIMI 78 Part B topline data Q4 2027",
        "Part B topline data", "severe hypertriglyceridemia (sHTG)", "MAR001 (MAR001/005)",
        "TYDAL-TIMI 78 Part B (Phase 2b)",
        "The presentation (Marea Therapeutics, a Lisata company; December 2026) lists \u201cQ4 2027 Phase 2b TYDAL "
        "Part B (sHTG) topline data\u201d and describes Part B as about 100 patients with triglycerides of 500 mg/dL "
        "or more randomized to MAR001 vs placebo, \u201ctopline Q4 2027\u201d. Lisata's release of September 17, 2026 "
        "(8-K exhibit 99.1, acquisition of Marea) said of the MAR001/005 Phase 2b and the MAR002 Phase 2: \u201cBoth "
        "studies are expected to report topline data in the fourth quarter of 2027.\u201d The MAR002 Phase 2 is "
        "already listed (readout_lsta_2027-12-31); this is the second study. Lisata trades on Nasdaq as LSTA "
        "(1-for-15 reverse split effective November 23, 2026, same symbol, 8-K exhibit 99.1 Nov 19, 2026).",
        "Nasdaq: LSTA (Lisata 8-K exhibit 99.1, September 17, 2026: \u201cLisata Therapeutics, Inc. (Nasdaq: "
        "LSTA)\u201d)"),
    row("readout_tars_2028-12-31-comfort", "TARS", "Tarsus Pharmaceuticals, Inc.", "2028-12-31", "year", "2028",
        "in 2028", "IRX-101 Phase 3 Comfort topline results (ocular antiseptic, intravitreal injections)",
        "Ophthalmology", TARS_URL, "8-K exhibit 99.1 (third quarter 2026 results)", "2026-11-03",
        "IRX-101: Plan to initiate the Phase 3 Comfort study evaluating an investigational ocular antiseptic for "
        "patients receiving intravitreal injections in the first half of 2027, with topline results expected in 2028.",
        "topline results", "antisepsis for patients receiving intravitreal injections", "IRX-101",
        "Comfort (Phase 3, planned start 1H 2027)",
        "The release (\u201cIRVINE, Calif., November 3, 2026\u201d) plans to start the study in the first half of "
        "2027; IRX-101 came with Tarsus's iRenix Medical acquisition (closed Jul 6, 2026, acquisitions.json). EDGAR "
        "full-text search for IRX-101, Nov 4, 2026 to Jan 4, 2027: no hits, so no newer timing.",
        "Nasdaq: TARS (Tarsus 8-K exhibit 99.1, November 3, 2026: \u201cNASDAQ: TARS\u201d)"),
    row("readout_ifrx_2028-12-31-izicopan-aav", "IFRX", "InflaRx N.V.", "2028-12-31", "year", "2028", "in 2028",
        "izicopan Phase 2 AAV trials first data readout", "Immunology", IFRX_URL,
        "6-K exhibit 99.1 (Capital Markets Day release)", "2026-11-03",
        "InflaRx intends to begin two Phase 2 trials in 2027, with first data readout anticipated in 2028",
        "first data readout", "ANCA-associated vasculitis (AAV)", "izicopan",
        "two Phase 2 trials in AAV (planned start 2027)",
        "The release (\u201cJena, Germany, November 3, 2026\u201d; headline \u201cInflaRx Highlights Izicopan "
        "Development Path and Commercial Opportunity in ANCA-Associated Vasculitis at Capital Markets Day\u201d) also "
        "describes an open-label two-stage Phase 2 in newly diagnosed or relapsing AAV testing glucocorticoid "
        "replacement: \u201cFirst data from this open-label study are expected in 2028.\u201d The trials start in 2027. "
        "Not included: the investigator-initiated aHUS pilot (2H 2027), the IgAN pilot (2028) and the China PK "
        "bridging study (1H 2027), none Phase 2/3; and BDB-001's Phase 3 in China (\u201cdata anticipated in 2H "
        "2028\u201d), which Staidson runs. EDGAR full-text search: no InflaRx filing Nov 15, 2026 to Jan 4, 2027, and "
        "no Form 25.",
        "Nasdaq: IFRX (InflaRx 6-K exhibit 99.1, November 3, 2026)"),
    row("readout_opth_2028-12-31-opti101", "OPTH", "Optimi Health Corp.", "2028-12-31", "year", "2028", "in 2028",
        "OPTI-101 Phase 2b topline data (major depressive disorder)", "CNS", OPTH_URL,
        "6-K exhibit 99.1", "2026-11-18",
        "Enrollment and dosing are expected to begin in Q1 2027, with topline data expected in 2028.",
        "topline data", "severe major depressive disorder", "OPTI-101 (naturally derived psilocybin)",
        "OPTI-101 Phase 2b (about 200 adults, planned start Q1 2027)",
        "The release (\u201cVANCOUVER, British Columbia, Nov. 18, 2026\u201d) sets out the OPTI-101 Phase 2b in about "
        "200 adults with severe MDD and says the amended protocol is still under Health Canada review (no US IND "
        "yet). Optimi's annual information form (6-K exhibit 99.3, December 29, 2026) repeats \u201cwith dosing "
        "expected to begin in the first quarter of 2027 and topline data expected in 2028\u201d and lists Nasdaq: "
        "OPTH, with December 29, 2026 expected to be its last day of trading on the CSE.",
        "Nasdaq: OPTH (Optimi 6-K exhibit 99.1, Nov. 18, 2026: \u201cNasdaq: OPTH\u201d)"),
]

ARGX_ID = "readout_argx_2026-12-31-fb102"
ARGX_HEAD = "argenx Announces Positive Topline Results from Phase 2 Study of FB102 in Celiac Disease"
ARGX_ROW = {
    "id": ARGX_ID, "t": "ARGX", "company": "argenx SE", "d": "2026-10-08", "dp": "day",
    "name": "FB102 Phase 2 celiac disease topline results", "type": "Readout", "ta": "Gastroenterology", "cap": "",
    "st": "Reported", "url": ARGX_URL, "ua": UA,
    "_d": {
        "nct_id": None,
        "indication": "Celiac disease",
        "market_cap_usd": None,
        "program": "FB102 (anti-CD122 antibody)",
        "trial": "Phase 2 celiac disease study",
        "source": "company release (results reported before the site listed this readout)",
        "source_url": ARGX_URL,
        "readout_described": "topline results",
        "reported_quote": ("today announced positive topline results from the Phase 2 study evaluating FB102, a "
                           "first-in-class CD122 inhibitor, in adults with celiac disease."),
        "date_quote": "October 8, 2026",
        "prior_guidance": {
            "url": ARGX_GUIDE_URL, "filed": "2026-08-27", "form": "press release",
            "quote": "A Phase 2 celiac disease study has been initiated with data expected in the second half of 2026.",
        },
        "red_team": (f"{DAY}: release re-opened at its primary source; headline, result quote and date checked. 6-K "
                     "exhibit 99.1 (\u201cOctober 8, 2026, 7:00 AM CET\u201d as printed; Amsterdam was on CEST, so "
                     "1:00 AM ET, before the US open). argenx's release of Aug 27, 2026 (Forte Biosciences "
                     "acquisition completed) had guided data in the second half of 2026; the site never listed it. "
                     "argenx's Q3 release (6-K Oct 22, 2026) says it is advancing FB102 to Phase 3 in celiac disease "
                     "\u201cbased on positive Phase 2 results\u201d."),
        "date_history": [{"date": "2026-10-08",
                          "note": f"created {DAY} from the company's release of 2026-10-08, which reports this readout"}],
        "review": f"argenx reported this readout on 2026-10-08: \u201c{ARGX_HEAD}\u201d (press release (6-K Exhibit 99.1)).",
        "reported_source_url": ARGX_URL,
        "listing": "Euronext & Nasdaq: ARGX (argenx 6-K exhibit 99.1, October 8, 2026)",
    },
}
ARGX_MANUAL = {
    "id": ARGX_ID, "t": "ARGX", "drug": "FB102", "reported_date": "2026-10-08", "outcome": "reported",
    "summary": f"argenx reported this readout on 2026-10-08: \u201c{ARGX_HEAD}\u201d (press release (6-K Exhibit 99.1)).",
    "source_url": ARGX_URL, "guided_window": "2026-H2",
    "note": f"OMW {DAY}, read at the company's 6-K exhibit (7:00 AM CET as printed = 1:00 AM ET, before the open)",
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j].isascii()
    ids = {r["id"] for r in rows}
    ch = []
    for r in ROWS:  # ARGX FB102 is carried by apply_0102g_results.py (same release), so not added here
        if r["id"] in ids:
            continue
        key = r["_d"]["program"].split()[0].lower()
        assert not any(x.get("t") == r["t"] and x.get("type") == "Readout" and key in json.dumps(x).lower()
                       for x in rows), r["id"]
        blob = json.dumps(r, ensure_ascii=False)
        assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, r["id"]
        if r["st"] == "Guided":
            assert r["d"][:4] in r["_d"]["guidance_text"], r["id"]
        rows.append(json.loads(json.dumps(r)))
        ch.append(f"+ {r['id']}")
    if ch and not DRY:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
    raw = io.open(MANUAL, encoding="utf-8").read()
    man = json.loads(raw)
    if False and not any(m.get("id") == ARGX_ID for m in man["reported"]):
        ch.append(f"+ readout_reported_manual.json {ARGX_ID}")
        if not DRY:
            man["reported"].append(ARGX_MANUAL)
            io.open(MANUAL, "w", encoding="utf-8", newline="").write(
                json.dumps(man, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    for x in ch:
        print("  " + x)
    print(f"{len(ch)} change(s){' (dry run)' if DRY else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
