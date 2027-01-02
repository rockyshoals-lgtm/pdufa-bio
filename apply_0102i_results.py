# -*- coding: utf-8 -*-
"""apply_0102i_results.py -- Phase 2 and Phase 3 results announced from Oct 1 to Dec 31, 2026 by US-listed companies,
for trials pdufa.bio never listed, added as rows already Reported (OMW, Eastern day Jan 2, 2027).

How they were found: the Johnson & Johnson press-release lists on jnj.com (pharmaceuticals pages 6 and 7), the
Regeneron investor press-release list (pages 0 and 1), Amgen's Q3 2026 results release, web searches for Vertex,
Gilead and AbbVie, and EDGAR full-text search of 8-K and 6-K filings ("primary endpoint" Oct 1, 2026 to Jan 4, 2027,
first 100 of 379 hits; "topline results" Oct 1 to Oct 28 and Nov 17 to Dec 31, 2026). Each hit was checked against
the dataset, readout_reported_manual.json and PR 1097's dataset (branch claude/project-thread-7f9128) for a row of
the same ticker within five days; the rest were opened. Each release below was read with WebFetch on the Eastern day
Jan 2, 2027 (~08:00-09:30 UTC = 3:00-4:30 AM ET = 0:00-1:30 AM PT; the fetch tool served stored copies) and
re-opened by a red-team pass that checked the quoted words, trial name, phase and NCT (where the release states one),
and that no earlier release of the same result was found. Headlines longer than the fetch tool's 125-character quote
limit were printed in segments and are joined here with a single space.

Every ticker still trades on a US exchange (NYSE: JNJ; Nasdaq: IMVT, ORKA, MIRM, VNDA; Clinuvel's ADSs on Nasdaq as
CUVL per its 20-F cover, filed Oct 30, 2026); none is a target in acquisitions.json. No partner row exists for any of
these trials (searched the dataset, readout_reported_manual.json and PR 1097 by trial name, NCT and drug).

Rows (id, ticker, release day by the Eastern calendar, source):
 1. readout_jnj_2026-11-10-caplyta452  JNJ  2026-11-10  J&J release (jnj.com, "New Brunswick, N.J. (November 10,
    2026)", no time printed): lumateperone (CAPLYTA), Study 452 (NCT06462612, stated in the release), second pivotal
    Phase 3, manic episodes in bipolar I disorder. "Study 452, the second pivotal Phase 3 study evaluating CAPLYTA
    (lumateperone) for the treatment of manic episodes with or without mixed features in adults with bipolar I
    disorder, met its primary and key secondary endpoints." (The first study, Study 451, was announced Sep 21, 2026,
    before this window; it is not added here.)
    https://www.jnj.com/media-center/press-releases/johnson-johnson-announces-caplyta-lumateperone-shows-significant-and-rapid-improvement-in-bipolar-mania-in-second-pivotal-phase-3-study
 2. readout_imvt_2026-11-09-d2tra  IMVT  2026-11-09  Immunovant 8-K ex 99.1 (Q3 results release, "DURHAM, N.C.
    November 9, 2026", call 8:00 a.m. ET that day): IMVT-1402, potentially registrational trial in difficult-to-treat
    rheumatoid arthritis, Period 2 (randomized withdrawal). "IMVT-1402 600 mg met the primary endpoint of ACR20
    response at Week 28 (92.5% vs. 75.6% placebo, p=0.0139)." The 300 mg arm did not differ from placebo. First
    report: EDGAR full text "ACR20" "IMVT-1402" (May 1, 2026 to Jan 4, 2027) finds only the May 20, 2026 Period 1
    release and 10-Qs before this filing. The release names no NCT or phase; ClinicalTrials.gov NCT06754462 (Phase 2b,
    ACPA-positive difficult-to-treat RA, ACR20 at Week 28) matches, so the row says Phase 2b per the registry and
    does not store an NCT as stated.
    https://www.sec.gov/Archives/edgar/data/1764013/000176401326000121/exhibit9912026119.htm
 3. readout_orka_2026-10-26-everlastb  ORKA  2026-10-26  Oruka 8-K ex 99.1 ("MENLO PARK, Calif., October 26, 2026",
    webcast 8:00 a.m. ET): ORKA-001, EVERLAST-B Phase 2b (187 patients, 1:1:1:1), moderate-to-severe psoriasis, Week 16.
    "61% of patients in the high-dose group achieved the primary endpoint of PASI 100 at Week 16, compared to 0% of
    patients receiving placebo (p<0.0001)." The release does not use the word "met"; the row says "Positive Week 16
    results" (its headline's words). The site's open row readout_orka_2027-12-31 (EVERLAST-B 52-week data) stays.
    https://www.sec.gov/Archives/edgar/data/907654/000121390026112281/ea030959401ex99-1.htm
 4. readout_mirm_2026-10-12-expand  MIRM  2026-10-12  Mirum 8-K, Item 8.01 ("On October 12, 2026, Mirum
    Pharmaceuticals, Inc. ... announced topline results from the Phase 3 EXPAND study"; the Business Wire release,
    "FOSTER CITY, Calif.", is listed at 8:00 AM on Oct 12, 2026): maralixibat (LIVMARLI), EXPAND Phase 3 (52
    patients), cholestatic pruritus in ultra-rare cholestatic liver diseases. "The study met its primary endpoint and
    achieved statistical significance across all five prespecified secondary endpoints, including the three endpoints
    in patients with BA and a native liver." No NCT is stated (ClinicalTrials.gov NCT06553768 is Mirum's Phase 3
    maralixibat cholestatic pruritus study; not stored as stated).
    https://www.sec.gov/Archives/edgar/data/1759425/000175942526000051/mirm-20261012.htm
 5. readout_cuvl_2026-12-16-cuv105  CUVL  2026-12-16  Clinuvel 6-K ex 99.1 (dateline "Melbourne", 16 December
    2026, Melbourne time, no time of day printed; 6-K filed with the SEC Dec 16, 2026): afamelanotide (SCENESSE)
    with NB-UVB, CUV105 non-registration Phase III (210 patients), vitiligo, topline. Subheadline: "SCENESSE ® and
    adjunct NB-UVB therapy did not provide statistically significant benefit over NB-UVB monotherapy". The primary
    endpoint was T-VASI50 (release; Day 140 is the first key secondary's timepoint, red team 2027-01-02). Final results "expected in the middle of 2027" per the release; the
    site's open row readout_cuvl_2027-12-31-cuv105 (final results) stays as it is (its date is a separate check).
    https://www.sec.gov/Archives/edgar/data/1290877/000149315226056944/ex99-1.htm
 6. readout_vnda_2026-10-27-nereus3601  VNDA  2026-10-27  Vanda release (PR Newswire, "WASHINGTON, Oct. 27, 2026",
    06:50 ET): tradipitant (NEREUS), Study 3601 (VP-VLY-686-3601), Phase III, prevention of vomiting with GLP-1
    receptor agonist therapy. "Any vomiting (primary) 43.0% (61/142) vs 58.5% (96/164) placebo (p=0.006); 27% relative
    reduction". The release does not use the word "met"; the row says "Positive results" (its headline's words).
    Vanda's Q3 release (8-K, Oct 28, 2026) confirms "In October 2026, Vanda announced positive results from the Phase
    III clinical study, VP-VLY-686-3601". The site's open tradipitant row (Motion Delos, NCT06138613) is another trial.
    https://www.prnewswire.com/news-releases/vanda-pharmaceuticals-announces-positive-results-from-study-3601-of-nereus-tradipitant-for-prevention-of-glp-1induced-vomiting-302920054.html

Stored as apply_0102h_bigpharma.py stores results the site never listed (st Reported, d = release day, dp day, source
and reported_source_url = the company's release or its SEC exhibit, outcome words in "oc", a
readout_reported_manual.json entry with outcome "positive" or "negative"). No release printed a time after 4 PM ET, so
none is marked released after the close. No /corrections entry: no published fact changes (results the site did not
carry, not fixes).

Idempotent. Facts only, not investment advice; no prices. RULE 1: release days are the Eastern calendar day of each
dateline (Clinuvel's is a Melbourne date with no time printed; its 6-K is dated the same day by EDGAR); times are as
printed (Eastern where marked ET).

    python apply_0102i_results.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2027-01-02"            # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T09:30:00Z"

MET = ("Met primary endpoint", "positive")

U_JNJ = ("https://www.jnj.com/media-center/press-releases/johnson-johnson-announces-caplyta-lumateperone-shows-"
         "significant-and-rapid-improvement-in-bipolar-mania-in-second-pivotal-phase-3-study")
U_IMVT = "https://www.sec.gov/Archives/edgar/data/1764013/000176401326000121/exhibit9912026119.htm"
U_ORKA = "https://www.sec.gov/Archives/edgar/data/907654/000121390026112281/ea030959401ex99-1.htm"
U_MIRM = "https://www.sec.gov/Archives/edgar/data/1759425/000175942526000051/mirm-20261012.htm"
U_CUVL = "https://www.sec.gov/Archives/edgar/data/1290877/000149315226056944/ex99-1.htm"
U_VNDA = ("https://www.prnewswire.com/news-releases/vanda-pharmaceuticals-announces-positive-results-from-study-3601-"
          "of-nereus-tradipitant-for-prevention-of-glp-1induced-vomiting-302920054.html")

NEW = [
    dict(id="readout_jnj_2026-11-10-caplyta452", t="JNJ", company="Johnson & Johnson", d="2026-11-10",
         name="lumateperone (CAPLYTA) Phase 3 Study 452 topline (bipolar mania)", ta="CNS",
         program="lumateperone (CAPLYTA)", trial="Study 452 (second pivotal Phase 3, NCT06462612)", nct="NCT06462612",
         indication="Manic episodes, with or without mixed features, associated with bipolar I disorder in adults",
         url=U_JNJ, src="company release (company newsroom)",
         head=("Johnson & Johnson Announces CAPLYTA (lumateperone) Shows Significant and Rapid Improvement in Bipolar "
               "Mania in Second Pivotal Phase 3 Study"),
         lead="",
         quote=("Study 452, the second pivotal Phase 3 study evaluating CAPLYTA (lumateperone) for the treatment of "
                "manic episodes with or without mixed features in adults with bipolar I disorder, met its primary and "
                "key secondary endpoints."),
         when="J&J release, “New Brunswick, N.J. (November 10, 2026)”, no time printed",
         tail=(" The release says the two positive Phase 3 studies will support a planned U.S. regulatory submission; "
               "the first, Study 451, was announced on September 21, 2026."),
         oc=MET),
    dict(id="readout_imvt_2026-11-09-d2tra", t="IMVT", company="Immunovant, Inc.", d="2026-11-09",
         name="IMVT-1402 Phase 2b difficult-to-treat rheumatoid arthritis Period 2 primary endpoint results",
         ta="Immunology", program="IMVT-1402",
         trial=("Potentially registrational trial in difficult-to-treat rheumatoid arthritis (Phase 2b per "
                "ClinicalTrials.gov NCT06754462)"), nct=None,
         indication="Active, difficult-to-treat, ACPA-positive rheumatoid arthritis",
         url=U_IMVT, src="company release (SEC filing, 8-K exhibit 99.1)",
         head=("Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended "
               "September 30, 2026"),
         lead="",
         quote="IMVT-1402 600 mg met the primary endpoint of ACR20 response at Week 28 (92.5% vs. 75.6% placebo, p=0.0139).",
         when="Immunovant release, “DURHAM, N.C. November 9, 2026”, no time printed (conference call 8:00 a.m. ET)",
         tail=(" The release says participants randomized to IMVT-1402 300 mg did not show a difference from placebo "
               "(75.0% maintaining an ACR20 response at Week 28, p=0.9426). "
               "It names no phase or NCT number; ClinicalTrials.gov NCT06754462 describes this Phase 2b randomized "
               "withdrawal trial."),
         by_hand=("red team 2027-01-02: the release gives the 600 mg dose meeting the primary endpoint and the 300 mg dose "
                  "showing no difference from placebo, so the outcome names the dose"),
         oc=("Met primary endpoint (600 mg dose)", "positive")),
    dict(id="readout_orka_2026-10-26-everlastb", t="ORKA", company="Oruka Therapeutics, Inc.", d="2026-10-26",
         name="ORKA-001 Phase 2b EVERLAST-B Week 16 results (psoriasis)", ta="Dermatology",
         program="ORKA-001", trial="EVERLAST-B (Phase 2b)", nct=None,
         indication="Moderate-to-severe plaque psoriasis",
         url=U_ORKA, src="company release (SEC filing, 8-K exhibit 99.1)",
         head=("Oruka Therapeutics Announces Positive Week 16 Results for ORKA-001 from the Ongoing EVERLAST-B Trial "
               "in Moderate-to-Severe Psoriasis"),
         lead="",
         quote=("61% of patients in the high-dose group achieved the primary endpoint of PASI 100 at Week 16, "
                "compared to 0% of patients receiving placebo (p<0.0001)."),
         when="Oruka release, “MENLO PARK, Calif., October 26, 2026”, no time printed (webcast 8:00 a.m. ET)",
         tail=(" The release says EVERLAST-B randomized 187 patients 1:1:1:1 to a low, mid or high dose of ORKA-001 "
               "or placebo."),
         oc=("Positive Week 16 results (company's words)", "positive")),
    dict(id="readout_mirm_2026-10-12-expand", t="MIRM", company="Mirum Pharmaceuticals, Inc.", d="2026-10-12",
         name="maralixibat (LIVMARLI) Phase 3 EXPAND topline (cholestatic pruritus)", ta="Hepatology",
         program="maralixibat (LIVMARLI)", trial="EXPAND (Phase 3)", nct=None,
         indication="Cholestatic pruritus in ultra-rare cholestatic liver diseases, children and adults",
         url=U_MIRM, src="company statement (SEC filing, 8-K Item 8.01)",
         head=("Mirum Pharmaceuticals Announces Primary Endpoint Met in Phase 3 EXPAND Study of LIVMARLI (maralixibat) "
               "in Ultra-Rare Cholestatic Liver Diseases"),
         lead="",
         quote=("The study met its primary endpoint and achieved statistical significance across all five prespecified "
                "secondary endpoints, including the three endpoints in patients with BA and a native liver."),
         when=("Mirum 8-K Item 8.01, “On October 12, 2026, Mirum Pharmaceuticals, Inc. ... announced topline results "
               "from the Phase 3 EXPAND study”; Business Wire release listed at 8:00 AM that day"),
         tail=" The 8-K says EXPAND enrolled 52 patients, 46 pediatric and six adult.",
         oc=MET),
    dict(id="readout_cuvl_2026-12-16-cuv105", t="CUVL", company="Clinuvel Pharmaceuticals Ltd", d="2026-12-16",
         name="afamelanotide (SCENESSE) Phase III CUV105 topline (vitiligo)", ta="Dermatology",
         program="afamelanotide (SCENESSE) with adjunct NB-UVB", trial="CUV105 (non-registration Phase III)", nct=None,
         indication="Vitiligo (Fitzpatrick skin types III to VI)",
         url=U_CUVL, src="company release (SEC filing, 6-K exhibit 99.1)",
         head="SCENESSE ® in vitiligo: CUV105 topline results",
         lead="",
         quote=("SCENESSE ® and adjunct NB-UVB therapy did not provide statistically significant benefit over NB-UVB "
                "monotherapy"),
         when="Clinuvel release, “Melbourne” dateline, 16 December 2026 (Melbourne date, no time printed); 6-K filed Dec 16",
         tail=(" The release names T-VASI50 (a total body surface area response) as the primary endpoint and says "
               "that final results are expected in the middle of 2027."),
         oc=("No statistically significant benefit (company's words)", "negative")),
    dict(id="readout_vnda_2026-10-27-nereus3601", t="VNDA", company="Vanda Pharmaceuticals Inc.", d="2026-10-27",
         name="tradipitant (NEREUS) Phase III Study 3601 results (GLP-1-induced vomiting)", ta="Gastroenterology",
         program="tradipitant (NEREUS)", trial="Study 3601 (VP-VLY-686-3601, Phase III)", nct=None,
         indication="Prevention of vomiting associated with GLP-1 receptor agonist therapy",
         url=U_VNDA, src="company release (PR Newswire)",
         head=("Vanda Pharmaceuticals Announces Positive Results from Study 3601 of NEREUS™ (tradipitant) for "
               "Prevention of GLP-1-Induced Vomiting"),
         lead="",
         quote="Any vomiting (primary) 43.0% (61/142) vs 58.5% (96/164) placebo (p=0.006); 27% relative reduction",
         when="Vanda release, “WASHINGTON, Oct. 27, 2026 /PRNewswire/”, 06:50 ET",
         tail=(" Participants received a single 1 mg dose of semaglutide, per the release. The site's other "
               "tradipitant row (Motion Delos, motion sickness) is a different trial."),
         oc=("Positive results (company's words)", "positive")),
]


def review(f):
    q = f["quote"]
    end = "" if q.endswith(".") else "."
    return (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). Per the company, "
            f"{f['lead']}“{q}”{end}{f.get('tail', '')}")


RED = (f"{DAY}: found by an OMW pass over EDGAR full-text search (8-K and 6-K, Oct 1 to Dec 31, 2026) and company "
       "press-release lists; release re-opened by a red-team pass: headline, quote, trial name, phase and NCT (where "
       "stated) checked word for word; no earlier release of the result found; the ticker still trades on a US "
       "exchange and is not a target in acquisitions.json; no partner row for the trial.")


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = 0
    for f in NEW:
        rv = review(f)
        oc, outcome = f["oc"]
        dd = {"nct_id": None, "indication": f["indication"], "market_cap_usd": None, "program": f["program"],
              "trial": f["trial"], "source_url": f["url"], "source": f["src"],
              "readout_described": "topline / primary endpoint results", "review": rv,
              "reported_source_url": f["url"],
              "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own release of {f['d']} "
                                                        "reporting the readout"}],
              "ta_basis": f"indication named in company source: {f['indication']}", "red_team": RED}
        if f.get("nct"):
            dd["nct_stated"] = f["nct"]
        if f.get("by_hand"):
            dd["oc_by_hand"] = f["by_hand"]
        want = {"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": UA, "_d": dd,
                "oc": oc}
        blob = json.dumps(want, ensure_ascii=False)
        assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, f["id"]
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
                 "indication": f["indication"],
                 "note": (f"OMW {DAY}: Oct-Dec 2026 result the site never listed (EDGAR and newsroom pass); "
                          "red-teamed against the primary release")}
        old = next((m for m in man["reported"] if m.get("id") == f["id"]), None)
        if old != entry:
            man["reported"] = [m for m in man["reported"] if m.get("id") != f["id"]] + [entry]
            n += 1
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
