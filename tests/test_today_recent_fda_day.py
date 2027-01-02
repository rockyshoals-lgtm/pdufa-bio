# -*- coding: utf-8 -*-
"""CI guard: /fda-decisions-today dates each decision by the FDA's own action day where an FDA record holds it.

2027-01-01 (OMW): the page's decision tiles read "PRAX . December 15, 2026 . CRL" while the FDA's letter
(CRL_NDA221226_20261214) is dated December 14 and December 15 is Praxis's announcement; TAK Entyvio (FDA December 18,
announced December 21) and NVS Khondaya (FDA December 14, announced December 15) were dated the same way. The tiles now
show the row's _d.fda_action_date (the announcement day in brackets where it differs) and keep "announced <day>" for a
row dated only by the sponsor's announcement (_d.decision_date_unsourced). Each tile still links its page key (dcd).

Checked two ways:
  1. fixtures through build_today_page.when_text / act_day (no build needed), each with a planted fault;
  2. when pdufa_site_src/fda-decisions-today/index.html exists, every decision tile on it whose dataset row carries
     fda_action_date names that day, and no tile shows a bare dcd that differs from the FDA's day.

    python tests/test_today_recent_fda_day.py
"""
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_today_page as T  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")


def fixtures():
    fails = []
    prax = {"t": "PRAX", "dcd": "2026-12-15", "oc": "CRL",
            "_d": {"fda_action_date": "2026-12-14", "fda_action_record": "CRL letter CRL_NDA221226_20261214"}}
    smmt = {"t": "SMMT", "dcd": "2026-11-16", "oc": "CRL",
            "_d": {"fda_action_date": "2026-11-13", "announcement_date": "2026-11-15"}}
    same = {"t": "NVO", "dcd": "2026-12-17", "oc": "Approved", "_d": {"fda_action_date": "2026-12-17"}}
    ann = {"t": "VTRS", "dcd": "2026-12-22", "oc": "Approved", "_d": {"decision_date_unsourced": True}}
    nofd = {"t": "XYZ", "dcd": "2026-12-10", "oc": "Approved", "_d": {}}
    want = [(prax, "December 14, 2026 (announced December 15)", "2026-12-14"),
            (smmt, "November 13, 2026 (announced November 15)", "2026-11-13"),
            (same, "December 17, 2026", "2026-12-17"),
            (ann, "announced December 22, 2026", "2026-12-22"),
            (nofd, "December 10, 2026", "2026-12-10")]
    for r, text, day in want:
        if T.when_text(r) != text:
            fails.append(f"{r['t']}: when_text gave {T.when_text(r)!r}, want {text!r}")
        if T.act_day(r) != day:
            fails.append(f"{r['t']}: act_day gave {T.act_day(r)!r}, want {day!r}")
    # planted fault: the old behaviour (page key as the day) must be told apart from the FDA's day
    if T.pretty(prax["dcd"]) in T.when_text(prax).split(" (")[0]:
        fails.append("PRAX: the tile's leading day is the announcement day (plant not caught)")
    return fails


def built_page():
    p = os.path.join(SITE, "fda-decisions-today", "index.html")
    if not os.path.exists(p):
        return [], 0
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    by = {f"{str(r.get('t') or '').upper()}-{str(r.get('dcd') or '')[:10]}": r for r in rows
          if r.get("type") == "PDUFA" and str(r.get("st", "")).lower() == "decided" and r.get("dcd")}
    doc = io.open(p, encoding="utf-8", errors="replace").read()
    tiles = re.findall(r'<a class="row" href="/fda-decision/([A-Z]{1,6}-\d{4}-\d{2}-\d{2})"><div class="t">(.*?)<span', doc)
    fails, n = [], 0
    if os.environ.get("PLANT_TODAY_DCD") == "1" and tiles:   # plant: a tile dated by its page key
        slug, txt = tiles[0]
        tiles[0] = (slug, f"{slug.split('-', 1)[0]} &middot; {T.pretty(slug.split('-', 1)[1])} ")
        by.setdefault(slug, {})
        by[slug] = dict(by[slug], _d=dict((by[slug].get("_d") or {}),
                                          fda_action_date="1999-01-01", decision_date_unsourced=False))
    for slug, txt in tiles:
        r = by.get(slug)
        if not r:
            continue
        d = r.get("_d") or {}
        fad = str(d.get("fda_action_date") or "")[:10]
        text = html.unescape(re.sub(r"<[^>]+>", "", txt))
        if d.get("decision_date_unsourced"):
            if "announced " + T.pretty(r.get("dcd")) not in text:
                fails.append(f"/fda-decision/{slug}: announcement-only row not labelled announced: {text.strip()!r}")
            continue
        if re.match(r"^\d{4}-\d{2}-\d{2}$", fad):
            n += 1
            lead = text.split("·", 1)[-1].split("(", 1)[0].strip()
            if lead != T.pretty(fad):
                fails.append(f"/fda-decision/{slug}: tile reads {text.strip()!r}; the FDA's action day is {T.pretty(fad)}")
    return fails, n


def main():
    fails = fixtures()
    f2, n = built_page()
    fails += f2
    if fails:
        print("FAIL: /fda-decisions-today dates a decision by something other than the FDA's action day:")
        for f in fails:
            print("  -", f)
        return 1
    print(f"OK -- fixtures pass; {n} tile(s) on the built page name the FDA's own action day.")
    return 0


def test_today_recent_fda_day():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
