# -*- coding: utf-8 -*-
"""apply_1223h_week_readouts.py -- OMW 2026-12-23 (ET): company readout news of Dec 17-22, 2026 the site did not carry.

Each item read on the company's own release on Dec 23 (Eastern):

NEW, reported (no row before):
  MRK  intismeran autogene + KEYTRUDA, Phase 2 INTerpath-005 (resected high-risk muscle-invasive urothelial cancer).
       Merck and Moderna release, Business Wire, Dec 17, 2026, 6:45 am EST: the combination "met the pre-specified
       interim efficacy threshold for disease-free survival (DFS)", the trial's primary endpoint.
  AZN  Saphnelo (anifrolumab), Phase III LAVENDER (cutaneous lupus erythematosus). AstraZeneca release, published
       22 December 2026: "Saphnelo LAVENDER Phase III trial met primary endpoint and all key secondary endpoints".
MOVED by the company:
  readout_ser_2027-06-30  Serina SER-252 single-ascending-dose topline: was "in the first half of 2027" (8-K Nov 12);
       Serina's Dec 17, 2026, 18:40 ET release: "the Company expects topline data from the SAD portion of the study in
       the fourth quarter of 2027". The release also reports the first two cohorts' unblinded results.
STOPPED by the company (removed from the forward list, as apply_1126_readout_mine.py does when a company's guidance
ends before its window; the /corrections entry keeps the record):
  readout_mgnx_2027-06-30-lorigerlim  MacroGenics lorigerlimab LINNET 3 mg/kg cohort, "updated results in the first
       half of 2027": MacroGenics's Dec 21, 2026, 16:15 ET release says it "will discontinue development of
       lorigerlimab in clear cell gynecologic cancer (CCGC)" and discontinued LINNET enrollment.

The SER and MGNX rows showed guidance the company has since replaced, so each gets a /corrections entry. Outcome words
are the companies' own. Idempotent. Facts only, not investment advice. RULE 1: times as printed.

    python apply_1223h_week_readouts.py [--dry-run]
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

MRK_URL = ("https://www.merck.com/news/merck-and-moderna-announce-phase-2-interpath-005-trial-evaluating-intismeran-"
           "autogene-plus-keytruda-pembrolizumab-in-patients-with-radically-resected-high-risk-muscle-invasive-"
           "urothelial-cance/")
AZN_URL = ("https://www.astrazeneca.com/media-centre/press-releases/2026/"
           "saphnelo-met-primary-endpoint-lavender-phiii-cle-trial.html")
SER_URL = ("https://www.globenewswire.com/news-release/2026/12/17/3424137/0/en/serina-therapeutics-reports-positive-"
           "unblinded-results-from-first-two-single-dose-cohorts-of-ser-252-registrational-study-in-advanced-"
           "parkinson-s-disease.html")
MGNX_URL = ("https://www.globenewswire.com/news-release/2026/12/21/3425655/0/en/macrogenics-discontinues-"
            "lorigerlimab-development-in-clear-cell-gynecologic-cancer.html")

NEW = [
    dict(id="readout_mrk_2026-12-17-interpath005", t="MRK", company="Merck & Co., Inc.", d="2026-12-17",
         name=("intismeran autogene + KEYTRUDA, muscle-invasive urothelial cancer: Phase 2 INTerpath-005 interim analysis "
               "(with Moderna)"), ta="Oncology",
         program="intismeran autogene (V940/mRNA-4157) + KEYTRUDA (pembrolizumab)", trial="INTerpath-005 (Phase 2)",
         indication="Radically resected high-risk muscle-invasive urothelial carcinoma", url=MRK_URL,
         outcome="reported",
         head=("Merck and Moderna Announce Phase 2 INTerpath-005 Trial Evaluating Intismeran Autogene Plus KEYTRUDA® "
               "(pembrolizumab) in Patients With Radically Resected High-Risk Muscle-Invasive Urothelial Cancer Met "
               "Criteria to Support Clinical Program Expansion"),
         lead="treatment with intismeran in combination with KEYTRUDA ",
         quote=("met the pre-specified interim efficacy threshold for disease-free survival (DFS), the trial’s primary "
                "endpoint"),
         when="Merck and Moderna release, Business Wire, December 17, 2026, 6:45 am EST"),
    dict(id="readout_azn_2026-12-22-lavender", t="AZN", company="AstraZeneca/Alexion", d="2026-12-22",
         name="Saphnelo (anifrolumab) Phase III LAVENDER topline", ta="Immunology",
         program="Saphnelo (anifrolumab)", trial="LAVENDER (Phase III)",
         indication="Cutaneous lupus erythematosus (CLE)", url=AZN_URL, outcome="positive",
         head=("Saphnelo LAVENDER Phase III trial met primary endpoint and all key secondary endpoints with statistically "
               "significant and highly clinically meaningful results in cutaneous lupus erythematosus"),
         lead="the primary endpoint was ",
         quote=("the proportion of patients treated with Saphnelo achieving CLASI-70 (a 70% or greater reduction from "
                "baseline in skin disease activity …) at Week 24 compared with placebo"),
         when="AstraZeneca release, published 22 December 2026; no time printed"),
]

SER = dict(id="readout_ser_2027-06-30", t="SER", d="2027-12-31", label="in the fourth quarter of 2027",
           quote="the Company expects topline data from the SAD portion of the study in the fourth quarter of 2027",
           url=SER_URL, filed="2026-12-17")
MGNX = dict(id="readout_mgnx_2027-06-30-lorigerlim", t="MGNX", date="2026-12-21", url=MGNX_URL,
            quote="will discontinue development of lorigerlimab in clear cell gynecologic cancer (CCGC)")

CORRS = [
    {"page": "/ticker/SER",
     "was": ("The Serina SER-252 single-ascending-dose topline row said the first half of 2027 after Serina's "
             "December 17, 2026 release moved it to the fourth quarter of 2027."),
     "now": "Dated the fourth quarter of 2027 (quarter precision), quoting the December 17 release.",
     "source": SER_URL},
    {"page": "/ticker/MGNX",
     "was": ("The MacroGenics lorigerlimab LINNET row still expected updated results in the first half of 2027 after "
             "MacroGenics said on December 21, 2026 that it is discontinuing lorigerlimab in clear cell gynecologic cancer."),
     "now": "Removed from the upcoming readouts: MacroGenics is discontinuing lorigerlimab in clear cell gynecologic cancer and stopped LINNET enrollment (release of December 21, 2026).",
     "source": MGNX_URL},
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
    for f in NEW:
        # 2026-12-24 red team: the sentence ends after the closing quote mark, so no page adds a second stop (".”.")
        review = (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). Per the company, "
                  f"{f['lead']}“{f['quote']}”.")
        summ = review
        if f["id"] in by:
            # 2026-12-24 red team: whole headlines and quote, the cancer named on the INTerpath-005 row
            x = by[f["id"]]
            if x["name"] != f["name"] or x["_d"].get("review") != review:
                x["name"] = f["name"]
                x["_d"]["review"] = review
                n += 1
                print(f"  {f['id']}: name and review updated")
        else:
            rows.append({"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day",
                         "name": f["name"], "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported",
                         "url": f["url"], "ua": NOW,
                         "_d": {"nct_id": None, "indication": f["indication"], "market_cap_usd": None,
                                "program": f["program"], "trial": f["trial"], "source_url": f["url"],
                                "source": "company release", "readout_described": "topline / interim results",
                                "review": review, "reported_source_url": f["url"],
                                "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own "
                                                  f"release of {f['d']} reporting the readout"}],
                                "ta_basis": f"indication named in company source: {f['indication']}",
                                "red_team": f"{DAY}: release read at its primary source; quote, trial and date checked."}})
            n += 1
            print(f"  {f['id']}: added (Reported {f['d']})")
        cur = next((m for m in man["reported"] if m["id"] == f["id"]), None)
        if cur is not None and cur.get("summary") != summ:
            cur["summary"] = summ
        if cur is None:
            man["reported"].append({"id": f["id"], "t": f["t"], "drug": f["program"], "reported_date": f["d"],
                                    "outcome": f["outcome"], "summary": summ, "source_url": f["url"],
                                    "guided_window": "", "trial": f["trial"], "indication": f["indication"],
                                    "note": f"OMW {DAY}: Dec 17-24 readout news check"})
    r = by[SER["id"]]
    dd = r["_d"]
    if r["d"] != SER["d"]:
        assert r["st"] == "Guided"
        dd.setdefault("date_history", []).append(
            {"date": SER["d"], "changed": DAY,
             "why": f"Re-sourced to the company's newest statement (press release {SER['filed']}): “{SER['quote']}”. "
                    f"Was {r['d']} ({r['dp']}, {dd.get('guided_label')})."})
        r.update({"d": SER["d"], "dp": "quarter", "dm": "2027-12", "url": SER["url"], "ua": NOW})
        dd.update({"guided_precision": "quarter", "guided_window": "2027-Q4", "guided_label": SER["label"],
                   "guided_form": "press release", "guided_filed": SER["filed"], "guidance_text": SER["quote"],
                   "source_url": SER["url"], "source": "company guidance (company release)"})
        n += 1
        print(f"  {SER['id']}: moved to Q4 2027")
    if MGNX["id"] in by:
        rows = [x for x in rows if x["id"] != MGNX["id"]]
        n += 1
        print(f"  {MGNX['id']}: removed (company stopped the program {MGNX['date']})")
    # The removed row was /drug/lorigerlimab's only row, so that page leaves the build; its address goes to the
    # company hub (59 such /drug -> /ticker redirects already), never to a 404.
    vp = os.path.join(HERE, "pdufa_site_src", "vercel.json")
    vj = json.load(io.open(vp, encoding="utf-8"))
    chg = False
    for x in vj.get("redirects", []):
        if x.get("destination") == "/drug/lorigerlimab":       # no chains: /drug/lorigerlimab-linnet went there
            x["destination"] = "/ticker/MGNX"
            chg = True
    if not any(x.get("source") == "/drug/lorigerlimab" for x in vj.get("redirects", [])):
        vj["redirects"].append({"source": "/drug/lorigerlimab", "destination": "/ticker/MGNX", "permanent": True})
        chg = True
    if chg:
        if not dry:
            io.open(vp, "w", encoding="utf-8").write(json.dumps(vj, indent=1, ensure_ascii=False))
        print("  /drug/lorigerlimab (and its old alias) -> /ticker/MGNX")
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
