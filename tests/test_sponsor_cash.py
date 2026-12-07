# -*- coding: utf-8 -*-
"""CI guard: sponsor cash on the open PDUFA event pages is exactly what the SEC filings tag (2026-12-06).

Self-tests build_sponsor_cash.compute() on small company-facts fixtures: a three-month figure is used as reported; a
year-to-date figure is turned into a quarter only by subtracting the previous filing's year-to-date figure from the same
fiscal-year start, and never shown as a quarter itself; an investment figure from another filing or date is not added;
a later filing's comparative never replaces the original; the quarters figure appears only when the quarter used cash.
Then checks every event page: the block is there exactly when the cache holds a showable record for the open event's
sponsor, it is what build_sponsor_cash.py renders from that record, and it uses no runway, risk or trading words.

    python tests/test_sponsor_cash.py      (PLANT=mix lets a year-to-date figure pass as a quarter and must FAIL)
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_sponsor_cash as C  # noqa: E402

BANNED = re.compile(r"runway|burn|\brisk|\bbuy\b|\bsell\b|dilut|bankrupt|going concern|catalyst play", re.I)


def fx(cash=(), sti=(), ocf=()):
    def rows(items):
        out = []
        for it in items:
            r = dict(zip(("end", "val", "accn", "form", "filed", "start"), it))
            if r.get("start") is None:
                r.pop("start", None)
            out.append(r)
        return out
    us = {C.CASH: {"units": {"USD": rows(cash)}}, C.OCF: {"units": {"USD": rows(ocf)}}}
    if sti:
        us["ShortTermInvestments"] = {"units": {"USD": rows(sti)}}
    return {"cik": 123, "entityName": "Fixture Bio", "facts": {"us-gaap": us}}


def self_tests():
    bad = []
    q1, q2, q3 = "0000000001-26-000001", "0000000001-26-000002", "0000000001-26-000003"
    k10 = "0000000001-27-000001"
    # 1. three-month figure reported in the filing: used as is
    r = C.compute(fx(cash=[("2026-03-31", 500, q1, "10-Q", "2026-05-05")],
                     ocf=[("2026-03-31", -50, q1, "10-Q", "2026-05-05", "2026-01-01")]))
    if not r or r.get("ocf", {}).get("how") != "reported" or r["ocf"]["val"] != -50 or r.get("quarters") != 10.0:
        bad.append(f"reported quarter: {r}")
    # 2. Q3 tags only nine months: quarter = 9M - 6M, both filings named; investments from the same filing added
    r = C.compute(fx(cash=[("2026-09-30", 300, q3, "10-Q", "2026-11-05"), ("2026-06-30", 380, q2, "10-Q", "2026-08-05")],
                     sti=[("2026-09-30", 100, q3, "10-Q", "2026-11-05")],
                     ocf=[("2026-09-30", -240, q3, "10-Q", "2026-11-05", "2026-01-01"),
                          ("2026-06-30", -160, q2, "10-Q", "2026-08-05", "2026-01-01"),
                          ("2026-03-31", -70, q1, "10-Q", "2026-05-05", "2026-01-01")]))
    o = (r or {}).get("ocf", {})
    if o.get("how") != "derived" or o.get("val") != -80 or o["ytd"]["accn"] != q3 or o["prior"]["accn"] != q2:
        bad.append(f"derived quarter: {o}")
    if (r or {}).get("sti") != 100 or (r or {}).get("quarters") != 5.0:
        bad.append(f"cash plus same-filing investments / 80: {r}")
    # 3. a year-to-date figure with no earlier filing from the same start is never shown as a quarter
    r = C.compute(fx(cash=[("2026-09-30", 300, q3, "10-Q", "2026-11-05")],
                     ocf=[("2026-09-30", -240, q3, "10-Q", "2026-11-05", "2026-01-01")]))
    if (r or {}).get("ocf") or "quarters" in (r or {}):
        bad.append(f"lone year-to-date shown as a quarter: {r}")
    # 4. investments tagged in another filing are not added
    r = C.compute(fx(cash=[("2026-09-30", 300, q3, "10-Q", "2026-11-05")],
                     sti=[("2026-09-30", 100, k10, "10-K", "2027-02-20")]))
    if (r or {}).get("sti"):
        bad.append(f"investments from another filing added: {r}")
    # 5. a later 10-K repeating the same date as a comparative does not replace the original filing
    r = C.compute(fx(cash=[("2026-09-30", 300, q3, "10-Q", "2026-11-05"), ("2026-09-30", 301, k10, "10-K", "2027-02-20")]))
    if (r or {}).get("filing", {}).get("accn") != q3 or r["cash"] != 300:
        bad.append(f"comparative replaced the original: {r}")
    # 6. a quarter that generated cash gets no quarters figure
    r = C.compute(fx(cash=[("2026-03-31", 500, q1, "10-Q", "2026-05-05")],
                     ocf=[("2026-03-31", 50, q1, "10-Q", "2026-05-05", "2026-01-01")]))
    if "quarters" in (r or {"quarters": 1}):
        bad.append(f"quarters on a cash-generating quarter: {r}")
    # 7. the 10-K quarter is the year less nine months
    r = C.compute(fx(cash=[("2026-12-31", 200, k10, "10-K", "2027-02-20")],
                     ocf=[("2026-12-31", -330, k10, "10-K", "2027-02-20", "2026-01-01"),
                          ("2026-09-30", -240, q3, "10-Q", "2026-11-05", "2026-01-01")]))
    if (r or {}).get("ocf", {}).get("val") != -90:
        bad.append(f"fourth quarter from the 10-K: {r}")
    return bad


def main():
    if os.environ.get("PLANT") == "mix":
        C.QUARTER_DAYS = (80, 400)
    bad = ["self-test: " + b for b in self_tests()]
    want = C.wanted()
    n = 0
    for f in sorted(glob.glob(os.path.join(C.SITE, "pdufa", "*", "index.html"))):
        doc = io.open(f, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(f, C.SITE)
        k = doc.count(C.B)
        if f not in want:
            if k:
                bad.append(f"{rel}: a cash block with no showable SEC record for its open event")
            continue
        if k != 1 or doc.count(C.E) != 1:
            bad.append(f"{rel}: {k} cash block(s), want 1 (python build_sponsor_cash.py)")
            continue
        blk = C.B + doc.split(C.B, 1)[1].split(C.E, 1)[0] + C.E
        if blk != C.block(*want[f]):
            bad.append(f"{rel}: cash block differs from the SEC record (python build_sponsor_cash.py)")
        text = re.sub(r"<[^>]+>", " ", blk)
        if BANNED.search(text):
            bad.append(f"{rel}: cash block uses {BANNED.search(text).group(0)!r}")
        n += 1
    for t, rec in C.load_cache().items():
        o = rec.get("ocf") or {}
        if "quarters" in rec:
            want_q = round((rec["cash"] + rec.get("sti", 0)) / -o.get("val", 1), 1) if o.get("val", 0) < 0 else None
            if want_q != rec["quarters"]:
                bad.append(f"_sponsor_cash.json {t}: quarters {rec['quarters']} is not the arithmetic ({want_q})")
        if o.get("how") == "derived" and o["ytd"]["val"] - o["prior"]["val"] != o["val"]:
            bad.append(f"_sponsor_cash.json {t}: derived quarter is not year-to-date less prior year-to-date")
    if bad:
        print("FAIL:\n  " + "\n  ".join(bad))
        return 1
    print(f"PASS: sponsor cash self-tests; {n} event page(s) show SEC cash exactly as tagged")
    return 0


def test_sponsor_cash():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
