# -*- coding: utf-8 -*-
"""CI guard: run-up study market caps measured from SEC share counts at each row's own eve date (2026-12-24).

Offline self-tests of measure_runup_mcap.measure() on hand-built companyfacts fixtures
(tests/fixtures/sec_companyfacts_amrx_min.json): the count used is the latest one on or before the eve and no more
than 200 days old; Amneal's two classes (Up-C, before 2024) are summed and named; preferred is never summed; several
unlabeled counts for one filing are not summed; a later 10-Q with no cover count, a split ratio fact or a >3x jump
after the count, a 20-F count, an ADR line and a mismatched company name all leave the row WITHOUT a tier; the tier
thresholds are fmp_mcap.tier_label's. Then, if _runup_mcap_measured.json exists, every measured record's tier is
its own mcap's tier and every unmeasured record carries a reason and no tier.

    python tests/test_measure_runup_mcap.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import measure_runup_mcap as M  # noqa: E402
from fmp_mcap import tier_label  # noqa: E402

FX = json.load(open(os.path.join(HERE, "tests", "fixtures", "sec_companyfacts_amrx_min.json"), encoding="utf-8"))
CO = {k: M.extract(v) for k, v in FX.items() if not k.startswith("_")}


M._CH, M._POL, M._HOLD = {}, {}, {}   # the fallback series are fixtures too (set in self_tests)
M._PX = {}   # fixture closes only: measure() reads the saved FMP close for (ticker, eve), never the CSV's eve_price


def row(ticker, eve, price, company):
    if price:
        M._PX.setdefault(ticker, {})[eve] = price
    # the CSV's own (dividend-adjusted) eve_price is deliberately wrong here: it must never be used
    return {"ticker": ticker, "eve_date": eve, "eve_price": "999999", "company": company, "pdufa_date": eve}


def self_tests():
    bad = []

    def expect(label, rec, status, reason="", **want):
        if rec["status"] != status or (reason and rec["reason"] != reason):
            bad.append(f"{label}: got {rec['status']}/{rec['reason']!r}, want {status}/{reason!r}")
            return
        for k, v in want.items():
            if rec.get(k) != v:
                bad.append(f"{label}: {k}={rec.get(k)!r}, want {v!r}")
        if status == "unmeasured" and (rec["tier"] or rec["mcap"]):
            bad.append(f"{label}: unmeasured row carries a tier/mcap")

    amrx = CO["AMRX"]
    name = "Amneal Pharmaceuticals Inc."
    # 1. two classes on the 10-Q cover, Apr 25 2022: Class A + Class B summed, both named, accession kept
    r = M.measure(row("AMRX", "2022-06-01", 5.0, name), amrx, "Amneal Pharmaceuticals, Inc.")
    expect("AMRX 2022 two classes", r, "measured", shares=150807252 + 152116890, shares_asof="2022-04-25",
           classes=["us-gaap:CommonClassAMember", "us-gaap:CommonClassBMember"], form="10-Q",
           accession="0001723128-22-000020", mcap=round((150807252 + 152116890) * 5.0), tier="Small ($300M-$2B)")
    # 2. one class after the Up-C collapse: 307,006,908 as of 2024-02-29
    r = M.measure(row("AMRX", "2024-05-01", 7.0, name), amrx, "Amneal Pharmaceuticals, Inc.")
    expect("AMRX 2024 one class", r, "measured", shares=307006908, shares_asof="2024-02-29", form="10-K",
           tier="Mid ($2B-$10B)")
    # 3. the latest count ON OR BEFORE the eve, never a later one
    r = M.measure(row("AMRX", "2025-10-30", 10.0, name), amrx, "")
    expect("AMRX count after eve not used", r, "unmeasured", "stale count", shares_asof="2024-02-29")
    r = M.measure(row("AMRX", "2025-12-01", 10.0, name), amrx, "")
    expect("AMRX 2025", r, "measured", shares=314362920, shares_asof="2025-10-31", tier="Mid ($2B-$10B)")
    # 4. staleness: 2023-04-30 count is 245 days before 2023-12-31
    r = M.measure(row("AMRX", "2023-12-31", 8.0, name), amrx, "")
    expect("AMRX stale", r, "unmeasured", "stale count")
    r = M.measure(row("AMRX", "2023-11-15", 8.0, name), amrx, "")      # 199 days: still measured
    expect("AMRX 199 days", r, "measured", shares=153337273 + 152116890)
    # 5. no count before the eve
    expect("AMRX before any count", M.measure(row("AMRX", "2021-01-04", 9.0, name), amrx, ""), "unmeasured",
           "no count on or before eve")
    # 6. reverse split 1:10 after the count (jump < 1/3): unmeasured; the post-split count itself is fine
    sp = CO["SPLIT"]
    sname = "Fixture Reverse Split Bio"
    r = M.measure(row("FXRS", "2022-05-01", 3.0, sname), sp, "")
    expect("reverse split after count", r, "unmeasured", "possible split")
    expect("post-split count", M.measure(row("FXRS", "2023-05-01", 30.0, sname), sp, ""), "measured",
           shares=10500000, mcap=315000000, tier="Small ($300M-$2B)")
    expect("pre-jump count 2021 also flagged", M.measure(row("FXRS", "2021-04-01", 3.0, sname), sp, ""),
           "unmeasured", "possible split")
    # 7. a split ratio fact dated after the count (a 2x split, no 3x jump)
    rt = CO["RATIO"]
    expect("split ratio fact", M.measure(row("FXFS", "2024-04-01", 20.0, "Fixture Forward Split Bio"), rt, ""),
           "unmeasured", "possible split")
    expect("after split ratio fact", M.measure(row("FXFS", "2024-09-01", 20.0, "Fixture Forward Split Bio"), rt, ""),
           "measured", shares=100000000)
    # 8. foreign: a 20-F count; an ADR line; an OTC Y/F ticker
    fo = CO["FOREIGN"]
    expect("20-F count", M.measure(row("FXFN", "2024-02-01", 10.0, "Fixture Foreign Biologics"), fo, ""),
           "unmeasured", "foreign filer / ADR")
    expect("ADR line", M.measure(row("ARGX", "2024-02-01", 10.0, "argenx SE"), fo, ""), "unmeasured",
           "foreign filer / ADR")
    expect("OTC ADR", M.measure(row("RHHBY", "2024-02-01", 10.0, "Roche"), None, ""), "unmeasured",
           "foreign filer / ADR")
    # 9. no CIK / name mismatch (a reused ticker)
    expect("no CIK", M.measure(row("ZZZZ", "2024-02-01", 1.0, "Nobody Inc."), None, ""), "unmeasured", "no CIK")
    expect("name mismatch", M.measure(row("AMRX", "2024-05-01", 7.0, "Totally Other Bio"), amrx,
                                      "Amneal Pharmaceuticals, Inc."), "unmeasured", "ticker/CIK name mismatch")
    # 10. unlabeled several counts for one filing: not summed; preferred class never summed
    two = {"shares": [{"end": "2024-01-31", "val": 100, "accn": "x-1", "form": "10-K", "filed": "2024-02-10"},
                      {"end": "2024-01-31", "val": 40, "accn": "x-1", "form": "10-K", "filed": "2024-02-10"}],
           "splits": [], "filings": [["x-1", "10-K", "2024-02-10"]], "name": "Two Count Bio"}
    expect("unlabeled two counts", M.measure(row("TWOC", "2024-03-01", 1.0, "Two Count Bio"), two, ""),
           "unmeasured", "unlabeled multiple counts")
    pref = {"shares": [{"end": "2024-01-31", "val": 1000000, "accn": "p-1", "form": "10-K", "filed": "2024-02-10",
                        "cls": "us-gaap:CommonStockMember"},
                       {"end": "2024-01-31", "val": 500000, "accn": "p-1", "form": "10-K", "filed": "2024-02-10",
                        "cls": "us-gaap:SeriesAPreferredStockMember"}],
            "splits": [], "filings": [["p-1", "10-K", "2024-02-10"]], "name": "Pref Bio"}
    expect("preferred not summed", M.measure(row("PREF", "2024-03-01", 2.0, "Pref Bio"), pref, ""), "measured",
           shares=1000000, classes=["us-gaap:CommonStockMember"])
    # 11. a later 10-Q filed before the eve with no cover count (moved to per-class tagging): unmeasured
    gap = {"shares": [{"end": "2022-02-20", "val": 5000000, "accn": "g-1", "form": "10-K", "filed": "2022-03-01"}],
           "splits": [], "filings": [["g-1", "10-K", "2022-03-01"], ["g-2", "10-Q", "2022-05-10"]], "name": "Gap Bio"}
    expect("later filing has no count", M.measure(row("GAPB", "2022-06-01", 2.0, "Gap Bio"), gap, ""),
           "unmeasured", "later filing has no count")
    expect("before that filing", M.measure(row("GAPB", "2022-05-01", 2.0, "Gap Bio"), gap, ""), "measured",
           shares=5000000)
    # 12a. 2026-12-24: the price is the saved split-adjusted close, named per record; no saved close -> unmeasured
    r = M.measure(row("AMRX", "2024-05-01", 7.0, name), amrx, "Amneal Pharmaceuticals, Inc.")
    if r.get("eve_price") != 7.0 or r.get("price_source") != M.PRICE_SOURCE:
        bad.append(f"price source: eve_price={r.get('eve_price')!r} source={r.get('price_source')!r}")
    expect("no saved close", M.measure(row("AMRX", "2024-05-02", 0, name), amrx, ""), "unmeasured",
           "no as-traded close on file")
    # 12c. 2026-12-24: fallback order px_fmp -> chart cache -> Polygon, source named; a held ticker's FMP closes
    # before its hold date are skipped (Polygon still counts)
    M._CH = {"AMRX": {"2024-05-03": 7.5}, "HELD": {"2024-05-03": 9.0}}
    M._POL = {"AMRX": [["2024-05-06", 7.75]], "HELD": [["2024-05-06", 8.0]]}
    M._HOLD = {"HELD": {"before": "2025-01-01"}}
    for (tk, day), want in {("AMRX", "2024-05-03"): (7.5, M.PRICE_SOURCE_CHART),
                            ("AMRX", "2024-05-06"): (7.75, M.PRICE_SOURCE_POLYGON),
                            ("HELD", "2024-05-03"): (None, None),
                            ("HELD", "2024-05-06"): (8.0, M.PRICE_SOURCE_POLYGON)}.items():
        if M.saved_close_src(tk, day) != want:
            bad.append(f"fallback {tk} {day}: {M.saved_close_src(tk, day)!r}, want {want!r}")
    M._CH, M._POL, M._HOLD = {}, {}, {}
    # 12b. a 2-for-1 change in the counts after the eve (below the 3x JUMP) is a possible split with saved closes
    two_for_one = {"name": "Fixture Twofer Bio", "splits": [], "filings": [],
                   "shares": [{"end": "2024-01-31", "val": 10_000_000, "accn": "a1", "form": "10-K", "filed": "2024-02-20"},
                              {"end": "2024-07-31", "val": 20_100_000, "accn": "a2", "form": "10-Q", "filed": "2024-08-08"}]}
    expect("2-for-1 after the eve", M.measure(row("TWOF", "2024-03-01", 5.0, "Fixture Twofer Bio"), two_for_one, ""),
           "unmeasured", "possible split")
    # 12. tier thresholds (one owner: fmp_mcap.tier_label)
    for m, t in ((49_999_999, "Nano (<$50M)"), (50e6, "Micro ($50M-$300M)"), (300e6, "Small ($300M-$2B)"),
                 (2e9, "Mid ($2B-$10B)"), (10e9, "Large (>$10B)")):
        if tier_label(m) != t:
            bad.append(f"tier_label({m}) = {tier_label(m)!r}, want {t!r}")
    # 13. extract keeps the cover facts' accession/form, the class label and the filing list, and nothing else
    if [e.get("cls") for e in amrx["shares"]][:2] != ["us-gaap:CommonClassAMember", "us-gaap:CommonClassBMember"]:
        bad.append("extract lost the class labels")
    if len(amrx["filings"]) != 4 or any(f[1] not in ("10-Q", "10-K") for f in amrx["filings"]):
        bad.append(f"extract filing list: {amrx['filings']}")
    if not CO["RATIO"]["splits"] or CO["AMRX"]["splits"]:
        bad.append("extract split facts wrong")
    return bad


def record_checks():
    bad = []
    p = M.OUTF
    if not os.path.exists(p):
        return bad, 0
    recs = json.load(open(p, encoding="utf-8"))
    for k, r in recs.items():
        if r["status"] == "measured":
            if not r.get("mcap") or r.get("tier") != tier_label(r["mcap"]) or not r.get("shares_asof"):
                bad.append(f"{k}: measured record inconsistent")
            elif r["shares_asof"] > r["eve_date"]:
                bad.append(f"{k}: share count dated after the eve")
            elif not r.get("price_source"):
                bad.append(f"{k}: measured record names no price source")
        elif not r.get("reason") or r.get("tier"):
            bad.append(f"{k}: unmeasured record without a reason or with a tier")
    return bad, len(recs)


def fetch_limits():
    """A slow or failing SEC cannot hold up the rebuild: reads stop at the time budget or after 5 failures in a row,
    and nothing already cached is lost. No network: _get is replaced and sleep is a no-op."""
    import datetime as dt
    bad = []
    rows = [row(f"T{i}", "2026-01-02", "10", "X") for i in range(12)]
    cikmap = {f"T{i}": (1000 + i, "X") for i in range(12)}
    real_get, real_sleep = M._get, M.time.sleep
    calls = []
    try:
        M.time.sleep = lambda s: None

        def boom(url):
            calls.append(url)
            raise TimeoutError("slow")
        M._get = boom
        cache = {"1000": {"fetched": "2020-01-01", "shares": [], "splits": [], "filings": [], "name": "kept"}}
        out = M.fetch(rows, cikmap, cache, dt.date(2026, 12, 24), budget=240.0)
        if len(calls) != 5:
            bad.append(f"fetch did not stop after 5 failures in a row ({len(calls)} reads)")
        if out.get("1000", {}).get("name") != "kept":
            bad.append("a failed read dropped the cached entry")
        calls.clear()
        M._get = lambda url: (calls.append(url), {"facts": {}})[1]
        M.fetch(rows, cikmap, {}, dt.date(2026, 12, 24), budget=-1.0)
        if calls:
            bad.append(f"fetch read {len(calls)} companies past its time budget")
    finally:
        M._get, M.time.sleep = real_get, real_sleep
    return bad


def main():
    bad = self_tests() + fetch_limits()
    more, n = record_checks()
    bad += more
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print(f"PASS: SEC market-cap self-tests; {n} record(s) in _runup_mcap_measured.json consistent")
    return 0


def test_measure_runup_mcap():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
