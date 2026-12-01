# -*- coding: utf-8 -*-
"""sync_readout_outcomes.py must never turn a split result into one word.

2026-12-01 live check: Novartis's RECHARGE review says "RECHARGE-2 met its primary endpoint" and RECHARGE-1 "did not
meet its primary endpoint"; first-match-wins rewrote the hand-written outcome to "Did not meet primary endpoint" and
/ticker/NVS served it. A review stating both keeps the hand-written oc.
"""
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sync_readout_outcomes as S  # noqa: E402


def _run(rows):
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, "dataset.mjs")
        io.open(p, "w", encoding="utf-8").write("export default " + json.dumps(rows) + ";\n")
        old = S.DATASET
        S.DATASET = p
        try:
            S.main()
        finally:
            S.DATASET = old
        src = io.open(p, encoding="utf-8").read()
        return {r["id"]: r for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    finally:
        shutil.rmtree(d)


def main():
    split = ("Novartis reported: “RECHARGE-2 met its primary endpoint”, while “RECHARGE-1 ... did not "
             "meet its primary endpoint”.")
    rows = [
        {"id": "a", "t": "X", "d": "2026-11-30", "type": "Readout", "st": "Reported",
         "oc": "RECHARGE-2 met primary endpoint; RECHARGE-1 did not", "_d": {"review": split}},
        {"id": "b", "t": "X", "d": "2026-11-30", "type": "Readout", "st": "Reported", "_d": {"review": split}},
        {"id": "c", "t": "X", "d": "2026-11-30", "type": "Readout", "st": "Reported",
         "_d": {"review": "The trial did not meet its primary endpoint."}},
        {"id": "e", "t": "X", "d": "2026-11-30", "type": "Readout", "st": "Reported",
         "_d": {"review": "The trial met its primary endpoint."}},
    ]
    out = _run(rows)
    assert out["a"]["oc"] == "RECHARGE-2 met primary endpoint; RECHARGE-1 did not", out["a"]
    assert not out["b"].get("oc"), out["b"]
    assert out["c"]["oc"] == "Did not meet primary endpoint", out["c"]
    assert out["e"]["oc"] == "Met primary endpoint", out["e"]
    src = io.open(os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    live = {r["id"]: r for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    nvs = live.get("readout_nvs_2026-12-31-remibrutin")
    if nvs:
        assert "RECHARGE-2 met" in str(nvs.get("oc")), nvs.get("oc")
    print("OK -- split results keep their hand-written outcome; single results still sync.")


if __name__ == "__main__":
    main()
