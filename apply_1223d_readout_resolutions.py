# -*- coding: utf-8 -*-
"""apply_1223d_readout_resolutions.py -- OMW 2026-12-23 (ET): passed readouts re-checked against company sources.

The site showed these three rows as "no topline found" / "scheduled date passed; no company results release found":

  readout_amgn_2026-07-15          Amgen, tezepelumab CROSSING Phase 3 (eosinophilic esophagitis, NCT05583227).
      Amgen reported the topline on Aug 27, 2026 (Amgen newsroom: "TEZSPIRE Demonstrates Positive Phase 3 Results in
      Eosinophilic Esophagitis Across Both Co-Primary and All Key Secondary Endpoints"). The row said no topline was
      found, which was wrong from Aug 27; one /corrections entry.
  readout_abbv_2026-12-12-sim0500  SIM0500 Phase 1 dose escalation, ASH 2026 oral, Dec 12. AbbVie issued nothing, but
      its co-developer Simcere Zaiming posted results on Dec 16, 2026 ("SIM0500 is being jointly advanced by Simcere
      Zaiming and AbbVie under a collaboration and option to license Agreement"). The Dec 15 check was true when made.
  readout_elvn_2026-07-15          Enliven, ELVN-002 (NCT05650879). Enliven's May 14, 2025, 16:05 ET release says it
      does not intend to pursue ELVN-002's development beyond 2025; the registry record was last updated July 2025.
      Served as "Stopped per company 2025-05-14".

Same conventions as apply_1212_posters.py (resolution with reviewed=, readout_reported_manual.json for the Amgen
row, outcome "reported": the release's own words, no verdict added). Idempotent. Facts only, not investment advice.
RULE 1: dates are the companies' own calendar dates; the check day is the Eastern date.

    python apply_1223d_readout_resolutions.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = eastern_today().isoformat()

AMGN_URL = ("https://www.amgen.com/newsroom/press-releases/2026/08/tezspire-demonstrates-positive-phase-3-results-in-"
            "eosinophilic-esophagitis-across-both-co-primary-and-all-key-secondary-endpoints")
AMGN_HEAD = ("TEZSPIRE® Demonstrates Positive Phase 3 Results in Eosinophilic Esophagitis Across Both Co-Primary and "
             "All Key Secondary Endpoints")
AMGN_QUOTE = "TEZSPIRE demonstrated statistically significant and clinically meaningful improvements"
SIM_URL = "https://en.simcere.com/news/detail.aspx?mtt=1652"
SIM_HEAD = ("SIM0500 Phase I Dose Escalation Data in 6L+ RRMM Presented in an Oral Session at 2026 ASH Annual Meeting, "
            "Demonstrating an ORR of >90%")
ELVN_URL = ("https://www.prnewswire.com/news-releases/enliven-therapeutics-reports-first-quarter-financial-results-"
            "and-provides-a-business-update-302455583.html")

ROWS = {
    "readout_amgn_2026-07-15": {
        "t": "AMGN", "d": "2026-07-15",
        "res": {"state": "sponsor_release", "date": "2026-08-27", "headline": AMGN_HEAD, "url": AMGN_URL,
                "quote": AMGN_QUOTE,
                "basis": ("read by hand: Amgen's release (THOUSAND OAKS, Calif., Aug. 27, 2026; no time printed) names "
                          "the Phase 3 CROSSING trial, NCT05583227, and reports the co-primary endpoints")},
    },
    "readout_abbv_2026-12-12-sim0500": {
        "t": "ABBV", "d": "2026-12-12",
        "res": {"state": "sponsor_release", "date": "2026-12-16", "headline": SIM_HEAD, "url": SIM_URL,
                "quote": "the objective response rate (ORR) was 92.9% among 14 patients",
                "basis": ("read by hand: release of AbbVie's co-developer Simcere Zaiming (release time 2026-12-16, no "
                          "hour printed), which says the Phase I dose-escalation data were presented orally at ASH on "
                          "December 12 and that SIM0500 is being jointly advanced by Simcere Zaiming and AbbVie")},
    },
    "readout_elvn_2026-07-15": {
        "t": "ELVN", "d": "2026-07-15",
        "res": {"state": "company_stopped", "date": "2025-05-14", "url": ELVN_URL,
                "quote": "the Company plans to explore strategic alternatives for the ELVN-002 program",
                "basis": ("read by hand: Enliven's Q1 2025 release (May 14, 2025, 16:05 ET) says it does not intend to "
                          "pursue ELVN-002's development beyond 2025; ClinicalTrials.gov still says active, not "
                          "recruiting, last updated 2025-07-10")},
    },
}

MANUAL_ADD = {
    "id": "readout_amgn_2026-07-15", "t": "AMGN", "drug": "tezepelumab (TEZSPIRE)", "reported_date": "2026-08-27",
    "outcome": "reported",
    "summary": ("Amgen reported the Phase 3 CROSSING topline in eosinophilic esophagitis on 2026-08-27: “" + AMGN_HEAD
                + "” (Amgen press release; no time printed). Per Amgen, “" + AMGN_QUOTE + "”."),
    "source_url": AMGN_URL, "guided_window": "2026-07-15",
    "note": "OMW 2026-12-23: found on re-check of passed readouts; row had said no topline found",
}

CORR_ADD = {
    "page": "/ticker/AMGN",
    "was": ("Amgen's tezepelumab CROSSING Phase 3 in eosinophilic esophagitis (NCT05583227) showed as having no topline "
            "found, as of Dec 15, 2026."),
    "now": ("Shown as reported on Aug 27, 2026, linking Amgen's release, which says TEZSPIRE met both co-primary and "
            "all key secondary endpoints."),
    "source": f"Amgen press release, August 27, 2026 ({AMGN_URL})",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, f in ROWS.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout" and r.get("d") == f["d"], rid
        old = (r.get("_d") or {}).get("resolution") or {}
        res = dict(f["res"])
        res.update({"checked": old.get("checked") if old.get("reviewed") and old.get("state") == res["state"] else DAY,
                    "reviewed": old.get("reviewed") if old.get("state") == res["state"] and old.get("reviewed") else DAY})
        if old.get("state") == res["state"] and old.get("date") == res["date"] and old.get("reviewed"):
            print(f"  {rid}: already current")
            continue
        r.setdefault("_d", {})["resolution"] = res
        n += 1
        print(f"  {rid}: resolution -> {res['state']} {res['date']}")
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    nm = 0
    if MANUAL_ADD["id"] not in {m["id"] for m in man["reported"]}:
        man["reported"].append(MANUAL_ADD)
        nm = 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    nc = 0
    if not any(e.get("page") == CORR_ADD["page"] and e.get("was") == CORR_ADD["was"] for e in corr["entries"]):
        corr["entries"].append(dict(CORR_ADD, date=DAY))
        nc = 1
    if a.dry_run:
        print(f"--dry-run: nothing written ({n} resolutions, {nm} reported, {nc} corrections)")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if nm:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} resolutions, {nm} reported, {nc} corrections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
