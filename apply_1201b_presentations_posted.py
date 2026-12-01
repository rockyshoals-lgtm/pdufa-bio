# -*- coding: utf-8 -*-
"""apply_1201b_presentations_posted.py -- two scheduled congress presentations were given and the companies posted
the slides/poster on their own sites; the site still said "Scheduled date passed, no company results release found".

  readout_inbx_2026-11-20-ozekibart  Inhibrx, ozekibart (INBRX-109), ChonDRAgon randomized Phase 2, conventional
      chondrosarcoma: CTOS 2026 oral talk, Fri Nov 20, 2026, 11:00 AM-12:30 PM KST (= Thu Nov 19, 9:00-10:30 PM ET).
      Inhibrx's own events page lists it and links the oral presentation PDF (data cutoff Sep 10, 2026).
  readout_ntla_2026-11-18  Intellia, nex-z Phase 1 long-term follow-up in ATTRv-PN: ISA 2026 e-poster, Wed Nov 18,
      2026, 10:04 a.m. UYT (= 08:04 ET). Intellia's Scientific Publications & Presentations page lists it (Nov 18,
      2026) and links the poster PDF (data cutoff Jun 29, 2026).

Neither company issued a press release on these presentations (checked through Nov 30, 2026 ET), so the row's
resolution is the sponsor's own posting, marked kind "presentation": the site says "Company-posted presentation" /
"Results presented", not "Sponsor release". The quote is each deck's own conclusion line; no outcome is inferred
(these are not primary-endpoint readouts). reviewed=<day> keeps resolve_past_readouts.py from re-matching them.

Idempotent. Facts only, not investment advice. RULE 1: times as the companies state them, Eastern given beside them.

    python apply_1201b_presentations_posted.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_readout_watch_ack.json")
DAY = "2026-11-30"  # ET day of the check and the red team (UTC was already Dec 1)

FIX = {
    "readout_inbx_2026-11-20-ozekibart": {
        "t": "INBX",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-11-20",
        "headline": ("Tetravalent Death Receptor 5 Agonist Ozekibart (INBRX-109) in Conventional Chondrosarcoma: "
                     "Subgroup Analysis and Updated Progression-Free Survival From the Randomized, Phase 2 ChonDRAgon "
                     "Study (CTOS 2026 oral presentation)"),  # title slide, verbatim (red team 2026-11-30 ET)
        "url": ("https://inhibrxbiosciences.investorroom.com/image/"
                "CTOS+2026_ChonDRAgon+Data+Update_Oral+Presentation.pdf"),
        "page": "https://inhibrxbiosciences.investorroom.com/events-and-presentations?item=62",
        "quote": "With longer follow-up, the PFS benefit of ozekibart was sustained and consistent",
        "note": ("Presented Nov 20, 2026, 11:00 AM-12:30 PM KST (Nov 19, 9:00-10:30 PM ET) at CTOS 2026, Seoul. "
                 "Slides posted on Inhibrx's own events page; the company issued no press release on this talk."),
    },
    "readout_ntla_2026-11-18": {
        "t": "NTLA",
        "state": "sponsor_release", "kind": "presentation", "date": "2026-11-18",
        "headline": ("Long-Term Durability, Outcomes, and Safety of Nexiguran Ziclumeran Gene Editing in Hereditary "
                     "Transthyretin Amyloidosis with Polyneuropathy (ISA 2026 poster)"),
        "url": ("https://www.intelliatx.com/wp-content/uploads/"
                "ISA-2026-Nex-z-3Y-PN-LTFU_Pos_16Nov26b_Corporate-Site.pdf"),
        "page": "https://www.intelliatx.com/publications-and-presentations-2/",
        "quote": ("A one-time treatment with nex-z resulted in rapid, deep, and durable reductions in serum TTR "
                  "through Year 4"),
        "note": ("E-poster Nov 18, 2026, 10:04 a.m. UYT (08:04 ET) at the ISA 2026 Symposium, Montevideo. Posted on "
                 "Intellia's Scientific Publications & Presentations page; the company issued no press release on it."),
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
    n = 0
    for rid, f in FIX.items():
        r = by.get(rid)
        assert r is not None, f"{rid} missing"
        assert r["t"] == f["t"] and r.get("type") == "Readout", rid
        res = {k: v for k, v in f.items() if k != "t"}
        res.update({"checked": DAY, "reviewed": DAY,
                    "basis": "company's own posting of the presentation, read by hand and by an independent red team"})
        if (r.get("_d") or {}).get("resolution") != res:
            r.setdefault("_d", {})["resolution"] = res
            n += 1
            print(f"  {rid}: resolution -> sponsor_release (presentation) {f['date']}")
        else:
            print(f"  {rid}: already current")
    ack = json.load(io.open(ACK, encoding="utf-8"))
    na = 0
    for e in ack.get("acks", []):
        f = FIX.get(e.get("id"))
        if f and not str(e.get("reason", "")).startswith(DAY):
            e["reason"] = (f"{DAY}: presentation given and posted by the company ({f['note'].split('. Slides')[0].split('. Posted')[0]}); "
                           f"served as 'Company-posted presentation {f['date']}' (resolution reviewed by hand).")
            na += 1
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    if na:
        io.open(ACK, "w", encoding="utf-8").write(json.dumps(ack, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} rows, {na} acks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
