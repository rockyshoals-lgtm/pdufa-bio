# -*- coding: utf-8 -*-
"""copyright_year.py -- the year the site's footers print after the copyright sign.

2027-01-01 (OMW, Day 27 audit): every footer still read "(c) 2026" on New Year's Day because thirteen builders and
apply_legal_footer.py wrote the year by hand. The year is now the build's Eastern year (CLAUDE.md RULE 1: the site
dates by the Eastern day). CI pins today for the whole run with PDUFA_ET_DATE (pdufa-rebuild.yml), so a run that
crosses midnight Eastern cannot print two years; outside CI the Eastern clock decides.
Guard: tests/test_footer_copyright_year.py.
"""
import datetime as dt
import os
import re


def build_year():
    pin = os.environ.get("PDUFA_ET_DATE", "")
    if re.match(r"^\d{4}-\d{2}-\d{2}$", pin):
        return int(pin[:4])
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).year
    except Exception:
        return (dt.datetime.utcnow() - dt.timedelta(hours=5)).year


COPYRIGHT_YEAR = str(build_year())
