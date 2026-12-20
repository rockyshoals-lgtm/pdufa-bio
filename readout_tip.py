# -*- coding: utf-8 -*-
"""readout_tip.py -- is a resolved readout a trial-in-progress poster (study design only, no results)?

2026-12-20 (red team on PR 765/766): Geron's IMAGINE poster at ASH 2026 (#3402) is a trial-in-progress poster. Its
row's resolution is the company's own release of the poster (state sponsor_release, kind presentation), so every
surface that reads "presentation" printed "Results presented", though no results were given. The month page (PR 766)
matched the words in the resolution; this is the same test, shared, so the ticker hub, the calendar feed and the
results page say the same thing. A row is trial-in-progress when its resolution's quote, note or headline says so.
"""
import re

_TIP = re.compile(r"trial[- ]in[- ]progress", re.I)
LABEL = "Trial-in-progress poster, study design only, no results"


def is_tip(res):
    res = res or {}
    return res.get("state") == "sponsor_release" and bool(
        _TIP.search(" ".join(str(res.get(k) or "") for k in ("quote", "note", "headline"))))
