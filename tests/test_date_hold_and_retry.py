# -*- coding: utf-8 -*-
"""CI guard for the 2026-12-18 hold-not-freeze change to the date checks.

  1. date_check_sig.row_sig changes when a row's date, precision, status, name, quote or source changes,
     and does not change for prices, run-up figures or timestamps (so a held row is exactly what was read).
  2. tests/test_date_checks_current.py holds an aged check only on an unchanged row and still blocks a row
     that changed after its check (its own self-test covers this; it is run here too).
  3. recheck_upcoming_dates.get retries a server error or a dropped connection and never retries a 4xx.
  4. record_date_check and the re-check store `sig` with every new ledger entry.

    python tests/test_date_hold_and_retry.py
"""
import io
import os
import sys
import urllib.error

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))
import date_check_sig  # noqa: E402
import recheck_upcoming_dates as R  # noqa: E402
import record_date_check  # noqa: E402
import test_date_checks_current as G  # noqa: E402


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_urlopen(script):
    calls = []

    def fake(req, timeout=30):
        calls.append(req.full_url)
        step = script[min(len(calls) - 1, len(script) - 1)]
        if isinstance(step, Exception):
            raise step
        return _Resp(step)
    return fake, calls


def retry_checks():
    real = R.urllib.request.urlopen
    out = []
    try:
        e500 = urllib.error.HTTPError("u", 500, "err", {}, None)
        e404 = urllib.error.HTTPError("u", 404, "gone", {}, None)
        fake, calls = _fake_urlopen([e500, urllib.error.URLError("reset"), b"ok"])
        R.urllib.request.urlopen = fake
        out.append((R.get("https://x.invalid/a", 0, waits=(0, 0, 0)) == "ok" and len(calls) == 3,
                    "a 500 and a dropped connection are retried, then the page is read"))
        fake, calls = _fake_urlopen([e404, b"ok"])
        R.urllib.request.urlopen = fake
        try:
            R.get("https://x.invalid/b", 0, waits=(0, 0, 0))
            out.append((False, "a 404 must raise"))
        except urllib.error.HTTPError:
            out.append((len(calls) == 1, "a 404 is not retried"))
        fake, calls = _fake_urlopen([e500])
        R.urllib.request.urlopen = fake
        try:
            R.get("https://x.invalid/c", 0, waits=(0, 0, 0))
            out.append((False, "a server error that never clears must raise"))
        except urllib.error.HTTPError:
            out.append((len(calls) == 4, "a lasting server error raises after three retries"))
    finally:
        R.urllib.request.urlopen = real
    return out


def main():
    row = {"id": "x", "t": "X", "type": "PDUFA", "st": "Upcoming", "d": "2026-12-30", "dp": "day", "name": "N",
           "_d": {"source_quote": "q", "source_url": "https://example.invalid/s"}}
    cases = [(date_check_sig.self_test(), "row_sig tracks what a check verifies, not prices or timestamps"),
             (G.self_test(), "the date guard holds unchanged rows and blocks changed ones"),
             ("sig" in R.ledger_entry({}, "2026-12-18", "s", "n", row), "the re-check stores sig"),
             (R.ledger_entry({}, "2026-12-18", "s", "n", row)["sig"] == date_check_sig.row_sig(row),
              "the re-check's sig is the row's")]
    j = {"checks": {}}
    e = record_date_check.record(j, "no_such_row_id", "CONFIRMED", "https://example.invalid/s")
    cases.append(("sig" not in e, "a row not in the dataset gets no sig (it can never be held)"))
    real = record_date_check.current_sig
    try:
        record_date_check.current_sig = lambda rid, dataset=None: "abc"
        e = record_date_check.record(j, "r", "CONFIRMED", "https://example.invalid/s", checked="2020-01-01")
        cases.append(("sig" not in e, "a back-dated check gets no sig (it read an older version of the row)"))
        e = record_date_check.record(j, "r", "CONFIRMED", "https://example.invalid/s")
        cases.append((e.get("sig") == "abc", "a check dated today gets the row's sig"))
    finally:
        record_date_check.current_sig = real
    cases += retry_checks()
    bad = [why for ok, why in cases if not ok]
    for why in bad:
        print("FAIL:", why)
    if bad:
        return 1
    print(f"OK -- {len(cases)} checks: an aged date check holds only a row unchanged since it was read; "
          "EDGAR server errors are retried, a missing page is not.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
