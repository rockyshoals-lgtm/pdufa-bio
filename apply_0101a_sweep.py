# -*- coding: utf-8 -*-
"""apply_0101a_sweep.py -- OMW accuracy sweep for the night of Dec 31, 2026 into Jan 1, 2027 (read 2027-01-01
03:55-04:40 UTC = Dec 31, 10:55-11:40 PM ET = 7:55-8:40 PM PT; RULE 1). The site dates by the Eastern day, so the
fix is dated 2026-12-31.

CHANGED (one row):

readout_ocs_2026-12-31  Oculis, licaminlimab, PREDICT-1 registrational symptoms trial, topline results. Guided
    "topline results are expected by the beginning of January 2027" (Oculis release, Dec 8, 2026), keyed Jan 2027.
    Oculis reported it on Dec 31, 2026 at 16:05 ET (GlobeNewswire, after the 4:00 PM ET close), furnished the same day
    as Exhibit 99.1 to a Form 6-K (accession 0001193125-26-516440, EDGAR files stamped 16:57:20 ET):
    "Oculis Announces Topline Results from PREDICT-1 Trial of Licaminlimab in Dry Eye Disease". The release says
    "PREDICT-1, a first genotype-guided symptoms study, did not meet its primary endpoint of change from baseline to
    Day 29 in global ocular discomfort severity score versus vehicle in TNFR1 genotype-positive patients; the key
    secondary endpoint in the overall study population was also not met." It "randomized 176 patients with DED at 14
    sites in the United States". Handled exactly as apply_1201_dec_reported.py handles a guided row the company
    reported: st Guided -> Reported, d = the release day (2026-12-31, dp day, dm dropped), url = the release, oc "Did not
    meet primary endpoint" (the company's words), _d.review / reported_source_url, a date_history entry, and a
    readout_reported_manual.json entry (outcome "primary endpoint not met", released_after_close, so
    build_readout_results.py measures the reaction on the next session). No /corrections entry: nothing published was
    wrong (the row said the results were due by early January 2027, and they came on Dec 31); this is news, as for the
    Dec 1 and Dec 24 reported rows (apply_1201_dec_reported.py, apply_1224a_readouts.py).
    Sources: GlobeNewswire release (URL below, read 2027-01-01 UTC) and SEC 6-K Ex 99.1 (URL below).

READ, NOT CHANGED (details in .task-notes/.../r0101/sweep.md):
  - EDGAR full-text search, every 8-K/6-K filed 2026-12-31 (547 documents, all pages filtered for healthcare filers) and
    sponsor-name batches (every PDUFA sponsor to Feb 28, 2027, Savara, and the year-end readout sponsors): only Oculis
    changes a row. Kazia (AGM notice), Silexion (Nasdaq equity compliance), IGC Pharma (ATM amendment), Organogenesis,
    Allogene and Heron (Nasdaq bid-price notices), CalciMedica (officer change) touch no open fact. Jan 1 is an SEC
    holiday.
  - FDA: Novel Drug Approvals 2026 still current as of 12/21/2026 (ends No. 61, Lohypto, 12/18); press announcements end
    Dec 18. Every Dec 2026 PDUFA row is decided except Savara MOLBREEVI (goal Nov 22; no FDA action announced; Savara
    filed nothing Dec 31).
  - The 17 readouts guided to end-2026 and Oncolytics GOBLET Cohort 4 final results: no results release found (EDGAR
    Dec 31 name searches 0 hits; web search of each sponsor's newest releases). Nothing marked missed.

Idempotent. Outcome words are the company's own; no outcome is inferred. Facts only, not investment advice.

    python apply_0101a_sweep.py [--dry-run]
"""
import datetime as dt
import io
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2026-12-31"        # Eastern day of the fix (fixed, so a rerun writes the same)
REPORTED = "2026-12-31"   # release day, ET (16:05 ET)
NOW = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

RID = "readout_ocs_2026-12-31"
URL = ("https://www.globenewswire.com/news-release/2026/12/31/3428943/0/en/oculis-announces-topline-results-from-"
       "predict-1-trial-of-licaminlimab-in-dry-eye-disease.html")
SEC_URL = "https://www.sec.gov/Archives/edgar/data/1953530/000119312526516440/ocs-ex99_1.htm"
HEAD = "Oculis Announces Topline Results from PREDICT-1 Trial of Licaminlimab in Dry Eye Disease"
QUOTE = ("PREDICT-1, a first genotype-guided symptoms study, did not meet its primary endpoint of change from baseline "
         "to Day 29 in global ocular discomfort severity score versus vehicle in TNFR1 genotype-positive patients; the "
         "key secondary endpoint in the overall study population was also not met.")
OC = "Did not meet primary endpoint"
SUMMARY = (f"Oculis reported PREDICT-1 topline results on December 31, 2026: “{QUOTE}” The trial randomized 176 "
           "patients with dry eye disease at 14 US sites (company press release, 16:05 ET, after the close; also "
           "furnished on Form 6-K).")


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = 0
    row = by.get(RID)
    assert row is not None and row["t"] == "OCS" and row.get("type") == "Readout", RID
    dd = row.setdefault("_d", {})
    assert dd.get("program") == "licaminlimab", dd.get("program")
    if row.get("st") == "Reported" and row.get("d") == REPORTED and row.get("url") == URL:
        print(f"  {RID}: already Reported")
    else:
        assert row.get("st") == "Guided", f"{RID} is {row.get('st')}"
        if not dd.get("date_history"):
            dd["date_history"] = [{"date": row["d"], "note": "date the row held before it was reported"}]
        dd["date_history"].append({
            "date": REPORTED, "changed": DAY,
            "why": (f"The company's release of {REPORTED} (16:05 ET) reports this readout: “{HEAD}”. A reported row "
                    f"carries the day it was reported. Was {row['d']} ({row.get('dp')}, "
                    f"{dd.get('guided_label') or 'company guidance'}).")})
        row.update({"st": "Reported", "d": REPORTED, "dp": "day", "url": URL, "ua": NOW, "oc": OC})
        row.pop("dm", None)
        n += 1
        print(f"  {RID}: Guided -> Reported {REPORTED} ({OC})")
    dd.pop("resolution", None)
    want = {"review": SUMMARY, "reported_source_url": URL, "reported_sec_exhibit": SEC_URL}
    if any(dd.get(k) != v for k, v in want.items()):
        dd.update(want)
        n += 1
    rt = (f"{DAY}: results release read at its primary source (GlobeNewswire and the SEC 6-K Ex 99.1); headline, "
          "quote and time checked word for word. ")
    if not str(dd.get("red_team") or "").startswith(rt):
        dd["red_team"] = (rt + str(dd.get("red_team") or ""))[:900]
        n += 1
    entry = {"id": RID, "t": "OCS", "drug": "licaminlimab", "reported_date": REPORTED,
             "outcome": "primary endpoint not met", "summary": SUMMARY, "source_url": URL,
             "guided_window": str(dd.get("guided_label") or ""), "trial": str(dd.get("trial") or ""),
             "indication": str(dd.get("indication") or ""), "released_after_close": True,
             "note": f"OMW {DAY}: Dec 31 night sweep; red-teamed against the primary release"}
    cur = next((m for m in man["reported"] if m.get("id") == RID), None)
    if cur != entry:
        man["reported"] = [m for m in man["reported"] if m.get("id") != RID] + [entry]
        n += 1
    if dry:
        print(f"--dry-run: {n} change(s)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
