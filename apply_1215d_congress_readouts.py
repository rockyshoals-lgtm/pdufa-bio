# -*- coding: utf-8 -*-
"""apply_1215d_congress_readouts.py -- OMW 2026-12-15 (ET): every company-Guided conference readout dated
Dec 7-15, 2026 (AES, SABCS, ESMO IO, ASH) whose day has passed now says what we found.

tests/test_guided_readouts_current.py fails a Guided row 10 days past its date with no outcome. 114 such rows
were due to trip it from Dec 18 (Rapport, Dec 7) to Dec 25. Each was searched by hand on Dec 15 (Eastern) in two
independent passes: the company's newsroom, its wire releases, SEC 8-K/6-K exhibits, and its congress,
publications and medical pages. Every find was re-opened by an independent red team (quote read verbatim on the
company's own page, matched to this row's abstract, dated from the company's own statement).

  27 rows  _d.resolution = sponsor_release, reviewed. kind "presentation" where the source is the poster or
           slides the company posted on its own site (served "Company-posted presentation DATE"); a company
           results release otherwise (served "Sponsor release DATE"). The quote is the company's own words.
  85 rows  _d.resolution = no_topline, checked 2026-12-15 (served "Scheduled date passed, no company results
           release as of 2026-12-15"). Not "reviewed", so resolve_past_readouts.py re-checks them once December
           closes, and an OMW sweep re-checks by hand. Nothing is inferred: no outcome is claimed for any of them.
           Geron's IMAGINE poster (#3402) is a trial-in-progress poster with no results, so it is one of these.
   2 rows  BriaCell (SABCS, Dec 11): already resolved by hand on 2026-12-11/12 (apply_1212_posters.py); ack only.
Rezolute's upLIFT topline (Dec 16) is not yet due and is left alone.

Each row gets a _readout_watch_ack.json entry with its reason. No live fact was wrong before (the rows showed
"Window passed; not yet checked"), so no /corrections entry. Idempotent. Facts only, not investment advice.
RULE 1: session times as the companies state them (mostly CST); checked dates are Eastern.

    python apply_1215d_congress_readouts.py [--dry-run]
"""
import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_readout_watch_ack.json")
SPEC = os.path.join(HERE, "_congress_readouts_1215.json")
DAY = "2026-12-15"
LO, HI = "2026-12-07", "2026-12-15"
SKIP = {"readout_bctx_2026-12-11-briaimt", "readout_bctx_2026-12-11-briaimt-2"}
SEARCHED = ("hand check on 2026-12-15 (Eastern), two independent passes: the company's newsroom and wire releases "
            "Dec 7-15, SEC 8-K/6-K filings, and its congress, publications and medical pages; no release or "
            "company-posted poster covering this presentation was found")
GERN = "readout_gern_2026-12-13"
GERN_NOTE = ("Geron's Dec 13, 2026 release lists poster #3402 (Sunday, Dec 13, 6:00-8:00 PM CT) as a "
             "trial-in-progress poster describing the IMAGINE study design, with no efficacy or safety results")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    spec = json.load(io.open(SPEC, encoding="utf-8"))
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    ack = json.load(io.open(ACK, encoding="utf-8"))
    acked = {e["id"] for e in ack["acks"]}
    todo = [r for r in rows if r.get("type") == "Readout" and r.get("st") == "Guided"
            and LO <= str(r.get("d"))[:10] <= HI and r["id"] not in acked]
    left = set(spec) - {r["id"] for r in todo} - acked
    assert not left, left
    n_found = n_none = n_ack = 0
    for r in todo:
        rid, d = r["id"], r.setdefault("_d", {})
        f = spec.get(rid)
        if rid in SKIP:
            res = d.get("resolution") or {}
            assert res.get("state") == "sponsor_release" and res.get("date"), rid
            reason = (f"{DAY}: results given in the company's release of {res['date']} (resolution reviewed by hand "
                      f"2026-12-12; release re-read by an independent red team {DAY}); served as 'Sponsor release "
                      f"{res['date']}'.")
        elif f:
            presentation = f["kind"] == "posted_presentation"
            res = {"state": "sponsor_release", "date": f["date"], "headline": (f.get("headline") or "")[:300],
                   "url": f["url"], "checked": DAY, "reviewed": DAY,
                   "basis": ("company's own posting of the presentation" if presentation else
                             "company's own results release for this presentation")
                            + ", read by hand and re-read by an independent red team"}
            if presentation:
                res["kind"] = "presentation"
            if f.get("quote"):
                res["quote"] = f["quote"]
            if f.get("session"):
                res["session"] = f["session"]
            if f.get("note"):
                res["note"] = f["note"]
            if d.get("resolution") != res:
                d["resolution"] = res
                n_found += 1
            label = "Company-posted presentation" if presentation else "Sponsor release"
            reason = (f"{DAY}: {'presentation given and posted by the company' if presentation else 'results given in the company release'}"
                      f" ({(f.get('session') or 'session as the company states')[:160]}); served as '{label} {f['date']}' "
                      f"(resolution reviewed by hand and by an independent red team {DAY}).")
        else:
            res = {"state": "no_topline", "checked": DAY, "searched": SEARCHED}
            if rid == GERN:
                res["note"] = GERN_NOTE
            if d.get("resolution") != res:
                d["resolution"] = res
                n_none += 1
            reason = (f"{DAY}: no company results release or company-posted poster found for this presentation (two "
                      f"independent hand passes)" + ("; " + GERN_NOTE if rid == GERN else "") +
                      f"; served 'Scheduled date passed, no company results release as of {DAY}'. Re-checked by "
                      "resolve_past_readouts.py once December closes and by hand on OMW sweeps; drop this ack when "
                      "a company result is recorded.")
        ack["acks"].append({"id": rid, "reason": reason})
        n_ack += 1
    print(f"{len(todo)} rows: {n_found} resolved to a company source, {n_none} no company result yet, {n_ack} acks")
    if a.dry_run:
        print("--dry-run: nothing written")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(
        src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    io.open(ACK, "w", encoding="utf-8").write(json.dumps(ack, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
