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



def _breaker(monkeypatch):
    import price_source as ps
    clock = {"t": 1000.0}
    monkeypatch.setattr(ps.time, "sleep", lambda s: clock.__setitem__("t", clock["t"] + s))
    monkeypatch.setattr(ps.time, "monotonic", lambda: clock["t"])
    monkeypatch.setattr(ps, "_fmp_down", {"streak": 0, "since": 0.0, "tripped": False})
    return ps, clock


class _Resp:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return b"[]"


def _seq_urlopen(ps, monkeypatch, outcomes, hits):
    """outcomes: iterator of 429 / 500 / 'timeout' / 'ok' per network call."""
    import urllib.error

    def fake(req, timeout=30):
        hits["n"] += 1
        o = next(outcomes)
        if o == "ok":
            return _Resp()
        if o == "timeout":
            raise TimeoutError("t")
        raise urllib.error.HTTPError(req.full_url, o, "x", {}, None)
    monkeypatch.setattr(ps.urllib.request, "urlopen", fake)


URL = "https://financialmodelingprep.com/stable/quote?symbol=X&apikey=k"


def test_fmp_breaker_trips_on_a_refusal_that_outlasts_a_minute(monkeypatch):
    import itertools
    ps, clock = _breaker(monkeypatch)
    hits = {"n": 0}
    _seq_urlopen(ps, monkeypatch, itertools.repeat(429), hits)
    for _ in range(ps.FMP_TRIP - 1):
        assert ps._get(URL) is None
    assert not ps.fmp_tripped()                       # FMP_TRIP-1 calls: not yet
    while not ps.fmp_tripped():                       # each call ~7s of backoff; trips after >= 65s
        assert ps._get(URL) is None
    assert clock["t"] - 1000.0 >= ps.FMP_TRIP_SECS
    before = hits["n"]
    assert ps._get(URL) is None and hits["n"] == before   # no more network calls


def test_fmp_breaker_ignores_a_per_minute_burst(monkeypatch):
    import itertools
    ps, clock = _breaker(monkeypatch)
    hits = {"n": 0}
    _seq_urlopen(ps, monkeypatch, itertools.repeat(429), hits)
    for _ in range(5):                                # five refused calls inside one burst (no time passes)
        monkeypatch.setattr(ps.time, "sleep", lambda s: None)
        assert ps._get(URL) is None
    assert not ps.fmp_tripped()


def test_fmp_breaker_resets_and_only_counts_final_429(monkeypatch):
    ps, clock = _breaker(monkeypatch)
    hits = {"n": 0}
    out = iter([429, 429, 429, 429,          # call 1: final 429 -> streak 1
                "ok",                        # call 2: success -> reset
                429, 429, 429, 500,          # call 3: final 500 -> not counted
                429, 429, 429, "timeout",    # call 4: final timeout -> not counted
                429, "ok"])                  # call 5: 429 clears on retry -> reset
    _seq_urlopen(ps, monkeypatch, out, hits)
    assert ps._get(URL) is None and ps._fmp_down["streak"] == 1
    assert ps._get(URL) == [] and ps._fmp_down["streak"] == 0
    assert ps._get(URL) is None and ps._fmp_down["streak"] == 0
    assert ps._get(URL) is None and ps._fmp_down["streak"] == 0
    assert ps._get(URL) == [] and ps._fmp_down["streak"] == 0
    assert not ps.fmp_tripped()


def test_t120_never_marks_short_from_a_failed_fetch():
    src = open(os.path.join(HERE, "add_t120_baseline.py"), encoding="utf-8").read()
    assert "if b:\n                cache[k] = b" in src
    assert "if cache.get(k):\n                short.add(k)" in src
