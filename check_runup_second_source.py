# -*- coding: utf-8 -*-
"""check_runup_second_source.py -- record which run-up study figures for a held ticker (_price_hold.json) are
reproduced from the Polygon closes, so were not drawn from the held FMP closes.

2026-12-24 (upkeep red team, PR 913): AstraZeneca's saved FMP closes before February 2, 2026 are held
(hold_price_figures.py). A decision page whose 120-day window reaches into those days showed its run-up with the line
"not affected", which nothing on record showed. This recomputes, for every study row of a held ticker added after the research set whose window reaches into the held days, the T-120 run-up
(eve close over the close 120 sessions earlier) and the T-120 peak from the Polygon closes recorded before the
2026-11-10 cutover (stock_runup_cache.json), and writes _runup_t120_second_source.json: for each row whose eve and
T-120 base the Polygon series covers, both values and whether they agree with the study to 0.1 point. This is a
reproduction, not an independent check: price_source._apply_recorded already serves AZN closes before its hold date
from this same file, so a match shows the figure came from the Polygon series (upkeep red team, PR 913). A row the
Polygon series does not cover is listed as not checked. hold_price_figures.py says on the page only what this file
shows. Offline; reads two files in the repo.
"""
import csv, io, json, os

from hold_price_figures import t120_window_held

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "_runup_t120_second_source.json")
TOL = 0.1  # points
# rows after the research set (which runs through February 2, 2026) were added by extend_runup_study.py from the saved
# FMP closes; the research set's own figures were not drawn from them
RESEARCH_END = "2026-02-02"


def main():
    holds = json.load(io.open(os.path.join(HERE, "_price_hold.json"), encoding="utf-8"))
    held = {k.upper() for k in (holds.get("tickers") or holds if isinstance(holds, dict) else {})}
    cache = json.load(io.open(os.path.join(HERE, "stock_runup_cache.json"), encoding="utf-8"))
    rows = {}
    for r in csv.DictReader(io.open(os.path.join(HERE, "pdufa_runup_bifrost_v2.csv"), encoding="utf-8")):
        t = r["ticker"].upper()
        if t not in held or not r.get("T-120_T-1") or r["pdufa_date"] <= RESEARCH_END:
            continue
        if not t120_window_held(t, r["pdufa_date"]):
            continue
        key = f"{t}|{r['pdufa_date']}"
        px = dict(cache.get(t) or [])
        ds = sorted(px)
        e = r.get("eve_date") or ""
        if e not in px or ds.index(e) < 120:
            rows[key] = {"checked": False, "why": "the Polygon series does not cover this row's eve and T-120 base"}
            continue
        i = ds.index(e)
        base_d = ds[i - 120]
        base = px[base_d]
        win = [px[d] for d in ds[i - 120:i + 1]]
        p1, pk = (px[e] / base - 1) * 100, (max(win) / base - 1) * 100
        s1, sk = float(r["T-120_T-1"]) * 100, float(r["T-120_peak"]) * 100
        rows[key] = {"checked": True, "base_date": base_d, "eve_date": e,
                     "runup_study": round(s1, 2), "runup_polygon": round(p1, 2),
                     "peak_study": round(sk, 2), "peak_polygon": round(pk, 2),
                     "match": abs(p1 - s1) <= TOL and abs(pk - sk) <= TOL}
    doc = {"_note": " ".join(__doc__.strip().split("\n\n")[0].split()), "tolerance_points": TOL, "rows": rows}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    ok = sum(1 for v in rows.values() if v.get("match"))
    print(f"Polygon reproduction: {ok} matched, {sum(1 for v in rows.values() if v.get('checked'))} checked, {len(rows)} rows")


if __name__ == "__main__":
    main()
