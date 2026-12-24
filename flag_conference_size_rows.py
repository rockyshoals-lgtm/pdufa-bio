# -*- coding: utf-8 -*-
"""flag_conference_size_rows.py -- list the conference run-up rows whose point-in-time size rests on a doubtful count.

Reproduces the 2026-12-24 check behind the conference size hold (_conference_size_hold.json): for each row of
conf_study/conference_runup_PUBLISHED.csv with an mcap_pit, the count the study used is the latest one on or before
the anchor day in conf_study/sec_shares_outstanding.json (the merged cache, tags not kept). A row is flagged when:
  * issued_or_mixed: that count is more than 3% above another count dated within the 100 days before it (the
    shares-issued tag or a mixed series winning over the outstanding count, as with Merck's quarter-end 3,577,103,522);
  * scale: the ticker's cache holds a count over 20 billion shares (a filing scale error);
and, for flagged rows, the tier the lower nearby count would give (the study's close times that count) is recorded.
Writes conf_study/conference_size_flagged_rows.csv. Facts about the data only.

    python flag_conference_size_rows.py
"""
import csv
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CSVF = os.path.join(HERE, "conf_study", "conference_runup_PUBLISHED.csv")
SH = os.path.join(HERE, "conf_study", "sec_shares_outstanding.json")
OUT = os.path.join(HERE, "conf_study", "conference_size_flagged_rows.csv")


def tier(mc):
    if mc is None or mc < 1e6:
        return ""
    return ("nano" if mc < 50e6 else "micro" if mc < 300e6 else "small" if mc < 2e9 else "mid" if mc < 10e9
            else "large")


def main():
    sh = json.load(open(SH, encoding="utf-8"))
    scale = {t for t, pts in sh.items() if any(v > 2e10 for _, v in pts)}
    rows = list(csv.DictReader(open(CSVF, encoding="utf-8", newline="")))
    out, n = [], 0
    for r in rows:
        if not r.get("mcap_pit"):
            continue
        n += 1
        tk, a = r["ticker"].upper(), r["anchor"][:10]
        pts = sorted(tuple(x) for x in sh.get(tk, []))
        used = [(e, v) for e, v in pts if e <= a]
        if not used:
            continue
        e0, v0 = used[-1]
        mc = float(r["mcap_pit"])
        lo = (dt.date.fromisoformat(e0) - dt.timedelta(days=100)).isoformat()
        vmin = min(v for e, v in used if e > lo)
        why = []
        if v0 > vmin * 1.03:
            why.append("issued_or_mixed")
        if tk in scale:
            why.append("scale")
        if not why:
            continue
        alt = mc / v0 * vmin
        out.append({"ticker": tk, "anchor": a, "conf": r.get("conf", ""), "reason": "+".join(why),
                    "count_used": int(v0), "count_used_end": e0, "lower_nearby_count": int(vmin),
                    "mcap_pit": round(mc), "tier_pit": r.get("cap_tier_pit", ""),
                    "mcap_with_lower_count": round(alt), "tier_with_lower_count": tier(alt)})
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]) if out else ["ticker"], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    changed = sum(1 for x in out if x["tier_pit"] != x["tier_with_lower_count"])
    print(f"{len(out)} of {n} rows with a point-in-time size flagged; {changed} would change tier with the lower count"
          f" -> {os.path.relpath(OUT, HERE)}")


if __name__ == "__main__":
    main()
