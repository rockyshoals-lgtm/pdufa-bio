# -*- coding: utf-8 -*-
"""apply_1224u_absi.py -- Absci ABS-201 full 26-week data: "early 2027" -> the second quarter of 2027 (OMW 2026-12-24).

Read at the SEC on 2026-12-24 (ET): Absci 8-K Ex 99.1, December 15, 2026, "Absci Announces Positive Interim
Proof-of-Concept Phase 1/2a Data from the HEADLINE Trial of ABS-201 in Pattern Hair Loss": "Absci anticipates reporting
full 26-week proof-of-concept data in the second quarter of 2027." The row said "early 2027" (Q3 release, November 12,
2026), so it is re-sourced to the newer filing at quarter precision, with a /corrections entry. Idempotent. Facts only.

    python apply_1224u_absi.py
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
DAY = eastern_today().isoformat()
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
RID = "readout_absi_2027-12-31"
URL = "https://www.sec.gov/Archives/edgar/data/1672688/000167268826000156/exhibit991-26x12x15pr.htm"
QUOTE = "Absci anticipates reporting full 26-week proof-of-concept data in the second quarter of 2027."
CORRS = [{
    "page": "/ticker/ABSI",
    "was": ("The Absci ABS-201 HEADLINE Phase 1/2a row showed full 26-week proof-of-concept data in early 2027, from "
            "Absci's November 12, 2026 release."),
    "now": ("Shown for the second quarter of 2027. Absci's 8-K of December 15, 2026, which reported interim HEADLINE data, "
            "says it \"anticipates reporting full 26-week proof-of-concept data in the second quarter of 2027.\""),
    "source": URL,
}]


def main():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    r = next((r for r in rows if r["id"] == RID), None)
    if r and r["_d"].get("guided_window") != "2027-Q2":
        dd = r["_d"]
        assert r["t"] == "ABSI" and dd["guided_label"] == "early 2027", r
        dd.setdefault("date_history", []).append(
            {"date": "2027-06-30", "changed": DAY,
             "why": f"Re-sourced to the company's newest statement (8-K 2026-12-15): \u201c{QUOTE}\u201d. "
                    f"Was {r['d']} ({dd.get('guided_label')}, from the November 12, 2026 release)."})
        r.update({"d": "2027-06-30", "dp": "quarter", "dm": "2027-06", "url": URL, "ua": NOW})
        dd.update({"guided_precision": "quarter", "guided_window": "2027-Q2", "guided_label": "second quarter of 2027",
                   "guided_form": "8-K", "guided_filed": "2026-12-15", "guidance_text": QUOTE, "source_url": URL,
                   "source": "company guidance (SEC filing)",
                   "red_team": ("2026-12-24: re-sourced to Absci's 8-K Ex 99.1 of December 15, 2026 (interim HEADLINE data). "
                                "Quote verbatim: \u201c" + QUOTE + "\u201d Replaces the November 12, 2026 release's "
                                "\u201cearly 2027\u201d.")})
        n += 1
        print(f"  {RID}: early 2027 -> Q2 2027 (8-K Dec 15)")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} row(s), {nc} correction(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
