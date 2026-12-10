"""How much FMP data this process read, printed once at exit (2026-12-09).

FMP's plan caps data at 150 GB per rolling 30 days. On Dec 9, 2026 the cap was reached and every FMP call (prices,
press releases) came back "Bandwidth Limit Reach", so the daily price step froze at the last close. Each script that
reads FMP calls add(len(body)) after a read; this prints one line per step, e.g.
    fmp-meter resolve_past_readouts.py: 312.4 MB in 640 call(s)
so the rebuild log shows which step spends the allowance. It never fails a step. Guard: tests/test_fmp_meter.py.
"""
import atexit
import os
import sys

_N = {"calls": 0, "bytes": 0}


def add(nbytes):
    try:
        _N["calls"] += 1
        _N["bytes"] += int(nbytes or 0)
    except Exception:  # noqa: BLE001
        pass


def summary():
    return f"{_N['bytes'] / 1e6:.1f} MB in {_N['calls']} call(s)"


def _report():
    if _N["calls"]:
        print(f"fmp-meter {os.path.basename(sys.argv[0] or '?')}: {summary()}")


atexit.register(_report)
