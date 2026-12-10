"""2026-12-09: FMP's 150 GB / 30-day data cap was reached and prices stopped updating. Guards for the meter and
for the two throttles that cut repeat reads (resolve_past_readouts lead pass once per Eastern day; earnings re-reads
of a ticker already read today look back only a few days)."""
import datetime as dt
import pytest  # noqa: F401  (run_ci_guards runs this file under pytest)
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def test_meter_counts_and_reports():
    code = "import fmp_meter; fmp_meter.add(1500000); fmp_meter.add(500000); print('x', fmp_meter.summary())"
    out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True).stdout
    assert "x 2.0 MB in 2 call(s)" in out
    assert "fmp-meter" in out          # the exit line


def test_meter_silent_without_calls():
    out = subprocess.run([sys.executable, "-c", "import fmp_meter"], cwd=HERE, capture_output=True, text=True).stdout
    assert "fmp-meter" not in out


def test_every_fmp_reader_meters():
    for f in ("price_source.py", "fetch_earnings_dates.py", "watch_fmp_press.py", "resolve_past_readouts.py",
              "check_pdufa_decided.py"):
        src = io.open(os.path.join(HERE, f), encoding="utf-8").read()
        assert "import fmp_meter" in src and "fmp_meter.add(" in src, f


def test_lead_pass_once_per_day(tmp_path, monkeypatch):
    import resolve_past_readouts as rpr
    p = tmp_path / "leads.json"
    monkeypatch.setattr(rpr, "EARLY_LEADS", str(p))
    today = dt.date(2026, 12, 10)
    assert rpr.early_leads_ran_today(today) is False                       # no file: run
    p.write_text(json.dumps({"checked": "2026-12-09", "leads": []}))
    assert rpr.early_leads_ran_today(today) is False                       # yesterday: run
    p.write_text(json.dumps({"checked": "2026-12-10", "leads": []}))
    assert rpr.early_leads_ran_today(today) is True                        # already today: skip
    p.write_text("{not json")
    assert rpr.early_leads_ran_today(today) is False                       # unreadable: run


def test_earnings_recent_lookback_only_for_same_day_reread():
    src = io.open(os.path.join(HERE, "fetch_earnings_dates.py"), encoding="utf-8").read()
    assert "RECENT_DAYS = 3" in src
    assert 'days = a.days if (ent.get("read") != today.isoformat() or a.days < RECENT_DAYS) else RECENT_DAYS' in src
    assert "frm = FROM if full else (today - dt.timedelta(days=days)).isoformat()" in src
