# -*- coding: utf-8 -*-
"""A readout the dataset marks Reported is on the weekly page in its own week.

2027-01-01: the week of Dec 28 said no tracked company had reported a readout while Oculis had reported PREDICT-1 on
Dec 31. The list read only rows with a resolution block; a row marked Reported carries its day and release without one.
Checks a fixture, then every Reported row of the last eight weeks against the list for its week.
"""
import datetime as dt
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def main():
    import build_weekly_decisions as W
    from site_dates import eastern_today
    src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    base = {"type": "Readout", "st": "Reported", "dp": "day", "d": "2026-12-31"}
    fix = [dict(base, id="a", t="ZZZA", name="reported row", _d={"reported_source_url": "https://example.org/a"}),
           dict(base, id="b", t="ZZZB", name="no release on file", _d={}),
           dict(base, id="c", t="ZZZC", name="Trial in progress poster", _d={"reported_source_url": "https://example.org/c"})]

    def week(rs, day):
        mon = day - dt.timedelta(days=day.weekday())
        W.readout_sections(rs, mon, mon + dt.timedelta(days=6), mon + dt.timedelta(days=7), mon + dt.timedelta(days=13),
                           day, W.esc, W.pretty)
        return set(W.WEEK["reported"])

    bad = []
    got = {t for t, _, _ in week(fix, dt.date(2026, 12, 31))}
    if got != {"ZZZA"}:
        bad.append(f"fixture week lists {sorted(got)}, expected ZZZA only (a release on file, results not a poster)")
    today, n = eastern_today(), 0
    for r in rows:
        x = r.get("_d") or {}
        if r.get("type") != "Readout" or r.get("st") != "Reported" or r.get("dp") != "day" or not x.get("reported_source_url"):
            continue
        if x.get("resolution") or "trial in progress" in str(r.get("name")).lower().replace("-", " "):
            continue
        d = dt.date.fromisoformat(r["d"])
        if not today - dt.timedelta(days=56) <= d <= today:
            continue
        n += 1
        if (str(r["t"]), str(r.get("name") or ""), r["d"]) not in week(rows, d):
            bad.append(f"{r['d']} {r['t']} {r.get('name')}: reported, not in its week's list")
    if bad:
        print("FAIL test_weekly_reported_rows:\n  " + "\n  ".join(bad[:20]))
        return 1
    print(f"ok test_weekly_reported_rows: {n} reported readouts of the last eight weeks are in their week's list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
