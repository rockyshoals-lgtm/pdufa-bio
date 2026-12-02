# -*- coding: utf-8 -*-
"""A talk or poster the company posted on its own site (resolution kind "presentation") must never be labeled a
press release, and the two rows fixed on 2026-11-30 ET must stay resolved to the company's posting.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def _rows():
    src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    return {r["id"]: r for r in json.loads(src[src.index("["):src.rindex("]") + 1])}


def test_rows_resolved_to_company_posting():
    import apply_1201b_presentations_posted as A
    rows = _rows()
    for rid, f in A.FIX.items():
        res = rows[rid]["_d"]["resolution"]
        assert res["state"] == "sponsor_release" and res["kind"] == "presentation", rid
        assert res["url"] == f["url"] and res["date"] == f["date"] and res.get("reviewed"), rid


def test_labels_name_a_presentation():
    lib = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "_lib.mjs"), encoding="utf-8").read()
    assert re.search(r"res\.kind === 'presentation'\) return 'Company-posted presentation '", lib)
    assert lib.index("Company-posted presentation") < lib.index("return 'Sponsor release '")
    import build_readout_months as M
    import inspect
    assert "company-posted presentation" in inspect.getsource(M)
    rr = io.open(os.path.join(HERE, "build_readout_results.py"), encoding="utf-8").read()
    assert '"Company-posted presentation" if res.get("kind") == "presentation"' in rr
    hub = io.open(os.path.join(HERE, "build_ticker_hubs.py"), encoding="utf-8").read()
    assert "'Results presented ' if r.get('res_kind') == 'presentation'" in hub and "res_kind=" in hub
    import build_hub_lede as L
    assert L.RESOLUTION_DATE.search("ozekibart · Company-posted presentation 2026-11-20")


if __name__ == "__main__":
    test_rows_resolved_to_company_posting()
    test_labels_name_a_presentation()
    print("OK -- company-posted presentations are labeled as presentations; INBX and NTLA rows resolved to them.")
