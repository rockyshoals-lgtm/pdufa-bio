# -*- coding: utf-8 -*-
"""runup_price_excluded.py -- run-up study rows left out of every price-based figure (_runup_price_excluded.json).

2026-12-24 (coordinator): AstraZeneca's 2025-2026 rows whose price window starts before its NYSE listing of
ordinary shares (Feb 2, 2026) rest on saved closes that are on the ordinary-share basis and noisy. They stay in the
decision and approval counts, and every median, coverage figure and per-row summary built from prices leaves them
out. One owner: runup_study_stats.py, build_runup_by_year.py, build_stock_runup.py and sync_runup_to_dataset.py all
ask excluded(row).
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FLAG = os.path.join(HERE, "_runup_price_excluded.json")


def spec():
    try:
        return json.load(io.open(FLAG, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


KEYS = frozenset(spec().get("rows") or [])


def key(r):
    return f"{str(r.get('ticker') or r.get('t') or '').strip().upper()}|{str(r.get('pdufa_date') or r.get('d') or '')[:10]}"


def excluded(r):
    return key(r) in KEYS
