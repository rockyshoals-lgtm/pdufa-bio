# -*- coding: utf-8 -*-
"""apply_0102l_mixed.py -- seven company-reported Phase 3 results of 2026 (June to September) that pdufa.bio never
listed (OMW, Eastern day Jan 2, 2027): Novartis Lp(a)HORIZON (with its Ionis partner row), Novartis REMODEL-1/-2,
Novartis HARBOR, Novo Nordisk ZEUS, and Definium Therapeutics Voyage and Emerge.

How they were checked: each lead (r0102k/res4.md) was searched in EDGAR full-text search (6-K and 8-K, 2026) and the
first announcement opened with WebFetch on the Eastern day Jan 2, 2027 (~13:40-14:40 UTC = 8:40-9:40 AM ET =
5:40-6:40 AM PT; the fetch tool served stored copies of the SEC pages). Each trial was checked against the dataset
(rows, _d.resolution, readout_reported_manual.json) and PR 1097's dataset (branch claude/project-thread-7f9128): none
of the seven trials is on the site or on that branch. A red-team pass re-opened every source and checked the
headline, quoted words, trial name, phase and date word for word; sentences longer than the fetch tool's quote limit
were printed in segments and are joined here with a single space (footnote numbers dropped).

Every ticker still trades on a US exchange: Novartis (NYSE ADS: NVS) and Novo Nordisk (NYSE ADS: NVO) file 6-Ks;
Ionis "(Nasdaq: IONS)" (Sep 4 release); Definium "(Nasdaq: DFTX)" (Aug 12 release; EDGAR full text Dec 1, 2026 to
Jan 4, 2027 shows only Form 4 and 144 filings, no Form 25 or 15). None is a target in acquisitions.json.

New rows (id, ticker, release day by the Eastern calendar, source):
 1. readout_nvs_2026-09-04-lpahorizon  NVS  2026-09-04  Novartis 6-K ("Basel, September 4, 2026"; the Ritzau
    distribution shows "4.9.2026 22:30:00 CEST" = 20:30 UTC = 4:30 PM ET Sep 4, after the close). Headline "Novartis
    announces Lp(a)HORIZON Phase III topline results for pelacarsen in patients with elevated Lp(a) and established
    cardiovascular disease (CVD)". "Novartis today announced that the pelacarsen phase III Lp(a)HORIZON trial, a
    pioneering cardiovascular outcomes study, did not meet its primary endpoint of reducing the risk of cardiovascular
    events, a composite of cardiovascular death, non-fatal myocardial infarction, non-fatal stroke, and urgent coronary
    revascularization requiring hospitalization, compared to placebo." 8,323 patients; NCT04023552. Partner row 2.
    https://www.sec.gov/Archives/edgar/data/1114448/000117184326005896/f6k_090426.htm
 2. readout_ions_2026-09-04-lpahorizon  IONS  2026-09-04  Ionis 8-K exhibit 99.1 ("CARLSBAD, Calif., September 4,
    2026", no time printed; the EDGAR filing's files are stamped 2026-09-04 17:00:39, Eastern, after the close).
    Headline begins "Ionis partner Novartis announces Lp(a)HORIZON Phase 3 topline results for pelacarsen" (the rest
    names the patient population; shortened with "..." in the row). Body: the trial "did not meet its primary endpoint of reducing the risk of cardiovascular
    events". Same trial as row 1 (partner-row pattern of readout_stok_2027-09-30-emperor: each company's row from its
    own release, linked by _d.partner_row).
    https://www.sec.gov/Archives/edgar/data/874015/000114036126035802/ef20081690_ex99-1.htm
 3. readout_nvs_2026-09-01-remodel  NVS  2026-09-01  Novartis 6-K ("Basel, September 1, 2026", no time printed).
    Headline "Novartis remibrutinib, a high-efficacy oral BTK inhibitor, significantly reduces relapse rates and shows
    favorable safety profile in Phase III RMS trials". "REMODEL-1/-2 trials met their primary endpoint, significantly
    reducing annualized relapse rate (ARR) vs teriflunomide in people living with relapsing multiple sclerosis (RMS)".
    About 2,000 patients, remibrutinib 100 mg vs teriflunomide; NCT05147220 and NCT05156281. EDGAR full text
    "REMODEL-1" Jan 1 to Aug 31, 2026: no Novartis filing (no earlier result). The site's SPMS row
    (readout_nvs_2029-12-31) is a different trial.
    https://www.sec.gov/Archives/edgar/data/1114448/000117184326005824/f6k_090126.htm
 4. readout_nvs_2026-09-08-harbor  NVS  2026-09-08  Novartis 6-K ("Basel, September 8, 2026", no time printed).
    Headline "Novartis provides update on delpacibart etedesiran (del-desiran) Phase III HARBOR study". "Novartis today
    announced that the global Phase III HARBOR study evaluating del-desiran in people living with myotonic dystrophy
    type 1 (DM1) did not demonstrate statistically significant improvement versus placebo on the primary endpoint of
    video hand opening time (vHOT), a novel measure of hand myotonia." About 150 participants; NCT06411288.
    https://www.sec.gov/Archives/edgar/data/1114448/000117184326005908/f6k_090826.htm
 5. readout_nvo_2026-07-31-zeus  NVO  2026-07-31  Novo Nordisk company announcement No 45 / 2026 (6-K; novonordisk.com
    gives 2026-07-31T11:21:00Z = 7:21 AM ET, before the open). Headline "Novo Nordisk provides update on the ZEUS phase 3
    trial in people with ASCVD, CKD and inflammation". "While ziltivekimab demonstrated target engagement and
    inhibition of the IL-6 pathway, as reflected by expected reductions in free IL-6 and high-sensitivity C-reactive
    protein (hsCRP) respectively, this did not translate into major adverse cardiovascular events (MACE) risk
    reduction versus placebo in people with atherosclerotic cardiovascular disease (ASCVD), chronic kidney disease
    (CKD) and inflammation (hazard ratio, 0.99; 95% confidence interval, 0.88 to 1.11)". Over 6,300 people. Novo's
    Q3 2026 report (company announcement No 65 / 2026, 6-K Nov 4, 2026) states "Ziltivekimab phase 3 trials ZEUS and
    HERMES did not meet the primary endpoint". The Q1 report (May 6, 2026) still listed ZEUS results for Q3 2026, so
    July 31 is the first announcement.
    https://www.sec.gov/Archives/edgar/data/353278/000117184326005109/f6k_073126.htm
 6. readout_dftx_2026-08-12-voyage  DFTX  2026-08-12  Definium 8-K exhibit 99.1 (Business Wire, New York; the 8-K
    says "On August 12, 2026, Definium Therapeutics, Inc. (the "Company") issued a press release"; webcast 8:00 a.m.
    EDT that day, before the open). Headline "Definium Therapeutics Announces Positive Topline Results from Phase 3
    Voyage Study of DT120 ODT in Generalized Anxiety Disorder". "Voyage met its primary endpoint, demonstrating a
    statistically significant and clinically meaningful improvement from baseline compared with placebo"; highlights:
    "Study met primary and all key secondary efficacy endpoints". 214 participants; primary endpoint HAM-A at Week 12.
    https://www.sec.gov/Archives/edgar/data/1813814/000110465926094528/tm2622948d1_ex99-1.htm
 7. readout_dftx_2026-06-22-emerge  DFTX  2026-06-22  Definium 8-K exhibit 99.1 (the 8-K: "On June 22, 2026,
    Definium Therapeutics, Inc. (the "Company") issued a press release"; webcast 8:00 a.m. EDT). Headline "Definium
    Therapeutics Announces Positive Topline Results from Phase 3 Emerge Study of DT120 Orally Disintegrating Tablet
    (ODT) in Major Depressive Disorder". "Emerge met its primary endpoint, demonstrating a statistically significant
    and clinically meaningful improvement" (MADRS total score at Week 6). 149 participants. The Voyage release refers to
    "the positive Emerge results in major depressive disorder (MDD) announced in June."
    https://www.sec.gov/Archives/edgar/data/1813814/000110465926076091/tm2618434d1_ex99-1.htm

The site's passed DFTX row readout_dftx_2026-09-30 (keyed on a June 424B5 that guided both Voyage and Panorama) stays
resolved to Panorama (Sep 14); rows 6 and 7 are the two other Phase 3 results and do not change it.

Stored as apply_0102k_results.py stores results the site never listed (st Reported, d = release day, dp day, source
and reported_source_url = the company's SEC exhibit, outcome words in "oc", a readout_reported_manual.json entry).
No /corrections entry: no published fact was wrong (new results).

Idempotent. Facts only, not investment advice; no prices. RULE 1: release days are the Eastern calendar day of each
release; times stated above are converted to Eastern (EDT, UTC-4, in June to September 2026).

    python apply_0102l_mixed.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2027-01-02"            # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T14:45:00Z"

U_NVS_LPA = "https://www.sec.gov/Archives/edgar/data/1114448/000117184326005896/f6k_090426.htm"
U_IONS_LPA = "https://www.sec.gov/Archives/edgar/data/874015/000114036126035802/ef20081690_ex99-1.htm"
U_NVS_REMODEL = "https://www.sec.gov/Archives/edgar/data/1114448/000117184326005824/f6k_090126.htm"
U_NVS_HARBOR = "https://www.sec.gov/Archives/edgar/data/1114448/000117184326005908/f6k_090826.htm"
U_NVO_ZEUS = "https://www.sec.gov/Archives/edgar/data/353278/000117184326005109/f6k_073126.htm"
U_NVO_Q3 = "https://www.sec.gov/Archives/edgar/data/0000353278/000162828026069805/caq32026.htm"
U_DFTX_VOYAGE = "https://www.sec.gov/Archives/edgar/data/1813814/000110465926094528/tm2622948d1_ex99-1.htm"
U_DFTX_EMERGE = "https://www.sec.gov/Archives/edgar/data/1813814/000110465926076091/tm2618434d1_ex99-1.htm"

SEC6K = "company release (SEC filing, Form 6-K)"
SEC8K = "company release (SEC filing, 8-K exhibit 99.1)"

LPA_TRIAL = "Lp(a)HORIZON (Phase 3 cardiovascular outcomes trial, NCT04023552)"
LPA_IND = "Elevated lipoprotein(a) with established cardiovascular disease"

NEW = [
    dict(id="readout_nvs_2026-09-04-lpahorizon", t="NVS", company="Novartis Ag", d="2026-09-04",
         name="pelacarsen Phase 3 Lp(a)HORIZON topline (elevated Lp(a), established cardiovascular disease)",
         ta="Cardiovascular", program="pelacarsen (licensed from Ionis)", trial=LPA_TRIAL, indication=LPA_IND,
         nct="NCT04023552", url=U_NVS_LPA, src=SEC6K,
         head=("Novartis announces Lp(a)HORIZON Phase III topline results for pelacarsen in patients with elevated "
               "Lp(a) and established cardiovascular disease (CVD)"),
         quote=("Novartis today announced that the pelacarsen phase III Lp(a)HORIZON trial, a pioneering "
                "cardiovascular outcomes study, did not meet its primary endpoint of reducing the risk of "
                "cardiovascular events"),
         lead="Per the company,",
         when=("Novartis release, Basel, September 4, 2026; distributed 22:30 CEST, which is 4:30 PM ET, after the "
               "US market close"),
         tail=(" The primary endpoint was a composite of cardiovascular death, non-fatal myocardial infarction, "
               "non-fatal stroke and urgent coronary revascularization requiring hospitalization, compared with "
               "placebo; the trial enrolled 8,323 patients. Novartis holds global rights to pelacarsen under a "
               "license and collaboration agreement with Ionis Pharmaceuticals, whose own release of the same day is "
               "listed under IONS."),
         oc=("Did not meet primary endpoint", "primary endpoint not met"), after=True,
         partner={"id": "readout_ions_2026-09-04-lpahorizon",
                  "note": "same trial listed under Ionis (licensor) from Ionis's own release"}),
    dict(id="readout_ions_2026-09-04-lpahorizon", t="IONS", company="Ionis Pharmaceuticals Inc.", d="2026-09-04",
         name="pelacarsen Phase 3 Lp(a)HORIZON topline, run by partner Novartis (elevated Lp(a), cardiovascular disease)",
         ta="Cardiovascular", program="pelacarsen (partnered with Novartis)", trial=LPA_TRIAL, indication=LPA_IND,
         nct="NCT04023552", url=U_IONS_LPA, src=SEC8K,
         head="Ionis partner Novartis announces Lp(a)HORIZON Phase 3 topline results for pelacarsen ...",
         quote="did not meet its primary endpoint of reducing the risk of cardiovascular events",
         lead="Per Ionis, the trial",
         when=("Ionis release, Carlsbad, Calif., September 4, 2026, no time printed; the 8-K's files are stamped "
               "17:00 ET that day, after the US market close"),
         tail=(" Ionis describes Lp(a)HORIZON as a Phase 3, randomized, placebo-controlled, double-blind, "
               "parallel-group, multi-center global cardiovascular outcomes trial (NCT04023552). Novartis licensed "
               "pelacarsen from Ionis and runs the trial; its own release of the same day is listed under NVS."),
         oc=("Did not meet primary endpoint", "primary endpoint not met"), after=True,
         partner={"id": "readout_nvs_2026-09-04-lpahorizon",
                  "note": "same trial listed under Novartis (licensee, runs the trial) from Novartis's own release"}),
    dict(id="readout_nvs_2026-09-01-remodel", t="NVS", company="Novartis Ag", d="2026-09-01",
         name="remibrutinib Phase 3 REMODEL-1 and REMODEL-2 topline (relapsing multiple sclerosis)", ta="CNS",
         program="remibrutinib (Rhapsido)",
         trial="REMODEL-1 and REMODEL-2 (two identical Phase 3 trials, NCT05147220 and NCT05156281)",
         indication="Relapsing multiple sclerosis (RMS)", nct="NCT05147220, NCT05156281", url=U_NVS_REMODEL, src=SEC6K,
         head=("Novartis remibrutinib, a high-efficacy oral BTK inhibitor, significantly reduces relapse rates and "
               "shows favorable safety profile in Phase III RMS trials"),
         quote=("REMODEL-1/-2 trials met their primary endpoint, significantly reducing annualized relapse rate (ARR) "
                "vs teriflunomide in people living with relapsing multiple sclerosis (RMS)"),
         lead="Per the company,",
         when="Novartis release, Basel, September 1, 2026, no time printed",
         tail=(" The release describes REMODEL-1 and REMODEL-2 as identical multicenter, randomized, double-blind, "
               "active comparator-controlled Phase III studies in which approximately 2,000 patients were randomized "
               "1:1 to remibrutinib 100 mg or teriflunomide."),
         oc=("Met primary endpoint (both trials)", "positive"), after=False, partner=None),
    dict(id="readout_nvs_2026-09-08-harbor", t="NVS", company="Novartis Ag", d="2026-09-08",
         name="del-desiran (delpacibart etedesiran) Phase 3 HARBOR topline (myotonic dystrophy type 1)",
         ta="Rare disease", program="delpacibart etedesiran (del-desiran)",
         trial="HARBOR (global Phase 3, NCT06411288)", indication="Myotonic dystrophy type 1 (DM1)",
         nct="NCT06411288", url=U_NVS_HARBOR, src=SEC6K,
         head="Novartis provides update on delpacibart etedesiran (del-desiran) Phase III HARBOR study",
         quote=("Novartis today announced that the global Phase III HARBOR study evaluating del-desiran in people "
                "living with myotonic dystrophy type 1 (DM1) did not demonstrate statistically significant "
                "improvement versus placebo on the primary endpoint of video hand opening time (vHOT), a novel "
                "measure of hand myotonia."),
         lead="Per the company,",
         when="Novartis release, Basel, September 8, 2026, no time printed",
         tail=(" The release describes HARBOR as a randomized, double-blind, placebo-controlled study of about 150 "
               "participants over 54 weeks and says evidence of clinical activity was observed in secondary "
               "endpoints and exploratory analyses."),
         oc=("No statistically significant improvement on primary endpoint (company's words)",
             "primary endpoint not met"), after=False, partner=None),
    dict(id="readout_nvo_2026-07-31-zeus", t="NVO", company="Novo Nordisk A/S", d="2026-07-31",
         name="ziltivekimab Phase 3 ZEUS cardiovascular outcomes results (ASCVD, CKD and inflammation)",
         ta="Cardiovascular", program="ziltivekimab",
         trial="ZEUS (Phase 3 event-driven cardiovascular outcomes trial)",
         indication="Atherosclerotic cardiovascular disease with chronic kidney disease and inflammation",
         nct=None, url=U_NVO_ZEUS, src=SEC6K,
         head="Novo Nordisk provides update on the ZEUS phase 3 trial in people with ASCVD, CKD and inflammation",
         quote=("this did not translate into major adverse cardiovascular events (MACE) risk reduction versus "
                "placebo"),
         lead="Per the company, ziltivekimab showed target engagement, but",
         when=("Novo Nordisk company announcement No 45 / 2026, Bagsværd, 31 July 2026; novonordisk.com gives 11:21 UTC, which is "
               "7:21 AM ET, before the US market open"),
         tail=(" The announcement gives a hazard ratio of 0.99 (95% confidence interval 0.88 to 1.11) in more than "
               "6,300 people with ASCVD, CKD and inflammation (hsCRP of 2 mg/L or more) treated with once-monthly "
               "ziltivekimab 15 mg or placebo. Novo Nordisk's Q3 2026 report (company announcement No 65 / 2026, "
               "Form 6-K, November 4, 2026) states \u201cZiltivekimab phase 3 trials ZEUS and HERMES did not meet "
               "the primary endpoint\u201d. ClinicalTrials.gov NCT05021835 lists time to first 3-point MACE as ZEUS's "
               "primary outcome."),
         oc=("Did not meet primary endpoint", "primary endpoint not met"), after=False, partner=None,
         extra_src=U_NVO_Q3),
    dict(id="readout_dftx_2026-08-12-voyage", t="DFTX", company="Definium Therapeutics, Inc.", d="2026-08-12",
         name="DT120 ODT Phase 3 Voyage topline (generalized anxiety disorder)", ta="CNS",
         program="DT120 ODT",
         trial="Voyage (Phase 3, randomized, double-blind, placebo-controlled)",
         indication="Generalized anxiety disorder (GAD)", nct=None, url=U_DFTX_VOYAGE, src=SEC8K,
         head=("Definium Therapeutics Announces Positive Topline Results from Phase 3 Voyage Study of DT120 ODT in "
               "Generalized Anxiety Disorder"),
         quote=("Voyage met its primary endpoint, demonstrating a statistically significant and clinically "
                "meaningful improvement from baseline compared with placebo"),
         lead="Per the company,",
         when=("Definium release, Business Wire, New York, August 12, 2026 (date from the 8-K); webcast 8:00 a.m. "
               "EDT that day, before the US market open"),
         tail=(" The release says the study met its primary and all key secondary efficacy endpoints; it enrolled 214 "
               "adults given a single 100 \u00b5g dose of DT120 ODT or placebo, with change from baseline in HAM-A "
               "total score at Week 12 as the primary endpoint."),
         oc=("Met primary and all key secondary endpoints", "positive"), after=False, partner=None,
         by_hand="red team 2027-01-02: the release says the study met its primary and all key secondary endpoints"),
    dict(id="readout_dftx_2026-06-22-emerge", t="DFTX", company="Definium Therapeutics, Inc.", d="2026-06-22",
         name="DT120 ODT Phase 3 Emerge topline (major depressive disorder)", ta="CNS",
         program="DT120 ODT",
         trial="Emerge (Phase 3, randomized, double-blind, placebo-controlled)",
         indication="Major depressive disorder (MDD)", nct=None, url=U_DFTX_EMERGE, src=SEC8K,
         head=("Definium Therapeutics Announces Positive Topline Results from Phase 3 Emerge Study of DT120 Orally "
               "Disintegrating Tablet (ODT) in Major Depressive Disorder"),
         quote=("Emerge met its primary endpoint, demonstrating a statistically significant and clinically "
                "meaningful improvement"),
         lead="Per the company,",
         when=("Definium release, New York, June 22, 2026 (date from the 8-K); webcast 8:00 a.m. EDT that day, before "
               "the US market open"),
         tail=(" The release says the study enrolled 149 adults across 20 sites given a single 100 \u00b5g dose of "
               "DT120 ODT or placebo, with change from baseline in MADRS total score at Week 6 as the primary "
               "endpoint."),
         oc=("Met primary endpoint", "positive"), after=False, partner=None),
]

def review(f):
    q = f["quote"]
    end = "" if q.endswith(".") else "."
    body = f"{f['lead']} \u201c{q}\u201d{end}"
    return (f"{f['company']} reported this readout on {f['d']}: \u201c{f['head']}\u201d ({f['when']}). "
            f"{body}{f.get('tail', '')}")


RED = (f"{DAY}: found by an OMW pass over EDGAR full-text search (6-K and 8-K, 2026); source re-opened by a red-team "
       "pass: headline, quote, trial name, phase and date checked word for word; no earlier release of the result "
       "found; the ticker still trades on a US exchange and is not a target in acquisitions.json; the trial is not on "
       "PR 1097's branch.")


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
        if f["nct"]:
            dd["nct_stated"] = f["nct"]
        if f.get("partner"):
            dd["partner_row"] = f["partner"]
        if f.get("by_hand"):
            dd["oc_by_hand"] = f["by_hand"]
        if f.get("extra_src"):
            dd["outcome_source_url"] = f["extra_src"]
        want = {"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": UA, "_d": dd,
                "oc": oc}
        clean(json.dumps(want, ensure_ascii=False), f["id"])
        cur = by.get(f["id"])
        if cur is None:
            # no second row for the same trial under the same ticker
            key = f["trial"].split(" (")[0].lower()
            twins = [r["id"] for r in rows if r.get("t") == f["t"] and r.get("type") == "Readout"
                     and key in (str(r.get("name")) + " " + str((r.get("_d") or {}).get("trial"))).lower()]
            assert not twins, (f["id"], twins)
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
        entry["note"] = (f"OMW {DAY}: 2026 result the site never listed (EDGAR pass); red-teamed against the "
                         "company's own statement")
        clean(json.dumps(entry, ensure_ascii=False), f["id"])
        put_manual(entry)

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
