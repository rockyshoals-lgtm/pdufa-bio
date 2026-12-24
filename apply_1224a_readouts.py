# -*- coding: utf-8 -*-
"""apply_1224a_readouts.py -- OMW 2026-12-24 (ET): readout news of Dec 17-23, 2026, each read at its primary source.

REPORTED (rows that were guided for 2026):
  TARA  IV Choline Chloride, THRIVE-3 Phase 2b interim. GlobeNewswire, December 22, 2026 16:15 ET (after the close):
        "All evaluable patients met the primary endpoint of increases in plasma choline levels at Week 8".
  MNOV  MN-166 (ibudilast), COMBAT-ALS Phase 2b/3 topline. GlobeNewswire, December 23, 2026 06:00 ET: "the double-blind
        portion of the study did not meet its primary endpoint".
NEW, reported (no row before):
  REGN  cemdisiran + pozelimab (cemdi-poze), Phase 3 ACCESS-1 registrational Cohort B, PNH. GlobeNewswire, December 22,
        2026 07:00 ET: met co-primary endpoints of non-inferiority to eculizumab. (The site's REGN cemdisiran row for
        geographic atrophy is a different study and stays as it is.)
NEW, guided (company statements of Dec 21-23):
  RNTX  LTI-03, Phase 2 RENEW (IPF): "we expect to report topline data in the third quarter of 2027" (8-K Ex 99.1,
        release dated December 22, 2026).
  DARE  Ovaprene, pivotal Phase 3: "topline efficacy and safety results in summer 2027" (GlobeNewswire, December 21,
        2026 08:35 ET).
  VRTX  VX-670 GALILEO: "Vertex expects to provide an update in the second half of 2027." (Business Wire, Dec 21, 2026).
  TARA  THRIVE-3 dose confirmation phase final results: "in mid-2027" (the December 22 release).
MOVED by the company:
  readout_cocp_2026-12-31  Cocrystal CDI-988 Phase 1b challenge study: was "late 2026" (Nov 15 release). Cocrystal's
        prospectus supplement of December 14, 2026: "We expect the study to be completed in the first quarter of 2027"
        and "It is not likely we will receive the report and be able to assess the report until January 2027." Dated the
        first quarter of 2027, with a /corrections entry.

Outcome words are the companies' own. Idempotent. Facts only, not investment advice. RULE 1: times as printed (ET).

    python apply_1224a_readouts.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

TARA_URL = "https://www.globenewswire.com/news-release/2026/12/22/3426456/0/en/index.html"
MNOV_URL = "https://www.globenewswire.com/news-release/2026/12/23/3426619/7767/en/index.html"
REGN_URL = "https://www.globenewswire.com/news-release/2026/12/22/3425853/0/en/index.html"
RNTX_URL = "https://www.sec.gov/Archives/edgar/data/1420565/000119312526506203/d101320dex991.htm"
DARE_URL = "https://www.globenewswire.com/news-release/2026/12/21/3425150/30757/en/index.html"
VRTX_URL = ("https://www.businesswire.com/news/home/20261221109635/en/Vertex-Provides-Update-on-Phase-12-GALILEO-Study-"
            "of-VX-670-in-Myotonic-Dystrophy-Type-1")
COCP_URL = "https://www.sec.gov/Archives/edgar/data/1412486/000149315226056701/form424b5.htm"

RESOLVE = [
    dict(id="readout_tara_2026-12-31", t="TARA", drug="IV Choline Chloride", date="2026-12-22", outcome="reported",
         head=("Protara Therapeutics Reports Positive Interim Results from Phase 2b Open-Label Dose Confirmation Phase of "
               "the THRIVE-3 Registrational Trial of IV Choline Chloride in Patients on Parenteral Support"),
         url=TARA_URL,
         quote="All evaluable patients met the primary endpoint of increases in plasma choline levels at Week 8",
         when="GlobeNewswire, December 22, 2026, 16:15 ET, after the 4:00 PM ET close", after_close=True, extra=""),
    dict(id="readout_mnov_2026-12-31", t="MNOV", drug="MN-166 (ibudilast)", date="2026-12-23",
         outcome="primary endpoint not met",
         head=("MediciNova Announces Topline Results from the COMBAT-ALS Phase 2b/3 Clinical Trial of MN-166 (ibudilast) "
               "in Amyotrophic Lateral Sclerosis; Primary Endpoint Not Met in the Overall Studied ALS Population"),
         url=MNOV_URL, quote="the double-blind portion of the study did not meet its primary endpoint",
         when="GlobeNewswire, December 23, 2026, 06:00 ET", extra=""),
]

NEW = dict(id="readout_regn_2026-12-22-access1", t="REGN", company="Regeneron Pharmaceuticals Inc.", d="2026-12-22",
           name=("cemdisiran + pozelimab (cemdi-poze), paroxysmal nocturnal hemoglobinuria: Phase 3 ACCESS-1 "
                 "registrational Cohort B (vs eculizumab)"),
           ta="Hematology", program="cemdisiran + pozelimab (cemdi-poze)",
           trial="ACCESS-1 (Phase 3), registrational Cohort B",
           indication="Paroxysmal nocturnal hemoglobinuria (PNH)", url=REGN_URL, outcome="positive",
           head=("Cemdisiran and Pozelimab (cemdi-poze) Pivotal Trial Met Co-Primary Endpoints of Non-Inferiority "
                 "Compared to Eculizumab in Transfusion Avoidance and Control of Hemolysis in Patients with Paroxysmal "
                 "Nocturnal Hemoglobinuria"),
           lead="the registrational Cohort B result: ",
           quote="74.0% of cemdi-poze patients did not require a transfusion",
           when="GlobeNewswire, December 22, 2026, 07:00 ET")

GUIDED = [
    dict(id="readout_rntx_2027-09-30", t="RNTX", company="Rein Therapeutics, Inc.", d="2027-09-30", dp="quarter",
         dm="2027-09", name="LTI-03 Phase 2 RENEW topline (idiopathic pulmonary fibrosis)", ta="Respiratory",
         program="LTI-03", trial="RENEW (Phase 2)", indication="Idiopathic pulmonary fibrosis (IPF)",
         prec="quarter", win="2027-Q3", label="in the third quarter of 2027", form="8-K", filed="2026-12-22",
         quote="we expect to report topline data in the third quarter of 2027.", url=RNTX_URL,
         source="company guidance (SEC filing)", described="topline data"),
    dict(id="readout_dare_2027-12-31", t="DARE", company="Daré Bioscience, Inc.", d="2027-12-31", dp="year",
         dm=None, name="Ovaprene pivotal Phase 3 topline", ta="Women's health",
         program="Ovaprene", trial="Pivotal Phase 3 (NCT06127199)", indication="Non-hormonal monthly contraception",
         prec="year", win="2027", label="summer 2027", form="press release", filed="2026-12-21",
         quote="anticipates reporting topline efficacy and safety results in summer 2027", url=DARE_URL,
         source="company guidance (company release)", described="topline efficacy and safety results"),
    dict(id="readout_vrtx_2027-12-31-vx670", t="VRTX", company="Vertex", d="2027-12-31", dp="year", dm=None,
         name="VX-670 Phase 1/2 GALILEO update", ta="Rare disease", program="VX-670", trial="Phase 1/2 GALILEO",
         indication="Myotonic dystrophy type 1", prec="half", win="2027-H2", label="in the second half of 2027",
         form="press release", filed="2026-12-21",
         quote="Vertex expects to provide an update in the second half of 2027.", url=VRTX_URL,
         source="company guidance (company release)", described="update"),
    dict(id="readout_tara_2027-12-31", t="TARA", company="Protara Therapeutics, Inc.", d="2027-12-31", dp="year",
         dm=None, name="IV Choline Chloride THRIVE-3 dose confirmation phase final results", ta="Gastroenterology",
         program="IV Choline Chloride", trial="THRIVE-3 (Phase 2b dose confirmation phase, registrational)",
         indication="Intestinal failure in patients dependent on parenteral support (PS) with choline deficiency",
         prec="year", win="2027", label="mid-2027", form="press release", filed="2026-12-22",
         quote="Expect to announce final results from dose confirmation phase of THRIVE-3 in mid-2027", url=TARA_URL,
         source="company guidance (company release)", described="final results (dose confirmation phase)"),
]

COCP = dict(id="readout_cocp_2026-12-31", t="COCP", d="2027-03-31",
            # 2026-12-24 red team: the label keeps to the company's words (it is "not likely" to receive the report
            # until January 2027), not a firmer "not before January 2027"
            label="in the first quarter of 2027 (study completion; Cocrystal says it is not likely to receive the report until January 2027)",
            quote=("We expect the study to be completed in the first quarter of 2027. … It is not likely we will receive "
                   "the report and be able to assess the report until January 2027."),
            url=COCP_URL, filed="2026-12-14")

CORRS = [
    {"page": "/ticker/COCP",
     "was": ("The Cocrystal CDI-988 Phase 1b challenge study row said preliminary efficacy results in late 2026 after "
             "Cocrystal's December 14, 2026 prospectus supplement said the study would be completed in the first quarter "
             "of 2027 and that it was not likely to receive and assess the report until January 2027."),
     "now": "Dated the first quarter of 2027 (quarter precision), quoting the December 14 prospectus supplement.",
     "source": COCP_URL},
]


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    corr = json.load(io.open(CORR, encoding="utf-8"))
    n = 0
    for f in RESOLVE:
        r = by.get(f["id"])
        assert r is not None and r["t"] == f["t"] and r.get("type") == "Readout", f["id"]
        res = {"state": "sponsor_release", "date": f["date"], "headline": f["head"], "url": f["url"], "quote": f["quote"],
               "checked": DAY, "reviewed": DAY,
               "basis": f"read by hand {DAY}: {f['when']}; the release reports this trial and says “{f['quote']}”"}
        old = (r.get("_d") or {}).get("resolution") or {}
        if old.get("url") != f["url"] or old.get("basis") != res["basis"]:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {f['id']}: resolution -> sponsor_release {f['date']}")
        summ = (f"{r.get('company') or f['t']} reported this readout on {f['date']}: “{f['head']}” ({f['when']}). "
                f"Per the company, “{f['quote']}”.")
        ent = {"id": f["id"], "t": f["t"], "drug": f["drug"], "reported_date": f["date"], "outcome": f["outcome"],
               "summary": summ, "source_url": f["url"], "guided_window": r["d"],
               "note": f"OMW {DAY}: Dec 17-23 readout news check"}
        if f.get("after_close"):
            ent["released_after_close"] = True
        cur = next((m for m in man["reported"] if m["id"] == f["id"]), None)
        if cur is None:
            man["reported"].append(ent)
        elif "Dec 17-23 readout news check" in str(cur.get("note")):
            cur.clear()
            cur.update(ent)
    f = NEW
    review = (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). Per the company, "
              f"{f['lead']}“{f['quote']}”.")
    if f["id"] not in by:
        rows.append({"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                     "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": NOW,
                     "_d": {"nct_id": None, "indication": f["indication"], "market_cap_usd": None,
                            "program": f["program"], "trial": f["trial"], "source_url": f["url"],
                            "source": "company release", "readout_described": "pivotal topline results",
                            "review": review, "reported_source_url": f["url"],
                            "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own release of "
                                              f"{f['d']} reporting the readout"}],
                            "ta_basis": f"indication named in company source: {f['indication']}",
                            "red_team": f"{DAY}: release read at its primary source; quote, trial and date checked."}})
        n += 1
        print(f"  {f['id']}: added (Reported {f['d']})")
    if not any(m["id"] == f["id"] for m in man["reported"]):
        man["reported"].append({"id": f["id"], "t": f["t"], "drug": f["program"], "reported_date": f["d"],
                                "outcome": f["outcome"], "summary": review, "source_url": f["url"],
                                "guided_window": "", "trial": f["trial"], "indication": f["indication"],
                                "note": f"OMW {DAY}: Dec 17-23 readout news check"})
    for g in GUIDED:
        if g["id"] in by:
            continue
        row = {"id": g["id"], "t": g["t"], "company": g["company"], "d": g["d"], "dp": g["dp"], "name": g["name"],
               "type": "Readout", "ta": g["ta"], "cap": "", "st": "Guided", "url": g["url"], "ua": NOW,
               "_d": {"nct_id": None, "indication": g["indication"], "market_cap_usd": None, "program": g["program"],
                      "trial": g["trial"], "guided_precision": g["prec"], "guided_window": g["win"],
                      "guided_label": g["label"], "guided_form": g["form"], "guided_filed": g["filed"],
                      "guidance_text": g["quote"], "source_url": g["url"], "source": g["source"],
                      "readout_described": g["described"],
                      "red_team": f"{DAY}: source read at its primary source; quote, program, timing and date checked.",
                      "date_history": [{"date": g["d"], "note": f"created {DAY} from the company's own statement "
                                        f"({g['form']} {g['filed']})"}],
                      "ta_basis": f"indication named in company source: {g['indication']}"}}
        if g["dm"]:
            row["dm"] = g["dm"]
        rows.append(row)
        n += 1
        print(f"  {g['id']}: added (Guided {g['label']})")
    r = by[COCP["id"]]
    dd = r["_d"]
    if r["d"] == COCP["d"] and dd.get("guided_label") != COCP["label"]:
        dd["guided_label"] = COCP["label"]
        n += 1
        print(f"  {COCP['id']}: label in the company's words")
    if r["d"] != COCP["d"]:
        assert r["st"] == "Guided"
        dd.setdefault("date_history", []).append(
            {"date": COCP["d"], "changed": DAY,
             "why": f"Re-sourced to the company's newest statement (prospectus supplement {COCP['filed']}): "
                    f"“{COCP['quote']}”. Was {r['d']} ({r['dp']}, {dd.get('guided_label')})."})
        r.update({"d": COCP["d"], "dp": "quarter", "dm": "2027-03", "url": COCP["url"], "ua": NOW})
        dd.update({"guided_precision": "quarter", "guided_window": "2027-Q1", "guided_label": COCP["label"],
                   "guided_form": "424B5", "guided_filed": COCP["filed"], "guidance_text": COCP["quote"],
                   "source_url": COCP["url"], "source": "company guidance (SEC filing)"})
        n += 1
        print(f"  {COCP['id']}: moved to Q1 2027")
    # an earlier wording of this run's own entry is replaced, never kept beside the new one
    olds = {c["page"]: c["was"] for c in CORRS}
    corr["entries"] = [e for e in corr["entries"] if not (e.get("page") in olds and e.get("was") != olds[e["page"]]
                                                          and str(e.get("was") or "").startswith("The Cocrystal CDI-988"))]
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if dry:
        print(f"--dry-run: {n} row change(s), {nc} correction(s)")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row change(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
