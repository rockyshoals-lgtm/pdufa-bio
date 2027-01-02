# -*- coding: utf-8 -*-
"""apply_0102j_results.py -- Phase 2 and Phase 3 results announced from Oct 1 to Dec 31, 2026 by US-listed companies
that pdufa.bio never listed as results (OMW, Eastern day Jan 2, 2027): four new rows already Reported, and one open
row marked Reported the standard way.

How they were found: EDGAR full-text search of 8-K and 6-K filings, Oct 1 to Dec 31, 2026 ("primary endpoint",
hits 101 to 200 of 473, plus date-window passes Oct 1-16, Oct 22-28, Nov 12-16, Nov 23-25, Nov 30-Dec 4, Dec 8-11,
Dec 16-18 and Dec 19-31; "did not meet its primary endpoint" (26 hits); "met its primary endpoint" topline (40
hits); "Chronic-J"), the leads in r0102i/results2.md, and Amgen's Q3 2026 results release. Each hit was checked
against the dataset (rows and their _d.resolution), readout_reported_manual.json and PR 1097's dataset (branch
claude/project-thread-7f9128) for the same trial. Each source below was read with WebFetch on the Eastern day Jan 2,
2027 (~09:30-11:30 UTC = 4:30-6:30 AM ET = 1:30-3:30 AM PT; the fetch tool served stored copies) and re-opened by a
red-team pass that checked the quoted words, trial name and phase, and searched for an earlier release of the same
result. Sentences longer than the fetch tool's 125-character quote limit were printed in segments and are joined here
with a single space.

Every ticker still trades on a US exchange (Nasdaq: ACRS, SNDX, AMGN, ZURA per their releases; NYSE: RCUS per its
8-K cover); none is a target in acquisitions.json; EDGAR full-text search of Forms 25, 25-NSE, 15-12B, 15-12G and
15F-12B (Oct 1, 2026 to Jan 4, 2027) finds none for Aclaris, Syndax, Arcus or Zura. No other row (partner or
sponsor) carries any of these trials.

New rows (id, ticker, release day by the Eastern calendar, source):
 1. readout_acrs_2026-11-16-admiration  ACRS  2026-11-16  Aclaris 8-K ex 99.1 ("WAYNE, Pa., November 16, 2026", no
    time printed): bosakitug (ATI-045, anti-TSLP antibody), ADMIRATION Phase 2, moderate-to-severe atopic
    dermatitis. Subheadline: "The ADMIRATION Trial Did Not Achieve its Primary Endpoint of Percent Change in Eczema
    Area and Severity Index (EASI) Score from Baseline at Week 24". Body: "The trial did not achieve the primary or
    secondary endpoints; however, pharmacodynamic (PD) results showed robust target engagement of TSLP and
    downregulation of biomarkers related to immune activation including Th1, Th2, and Th17." No NCT stated.
    https://www.sec.gov/Archives/edgar/data/1557746/000110465926127478/acrs-ex99d1.htm
 2. readout_sndx_2026-10-12-maxpire  SNDX  2026-10-12  Syndax Q3 release, 8-K ex 99.1 ("NEW YORK, NY, November 2,
    2026"): "In October 2026, the Company announced that the MAXPIRe Phase 2 trial of axatilimab in idiopathic
    pulmonary fibrosis (IPF) did not meet its primary endpoint." The announcement itself, "Syndax Announces Topline
    Results from MAXPIRe Phase 2 Trial of Axatilimab in Idiopathic Pulmonary Fibrosis", carries the dateline "NEW
    YORK, Oct. 12, 2026 (GLOBE NEWSWIRE)" in its full text as republished (Finviz, listed 4:01 PM; BiopharmaWatch,
    page time 2026-10-12T20:01:00Z = 4:01 PM EDT): both copies place it after the 4:00 PM ET close, so the manual
    entry is marked released_after_close and the reaction is measured on the next session. The original GlobeNewswire
    page was not reachable, so the row's link is the company's own SEC exhibit. EDGAR full text "MAXPIRe" (Sep 1 to
    Dec 31, 2026) finds only this release and a Royalty Pharma mention. ClinicalTrials.gov NCT06132256 is MAXPIRe
    (not stored as stated).
    https://www.sec.gov/Archives/edgar/data/1395937/000119312526443613/sndx-ex99_1.htm
 3. readout_amgn_2026-11-03-chronicj  AMGN  2026-11-03  Amgen Q3 results release, 8-K ex 99.1 ("THOUSAND OAKS, Calif.
    (Nov. 3, 2026)", no time printed): "Chronic-J, a Phase 3 study of TEPEZZA in Japanese patients with chronic thyroid
    eye disease (TED) met both primary endpoints, with a safety profile consistent with the established profile."
    First disclosure found: EDGAR full text "Chronic-J" (all of 2026) has this filing only, and a web search found no
    earlier Amgen release. The release gives no month for the result, so the row is dated by this release.
    https://www.sec.gov/Archives/edgar/data/318154/000031815426000153/amgn-20260930earningsrelea.htm
 4. readout_rcus_2026-11-23-prism1  RCUS  2026-11-23  Arcus 8-K, Item 8.01 (date of report November 23, 2026):
    "On November 23, 2026, Arcus Biosciences, Inc. ("Arcus") announced the discontinuation of the Phase 3 PRISM-1
    clinical study as a result of not reaching the pre-specified efficacy boundary for overall survival ("OS"), the
    study's primary endpoint." The 8-K adds that the decision followed the Independent Data Monitoring Committee's
    review of an event-driven, pre-specified interim analysis of OS, and that the quemliclustat regimen "showed
    similar efficacy for the primary and secondary endpoints compared with gemcitabine/nab-paclitaxel alone." Arcus's
    release (Business Wire, "HAYWARD, Calif.", Nov 23, 2026, no time printed) is headlined "Arcus Provides Update on
    Phase 3 PRISM-1 Study of Quemliclustat in Metastatic Pancreatic Cancer". The row keeps the company's words
    (interim analysis, efficacy boundary not reached); it does not say "did not meet".
    https://www.sec.gov/Archives/edgar/data/1724521/000172452126000061/rcus-20261123.htm

Open row marked Reported (handled exactly as apply_0101a_sweep.py handles a passed row the company reported):
 5. readout_zura_2026-11-15  ZURA  Estimated 2026-09-15 (registry window of NCT06993610, the Phase 2 TibuSHIELD study
    of tibulizumab in hidradenitis suppurativa) -> Reported 2026-11-09. Its _d.resolution already pointed to the
    release (read by hand 2026-12-11), but the row kept its estimated date and had no outcome or manual entry. Zura
    8-K ex 99.1 ("HENDERSON, Nev.--(BUSINESS WIRE)--November 9, 2026", 7:00 AM as printed, Business Wire, before the
    open): "Zura Bio Limited (Nasdaq: ZURA) ... today announced that its Phase 2 TibuSHIELD study, which evaluated
    tibulizumab (ZB-106) in adults with moderate-to-severe hidradenitis suppurativa (HS), did not meet its primary
    endpoint of percentage change from baseline in total abscess and inflammatory nodule (AN) count at Week 16 in
    either the 300 mg or 150 mg treatment arm." The release says 247 participants. st Estimated -> Reported, d = the
    release day (dp day), url = the SEC exhibit, oc "Did not meet primary endpoint", date_history entry, manual entry
    (outcome "primary endpoint not met").
    https://www.sec.gov/Archives/edgar/data/1855644/000110465926124149/tm2629310d1_ex99-1.htm

Stored as apply_0102i_results.py stores results the site never listed (st Reported, d = release day, dp day, source
and reported_source_url = the company's SEC exhibit, outcome words in "oc", a readout_reported_manual.json entry).
No /corrections entry: no published fact was wrong (new results; the ZURA row was a passed registry window whose
result the site already pointed to, now given its reported day and outcome, as for the Dec 31 Oculis row).

Idempotent. Facts only, not investment advice; no prices. RULE 1: release days are the Eastern calendar day of each
dateline; times are as printed (Zura's 7:00 AM is Business Wire's Eastern listing); Syndax's 20:01 UTC is 4:01 PM
EDT (UTC-4 on Oct 12, 2026).

    python apply_0102j_results.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2027-01-02"            # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T11:30:00Z"

U_ACRS = "https://www.sec.gov/Archives/edgar/data/1557746/000110465926127478/acrs-ex99d1.htm"
U_SNDX = "https://www.sec.gov/Archives/edgar/data/1395937/000119312526443613/sndx-ex99_1.htm"
U_AMGN = "https://www.sec.gov/Archives/edgar/data/318154/000031815426000153/amgn-20260930earningsrelea.htm"
U_RCUS = "https://www.sec.gov/Archives/edgar/data/1724521/000172452126000061/rcus-20261123.htm"
U_ZURA = "https://www.sec.gov/Archives/edgar/data/1855644/000110465926124149/tm2629310d1_ex99-1.htm"

NEW = [
    dict(id="readout_acrs_2026-11-16-admiration", t="ACRS", company="Aclaris Therapeutics, Inc.", d="2026-11-16",
         name="bosakitug (ATI-045) Phase 2 ADMIRATION topline (atopic dermatitis)", ta="Dermatology",
         program="bosakitug (ATI-045, anti-TSLP antibody)", trial="ADMIRATION (Phase 2)",
         indication="Moderate-to-severe atopic dermatitis in adults",
         url=U_ACRS, src="company release (SEC filing, 8-K exhibit 99.1)",
         head=("Aclaris Therapeutics Announces Top Line Phase 2 Results for its Anti-TSLP Monoclonal Antibody "
               "Bosakitug (ATI-045) in Atopic Dermatitis (AD)"),
         quote=("The ADMIRATION Trial Did Not Achieve its Primary Endpoint of Percent Change in Eczema Area and "
                "Severity Index (EASI) Score from Baseline at Week 24"),
         when="Aclaris release, “WAYNE, Pa., November 16, 2026”, no time printed",
         tail=(" The release adds: “The trial did not achieve the primary or secondary endpoints; however, "
               "pharmacodynamic (PD) results showed robust target engagement of TSLP and downregulation of biomarkers "
               "related to immune activation including Th1, Th2, and Th17.”"),
         oc=("Did not achieve primary endpoint (company's words)", "primary endpoint not met"), after=False),
    dict(id="readout_sndx_2026-10-12-maxpire", t="SNDX", company="Syndax Pharmaceuticals, Inc.", d="2026-10-12",
         name="axatilimab Phase 2 MAXPIRe topline (idiopathic pulmonary fibrosis)", ta="Respiratory",
         program="axatilimab", trial="MAXPIRe (Phase 2)",
         indication="Idiopathic pulmonary fibrosis (IPF)",
         url=U_SNDX, src="company release (SEC filing, 8-K exhibit 99.1, Q3 2026 results)",
         head=("Syndax Announces Topline Results from MAXPIRe Phase 2 Trial of Axatilimab in Idiopathic Pulmonary "
               "Fibrosis"),
         quote=("In October 2026, the Company announced that the MAXPIRe Phase 2 trial of axatilimab in idiopathic "
                "pulmonary fibrosis (IPF) did not meet its primary endpoint."),
         when=("GlobeNewswire release, “NEW YORK, Oct. 12, 2026”, listed at 4:01 PM ET, after the close; quote from "
               "Syndax's Q3 release of November 2, 2026"),
         tail=(" The Q3 release adds: “The safety and tolerability profile observed in MAXPIRe was consistent with "
               "previous clinical studies of axatilimab, with no new safety signals identified.”"),
         oc=("Did not meet primary endpoint", "primary endpoint not met"), after=True),
    dict(id="readout_amgn_2026-11-03-chronicj", t="AMGN", company="Amgen Inc.", d="2026-11-03",
         name="teprotumumab (TEPEZZA) Phase 3 Chronic-J results (chronic thyroid eye disease, Japan)",
         ta="Ophthalmology", program="teprotumumab (TEPEZZA)", trial="Chronic-J (Phase 3, Japan)",
         indication="Chronic thyroid eye disease (TED) in Japanese patients",
         url=U_AMGN, src="company release (SEC filing, 8-K exhibit 99.1, Q3 2026 results)",
         head="AMGEN REPORTS THIRD QUARTER 2026 FINANCIAL RESULTS",
         quote=("Chronic-J, a Phase 3 study of TEPEZZA in Japanese patients with chronic thyroid eye disease (TED) met "
                "both primary endpoints, with a safety profile consistent with the established profile."),
         when="Amgen release, “THOUSAND OAKS, Calif. (Nov. 3, 2026)”, no time printed",
         tail=(" The release says the results will be shared with the scientific community and regulatory "
               "authorities. It is the first disclosure of the result found (EDGAR full-text search, 2026)."),
         oc=("Met both primary endpoints", "positive"), after=False),
    dict(id="readout_rcus_2026-11-23-prism1", t="RCUS", company="Arcus Biosciences, Inc.", d="2026-11-23",
         name="quemliclustat Phase 3 PRISM-1 interim overall survival analysis (metastatic pancreatic cancer)",
         ta="Oncology", program="quemliclustat + gemcitabine/nab-paclitaxel", trial="PRISM-1 (Phase 3)",
         indication="Treatment-naive metastatic pancreatic ductal adenocarcinoma (PDAC)",
         url=U_RCUS, src="company statement (SEC filing, 8-K Item 8.01)",
         head="Arcus Provides Update on Phase 3 PRISM-1 Study of Quemliclustat in Metastatic Pancreatic Cancer",
         quote=("On November 23, 2026, Arcus Biosciences, Inc. (“Arcus”) announced the discontinuation of the Phase 3 "
                "PRISM-1 clinical study as a result of not reaching the pre-specified efficacy boundary for overall "
                "survival (“OS”), the study’s primary endpoint."),
         when="Arcus release (Business Wire, “HAYWARD, Calif.”, November 23, 2026, no time printed) and 8-K Item 8.01",
         tail=(" Per the 8-K, the decision followed the Independent Data Monitoring Committee's review of an "
               "event-driven, pre-specified interim analysis of OS, at which “the quemliclustat regimen showed similar "
               "efficacy for the primary and secondary endpoints compared with gemcitabine/nab-paclitaxel alone.”"),
         oc=("Discontinued: interim OS efficacy boundary not reached (company's words)", "primary endpoint not met"),
         after=False),
]

ZURA_ID = "readout_zura_2026-11-15"
ZURA_D = "2026-11-09"
ZURA_HEAD = "Zura Bio Provides Clinical Update on Phase 2 TibuSHIELD Study of Tibulizumab (ZB-106) in Hidradenitis Suppurativa"
ZURA_QUOTE = ("its Phase 2 TibuSHIELD study, which evaluated tibulizumab (ZB-106) in adults with moderate-to-severe "
              "hidradenitis suppurativa (HS), did not meet its primary endpoint of percentage change from baseline in "
              "total abscess and inflammatory nodule (AN) count at Week 16 in either the 300 mg or 150 mg treatment arm.")
ZURA_OC = "Did not meet primary endpoint"
ZURA_SUMMARY = (f"Zura Bio Ltd reported this readout on {ZURA_D}: “{ZURA_HEAD}” (Zura release, Business Wire, "
                f"“HENDERSON, Nev.”, November 9, 2026, 7:00 AM ET, before the open). Per the company, “{ZURA_QUOTE}” "
                "The release says the study enrolled 247 participants.")


def review(f):
    q = f["quote"]
    end = "" if q.endswith(".") else "."
    return (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). Per the company, "
            f"“{q}”{end}{f.get('tail', '')}")


RED = (f"{DAY}: found by an OMW pass over EDGAR full-text search (8-K and 6-K, Oct 1 to Dec 31, 2026); source re-opened "
       "by a red-team pass: headline, quote, trial name and phase checked word for word; no earlier release of the "
       "result found; the ticker still trades on a US exchange and is not a target in acquisitions.json; no partner "
       "or sponsor row for the trial.")


def clean(blob, rid):
    assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, rid


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = 0

    def put_manual(entry):
        nonlocal n
        old = next((m for m in man["reported"] if m.get("id") == entry["id"]), None)
        if old != entry:
            man["reported"] = [m for m in man["reported"] if m.get("id") != entry["id"]] + [entry]
            n += 1

    for f in NEW:
        rv = review(f)
        oc, outcome = f["oc"]
        dd = {"nct_id": None, "indication": f["indication"], "market_cap_usd": None, "program": f["program"],
              "trial": f["trial"], "source_url": f["url"], "source": f["src"],
              "readout_described": "topline / primary endpoint results", "review": rv,
              "reported_source_url": f["url"],
              "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own statement of the "
                                                        f"result announced {f['d']}"}],
              "ta_basis": f"indication named in company source: {f['indication']}", "red_team": RED}
        want = {"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": UA, "_d": dd,
                "oc": oc}
        clean(json.dumps(want, ensure_ascii=False), f["id"])
        cur = by.get(f["id"])
        if cur is None:
            rows.append(want)
            by[f["id"]] = want
            n += 1
            print(f"  {f['id']}: added (Reported {f['d']}, {oc})")
        elif cur != want:
            cur.clear()
            cur.update(want)
            n += 1
            print(f"  {f['id']}: updated")
        entry = {"id": f["id"], "t": f["t"], "drug": f["program"], "reported_date": f["d"], "outcome": outcome,
                 "summary": rv, "source_url": f["url"], "guided_window": "", "trial": f["trial"],
                 "indication": f["indication"]}
        if f["after"]:
            entry["released_after_close"] = True
        entry["note"] = (f"OMW {DAY}: Oct-Dec 2026 result the site never listed (EDGAR pass); red-teamed against "
                         "the company's own statement")
        clean(json.dumps(entry, ensure_ascii=False), f["id"])
        put_manual(entry)

    # ZURA: passed registry window, reported by the company on Nov 9, 2026 (row kept Estimated until now)
    row = by.get(ZURA_ID)
    assert row is not None and row["t"] == "ZURA" and row.get("type") == "Readout", ZURA_ID
    dd = row.setdefault("_d", {})
    assert (dd.get("nct_id") or {}).get("nct") == "NCT06993610", dd.get("nct_id")
    if row.get("st") == "Reported" and row.get("d") == ZURA_D and row.get("url") == U_ZURA:
        print(f"  {ZURA_ID}: already Reported")
    else:
        assert row.get("st") == "Estimated", f"{ZURA_ID} is {row.get('st')}"
        dd.setdefault("date_history", [{"date": row["d"], "note": "date the row held before it was reported"}])
        dd["date_history"].append({
            "date": ZURA_D, "changed": DAY,
            "why": (f"The company's release of {ZURA_D} (7:00 AM ET) reports this readout: “{ZURA_HEAD}”. A reported "
                    f"row carries the day it was reported. Was {row['d']} ({row.get('dp')}, ClinicalTrials.gov "
                    "primary-completion window).")})
        row.update({"st": "Reported", "d": ZURA_D, "dp": "day", "url": U_ZURA, "ua": UA, "oc": ZURA_OC})
        row.pop("dm", None)
        n += 1
        print(f"  {ZURA_ID}: Estimated -> Reported {ZURA_D} ({ZURA_OC})")
    if dd.pop("resolution", None) is not None:   # as apply_0101a_sweep.py: a Reported row carries no passed-window resolution
        n += 1
    want = {"review": ZURA_SUMMARY, "reported_source_url": U_ZURA, "indication": "Moderate-to-severe hidradenitis suppurativa",
            "program": "tibulizumab (ZB-106)", "trial": "TibuSHIELD (Phase 2, NCT06993610)"}
    if any(dd.get(k) != v for k, v in want.items()):
        dd.update(want)
        n += 1
    rt = (f"{DAY}: results release read at its primary source (Zura 8-K exhibit 99.1); headline, quote and time "
          "checked word for word. ")
    if not str(dd.get("red_team") or "").startswith(rt):
        dd["red_team"] = (rt + str(dd.get("red_team") or ""))[:900]
        n += 1
    clean(json.dumps(row, ensure_ascii=False), ZURA_ID)
    put_manual({"id": ZURA_ID, "t": "ZURA", "drug": "tibulizumab (ZB-106)", "reported_date": ZURA_D,
                "outcome": "primary endpoint not met", "summary": ZURA_SUMMARY, "source_url": U_ZURA,
                "guided_window": "2026-09 (ClinicalTrials.gov primary completion, not company-confirmed)",
                "trial": "TibuSHIELD (Phase 2, NCT06993610)",
                "indication": "Moderate-to-severe hidradenitis suppurativa",
                "note": f"OMW {DAY}: passed registry window; the company's 7:00 AM ET release, before the open"})

    if dry:
        print(f"--dry-run: {n} change(s)")
        return 0
    if n:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
