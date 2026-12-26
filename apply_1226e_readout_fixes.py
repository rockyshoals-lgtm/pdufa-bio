# -*- coding: utf-8 -*-
"""apply_1226e_readout_fixes.py -- three more 2027 readout rows brought to the company's newest statement.

OMW 2026-12-26 (UTC), red team of the 413 company-guided readouts due April to December 2027, rows 181-360: 177 hold.
Each of these three was then read again here at the newer source:

  SABS  readout_sabs_2027-12-31  SAB-142 SAFEGUARD topline: "2H 2027" (Nov 5 release). SAB's 8-K of Dec 17, 2026 (EX-99.1):
        "topline data are expected in late Q4 2027/early Q1 2028". The window now runs Oct 1, 2027 to Mar 31, 2028
        (guided_precision window), keyed to its last day like the Spyre and BridgeBio rows guided across two years.
  AVLN  readout_avln_2027-12-31-ap03  AP03 Phase 1: "second half of 2027" (Nov 12 release). Avalyn's Dec 15, 2026 release
        (08:00 ET): "expects to share initial results mid-year 2027". Year precision with the company's words.
  SANA  readout_sana_2027-12-31-sg293  SG293 first data: "as early as the first half of 2027" (Nov 5 release). Sana's 8-K of
        Dec 21, 2026 (Item 8.01): initial clinical data for SG293 "in 2027". Same year window; label and source updated.

Idempotent. Facts only, not investment advice.

    python apply_1226e_readout_fixes.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()

SABS_URL = "https://www.sec.gov/Archives/edgar/data/1833214/000119312526500300/sabs-ex99_1.htm"
AVLN_URL = ("https://www.globenewswire.com/news-release/2026/12/15/3421499/0/en/avalyn-announces-first-participant-dosed-"
            "in-phase-1-healthy-volunteer-trial-of-ap03-an-investigational-inhaled-combination-therapy-for-pulmonary-"
            "fibrosis.html")
SANA_URL = "https://www.sec.gov/Archives/edgar/data/1770121/000119312526504334/sana-20261221.htm"
SABS_Q = "With enrollment complete and the last patient last visit expected in Q4 2027, topline data are expected in late Q4 2027/early Q1 2028."
AVLN_Q = "Avalyn is conducting the Phase 1 trial in Australia and expects to share initial results mid-year 2027."
SANA_Q = ("In addition, the Company expects to share initial clinical data for SG293, a CD8-targeted fusosome that "
          "delivers the genetic material to make CD19-directed CAR T cells, in 2027.")

RETIRE = {}
EDITS = {
    "readout_sabs_2027-12-31": {
        "fields": {"guided_precision": "window", "guided_window": "2027-10-01..2028-03-31",
                   "guided_label": "late Q4 2027/early Q1 2028", "guided_form": "8-K exhibit 99.1",
                   "guided_filed": "2026-12-17", "guidance_text": SABS_Q, "date_quote": SABS_Q,
                   "source_url": SABS_URL, "source": "company guidance (SEC filing)"},
        "url": SABS_URL, "d": "2028-03-31",
        "corr": {"page": "/ticker/SABS",
                 "was": "SAB Biotherapeutics' SAFEGUARD topline (SAB-142) was listed as expected in the second half of 2027, from its November 5, 2026 release.",
                 "now": ("SAB's 8-K of December 17, 2026 says topline data are expected \u201clate Q4 2027/early Q1 2028\u201d. "
                         "The row now shows that window, which can run into 2028."),
                 "src": SABS_URL}},
    "readout_avln_2027-12-31-ap03": {
        "fields": {"guided_precision": "year", "guided_window": "2027", "guided_label": "mid-year 2027",
                   "guided_form": "press release", "guided_filed": "2026-12-15", "guidance_text": AVLN_Q,
                   "date_quote": AVLN_Q, "source_url": AVLN_URL, "source": "company guidance (company release)"},
        "url": AVLN_URL,
        "corr": {"page": "/ticker/AVLN",
                 "was": "Avalyn's AP03 Phase 1 results were listed as expected in the second half of 2027, from its November 12, 2026 release.",
                 "now": ("Avalyn's newer release of December 15, 2026 says it \u201cexpects to share initial results mid-year "
                         "2027\u201d. The row now quotes it."),
                 "src": AVLN_URL}},
    "readout_sana_2027-12-31-sg293": {
        "fields": {"guided_label": "in 2027", "guided_form": "8-K (Item 8.01)", "guided_filed": "2026-12-21",
                   "guidance_text": SANA_Q, "date_quote": SANA_Q, "source_url": SANA_URL,
                   "source": "company guidance (SEC filing)"},
        "url": SANA_URL,
        "corr": {"page": "/ticker/SANA",
                 "was": "Sana's first data for SG293 were listed as possible \u201cas early as the first half of 2027\u201d, from its November 5, 2026 release.",
                 "now": ("Sana's 8-K of December 21, 2026 says it expects to share initial clinical data for SG293 "
                         "\u201cin 2027\u201d. The row now quotes it; the year window is unchanged."),
                 "src": SANA_URL}},
}

def window_words(prec, gw):
    """The stored window in words, for the row's date_history note."""
    gw = str(gw or "")
    if prec == "half" and len(gw) == 7 and gw[5] == "H":
        return ("the first" if gw[6] == "1" else "the second") + f" half of {gw[:4]}"
    if prec == "year" and len(gw) == 4:
        return f"the year {gw}"
    if prec == "window" and ".." in gw:
        a, b = gw.split("..")
        return f"{a} to {b}"
    return f"{prec} {gw}".strip()


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    corrs = [dict(f) for f in RETIRE.values()]
    for rid, e in EDITS.items():
        r = by[rid]
        d = r["_d"]
        if d.get("guided_label") != e["fields"]["guided_label"]:
            d.setdefault("date_history", []).append(
                {"date": r["d"], "changed": DAY,
                 "why": f"Re-sourced to the company's newer statement ({e['fields']['guided_form']} "
                        f"{e['fields']['guided_filed']}): \u201c{e['fields']['date_quote']}\u201d. Was "
                        f"\u201c{d.get('guided_label')}\u201d ({d.get('guided_filed')}); "
                        + ("window unchanged." if (d.get("guided_precision"), str(d.get("guided_window"))) ==
                           (e["fields"].get("guided_precision", d.get("guided_precision")),
                            str(e["fields"].get("guided_window", d.get("guided_window"))))
                           else f"window was {window_words(d.get('guided_precision'), d.get('guided_window'))}, now "
                                f"{window_words(e['fields'].get('guided_precision'), e['fields'].get('guided_window'))}.")})
            d.update(e["fields"])
            if e.get("d") and r["d"] != e["d"]:
                d["date_history"][-1]["why"] += (f" Keyed to the window's last day, {e['d']} (was {r['d']}), as other readouts guided "
                                                 f"across two years are (Spyre SKYLIGHT, BridgeBio FORTIFY).")
                d["date_history"][-1]["date"] = e["d"]
                r["d"] = e["d"]
            r["url"] = e["url"]
            n += 1
            print(f"  ~ {rid}: {e['fields']['guided_label']}")
        corrs.append(e["corr"])
    gone = [rid for rid in RETIRE if rid in by]
    for rid in gone:
        print(f"  - {rid}: removed")
    rows = [x for x in rows if x["id"] not in RETIRE]
    n += len(gone)
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(c.get("page"), c.get("was")) for c in corr["entries"]}
    nc = 0
    for f in corrs:
        if (f["page"], f["was"]) not in have:
            corr["entries"].append({"date": DAY, "page": f["page"], "was": f["was"], "now": f["now"], "source": f["src"]})
            nc += 1
    print(f"{n} change(s), {nc} correction(s)")
    if dry:
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
