# -*- coding: utf-8 -*-
"""apply_1213_jnj_auriga.py -- OMW 2026-12-13 (ET): J&J's AURIGA final efficacy and safety poster at ASH 2026
(abstract #4028, Sun Dec 13, 2026, 6:00-8:00 PM CST = 7:00-9:00 PM ET) is posted on J&J Medical Connect.
No press release on AURIGA was found.

Same convention as apply_1212_posters.py / apply_1213_blte_deck.py: resolution sponsor_release, kind
"presentation". One /corrections entry. Idempotent. Facts only, not investment advice.
RULE 1: time as the company states it, Eastern given beside it.

    python apply_1213_jnj_auriga.py [--dry-run]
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
    "readout_jnj_2026-12-13-daratumuma": {
        "t": "JNJ",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-12-13",
        "headline": ("Final Efficacy and Safety Outcomes of Subcutaneous Daratumumab Plus Lenalidomide Versus "
                     "Lenalidomide Alone as Maintenance Therapy in Newly Diagnosed Multiple Myeloma After Transplant: "
                     "AURIGA Study"),
        "url": ("https://www.jnjmedicalconnect.com/media/attestation/congresses/oncology/2026/ash/"
                "final-efficacy-and-safety-outcomes-of-subcutaneous-daratumumab-plus-lenalidomide.pdf"),
        "page": "https://www.jnjmedicalconnect.com/therapeutic-areas/oncology/congress/ash-2026",
        "quote": "The addition of DARA to R maintenance led to significantly improved PFS",
        "note": ("ASH 2026 poster, abstract #4028, Dec 13, 2026, 6:00-8:00 PM CST (7:00-9:00 PM ET), New Orleans. "
                 "Posted on J&J Medical Connect; J&J's ASH 2026 abstract chart lists #4028 under this title. "
                 "No J&J press release on AURIGA was found."),
        "corr_was": ("J&J's AURIGA final efficacy and safety poster at ASH 2026 (abstract #4028, Dec 13) still showed "
                     "as guided, with no result."),
        "corr_now": ("Shown as a company-posted presentation of Dec 13, 2026, linking the poster J&J posted on J&J "
                     "Medical Connect, with the poster's own conclusion sentence."),
        "corr_src": ("J&J Medical Connect, ASH 2026 congress page "
                     "(https://www.jnjmedicalconnect.com/therapeutic-areas/oncology/congress/ash-2026), and J&J's "
                     "ASH 2026 abstract chart (https://www.jnj.com/innovativemedicine/download/ASH-2026-abstract-chart)"),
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
