# -*- coding: utf-8 -*-
"""apply_1224o_q2_readouts.py -- Q2 2027 readout sweep: two Adicet prula-cel rows leave, AC Immune's ACI-19764 moves to 2027.

OMW 2026-12-24 (ET). Every readout row due April to June 2027 was re-read at the company's newest release or filing.
Two programs changed, each read at its primary source on 2026-12-24 (ET):

  * Adicet (ACET). 8-K Ex 99.1 of December 16, 2026, "Adicet Announces Strategic Reprioritization to Focus on In Vivo
    CAR-T Pipeline": Adicet will "suspend clinical development of prulacabtagene leucel (prula-cel) and ADI-212" and
    "intends to seek strategic partners to advance prula-cel and ADI-212". The release gives no prula-cel data timing.
    The two rows that showed prula-cel guidance from the November 5, 2026 8-K (12-month follow-up data in Q1 2027,
    and SSc data in Q2 2027) are removed, as apply_1224d_caba_guidance.py did for Cabaletta. They were the only rows
    naming prula-cel, so /drug/prula-cel goes to /ticker/ACET through _drug_pages_retired.json.
  * AC Immune (ACIU). GlobeNewswire, December 10, 2026, 07:30 ET, Kiniksa license: "A Phase 1b cohort in participants
    with elevated cardiovascular risk is ongoing, with data expected in 2027." The row said H1 2027 (Q3 update table,
    November 4, 2026), so it is re-sourced to the newer release at year precision. ACI-19764 is now KPL-630, licensed
    worldwide to Kiniksa; AC Immune says it will complete the ongoing Phase 1.

Each change gets a /corrections entry. Reviewer follow-ups (2026-12-24): ACET gets a sourced status line on /ticker/ACET
(ticker_status.json) from the Dec 16 8-K; the ACI-19764 row's notes now describe the Dec 10 release, not the Nov 4 table;
and ERAS gets a status line for its Nov 20, 2026 release, which no longer lists the monotherapy expansion data the
Nov 12 release expected in the first half of 2027 (the row is held as last stated Nov 12, 2026; a HELD check is
recorded separately). On review (same day) the Erasca row is removed rather than held, so no page shows it as current;
the status line keeps the November 12 timing. Idempotent. Facts only, not investment advice.

    python apply_1224o_q2_readouts.py [--dry-run]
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
CORR = os.path.join(HERE, "_corrections.json")
RETIRED = os.path.join(HERE, "_drug_pages_retired.json")
STATUS = os.path.join(HERE, "ticker_status.json")
DAY = eastern_today().isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

ACET_ROWS = ("readout_acet_2027-03-31", "readout_acet_2027-06-30")
ERAS_ROW = "readout_eras_2027-06-30"
ACET_URL = "https://www.sec.gov/Archives/edgar/data/1720580/000172058026000071/acet-ex99_1.htm"
ACIU = {
    "id": "readout_aciu_2027-06-30",
    "url": ("https://www.globenewswire.com/news-release/2026/12/10/3418981/0/en/ac-immune-announces-exclusive-global-"
            "licensing-agreement-with-kiniksa-pharmaceuticals-for-nlrp3-inhibitor-portfolio.html"),
    "filed": "2026-12-10",
    "quote": "A Phase 1b cohort in participants with elevated cardiovascular risk is ongoing, with data expected in 2027.",
}
ERAS_URL = "https://www.sec.gov/Archives/edgar/data/1761918/000119312526469283/eras-20261120.htm"
STATUS_LINES = {
    "ACET": {"date": "2026-12-16",
             "text": ("Adicet said it will suspend clinical development of prulacabtagene leucel (prula-cel) and ADI-212 to "
                      "focus on its in vivo CAR-T programs, and intends to seek strategic partners to advance both; it gave "
                      "no prula-cel data timing."),
             "label": "8-K", "url": ACET_URL},
    "ERAS": {"date": "2026-11-20",
             "text": ("Erasca's ERAS-0015 data update lists \u201cCombination dose escalation and expansion data expected in "
                      "2027\u201d as its data milestone. It no longer lists the Phase 1 monotherapy expansion data that its "
                      "November 12, 2026 release expected in the first half of 2027."),
             "label": "8-K", "url": None},
}
CORRS = [
    {"page": "/ticker/ACET",
     "was": ("Two Adicet prula-cel readout rows still expected 12-month follow-up data in the first quarter of 2027 and "
             "systemic sclerosis data in the second quarter of 2027 after Adicet said on December 16, 2026 that it will "
             "suspend clinical development of prula-cel."),
     "now": ("Removed from the upcoming readouts. Adicet's 8-K of December 16, 2026 says it will suspend clinical "
             "development of prula-cel and ADI-212 and seek strategic partners for both; it gives no prula-cel data timing."),
     "source": ACET_URL},
    {"page": "/ticker/ERAS",
     "was": ("The Erasca ERAS-0015 AURORAS-1 Phase 1 monotherapy expansion row still showed data in the first half of 2027, "
             "from Erasca's November 12, 2026 release, after its November 20, 2026 data update (8-K) dropped that "
             "milestone."),
     "now": ("Removed from the upcoming readouts. Erasca's November 20, 2026 8-K lists \"Combination dose escalation and "
             "expansion data expected in 2027\" and no longer lists the monotherapy expansion data; it neither moves nor "
             "reports them. /ticker/ERAS states this with the November 12 timing."),
     "source": "https://www.sec.gov/Archives/edgar/data/1761918/000119312526469283/eras-20261120.htm"},
    {"page": "/ticker/ACIU",
     "was": ("The AC Immune ACI-19764 Phase 1b readout (cohort with elevated cardiovascular risk) was shown for the first "
             "half of 2027, from AC Immune's November 4, 2026 update."),
     "now": ("Shown for 2027. AC Immune's December 10, 2026 release, announcing the license of ACI-19764 (now KPL-630) to "
             "Kiniksa, says the Phase 1b cohort is ongoing \"with data expected in 2027\"."),
     "source": ACIU["url"]},
]


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    for rid in ACET_ROWS:
        r = next((r for r in rows if r["id"] == rid), None)
        if r:
            assert r["t"] == "ACET" and r["type"] == "Readout" and r["st"] == "Guided" and "prula-cel" in r["name"], r
            rows = [x for x in rows if x["id"] != rid]
            n += 1
            print(f"  {rid}: removed (Adicet suspended prula-cel clinical development, Dec 16)")
    r = next((r for r in rows if r["id"] == ERAS_ROW), None)
    if r:   # 852 review (2026-12-24): a row the company no longer lists is not shown as current; the status line keeps it
        assert r["t"] == "ERAS" and r["st"] == "Guided" and r["_d"].get("guided_filed") == "2026-11-12", r
        rows = [x for x in rows if x["id"] != ERAS_ROW]
        n += 1
        print(f"  {ERAS_ROW}: removed (Erasca's Nov 20 8-K no longer lists it)")
    r = next((r for r in rows if r["id"] == ACIU["id"]), None)
    if r and r["_d"].get("guided_window") != "2027":
        dd = r["_d"]
        assert r["t"] == "ACIU" and dd["guided_window"] == "2027-H1", r
        dd.setdefault("date_history", []).append(
            {"date": "2027-12-31", "changed": DAY,
             "why": f"Re-sourced to the company's newest statement (press release {ACIU['filed']}): \u201c{ACIU['quote']}\u201d. "
                    f"Was {r['d']} ({dd.get('guided_label')}, from the November 4, 2026 update)."})
        r.update({"d": "2027-12-31", "dp": "year", "url": ACIU["url"], "ua": NOW,
                  "name": "ACI-19764 (KPL-630) Phase 1b Data from Phase 1b cohort with elevated cardiovascular risk"})
        dd.update({"program": "ACI-19764 (KPL-630)", "guided_precision": "year", "guided_window": "2027",
                   "guided_label": "2027", "guided_form": "press release", "guided_filed": ACIU["filed"],
                   "guidance_text": ACIU["quote"], "source_url": ACIU["url"],
                   "source": "company guidance (company release)",
                   "readout_described": "Data from the ongoing Phase 1b cohort in participants with elevated cardiovascular risk"})
        n += 1
        print(f"  {ACIU['id']}: H1 2027 -> 2027 (AC Immune release, Dec 10)")
    r = next((r for r in rows if r["id"] == ACIU["id"]), None)
    note = ("2026-12-24: re-sourced to AC Immune's December 10, 2026 release (GlobeNewswire, 07:30 ET) licensing ACI-19764, "
            "now KPL-630, to Kiniksa. Quote verbatim: \u201c" + ACIU["quote"] + "\u201d AC Immune says it will complete the "
            "ongoing Phase 1. Replaces the November 4, 2026 6-K table timing (H1 2027).")
    if r and r["_d"].get("red_team") != note:
        r["_d"]["red_team"] = note
        r["_d"]["ta_basis"] = "Company release: Phase 1b cohort in participants with elevated cardiovascular risk"
        r["_d"]["indication"] = "elevated cardiovascular risk"
        n += 1
        print(f"  {ACIU['id']}: notes describe the Dec 10 release")
    rj = json.load(io.open(RETIRED, encoding="utf-8"))
    nr = 0
    if rj["pages"].get("prula-cel") != "/ticker/ACET":
        rj["pages"]["prula-cel"] = "/ticker/ACET"
        nr = 1
    st = json.load(io.open(STATUS, encoding="utf-8"))
    ns = 0
    for tk, it in STATUS_LINES.items():
        it = dict(it, url=it["url"] or ERAS_URL)
        items = st.setdefault(tk, {"items": []})["items"]
        if not any(x.get("date") == it["date"] and x.get("url") == it["url"] for x in items):
            items.append(it)
            items.sort(key=lambda x: x["date"], reverse=True)
            ns += 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if dry:
        print(f"--dry-run: {n} row change(s), {nr} retired drug page(s), {nc} correction(s)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nr:
        io.open(RETIRED, "w", encoding="utf-8").write(json.dumps(rj, indent=1, ensure_ascii=False) + "\n")
    if ns:
        io.open(STATUS, "w", encoding="utf-8").write(json.dumps(st, indent=1, ensure_ascii=False) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row change(s), {nr} retired drug page(s), {ns} status line(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
