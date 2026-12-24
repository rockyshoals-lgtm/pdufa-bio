# -*- coding: utf-8 -*-
"""A readout released after the 4:00 PM ET close is measured on the next session (red team 2026-12-24).

Incyte (TRuE-HS, 4:30 PM EST) and Vertex (GALILEO, 4:02 PM EST) reported on Dec 21, 2026 after the close. Measuring the
"day-of" move on Dec 21's own close against Dec 18's would show a move that happened before the news. Their entries
carry released_after_close; build_readout_results must then use the release day's close as the prior close and the next
session's close as the reaction. RULE 1: all sessions are Eastern dates.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def test_readout_after_close():
    import build_readout_results as b
    bars = [("2026-12-17", 100.0), ("2026-12-18", 110.0), ("2026-12-21", 121.0), ("2026-12-22", 108.9)]
    entry = {"id": "x", "t": "TST", "drug": "Drug", "reported_date": "2026-12-21", "outcome": "reported",
             "source_url": "https://example.com/r", "released_after_close": True}
    b.load_confirmed = lambda: [entry]
    b.poly_daily_dated = lambda key, t, s, e: bars
    b._day_bar_final = lambda d: True
    html = b.build_section([], "k", 0)
    html = html if isinstance(html, str) else json.dumps(html)
    assert "-10.0%" in html, "after-close move must be 2026-12-22 close vs 2026-12-21 close (-10.0%)"
    assert "reaction is the 2026-12-22 close" in html and "after the 4:00 PM ET close" in html
    entry.pop("released_after_close")
    html = b.build_section([], "k", 0)
    html = html if isinstance(html, str) else json.dumps(html)
    assert "+10.0%" in html, "an in-session release keeps the day-of move (2026-12-21 vs 2026-12-18)"
    man = json.load(io.open(os.path.join(HERE, "readout_reported_manual.json"), encoding="utf-8"))["reported"]
    for rid in ("readout_incy_2026-12-31-ruxolitini", "readout_vrtx_2026-12-31"):
        m = next((x for x in man if x["id"] == rid), None)
        assert m is None or m.get("released_after_close") is True, f"{rid}: released after the close"
    print("ok test_readout_after_close")


if __name__ == "__main__":
    test_readout_after_close()
