# -*- coding: utf-8 -*-
"""A goal the sponsor gave only as a calendar quarter is named as that quarter in the Verified line (2026-12-24).

Red team on /fda-decision/TAK-2026-12-21 (ENTYVIO pediatric): Takeda's June 9, 2026 release says the FDA set "a PDUFA goal
date in the first quarter of calendar year 2027", and the page's Verified line said "Goal date: none on record". A quarter
is not a day, so no margin is computed; but it is on record. A quarter that is only an expected decision (Novo
Nordisk's CagriSema: "FDA goal date not announced") is not a goal and keeps "none on record".
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def test_verified_goal_quarter():
    import inject_verified_against as v
    src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read()
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    by = {r["id"]: r for r in rows}
    r = by.get("pdufa_tak_2027-03-31_entyvio_peds")
    if r:
        out = v.line_for(r) if hasattr(v, "line_for") else None
        page = io.open(os.path.join(HERE, "pdufa_site_src", "fda-decision", "TAK-2026-12-21", "index.html"),
                       encoding="utf-8").read()
        assert "Goal quarter Q1 2027, no day stated" in page, "TAK-2026-12-21 must name Takeda's Q1 2027 goal quarter"
        assert out is None or "Goal quarter Q1 2027" in out
    nvo = os.path.join(HERE, "pdufa_site_src", "fda-decision", "NVO-2026-12-17", "index.html")
    if os.path.exists(nvo):
        assert "Goal quarter" not in io.open(nvo, encoding="utf-8").read(), \
            "NVO-2026-12-17: an expected-decision quarter is not a goal"
    print("ok test_verified_goal_quarter")


if __name__ == "__main__":
    test_verified_goal_quarter()
