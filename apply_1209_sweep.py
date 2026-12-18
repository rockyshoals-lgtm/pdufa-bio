# -*- coding: utf-8 -*-
"""apply_1209_sweep.py -- OMW accuracy sweep 2 (2026-12-09 ET): one row the company's own words changed, two
congress posters the companies posted on their own sites.

  readout_iva_2026-12-31  Inventiva, lanifibranor NATiV3 Phase 3 topline, guided "fourth quarter of 2026" (Nov 23).
      Inventiva, Dec 8, 2026, 16:01 ET (GlobeNewswire; also filed as a 6-K): "Inventiva is not in a position to
      report topline results in Q4 2026 as previously communicated" and it "plans to provide an update in Q1 2027 on
      the timeline for reporting topline results". No new readout window is given, so the row goes (not guessed);
      a row comes back when Inventiva states a timeline. Its drug pages 301 to /ticker/IVA.
  readout_arwr_2026-12-03  Arrowhead, ARO-ALK7 Phase 1/2a Part 1 (monotherapy), WCIRDC 2026 poster, Abstract #0062,
      Thu Dec 3, 2026, 6:00 PM PT (= 9:00 PM ET). Arrowhead's WCIRDC 2026 event page lists it and links the "Part 1
      Poster" PDF. Arrowhead's Dec 3 press release covers Part 2 (with tirzepatide; its own row
      readout_arwr_2026-12-04 is already Reported), not this poster.
  readout_prax_2026-12-06  Praxis, elsunersen EMBRAVE Part A, AES 2026 poster 2.156, Sun Dec 6, 2026, 12:00-2:00 PM
      MST (= 2:00-4:00 PM ET). Praxis's Scientific Publications page links the poster PDF. Praxis issued no press
      release on it (its only release since Dec 1 is the Dec 3 inducement grants).

The two posters get the 2026-12-01 convention (apply_1201b_presentations_posted.py): resolution sponsor_release,
kind "presentation", served as "Company-posted presentation DATE". The quote is each poster's own conclusion or
headline figure; no outcome is inferred.

Idempotent. Facts only, not investment advice. RULE 1: times as the companies state them, Eastern given beside them.

    python apply_1209_sweep.py [--dry-run]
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
ACK = os.path.join(HERE, "_readout_watch_ack.json")
DAY = "2026-12-09"

IVA_URL = ("https://www.globenewswire.com/news-release/2026/12/08/3417763/0/en/"
           "inventiva-provides-update-on-phase-3-nativ3-clinical-trial-of-lanifibranor-in-mash.html")

RETIRE = {
    "readout_iva_2026-12-31": {
        "t": "IVA", "page": "/ticker/IVA",
        "was": ("Inventiva's Phase 3 NATiV3 trial of lanifibranor in MASH was listed with topline results guided for "
                "the fourth quarter of 2026."),
        "now": ("Removed. On Dec 8, 2026 Inventiva said it “is not in a position to report topline results in Q4 "
                "2026 as previously communicated” and plans to give an update in Q1 2027 on the timeline for "
                "reporting them. It gave no new date, so none is listed until it does."),
        "src": f"Inventiva press release, GlobeNewswire, December 8, 2026 ({IVA_URL})",
    },
}
RETIRED_PAGES = {"lanifibranor-nativ3": "/ticker/IVA", "iva337": "/ticker/IVA"}

POSTERS = {
    "readout_arwr_2026-12-03": {
        "t": "ARWR",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-12-03",
        "headline": ("Safety and Pharmacodynamics of ARO-ALK7, an siRNA Targeting Adipose Activin Receptor-like Kinase 7 "
                     "(ALK7), in Adults with Obesity: Interim Phase 1/2a Results (WCIRDC 2026 poster, Part 1)"),
        "url": "https://ir.arrowheadpharma.com/static-files/09a40ffe-2dea-4405-be73-a5e71107779a",
        "page": ("https://ir.arrowheadpharma.com/events/event-details/"
                 "world-congress-insulin-resistance-diabetes-cardiovascular-disease-wcirdc-2026"),
        "quote": ("ARO-ALK7 produced deep and sustained reductions in adipose ALK7 mRNA and was generally "
                  "well-tolerated in adults with obesity"),
        "note": ("Poster Abstract #0062, Dec 3, 2026, 6:00 PM PT (9:00 PM ET), WCIRDC 2026, Los Angeles. Posted on "
                 "Arrowhead's WCIRDC 2026 event page as the Part 1 poster; Arrowhead's Dec 3 press release covers the "
                 "Part 2 tirzepatide combination, not this poster."),
        "corr_was": ("Arrowhead's ARO-ALK7 Part 1 poster at WCIRDC 2026 (Dec 3) showed as “Scheduled date passed” "
                     "with no company results release found."),
        "corr_now": ("Shown as a company-posted presentation of Dec 3, 2026, linking the Part 1 poster Arrowhead posted "
                     "on its WCIRDC 2026 event page, with the poster's own conclusion."),
        "corr_src": ("Arrowhead WCIRDC 2026 event page, which lists Abstract #0062 in the Dec 3 poster session and links "
                     "the Part 1 poster (https://ir.arrowheadpharma.com/events/event-details/"
                     "world-congress-insulin-resistance-diabetes-cardiovascular-disease-wcirdc-2026)"),
    },
    "readout_prax_2026-12-06": {
        "t": "PRAX",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-12-06",
        "headline": ("Elsunersen, a Novel Antisense Oligonucleotide, Demonstrates Consistently Well-Tolerated Seizure "
                     "Reduction and Quality-of-Life Improvements in Children with Early Onset SCN2A Developmental and "
                     "Epileptic Encephalopathy (AES 2026 poster)"),
        "url": "https://praxismedicines.com/wp-content/uploads/2026/12/AES2026_EMBRAVE-Part-A-Elsu-EAP-1.pdf",
        "page": ("https://praxismedicines.com/publication/elsunersen-a-novel-antisense-oligonucleotide-demonstrates-"
                 "seizure-reduction-and-broad-functional-improvements-in-pediatric-participants-with-early-onset-"
                 "scn2a-developmental-and-epileptic-encephalopa/"),
        "quote": "77% Placebo-adjusted seizure reduction, p=0.015",
        "note": ("Poster 2.156, Dec 6, 2026, 12:00-2:00 PM MST (2:00-4:00 PM ET), AES 2026, Denver. Posted on Praxis's "
                 "Scientific Publications page; EMBRAVE Part A, 7 on elsunersen and 2 on sham. The poster also covers "
                 "the expanded access program. Praxis had issued no press release on it as of Dec 9, 2026."),
        "corr_was": ("Praxis's elsunersen EMBRAVE Part A poster at AES 2026 (Dec 6) showed as “Scheduled date "
                     "passed” with no company results release found."),
        "corr_now": ("Shown as a company-posted presentation of Dec 6, 2026, linking the poster Praxis posted on its "
                     "publications page, with the poster's primary-endpoint line."),
        "corr_src": ("Praxis Scientific Publications page, AES 2026 poster "
                     "(https://praxismedicines.com/wp-content/uploads/2026/12/AES2026_EMBRAVE-Part-A-Elsu-EAP-1.pdf)"),
    },
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    for rid, f in RETIRE.items():
        r = by.get(rid)
        if r is None:
            print(f"  {rid}: already gone")
            continue
        assert r["t"] == f["t"] and r.get("st") == "Guided" and r.get("d") == "2026-12-31", rid
        print(f"  {rid}: retire")
    rows = [r for r in rows if r["id"] not in RETIRE]
    left = [r["id"] for r in rows if r.get("t") == "IVA"]
    assert not left, f"IVA rows remain {left}: check whether the drug page should stay"
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, f in POSTERS.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout" and r.get("d") == f["date"], rid
        res = {k: v for k, v in f.items() if k not in ("t",) and not k.startswith("corr_")}
        res.update({"checked": DAY, "reviewed": DAY,
                    "basis": "company's own posting of the presentation, read by hand and by an independent red team"})
        if (r.get("_d") or {}).get("resolution") != res:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> sponsor_release (presentation) {f['date']}")
        else:
            print(f"  {rid}: already current")
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    adds = [(f["page"], f["was"], f["now"], f["src"]) for f in RETIRE.values()]
    adds += [(f"/ticker/{f['t']}", f["corr_was"], f["corr_now"], f["corr_src"]) for f in POSTERS.values()]
    nc = 0
    for page, was, now, s in adds:
        if (DAY, page, was) not in have:
            corr["entries"].append({"date": DAY, "page": page, "was": was, "now": now, "source": s})
            nc += 1
    ret = json.load(io.open(RETIRED_FILE, encoding="utf-8"))
    nr = sum(1 for k, v in RETIRED_PAGES.items() if ret.get("pages", {}).get(k) != v)
    ret.setdefault("pages", {}).update(RETIRED_PAGES)
    ack = json.load(io.open(ACK, encoding="utf-8"))
    na = 0
    for e in ack.get("acks", []):
        f = POSTERS.get(e.get("id"))
        if f and not str(e.get("reason", "")).startswith(DAY):
            e["reason"] = (f"{DAY}: presentation given and posted by the company; served as 'Company-posted "
                           f"presentation {f['date']}' (resolution reviewed by hand).")
            na += 1
    if a.dry_run:
        print(f"--dry-run: nothing written ({n} resolutions, {nc} corrections, {nr} redirects, {na} acks)")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    io.open(RETIRED_FILE, "w", encoding="utf-8").write(json.dumps(ret, indent=1, ensure_ascii=False) + "\n")
    if na:
        io.open(ACK, "w", encoding="utf-8").write(json.dumps(ack, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} resolutions, {nc} corrections, {nr} redirects, {na} acks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
