# -*- coding: utf-8 -*-
"""apply_1213_blte_deck.py -- OMW 2026-12-13 (ET): Belite Bio's Dec 3 FLORetina readout still showed as
"Scheduled date passed, no company results release found".

  readout_blte_2026-12-03  Belite Bio, tinlarebant Phase 3 DRAGON results, FLORetina ICOOR 2026 free paper,
      Thu Dec 3, 2026, 12:27-12:30 p.m. CET (= 6:27-6:30 a.m. ET), Florence. Belite's investor site links the
      deck on its "FLORetina ICOOR Meeting 2026" event page. No press release on this presentation was found.

Same convention as apply_1212_posters.py: resolution sponsor_release, kind "presentation", served as
"Company-posted presentation DATE". One /corrections entry. Idempotent. Facts only, not investment advice.
RULE 1: time as the company states it, Eastern given beside it.

    python apply_1213_blte_deck.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2026-12-13"  # ET day of the check (UTC was already Dec 14)

POSTERS = {
    "readout_blte_2026-12-03": {
        "t": "BLTE",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-12-03",
        "headline": ("Results from the Phase 3 DRAGON Study of Tinlarebant for Adolescent and Adult Stargardt "
                     "Disease (FLORetina ICOOR 2026 presentation)"),
        "url": "https://belitebio.gcs-web.com/static-files/771a0dad-3a13-4858-b573-f08dbe622d45",
        "page": "https://belitebio.gcs-web.com/events/event-details/floretina-icoor-meeting-2026",
        "quote": ("By Month 25, tinlarebant demonstrated a statistically significant 35.7% annualized reduction in "
                  "DDAF lesion growth compared to placebo"),
        "note": ("Free paper, Dec 3, 2026, 12:27-12:30 p.m. CET (6:27-6:30 a.m. ET), FLORetina ICOOR 2026, Florence, "
                 "presented by Dr. Bart P Leroy. Posted on Belite Bio's FLORetina ICOOR Meeting 2026 event page. "
                 "Belite first released DRAGON topline (adolescents), including the 35.7% figure, on Dec 1, 2025, and "
                 "repeated it in its Jul 20, 2026 release; no press release on this presentation was found. The deck's title names adolescent and "
                 "adult Stargardt disease."),
        "corr_was": ("Belite Bio's DRAGON results talk at FLORetina ICOOR 2026 (Dec 3) showed as “Scheduled date "
                     "passed” with no company results release found."),
        "corr_now": ("Shown as a company-posted presentation of Dec 3, 2026, linking the deck Belite Bio posted on its "
                     "investor site, with the deck's own primary endpoint sentence."),
        "corr_src": ("Belite Bio investor site, event “FLORetina ICOOR Meeting 2026” "
                     "(https://belitebio.gcs-web.com/events/event-details/floretina-icoor-meeting-2026)"),
    },
}

RELEASES = {}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    n = 0
    for rid, f in POSTERS.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout" and r.get("d") == f["date"], rid
        res = {k: v for k, v in f.items() if k != "t" and not k.startswith("corr_")}
        res.update({"checked": DAY, "reviewed": DAY,
                    "basis": "company's own posting of the presentation, read by hand and by an independent red team"})
        if (r.get("_d") or {}).get("resolution") != res:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> sponsor_release (presentation) {f['date']}")
        else:
            print(f"  {rid}: already current")
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    have_man = {m["id"] for m in man["reported"]}
    nm = 0
    for rid, f in RELEASES.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout" and r.get("d") == f["date"], rid
        res = {"state": "sponsor_release", "date": f["date"], "headline": BRIA_HEAD, "url": BRIA_URL,
               "checked": DAY, "reviewed": DAY,
               "basis": (f"read by hand {DAY} and by an independent red team: the release reports the {f['what']} "
                         f"and says “{f['quote']}”; pooled, blinded Phase 3 data, no verdict given")}
        if (r.get("_d") or {}).get("resolution") != res:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> sponsor_release {f['date']}")
        if rid not in have_man:
            man["reported"].append({"id": rid, "t": f["t"], "drug": f["drug"], "reported_date": f["date"],
                                    "outcome": "reported",
                                    "summary": (f"BriaCell Therapeutics reported the {f['what']} on {f['date']}: "
                                                f"“{f['quote']}” (pooled, blinded Phase 3 Bria-ABC data; company "
                                                "press release “" + BRIA_HEAD + "”)."),
                                    "source_url": BRIA_URL, "guided_window": f["date"],
                                    "note": f"OMW {DAY}: red-teamed against the release and the poster"})
            nm += 1
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in corr["entries"]}
    nc = 0
    adds = [(f, f["corr_src"]) for f in POSTERS.values()] + []
    for f, source in adds:
        key = (DAY, f"/ticker/{f['t']}", f["corr_was"])
        if key not in have:
            corr["entries"].append({"date": DAY, "page": key[1], "was": f["corr_was"], "now": f["corr_now"],
                                    "source": source})
            nc += 1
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
