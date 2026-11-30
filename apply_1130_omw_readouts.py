# -*- coding: utf-8 -*-
"""apply_1130_omw_readouts.py -- two readout rows set to what the companies' own documents say, red-teamed 2026-11-29
(ET evening; Nov 30 UTC).

  readout_bsem_2026-09-30  BioStem VLU study topline. BioStem's Q3 2026 release (GlobeNewswire, Nov 12, 2026): "Top-line
      results from the Company's VLU study scheduled to be reported at the Innovations in Wound Healing meeting in early
      December". The organizer's site (whinnovations.com, home and schedule pages) gives the meeting as December 6-9,
      2026, Hawks Cay Resort, Duck Key, Florida. The window narrows from "December 2026" (d Dec 31) to the meeting,
      Dec 6-9 (same convention as apply_1129_meeting_windows.py). The schedule names no BioStem session, so no day.
  readout_nuvb_2027-03-15  NUV-1511 Phase 1/2 (NCT06334432), a registry estimate (March 2027 primary completion).
      Nuvation Bio's 8-K (Item 8.01, filed Nov 26, 2025, accession 0001193125-25-298551): "On November 26, 2025, the
      Company announced its decision to discontinue development of NUV-1511". The company no longer develops the drug,
      so the registry date is not a readout. The row goes; the /drug/nuv-1511 page, whose only event it was, 301s to
      /ticker/NUVB (_drug_pages_retired.json); a /corrections entry records it.

No outcome is inferred. Idempotent. Facts only, not investment advice. RULE 1: calendar dates as printed (the 8-K's
date is Eastern; the meeting's dates are meeting-local, Florida, Eastern).

    python apply_1130_omw_readouts.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
RETIRED_FILE = os.path.join(HERE, "_drug_pages_retired.json")
DAY = "2026-11-29"  # ET day of the red team

BSEM_ID = "readout_bsem_2026-09-30"
BSEM = dict(d="2026-12-09", dp="month", prec="window", win="2026-12-06..2026-12-09",
            label="Innovations in Wound Healing meeting, December 6-9, 2026",
            quote=("Top-line results from the Company's VLU study scheduled to be reported at the Innovations in Wound "
                   "Healing meeting in early December"),
            meet="whinnovations.com states the meeting is December 6-9, 2026, Hawks Cay Resort, Duck Key, Florida",
            meet_url="https://whinnovations.com/")

NUVB_ID = "readout_nuvb_2027-03-15"
NUVB_NCT = "NCT06334432"
NUVB_8K = "https://www.sec.gov/Archives/edgar/data/1811063/000119312525298551/d82457d8k.htm"
RETIRED_PAGES = {"nuv-1511": "/ticker/NUVB"}
CORR_ENTRY = {
    "date": DAY, "page": "/ticker/NUVB",
    "was": ("Nuvation Bio's Phase 1/2 trial of NUV-1511 in advanced solid tumors (NCT06334432) was listed as an "
            "upcoming readout, estimated March 2027 from the registry."),
    "now": ("Removed. Nuvation Bio said on Nov 26, 2025 that it decided to discontinue development of NUV-1511, so the "
            "registry's March 2027 date is not a readout. The NUV-1511 page now leads to the NUVB page."),
    "source": "Nuvation Bio Form 8-K, Nov 26, 2025 (SEC EDGAR)",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}

    r = by.get(BSEM_ID)
    assert r is not None, f"{BSEM_ID} missing"
    d = r.setdefault("_d", {})
    if r["d"] == BSEM["d"] and d.get("guided_window") == BSEM["win"]:
        print(f"  {BSEM_ID}: already tightened")
    else:
        assert r.get("st") == "Guided", f"{BSEM_ID} is {r.get('st')}"
        assert d.get("guidance_text") == BSEM["quote"], f"{BSEM_ID}: quote changed"
        was = f'{r["d"]} ({r["dp"]}, {d.get("guided_label")})'
        r["d"], r["dp"], r["dm"] = BSEM["d"], BSEM["dp"], "2026-12"
        d.update(guided_precision=BSEM["prec"], guided_window=BSEM["win"], guided_label=BSEM["label"],
                 date_quote=BSEM["quote"], meeting_dates=BSEM["meet"], meeting_dates_url=BSEM["meet_url"],
                 session_note="the meeting schedule (whinnovations.com/schedule) names no BioStem or VLU session, "
                              "so no presentation day is published")
        d.setdefault("date_history", []).append({"date": BSEM["d"], "changed": DAY,
            "why": f"Tightened to the meeting the sponsor named ({BSEM['meet']}). Was {was}."})
        d["red_team"] = (f"{DAY}: sponsor release re-opened and the meeting dates read on the organizer's site by an "
                         f"independent pass. " + str(d.get("red_team") or ""))[:900]
        print(f"  {BSEM_ID}: {was} -> {BSEM['d']} {BSEM['win']}")

    n = by.get(NUVB_ID)
    if n is None:
        print(f"  {NUVB_ID}: already gone")
    else:
        blk = (n.get("_d") or {}).get("nct_id") or {}
        assert n.get("st") == "Estimated", f"{NUVB_ID} is {n.get('st')}, expected Estimated"
        assert str(blk.get("nct") or "").upper() == NUVB_NCT, f"{NUVB_ID}: NCT {blk.get('nct')}"
        print(f"  {NUVB_ID}: retire")
        rows = [x for x in rows if x["id"] != NUVB_ID]
    left = [x["id"] for x in rows if "nuv-1511" in json.dumps(x).lower()]
    assert not left, f"rows still name NUV-1511: {left}"

    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    if (CORR_ENTRY["date"], CORR_ENTRY["page"], CORR_ENTRY["was"]) not in have:
        corr["entries"].append(dict(CORR_ENTRY))
    ret = json.load(io.open(RETIRED_FILE, encoding="utf-8"))
    ret.setdefault("pages", {}).update(RETIRED_PAGES)

    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    io.open(RETIRED_FILE, "w", encoding="utf-8").write(json.dumps(ret, indent=1, ensure_ascii=False) + "\n")
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
