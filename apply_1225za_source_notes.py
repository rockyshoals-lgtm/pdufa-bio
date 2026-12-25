# -*- coding: utf-8 -*-
"""apply_1225za_source_notes.py -- the red teams' minor source notes on PRs 918, 940, 942 and 945, each re-read at its
source on 2026-12-25 (UTC). Idempotent.

1. CalciMedica CMZ-103 readout (945): cites CalciMedica's own GlobeNewswire release of Dec 3, 2026 (7:00 ET), where
   the quoted sentence is, in place of a Finviz reprint.
2. Denali zafinofusp alfa congress readout (942): the quoted sentence ("...at a medical congress in the first quarter
   of 2027.") is in Denali's Nov 3, 2026 Q3 release, not in the Dec 7 8-K exhibit the row cited. The row cites the
   Dec 7 release, which names WORLDSymposium 2027 (Jan. 31-Feb. 4): the row moves to that window (stored at year
   precision on its last day, like the other cross-month windows, so the page prints the meeting's dates) with a
   date_history entry; the Nov 3 sentence is kept as earlier_source.
3. Immutep TACTI-003 Part B (942): the label matches Immutep's Nov 5 release ("14 December 2026, 17:30 GMT"). The
   result note now says Immutep first released the final OS result with the abstract on Dec 9, 2026, 19:15 ET.
4. AstraZeneca Datroway and Enhertu readouts (940): AstraZeneca's 9M/Q3 2026 clinical-trials appendix marks eight of
   these trials "Partnered (Daiichi Sankyo)"; those rows name Daiichi Sankyo as partner. AVANZAR's entry carries no
   such line, so it gets none.
5. /corrections: one entry for the 35 AstraZeneca rows that were labelled "AstraZeneca/Alexion" until PR 940.
6. Run-up company sizes (918): a measured size within 5% of a tier boundary carries `tier_note` (records only; the
   by-size figures stay held). measure_runup_mcap.py writes the same note on its next run.
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(ROOT, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(ROOT, "_corrections.json")
MCAP = os.path.join(ROOT, "_runup_mcap_measured.json")

CALC_GNW = ("https://www.globenewswire.com/news-release/2026/12/03/3414583/0/en/calcimedica-to-initiate-a-poc-phase-"
            "1b-2a-trial-of-auxora-in-patients-with-group-4-pulmonary-hypertension-cteph.html")
DNLI_Q3 = ("https://www.globenewswire.com/news-release/2026/11/03/3394747/0/en/denali-therapeutics-reports-third-"
           "quarter-2026-financial-results-and-business-highlights.html")
DNLI_DEC7_GNW = ("https://www.globenewswire.com/news-release/2026/12/07/3416243/0/en/denali-therapeutics-announces-"
                 "positive-topline-results-from-pivotal-phase-1-2-study-of-zafinofusp-alfa-dnl126-in-sanfilippo-syndrome-"
                 "type-a-mps-iiia.html")
DNLI_WIN = "2027-01-31..2027-02-04"
DNLI_DEC7_QUOTE = ("Detailed results from the study will be presented at WORLD Symposium \u2122 2027, held Jan. 31-Feb. 4 "
                   "in San Diego, California.")
DNLI_DEC7 = "https://www.sec.gov/Archives/edgar/data/0001714899/000171489926000123/ex9912026pressrelease12726.htm"
IMMP_ABS = ("https://www.globenewswire.com/news-release/2026/12/10/3418796/0/en/immutep-announces-final-overall-"
            "survival-results-reinforcing-the-potential-of-chemo-free-therapy-in-first-line-pd-l1-negative-head-and-"
            "neck-cancer.html")
AZ_APPX = "https://www.astrazeneca.com/content/dam/az/PDF/2026/9mq3/9M-and-Q3-2026-results-clinical-trials-appendix.pdf"
DAIICHI_ROWS = [
    "readout_azn_2027-06-30-datopotama", "readout_azn_2027-06-30-datopotama-2", "readout_azn_2027-06-30-datopotama-3",
    "readout_azn_2027-06-30-trastuzuma", "readout_azn_2027-12-31", "readout_azn_2027-12-31-datopotama",
    "readout_azn_2027-12-31-datopotama-2", "readout_azn_2027-12-31-trastuzuma",
]
IMMP_NOTE = (" Immutep first released the final OS result (17.6 months) with the abstract on Dec 9, 2026, 7:15 PM ET "
             "(Dec 10 in Sydney), before the Dec 14 poster.")
TIERS = [(50e6, "Nano", "Micro"), (300e6, "Micro", "Small"), (2e9, "Small", "Mid"), (10e9, "Mid", "Large")]


def tier_note(mcap):
    for b, lo, hi in TIERS:
        if mcap and abs(mcap - b) / b <= 0.05:
            amt = f"${b / 1e9:g}B" if b >= 1e9 else f"${b / 1e6:g}M"
            return (f"within 5% of the {amt} line between {lo} and {hi}; a small change in the share count or the "
                    f"close would put it in the other tier")
    return None


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    R = {r["id"]: r for r in rows}
    n = 0

    r = R["readout_calc_2027-12-31"]
    d = r["_d"]
    if r["url"] != CALC_GNW:
        r["url"] = d["source_url"] = CALC_GNW
        d["source"] = "company guidance (CalciMedica release, Dec 3, 2026, 7:00 AM ET, GlobeNewswire)"
        n += 1

    r = R["readout_dnli_2027-03-31"]
    d = r["_d"]
    if d.get("guided_window") != DNLI_WIN:
        r["d"], r["dp"], r["url"] = "2027-02-04", "year", DNLI_DEC7_GNW
        r.pop("dm", None)
        d.update({
            "guided_precision": "window", "guided_window": DNLI_WIN,
            "guided_label": "WORLDSymposium 2027, January 31 to February 4, 2027",
            "guided_filed": "2026-12-07", "guided_form": "press release (8-K EX-99.1)",
            "guidance_text": DNLI_DEC7_QUOTE, "date_quote": DNLI_DEC7_QUOTE,
            "source_url": DNLI_DEC7_GNW,
            "source": "company guidance (Denali Therapeutics release, Dec 7, 2026, GlobeNewswire; 8-K EX-99.1)",
            "earlier_source": {"date": "2026-11-03", "url": DNLI_Q3, "quote": (
                "Denali plans to present additional data from the Phase 1/2 study at a medical congress in the first "
                "quarter of 2027.")}})
        d.pop("source_quote", None)
        d.pop("newer_source", None)
        hist = d.setdefault("date_history", [])
        if not any(h.get("date") == "2027-02-04" for h in hist):
            hist.append({"date": "2027-02-04", "changed": "2026-12-25", "why": (
                "Denali's Dec 7, 2026 release names the meeting: WORLDSymposium 2027, held Jan. 31-Feb. 4. Was "
                "2027-03-31 (quarter, first quarter of 2027, Nov 3 release).")})
        n += 1

    res = R["readout_immp_2026-12-14"]["_d"]["resolution"]
    if "Dec 9, 2026" not in res.get("note", ""):
        res["note"] = res.get("note", "").rstrip() + IMMP_NOTE
        res["first_release_url"] = IMMP_ABS
        n += 1

    for rid in DAIICHI_ROWS:
        d = R[rid]["_d"]
        if d.get("partner") != "Daiichi Sankyo":
            d["partner"] = "Daiichi Sankyo"
            d["partner_quote"] = "Partnered (Daiichi Sankyo)"
            d["partner_source"] = AZ_APPX
            n += 1

    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])

    craw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(craw)
    page = "/ticker/AZN"
    want = {
            "date": "2026-12-25", "page": page,
            "was": ("35 AstraZeneca rows named the company \u201cAstraZeneca/Alexion\u201d, 34 of them for drugs Alexion has "
                    "no part in (Truqap, Orpathys with Tagrisso, sonesitatug vedotin, and the oncology and "
                    "cardiovascular readouts)."),
            "now": ("Each row names the company as its own release or FDA letter does: \u201cAstraZeneca\u201d. The "
                    "Ultomiris IgA nephropathy approval names \u201cAlexion, AstraZeneca Rare Disease\u201d."),
            "source": ("AstraZeneca 9M and Q3 2026 clinical-trials appendix (" + AZ_APPX + "); AstraZeneca 6-K of Oct 22, "
                       "2026; Drugs@FDA for NDA 218197 and BLA 761108")}
    have = [e for e in cor["entries"] if e.get("page") == page and "AstraZeneca/Alexion" in e.get("was", "")]
    if not have:
        cor["entries"].append(want)
    elif have[0] != want:
        have[0].update(want)
    if json.dumps(cor) != json.dumps(json.loads(craw)):
        io.open(CORR, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        n += 1

    m = json.load(io.open(MCAP, encoding="utf-8"))
    k = 0
    for key, rec in m.items():
        note = tier_note(rec.get("mcap")) if rec.get("status") == "measured" else None
        if note and rec.get("tier_note") != note:
            rec["tier_note"] = note
            k += 1
    if k:
        tmp = MCAP + ".tmp"
        with io.open(tmp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=1, sort_keys=True)
            f.write("\n")
        os.replace(tmp, MCAP)
    print(f"{n} dataset/corrections changes, {k} size records noted")


if __name__ == "__main__":
    main()
