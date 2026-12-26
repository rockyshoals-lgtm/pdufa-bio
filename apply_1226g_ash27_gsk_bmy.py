# -*- coding: utf-8 -*-
"""apply_1226g_ash27_gsk_bmy.py -- ASH 2027 dates, GSK velzatinib narrowed to second line, ten BMS rows re-sourced.

OMW 2026-12-26 (UTC), last part of the April-December 2027 readout red team and the 2027 conference pass.

  ASH 2027  The organiser now prints it (hematology.org/meetings/annual-meeting, read 2026-12-25): "The 69th ASH Annual
            Meeting and Exposition will be held December 4-7, 2027, in San Diego, California." Added to
            conferences.json. Every other 2027 conference date read on an organiser page this pass already matched.
  GSK       readout_gsk_2027-12-31-velzatinib said "1L or 2L" (Q3 results table, Oct 28, 2026). GSK's Form 6-K of
            Nov 19, 2026 puts the H2 2027 data on the second-line trial: "Enrolment in the second-line clinical trial is
            tracking ahead of schedule ... with data expected in the second half of 2027", and gives no timing for the
            first-line trial. The row now names the second-line trial and cites the 6-K; /corrections entry.
  BMY       Ten 2027 rows cited the bms.com copy of BMS's Q3 2026 deck, which now answers with a bot check. Each was read
            on the SEC copy (8-K EX-99.2, Oct 29, 2026), slide "Significant data expected in 2026...and beyond*", where
            all ten are listed under 2027; they now cite it, as the delocamten row does (apply_1225u_readouts_h2.py).
            Same words, same dates: a source link change, not a correction.

Idempotent. Facts only, not investment advice.

    python apply_1226g_ash27_gsk_bmy.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CONF = os.path.join(HERE, "conferences.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()

ASH = {"code": "ASH", "name": "American Society of Hematology Annual Meeting", "start": "2027-12-04",
       "end": "2027-12-07", "city": "San Diego, US", "focus": "Haematology",
       "source": "https://www.hematology.org/meetings/annual-meeting", "verified_on": DAY,
       "quote": ("The 69th ASH Annual Meeting and Exposition will be held December 4-7, 2027, in San Diego, "
                 "California.")}
GSK_ID = "readout_gsk_2027-12-31-velzatinib"
GSK_URL = "https://www.sec.gov/Archives/edgar/data/0001131399/000165495426009980/a7721d.htm"
GSK_Q = ("Enrolment in the second-line clinical trial is tracking ahead of schedule, reflecting strong interest in "
         "velzatinib from the GIST community, with data expected in the second half of 2027.")
BMY_SEC = "https://www.sec.gov/Archives/edgar/data/14272/000001427226000022/q32026resultspresentatio.htm"
BMY_IDS = ["readout_bmy_2027-12-31", "readout_bmy_2027-12-31-golcadomid", "readout_bmy_2027-12-31-admilparan",
           "readout_bmy_2027-12-31-xanomeline", "readout_bmy_2027-12-31-xanomeline-2",
           "readout_bmy_2027-12-31-mezigdomid", "readout_bmy_2027-12-31-deucravaci", "readout_bmy_2027-12-31-moponetug",
           "readout_bmy_2027-12-31-irafamdast", "readout_bmy_2027-12-31-irafamdast-2"]
CORRS = [{"page": "/ticker/GSK",
          "was": ("GSK's velzatinib Phase III data in the second half of 2027 were listed for first- or second-line "
                  "GIST, from GSK's Q3 2026 results table."),
          "now": ("GSK's Form 6-K of November 19, 2026 ties the second-half 2027 data to the second-line trial and gives "
                  "no timing for the first-line trial. The row now names the second-line trial."),
          "source": GSK_URL}]


def main():
    dry = "--dry-run" in sys.argv
    n = 0
    raw = io.open(CONF, encoding="utf-8").read()
    conf = json.loads(raw)
    if not any(c.get("code") == "ASH" and c.get("start") == ASH["start"] for c in conf["conferences"]):
        conf["conferences"].append(ASH)
        conf["conferences"].sort(key=lambda c: c.get("start") or "")
        n += 1
        print("  + ASH 2027 Dec 4-7, San Diego")
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    r = by[GSK_ID]
    d = r["_d"]
    if d.get("source_url") != GSK_URL:
        d.setdefault("date_history", []).append(
            {"date": r["d"], "changed": DAY,
             "why": f"Re-sourced to GSK's Form 6-K of 2026-11-19: \u201c{GSK_Q}\u201d. The H2 2027 data are the second-line "
                    "trial's; the Q3 table's \u201c1L or 2L\u201d is narrowed. Window unchanged."})
        r.update({"name": "velzatinib Phase III second-line GIST trial data", "url": GSK_URL})
        d.update({"indication": "Second-line advanced or metastatic gastrointestinal stromal tumours",
                  "trial": "Phase III (second-line GIST)", "guided_label": "in the second half of 2027",
                  "guided_form": "Form 6-K", "guided_filed": "2026-11-19", "guidance_text": GSK_Q, "date_quote": GSK_Q,
                  "source_url": GSK_URL, "source": "company guidance (SEC filing)"})
        n += 1
        print(f"  ~ {GSK_ID}: second-line trial, 6-K Nov 19")
    for rid in BMY_IDS:
        d = by[rid]["_d"]
        if d.get("source_url") != BMY_SEC:
            d.update({"source_url": BMY_SEC, "source": "company guidance (BMS Q3 2026 deck, 8-K EX-99.2, Oct 29, 2026)",
                      "guided_form": "company presentation (8-K EX-99.2)",
                      "source_note": (f"Read {DAY} on sec.gov: the bms.com PDF now answers with a bot check. Slide "
                                      "\u201cSignificant data expected in 2026\u2026and beyond*\u201d lists this program "
                                      "under 2027.")})
            by[rid]["url"] = BMY_SEC
            n += 1
            print(f"  ~ {rid}: SEC copy")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(c.get("page"), c.get("was")) for c in corr["entries"]}
    nc = 0
    for c in CORRS:
        if (c["page"], c["was"]) not in have:
            corr["entries"].append(dict(c, date=DAY))
            nc += 1
    print(f"{n} change(s), {nc} correction(s)")
    if dry:
        return 0
    if n:
        io.open(CONF, "w", encoding="utf-8").write(json.dumps(conf, indent=1, ensure_ascii=raw.isascii())
                                                   + ("\n" if raw.endswith("\n") else ""))
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
