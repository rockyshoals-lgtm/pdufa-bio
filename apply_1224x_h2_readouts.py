# -*- coding: utf-8 -*-
"""apply_1224x_h2_readouts.py -- second-half-2027 readout sweep, batch 1 (OMW 2026-12-24).

Three rows re-sourced to each company's newest statement, read on 2026-12-24 (ET):
- BMY milvexian LIBREXIA AF: "2027" (Q3 2026 deck) -> the first quarter of 2027. BMS release of December 14, 2026,
  "Update on Phase 3 LIBREXIA Stroke Trial": "The topline results from the ongoing Phase 3 LIBREXIA AF study are
  expected in the first quarter of 2027."
- AIM Ampligen DURIPANC survival analyses: "Q3 2027" (November 13 release) -> later in 2027. AIM's year-end letter of
  December 22, 2026: "We expect topline results in Q1 2027, followed by additional analyses of overall survival and
  immune response later in the year." It no longer names a quarter.
- LeonaBio ELAINE-3: still the second half of 2027, now from the 8-K of December 23, 2026, which says the company
  "intends to modify the ELAINE-3 study design"; a LONA status line records that.
Idempotent. Facts only.

    python apply_1224x_h2_readouts.py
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
STATUS = os.path.join(HERE, "ticker_status.json")
DAY = eastern_today().isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

BMY_ID = "readout_bmy_2027-12-31-milvexian"
BMY_URL = "https://news.bms.com/news/corporate-financial/2026/Update-on-Phase-3-LIBREXIA-Stroke-Trial/"
BMY_Q = "The topline results from the ongoing Phase 3 LIBREXIA AF study are expected in the first quarter of 2027."
AIM_ID = "readout_aim_2027-09-30"
AIM_URL = ("https://www.globenewswire.com/news-release/2026/12/22/3426009/0/en/"
           "aim-immunotech-issues-2026-year-end-letter-to-shareholders.html")
AIM_Q = ("We expect topline results in Q1 2027, followed by additional analyses of overall survival and immune "
         "response later in the year.")
AIM_TOP_ID = "readout_aim_2027-03-31"   # the topline row: same letter, Q1 2027 unchanged, re-quoted (review of #864)
LONA_ID = "readout_lona_2026-12-31"
LONA_URL = "https://www.sec.gov/Archives/edgar/data/0001620463/000119312526507407/lona-ex99_1.htm"
LONA_Q = ("the company intends to modify the ELAINE-3 study design to support a topline data readout in the second "
          "half of 2027.")

CORRS = [
    {"page": "/ticker/BMY",
     "was": ("The milvexian Phase 3 LIBREXIA AF row showed data in 2027, from the 2027 column of Bristol Myers "
             "Squibb's Q3 2026 results presentation (October 29, 2026)."),
     "now": ("Shown for the first quarter of 2027. Bristol Myers Squibb's December 14, 2026 release on LIBREXIA "
             "Stroke says: \"" + BMY_Q + "\""),
     "source": BMY_URL},
    {"page": "/ticker/AIM",
     "was": ("The Ampligen DURIPANC Phase 2 survival analyses row showed the third quarter of 2027, from AIM "
             "ImmunoTech's November 13, 2026 release."),
     "now": ("Shown as later in 2027. AIM's year-end shareholder letter of December 22, 2026 says: \"" + AIM_Q +
             "\" The letter names no quarter for the survival analyses."),
     "source": AIM_URL},
]
LONA_STATUS = {
    "date": "2026-12-23",
    "text": ("LeonaBio said that, given longer-than-expected median progression-free survival by local investigator "
             "assessment, it intends to modify the ELAINE-3 study design to support a topline readout in the second "
             "half of 2027; potential changes include the number of progression events needed for the primary "
             "analysis. It expects enrollment to be completed in the first quarter of 2027."),
    "label": "8-K",
    "url": LONA_URL,
}


def resource(r, *, d, dp, dm, prec, window, label, form, filed, quote, url, src, why_was, note):
    dd = r["_d"]
    dd.setdefault("date_history", []).append(
        {"date": d, "changed": DAY,
         "why": f"Re-sourced to the company's newest statement ({form} {filed}): \u201c{quote}\u201d. {why_was}"})
    r.update({"d": d, "dp": dp, "dm": dm, "url": url, "ua": NOW})
    dd.update({"guided_precision": prec, "guided_window": window, "guided_label": label, "guided_form": form,
               "guided_filed": filed, "guidance_text": quote, "source_url": url, "source": src,
               "red_team": f"{DAY}: {note} Quote verbatim: \u201c{quote}\u201d"})


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    r = by.get(BMY_ID)
    if r and r["_d"].get("guided_window") != "2027-Q1":
        assert r["t"] == "BMY" and r["_d"]["guided_window"] == "2027", r["_d"]
        resource(r, d="2027-03-31", dp="quarter", dm="2027-03", prec="quarter", window="2027-Q1",
                 label="first quarter of 2027", form="press release", filed="2026-12-14", quote=BMY_Q, url=BMY_URL,
                 src="company guidance (company release)",
                 why_was="Was 2027-12-31 (2027, from the Q3 2026 results deck of 2026-10-29).",
                 note="re-sourced to the BMS release of December 14, 2026 (Update on Phase 3 LIBREXIA Stroke Trial).")
        n += 1
        print(f"  {BMY_ID}: 2027 -> Q1 2027")
    r = by.get(AIM_ID)
    if r and r["_d"].get("guided_label") != "later in 2027":
        assert r["t"] == "AIM" and r["_d"]["guided_window"] == "2027-Q3", r["_d"]
        resource(r, d="2027-12-31", dp="year", dm="2027-12", prec="year", window="2027", label="later in 2027",
                 form="press release", filed="2026-12-22", quote=AIM_Q, url=AIM_URL,
                 src="company guidance (company release)",
                 why_was="Was 2027-09-30 (Q3 2027, from the November 13, 2026 release).",
                 note=("re-sourced to AIM's year-end shareholder letter of December 22, 2026, which names no quarter "
                       "for the survival analyses; shown at year precision."))
        n += 1
        print(f"  {AIM_ID}: Q3 2027 -> later in 2027")
    r = by.get(AIM_TOP_ID)
    if r and r["_d"].get("source_url") != AIM_URL:
        dd = r["_d"]
        assert r["t"] == "AIM" and dd["guided_window"] == "2027-Q1", dd
        r.update({"url": AIM_URL, "ua": NOW})
        dd.update({"guided_filed": "2026-12-22", "guidance_text": AIM_Q, "source_url": AIM_URL,
                   "red_team": (f"{DAY}: re-sourced to AIM's year-end shareholder letter of December 22, 2026; timing "
                                f"unchanged (Q1 2027). Quote verbatim: \u201c{AIM_Q}\u201d")})
        n += 1
        print(f"  {AIM_TOP_ID}: re-quoted from the Dec 22 letter (Q1 2027 unchanged)")
    r = by.get(LONA_ID)
    if r and r["_d"].get("source_url") != LONA_URL:
        dd = r["_d"]
        assert r["t"] == "LONA" and dd["guided_window"] == "2027-H2", dd
        r.update({"url": LONA_URL, "ua": NOW})
        dd.update({"guided_form": "8-K", "guided_filed": "2026-12-23", "guidance_text": LONA_Q,
                   "source_url": LONA_URL, "source": "company guidance (SEC filing)",
                   "accession": "0001193125-26-507407",
                   "red_team": (f"{DAY}: re-sourced to LeonaBio's 8-K Ex 99.1 of December 23, 2026; timing unchanged "
                                f"(second half of 2027). Quote verbatim: \u201c{LONA_Q}\u201d")})
        n += 1
        print(f"  {LONA_ID}: re-sourced to the Dec 23 8-K (2H 2027 unchanged)")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    st = json.load(io.open(STATUS, encoding="utf-8"))
    ns = 0
    items = st.setdefault("LONA", {}).setdefault("items", [])
    if not any(x.get("url") == LONA_URL for x in items):
        items.append(LONA_STATUS)
        ns = 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    if ns:
        io.open(STATUS, "w", encoding="utf-8").write(json.dumps(st, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row(s), {nc} correction(s), {ns} status line(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
