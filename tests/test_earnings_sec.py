# -*- coding: utf-8 -*-
"""CI guard: results dates from the companies' own Form 8-K (Item 2.02) stand in only where the newswire feed carried
no results release, and only for what the filing itself says.

  * parse checks on 8-K Item 2.02 wording as filers print it: the quarter named by its last day, three-months-ended,
    quarter and year, fiscal quarters (no key: the year is the company's own), a preliminary January update (never
    results), an Item 2.02 that names no results; EDGAR acceptance times read as printed (Eastern)
  * builder checks on constructed caches: a newswire release beats the 8-K for the same period whatever the order;
    an 8-K makes a passed announced day reported; a ticker with only 8-K rows gets a page; 8-K rows never enter the
    cross-company quarter statistics; a failed time self-check drops every 8-K row; a non-results, preliminary or
    non-EDGAR row is never used
  * against _earnings_sec.json when present: every stored filing is an 8-K with Item 2.02 or a 6-K, with an EDGAR link
  * 6-K (foreign private issuers, 2026-11-29): the EX-99.1 is found by the index's own Type column; a 6-K stands in
    only through that exhibit's results headline, is marked 6-K, and never enters the 8-K time self-check

PLANT=1 loosens the builder's time check until a five-hour shift (a time-zone error) passes; the guard must fail.
"""
import io
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build_earnings_pages as B  # noqa: E402
import fetch_earnings_sec as S  # noqa: E402

PARSE = [
    # (Item 2.02 text, accepted, status, key)
    ("On October 28, 2026, Biogen Inc. issued a press release announcing its financial results for the third quarter "
     "ended September 30, 2026. A copy of the press release is furnished as Exhibit 99.1.", "2026-10-28 06:07",
     "results", "2026Q3"),
    ("On November 5, 2026, the Company announced its financial results for the quarter ended September 30, 2026 and "
     "provided a business update.", "2026-11-05 16:01", "results", "2026Q3"),
    ("On February 26, 2026, AbCellera Biologics Inc. issued a press release reporting its financial results for the "
     "fourth quarter and full year ended December 31, 2025.", "2026-02-26 16:03", "results", "2025Q4+FY"),
    ("On March 3, 2026, the Registrant reported its results of operations for the three months and year ended "
     "December 31, 2025.", "2026-03-03 07:00", "results", "2025Q4+FY"),
    ("On August 7, 2025, the Company issued a press release announcing financial results for the three months ended "
     "June 30, 2025.", "2025-08-07 16:05", "results", "2025Q2"),
    ("On November 12, 2026, the Company announced its financial results for the year ended December 31, 2025 and the "
     "six months ended June 30, 2026.", "2026-11-12 08:00", "no_period", None),
    ("On November 19, 2026, the Company issued a press release announcing that its previously reported financial "
     "results for the third quarter ended September 30, 2026 contained an error.", "2026-11-19 08:00", "not_results",
     None),
    ("On November 12, 2026, the Company filed its Quarterly Report on Form 10-Q, which reported financial results for "
     "the third quarter ended September 30, 2026.", "2026-11-12 16:30", "not_results", None),
    ("On November 18, 2026, the Company issued a press release announcing revised financial results for the third "
     "quarter ended September 30, 2026.", "2026-11-18 08:00", "not_results", None),
    ("On August 25, 2026, the Company issued a press release announcing its financial results for the fiscal year "
     "ended June 30, 2026.", "2026-08-25 16:05", "no_period", None),
    ("On November 5, 2026, the Company issued a press release announcing its financial results for the third quarter "
     "ended September 30, 2026. The press release contains forward-looking statements that are subject to risks, and "
     "actual results may differ.", "2026-11-05 16:05", "results", "2026Q3"),
    # red team, 2026-11-27: wording that only mentions results, or results of another time, is never results
    ("On October 20, 2026, the Company issued a press release announcing that it will release financial results for "
     "the third quarter ended September 30, 2026 after the market close on November 12, 2026.", "2026-10-20 08:00",
     "not_results", None),
    ("On October 22, 2026, the Company issued a press release announcing the date of its third quarter 2026 financial "
     "results conference call.", "2026-10-22 08:00", "not_results", None),
    ("On January 12, 2026, the Company announced certain unaudited financial results for the fourth quarter and full "
     "year ended December 31, 2025.", "2026-01-12 07:00", "preliminary", "2025Q4+FY"),
    ("In connection with the proposed public offering, the Company is disclosing certain financial results for the "
     "quarter ended September 30, 2026.", "2026-10-25 07:00", "not_results", None),
    ("On September 8, 2026, the Company posted an updated corporate presentation, which includes financial results "
     "for the quarter ended June 30, 2026.", "2026-09-08 08:00", "not_results", None),
    ("On November 10, 2026, the Company announced financial results for the quarter ended December 31, 2026.",
     "2026-11-10 16:05", "no_period", None),
    ("On November 10, 2026, the Company announced its financial results for the third quarter ended September 30, "
     "2025.", "2026-11-10 16:05", "no_period", None),
    ("On August 12, 2026, the Company issued a press release announcing its financial results for the quarter and "
     "year ended June 30, 2026.", "2026-08-12 16:05", "no_period", None),
    ("On November 5, 2026, the Company issued a press release announcing its financial results for the three months "
     "ended September 30, 2026 compared with the three months ended September 30, 2025. The information in this Item "
     "2.02 shall not be deemed filed or otherwise subject to the liabilities of that section.", "2026-11-05 16:05",
     "results", "2026Q3"),
    ("On February 4, 2026, the Company issued a press release announcing its financial results for its first quarter "
     "of fiscal 2026 ended December 31, 2025.", "2026-02-04 16:10", "no_period", None),   # fiscal: never from an 8-K
    ("On November 3, 2026, Roivant Sciences Ltd. issued a press release announcing its financial results for the "
     "second fiscal quarter ended September 30, 2026.", "2026-11-03 07:30", "no_period", None),
    # a fiscal quarter whose ordinal matches the calendar quarter ending that day is that quarter (Incyte, 8-Ks
    # 0000879169-24-000074 and -000042); a fiscal year off the calendar still gives no key (Replimune, March year end)
    ("On April 30, 2024, Incyte Corporation issued a press release announcing its financial results for the first "
     "fiscal quarter ended March 31, 2024.", "2024-04-30 07:10", "results", "2024Q1"),
    ("On February 13, 2024, Incyte Corporation issued a press release announcing its financial results for the fourth "
     "fiscal quarter and year ended December 31, 2023.", "2024-02-13 07:03", "results", "2023Q4+FY"),
    ("On August 8, 2024, Replimune Group, Inc. issued a press release announcing its financial results for the first "
     "fiscal quarter ended June 30, 2024.", "2024-08-08 08:00", "no_period", None),
    ("On May 16, 2024, the Company issued a press release announcing its financial results for the fourth quarter and "
     "fiscal year ended March 31, 2024.", "2024-05-16 08:08", "no_period", None),
    ("On August 16, 2024, the Company issued a press release announcing its financial results for the fiscal "
     "fourth quarter ended June 30, 2024.", "2024-08-16 08:08", "no_period", None),
    ("On February 20, 2025, Glaukos Corporation issued a press release announcing its financial results for the "
     "fourth quarter and fiscal year ended December 31, 2024.", "2025-02-20 16:10", "results", "2024Q4+FY"),
    ("On February 20, 2025, the Company issued a press release announcing its financial results for the quarter and "
     "fiscal year ended December 31, 2024.", "2025-02-20 16:10", "no_period", None),
    # 'fiscal' before the ordinal or with none, and a fiscal-year label elsewhere in the sentence (a March year end)
    ("On May 1, 2025, the Company issued a press release announcing its financial results for the fiscal quarter "
     "ended March 31, 2025.", "2025-05-01 08:00", "no_period", None),
    ("On May 1, 2025, the Company issued a press release announcing its financial results for the third quarter of "
     "fiscal 2025, the quarter ended March 31, 2025.", "2025-05-01 08:00", "no_period", None),
    ("On May 1, 2025, the Company issued a press release announcing its financial results for its fiscal first "
     "quarter ended March 31, 2025.", "2025-05-01 08:00", "results", "2025Q1"),
    ("On January 12, 2026, the Company announced certain preliminary unaudited financial information for the fourth "
     "quarter and full year ended December 31, 2025, including net product revenue.", "2026-01-12 07:00",
     "preliminary", "2025Q4+FY"),
    ("The Company expects to report cash, cash equivalents and marketable securities of approximately $400 million "
     "as of December 31, 2025.", "2026-01-09 08:00", "preliminary", None),
    # Johnson & Johnson says 'sales and earnings' (8-K 0000200406-24-000071); a notice of the date is still not results
    ("On July 17, 2024, Johnson & Johnson issued the attached press release (Exhibit 99.1) announcing its sales and "
     "earnings for the second quarter ended June 30, 2024.", "2024-07-17 08:14", "results", "2024Q2"),
    ("On July 10, 2024, Johnson & Johnson announced that it will report its sales and earnings for the second quarter "
     "ended June 30, 2024 on July 17, 2024.", "2024-07-10 08:00", "not_results", None),
    # estimates, pre-announcements, postponements, timing notices and someone else's figures are not results
    # (red team of #508, 2026-12-04)
    ("On July 17, 2024, the Company announced that sales and earnings for the second quarter ended June 30, 2024 are "
     "expected to be lower than consensus.", "2024-07-17 08:00", "preliminary", "2024Q2"),
    ("On January 13, 2025, the Company announced its expected financial results for the fourth quarter ended December "
     "31, 2024.", "2025-01-13 07:00", "preliminary", "2024Q4"),
    ("On July 17, 2024, the Company announced it would discuss its sales and earnings for the second quarter ended "
     "June 30, 2024 on a call.", "2024-07-17 08:00", "not_results", None),
    ("On July 10, 2024, the Company announced it postponed the release of its financial results for the second "
     "quarter ended June 30, 2024.", "2024-07-10 08:00", "not_results", None),
    ("On July 17, 2024, the Company announced that its financial results for the second quarter ended June 30, 2024 "
     "should no longer be relied upon.", "2024-07-17 08:00", "not_results", None),
    ("On July 17, 2024, the Company's partner Acme Corp. reported its financial results for the second quarter ended "
     "June 30, 2024.", "2024-07-17 08:00", "not_results", None),
    ("On May 1, 2026, the Company made available an investor presentation, which includes its cash position. The "
     "presentation is furnished as Exhibit 99.1.", "2026-05-01 08:00", "not_results", None),
]

BODY = ("UNITED STATES SECURITIES AND EXCHANGE COMMISSION FORM 8-K ... Item 2.02 Results of Operations and Financial "
        "Condition. On October 28, 2026, Biogen Inc. issued a press release announcing its financial results for the "
        "third quarter ended September 30, 2026. The information in this Item 2.02 is furnished. Item 9.01 Financial "
        "Statements and Exhibits. (d) Exhibits 99.1 Press release.")


def parse_checks():
    f = []
    for text, acc, st, k in PARSE:
        got = S.classify(text, acc)
        if (got[0], got[2]) != (st, k):
            f.append(f"parse {text[:70]!r}: got {got[0]} {got[2]}, want {st} {k}")
    cache = {"rules_8k": 0, "tickers": {"X": {"filings": {
        "a": {"form": "8-K", "status": "no_period", "period": "first fiscal quarter ended March 31, 2024", "where": "8-K"},
        "b": {"form": "8-K", "status": "results", "period_key": "2024Q2"},
        "c": {"form": "6-K", "status": "no_period"}, "d": {"form": "8-K", "status": "not_results"},
        "e": {"form": "8-K", "status": "covered"}, "g": {"form": "8-K", "status": "preliminary"}}}}}
    S.reopen_8k(cache)
    fl = cache["tickers"]["X"]["filings"]
    if fl["a"].get("status") != "no_period" or not fl["a"].get("reread") or fl["b"].get("reread") or \
            fl["b"].get("status") != "results" or fl["c"].get("reread") or not fl["d"].get("reread") or \
            fl["e"].get("reread") or fl["g"].get("reread") or \
            fl["c"].get("status") != "no_period" or fl["d"].get("status") != "not_results" or \
            cache.get("rules_8k") != S.RULES_8K:
        f.append(f"reopen_8k: only 8-Ks read with no period or as not results are marked, keeping their status: {fl}")
    fl["a"].pop("reread")
    fl["d"].pop("reread")
    S.reopen_8k(cache)
    if fl["a"].get("reread") or fl["d"].get("reread"):
        f.append("reopen_8k marked again under the same RULES_8K")
    # Eli Lilly's Q1 2024 layout: the paragraph opens with 'this Item 2.02' and refers to it again before the results
    lly = ("FORM 8-K ... Item 2.02: Results of Operations and Financial Condition The information in this Item 2.02, "
           "including Exhibit 99.1 attached hereto, is being furnished and shall not be deemed \"filed\" for purposes of "
           "Section 18 of the Securities Exchange Act of 1934, as amended, or otherwise subject to the liabilities of that "
           "section. Attached hereto as Exhibit 99.1 and incorporated by reference into this Item 2.02 is a copy of the "
           "press release dated April 30, 2024, announcing the financial results of Eli Lilly and Company for the quarter "
           "ended March 31, 2024. Item 9.01. Financial Statements and Exhibits (d) Exhibits 99.1 Press release")
    seg = S.item_202(lly)
    got = S.classify(seg, "2024-04-30 06:45")
    if got[0] != "results" or got[2] != "2024Q1" or "Item 9.01" in seg or "Exhibits 99.1" in seg:
        f.append(f"a self-referencing Item 2.02 paragraph was cut short or misread: {got} {seg[:80]!r}")
    for disc in ("The information in this Item 2.02, including the unaudited financial information in Exhibit 99.1, shall "
                 "not be deemed \"filed\" for purposes of Section 18 of the Exchange Act.",
                 "The information in this Item 2.02 includes selected financial information and shall not be deemed "
                 "\"filed\" for purposes of Section 18 of the Exchange Act.",
                 "The cash and revenue figures furnished in this Item 2.02 are not subject to Section 18 of the Exchange Act."):
        for order in (0, 1):
            res = ("On July 17, 2024, the Company issued a press release announcing its financial results for the second "
                   "quarter ended June 30, 2024.")
            body = "Item 2.02 Results of Operations and Financial Condition. " + \
                (f"{disc} {res}" if order else f"{res} {disc}") + " Item 9.01 Financial Statements and Exhibits."
            got = S.classify(S.item_202(body), "2024-07-17 06:45")
            if (got[0], got[2]) != ("results", "2024Q2"):
                f.append(f"the furnishing disclaimer turned results into {got[0]}: {disc[:60]!r} order {order}")
    pre = ("Item 2.02 Results of Operations and Financial Condition. On January 8, 2025, the Company announced certain "
           "preliminary unaudited cash figures as of December 31, 2024, which shall not be deemed filed under Section 18. "
           "Item 7.01 Regulation FD Disclosure.")
    if S.classify(S.item_202(pre), "2025-01-08 07:00")[0] != "preliminary":
        f.append("a preliminary update inside the furnishing sentence was not read as preliminary")
    ref = S.item_202("Item 2.02 Results of Operations and Financial Condition. The company furnished its results under "
                     "Item 7.01 as well. Item 7.01 Regulation FD Disclosure. Slides.")
    if "Slides" in ref or "as well" not in ref:
        f.append(f"a cross-reference to Item 7.01 or the Item 7.01 heading was misread: {ref!r}")
    seg = S.item_202(S.text_of(f"<html><body><p>{BODY}</p></body></html>"))
    if "third quarter ended September 30, 2026" not in seg or "Exhibits 99.1" in seg:
        f.append(f"item_202 did not cut the Item 2.02 paragraph: {seg[:120]!r}")
    # EDGAR's acceptanceDateTime is UTC: 4 hours ahead of Eastern in summer (EDT), 5 in winter (EST)
    for raw, want in (("2026-10-28T10:07:33.000Z", "2026-10-28 06:07"), ("2026-10-28T20:05:00.000Z", "2026-10-28 16:05"),
                      ("2026-01-15T21:05:00.000Z", "2026-01-15 16:05"), ("2026-11-02T01:30:00.000Z", "2026-11-01 20:30")):
        if S.accepted_et(raw) != want:
            f.append(f"acceptance time {raw} read as {S.accepted_et(raw)!r}, want {want} Eastern")
    if S.accepted_et("garbage"):
        f.append("a bad acceptance time gave a value")
    if not S.covered("2026-10-29 07:00", [("2026-10-28 16:05", "2026Q3")]) or \
            S.covered("2026-10-31 07:00", [("2026-10-28 16:05", "2026Q3")]):
        f.append("covered(): a newswire release within a day is the test")
    return f


def R(kind, pub, k, **kw):
    r = {"kind": kind, "published_et": pub, "period_key": k, "period": k, "url": "https://example.com/" + pub,
         "title": "t", "site": "businesswire.com"}
    r.update(kw)
    return r


def F(acc, st, k, a="2026-10-28 06:07"):
    return {acc: {"form": "8-K", "items": "2.02,9.01", "accepted_et": a, "filing_date": a[:10], "status": st,
                  "period": k, "period_key": k, "url": f"https://www.sec.gov/Archives/edgar/data/1/{acc}-index.htm"}}


def build_checks(plant=False):
    f = []
    if plant:
        B.SEC_CHECK_MAX = 400           # the planted fault: a check loose enough to pass a five-hour shift
    wire = {"tickers": {
        "AAA": {"name": "Alpha Inc.", "releases": [
            R("schedule", "2026-10-10 08:00", "2026Q3", report_date="2026-10-28"),
            R("results", "2026-10-28 16:05", "2026Q3"),
            R("results", "2026-07-29 16:05", "2026Q2")]},
        "BBB": {"name": "Beta Inc.", "releases": [
            R("schedule", "2026-10-15 08:00", "2026Q3", report_date="2026-11-04"),
            R("schedule", "2026-11-10 08:00", "2026Q4", report_date="2027-02-20")]},
        "CCC": {"name": "Gamma Inc.", "releases": []},
        "DDD": {"name": "Delta Inc.", "releases": []},
        "EEE": {"name": "Epsilon Inc.", "releases": [
            R("schedule", "2026-10-20 08:00", "2026Q3", report_date="2026-11-05")]},
        "FYC": {"name": "Fiscal Co.", "releases": [
            R("results", "2026-08-20 16:05", "FY2026Q4"), R("results", "2025-08-21 16:05", "FY2025Q4")]},
    }}
    good = {"n": 40, "median_min": 7.0, "dated": 200, "dated_bad": 0}
    sec = {"check": good, "tickers": {
        # filed 30 minutes AFTER the newswire release: the release is the record, and the 8-K is not used at all
        "AAA": {"filings": {**F("0000000001-26-000001", "results", "2026Q3", "2026-10-28 16:35"),
                            # two days from any release, for a period the newswire also has: kept, but the release wins
                            **F("0000000001-26-000002", "results", "2026Q2", "2026-07-31 08:00")}},
        "BBB": {"filings": {**F("0000000002-26-000001", "results", "2026Q3", "2026-11-04 16:10"),
                            **F("0000000002-26-000002", "preliminary", "2026Q2", "2026-07-08 07:00"),
                            # before the announced day of February 20: never used
                            **F("0000000002-26-000003", "results", "2026Q4", "2027-02-10 07:00")}},
        # two weeks after the announced day (a correction, not the release): never used, and not in the CSV
        "EEE": {"filings": F("0000000006-26-000001", "results", "2026Q3", "2026-11-19 08:00")},
        "CCC": {"filings": {**F("0000000003-26-000001", "results", "2026Q3", "2026-11-05 07:00"),
                            **F("0000000003-26-000002", "results", "2026Q2", "2026-08-06 07:00"),
                            **F("0000000003-26-000003", "no_period", None, "2026-05-07 07:00"),
                            **F("0000000003-26-000005", "results", "2025Q3", "2026-11-12 07:00"),   # stale period
                            "0000000003-26-000004": dict(F("x", "results", "2026Q1", "2026-05-01 07:00")["x"],
                                                         url="https://example.com/fake-8k")}},
        # two 8-Ks claim one period: neither is used
        "DDD": {"filings": {**F("0000000004-26-000001", "results", "2025Q4", "2026-01-12 07:00"),
                            **F("0000000004-26-000002", "results", "2025Q4", "2026-03-02 16:05")}},
        # a fiscal-year company: an 8-K's calendar key must not relabel its fiscal releases
        "FYC": {"filings": F("0000000005-26-000001", "results", "2026Q3", "2026-11-03 16:01")},
    }}
    d = tempfile.mkdtemp()
    wp, sp = os.path.join(d, "w.json"), os.path.join(d, "s.json")
    json.dump(wire, io.open(wp, "w", encoding="utf-8"))

    def load(chk):
        json.dump(dict(sec, check=chk), io.open(sp, "w", encoding="utf-8"))
        return B.load(wp, sp)
    c, T = load(good)
    today = B.d_of("2026-11-20")
    if c.get("_sec_note"):
        return [f"8-K rows dropped: {c['_sec_note']}"]
    for k in ("2026Q3", "2026Q2"):
        if B.is_8k(T["AAA"]["P"][k]["results"]):
            f.append(f"AAA {k}: an 8-K replaced or stood beside the newswire release")
    if any(r.get("accession") == "0000000001-26-000001" for r in T["AAA"]["rel"]):
        f.append("AAA: an 8-K within a day of a newswire results release was kept")
    b = T["BBB"]["P"]
    if B.status_of(b["2026Q3"], today)[1] != "reported" or not B.is_8k(b["2026Q3"]["results"]):
        f.append("BBB: the 8-K did not make the passed announced day reported")
    if "2026Q2" in b:
        f.append("BBB: a preliminary 8-K was used as results")
    if b["2026Q4"]["results"]:
        f.append("BBB: an 8-K dated before the announced report day was used")
    if set(T.get("CCC", {}).get("P", {})) != {"2026Q3", "2026Q2"}:
        f.append(f"CCC: 8-K-only periods {sorted(T.get('CCC', {}).get('P', {}))}, want 2026Q2 and 2026Q3 "
                 "(no-period, stale and non-EDGAR rows never used)")
    if "CCC" in T and not B.has_page(T["CCC"], today):
        f.append("CCC: two 8-K periods but no page")
    if any(p["results"] for p in T.get("DDD", {}).get("P", {}).values()):
        f.append("DDD: two 8-Ks for one period, and one was used")
    if T["EEE"]["P"]["2026Q3"]["results"]:
        f.append("EEE: an 8-K two weeks after the announced day was used as the release")
    csv_path = os.path.join(d, "e.csv")
    B.write_csv(T, csv_path, set())
    if "0000000006-26-000001" in io.open(csv_path, encoding="utf-8-sig").read():
        f.append("the CSV publishes an 8-K the page does not use")
    fy = T["FYC"]["P"]
    if "FY2026Q4" not in fy or any(k.endswith("+FY") for k in fy):
        f.append(f"FYC: a fiscal company's releases were relabeled calendar: {sorted(fy)}")
    by_q = B.gather(T, today)[3]
    if any(tk in ("BBB", "CCC") for v in by_q.values() for _, tk in v):
        f.append("8-K rows entered the cross-company quarter statistics")
    if "CCC" in T:
        r = T["CCC"]["P"]["2026Q3"]["results"]
        if "(8-K, accepted by EDGAR)" not in B.res_time(r) or B.days_after_end("2026Q3", r) is not None:
            f.append("an 8-K time is not marked, or it was given a day count")
    # the time checks fail closed: a five-hour median, too few pairs, or EDGAR's filing-date rule broken
    for chk, why in ((dict(good, median_min=300.0), "a five-hour median"), (dict(good, n=3), "three pairs"),
                     (dict(good, dated_bad=40), "40 of 200 filings off EDGAR's filing-date rule")):
        _, T2 = load(chk)
        if any(B.is_8k(p["results"]) for t in T2.values() for p in t["P"].values()):
            f.append(f"8-K rows used despite {why}")
    return f


# argenx's Q3 2025 6-K index (0001697862-25-000059) as EDGAR prints it, cut to the document table
IDX_6K = ('<table class="tableFile" summary="Document Format Files"><tr><th scope="col">Seq</th><th scope="col">'
          'Description</th><th scope="col">Document</th><th scope="col">Type</th><th scope="col">Size</th></tr>'
          '<tr><td scope="row">1</td><td scope="row">6-K</td><td scope="row"><a href="/Archives/edgar/data/1697862/'
          '000169786225000059/a01coverpageforsecfilingq3.htm">a01coverpageforsecfilingq3.htm</a></td>'
          '<td scope="row">6-K</td><td scope="row">40000</td></tr>'
          '<tr class="blueRow"><td scope="row">2</td><td scope="row">EX-99.1</td><td scope="row"><a href="/Archives/'
          'edgar/data/1697862/000169786225000059/a02earningspressreleaseq3.htm">a02earningspressreleaseq3.htm</a>'
          '</td><td scope="row">EX-99.1</td><td scope="row">90000</td></tr>'
          '<tr><td scope="row">3</td><td scope="row">EX-99.2</td><td scope="row"><a href="/Archives/edgar/data/'
          '1697862/000169786225000059/argxq3investorpresentati.htm">argxq3investorpresentati.htm</a></td>'
          '<td scope="row">EX-99.2</td><td scope="row">20000</td></tr></table>')


def six_k_checks():
    f = []
    if S.ex991_of_index(IDX_6K) != "a02earningspressreleaseq3.htm":
        f.append(f"6-K: EX-99.1 read from the index as {S.ex991_of_index(IDX_6K)!r}")
    if S.ex991_of_index(IDX_6K.replace("EX-99.1", "EX-99.3")) is not None:
        f.append("6-K: a filing with no EX-99.1 gave an exhibit")
    # (exhibit text as it opens, accepted, want): headline only; red team 2026-11-29 cases (company names real where
    # the shape is theirs, wording shortened)
    SIX = [
        ("argenx Reports Third Quarter 2025 Financial Results and Provides Business Update October 30, 2025, 7:00 AM "
         "CET Amsterdam, the Netherlands - argenx SE today announced", "2025-10-30 08:04", "2025Q3"),
        ("Exhibit 99.1 PRESS RELEASE Regulated information Molecular Partners Reports Fourth Quarter and Full-Year 2023 "
         "Financial Results Zurich-Schlieren, Switzerland, March 14, 2024", "2024-03-14 07:00", "2023Q4+FY"),
        ("argenx to Report Third Quarter 2025 Financial Results on October 30", "2025-10-15 06:05", None),
        ("Transparency notification received from BlackRock", "2025-10-03 16:32", None),
        ("Pharming Group publishes 2024 Annual Report Leiden, The Netherlands, April 3, 2025: Pharming Group N.V. "
         "published its Annual Report 2024, which includes its full year 2024 financial results", "2025-04-03 08:00",
         None),
        ("argenx files Annual Report on Form 20-F for full year 2024 financial results", "2025-03-01 08:00", None),
        ("Company announces share buyback program Leiden, the Netherlands, May 2, 2025 - Results of the first "
         "quarter 2025 were reported", "2025-05-02 08:00", None),
        ("CORRECTION: argenx Reports Third Quarter 2025 Financial Results", "2025-10-31 08:00", None),
        ("Alvotech Reports Restated Financial Results for First Six Months of 2025", "2025-09-01 08:00", None),
        # third red team: newswire datelines must end the headline too
        ("Company X Announces Board Change VANCOUVER, British Columbia, Nov. 12, 2025 (GLOBE NEWSWIRE) -- Company X "
         "Inc. reports third quarter 2025 financial results today", "2025-11-12 08:00", None),
        ("Kazia Provides Corporate Update -- Kazia Therapeutics reports Q3 2025 financial results", "2025-11-12 08:00",
         None),
        ("Company Y Appoints Chief Medical Officer /PRNewswire/ -- Company Y reports third quarter 2025 financial "
         "results", "2025-11-12 08:00", None),
        ("argenx Reports Third Quarter 2025 Financial Results Amsterdam, the Netherlands, October 31, 2025 - argenx "
         "today issued a correction to its release", "2025-10-31 07:00", None),
        ("Alvotech Reports Financial Results for First Six Months of 2025 and Provides Business Update REYKJAVIK, "
         "ICELAND (August 13, 2025)", "2025-08-13 16:30", "2025H1"),
    ]
    for text, acc_et, want in SIX:
        st, _, k, where = S.status_6k(text, acc_et)
        if (st == "results" and k) != (want or False) or (want and (k != want or where != "EX-99.1")):
            f.append(f"6-K: {text[:60]!r} read as {st} {k}, want {want}")
    # 2026-11-30: argenx's Q3 2026 release puts its title in its own block, then a subtitle and bullets, and the
    # dateline only after them; the title is read from the first block, under every other rule
    SUB = (" Global VYVGART net product sales of $1.7 billion in the third quarter, up 54% year over year, with new "
           "patients across indications and more launches ahead in the coming year as planned and more words here "
           "Amsterdam, the Netherlands - argenx SE today announced")
    T26 = "argenx Reports Third Quarter 2026 Financial Results and Provides Business Update"
    BLOCKS = [
        (T26 + SUB, T26, "2026-10-22 08:20", "2026Q3"),
        ("Exhibit 99.1 " + T26 + SUB, T26, "2026-10-22 08:20", "2026Q3"),
        (T26 + SUB, "", "2026-10-22 08:20", None),                                   # no block: nothing read
        ("Valneva SE " + T26 + SUB, "Valneva SE", "2026-10-22 08:20", None),         # a letterhead block
        ("Lead text " + T26 + SUB, T26, "2026-10-22 08:20", None),                   # the block is not where it opens
        ((T26 + " ") * 3 + SUB, (T26 + " ") * 3, "2026-10-22 08:20", None),          # longer than a headline
        ("Pharming Group publishes 2025 Annual Report" + SUB, "Pharming Group publishes 2025 Annual Report",
         "2026-04-03 08:00", None),
        (T26 + " This release corrects the release of October 22" + SUB, T26, "2026-10-23 08:00", None),
        # red team 2: a correction said in the dateline sentence, past the subtitle; a block that is a dateline
        (T26 + SUB + " a correction of its release of October 22", T26, "2026-10-23 08:00", None),
        ("BOSTON, October 24, 2026 - X Reports Third Quarter 2026 Financial Results" + SUB,
         "BOSTON, October 24, 2026 - X Reports Third Quarter 2026 Financial Results", "2026-10-24 08:00", None),
    ]
    for text, block, acc_et, want in BLOCKS:
        st, _, k, where = S.status_6k(S.text_of(text), acc_et, block)
        if (st == "results" and k) != (want or False) or (want and (k != want or where != "EX-99.1")):
            f.append(f"6-K block: {text[:50]!r} / {block[:30]!r} read as {st} {k}, want {want}")
    html_ex = ("<html><head><title>a02</title></head><body><p><img src='logo.jpg' alt='argenx'></p>"
               "<p style='x'><b>EX-99.1</b></p><p><b>" + T26 + "</b></p><p><i>Global VYVGART</i> net sales</p>")
    body = S.body_of(html_ex)
    if S.first_block(body) != T26:
        f.append(f"6-K: first block read as {S.first_block(body)!r}")
    # end to end as read_6k reads an exhibit: the <title> must not open the text (red team 2026-11-30)
    full = html_ex + "<p>" + SUB + "</p></body></html>"
    st, _, k, _ = S.status_6k(S.text_of(S.body_of(full)), "2026-10-22 08:20", S.first_block(S.body_of(full)))
    if (st, k) != ("results", "2026Q3"):
        f.append(f"6-K: argenx-shaped exhibit end to end read as {st} {k}")
    # run 641 (2026-11-30): the exhibit as EDGAR served it opened with its SGML document header, read as
    # "EX-99.1 2 a02earningspressreleaseq3.htm EX-99.1 argenx Reports ..."; without the header it reads as results
    sgml = ("<DOCUMENT>\n<TYPE>EX-99.1\n<SEQUENCE>2\n<FILENAME>a02earningspressreleaseq3.htm\n<DESCRIPTION>EX-99.1\n"
            "<TEXT>\n")
    for hdr in (sgml, sgml.replace("<DOCUMENT>\n", ""), "<TYPE>EX-99.1</TYPE><SEQUENCE>2</SEQUENCE><TEXT>"):
        raw = hdr + ("<html><body><p><img src='logo.jpg' alt=''></p><p><b>" + T26 + "</b></p><p>" + SUB +
                     "</p></body></html>\n</TEXT>")
        b = S.body_of(raw)
        st, _, k, _ = S.status_6k(S.text_of(b), "2026-10-22 08:20", S.first_block(b))
        if (st, k) != ("results", "2026Q3") or S.text_of(b).startswith(("EX-99", "2 ")):
            f.append(f"6-K: an exhibit opening with EDGAR's header {hdr[:30]!r} read as {st} {k}: {S.text_of(b)[:60]!r}")
    # PolyPid's header carries the whole headline in its description; read without it, the release's own words count
    pyp = ('<TYPE>EX-99.1\n<SEQUENCE>2\n<FILENAME>ea021138101ex99-1_polypid.htm\n<DESCRIPTION>PRESS RELEASE ISSUED BY '
           'POLYPID LTD. ON AUGUST 14, 2024, TITLED "POLYPID PROVIDES CORPORATE UPDATE AND REPORTS SECOND QUARTER 2024 '
           'FINANCIAL RESULTS."\n<TEXT>\n<html><body><p>Exhibit 99.1</p><p>PolyPid Provides Corporate Update and Reports '
           'Second Quarter 2024 Financial Results</p><p>PETACH TIKVA, Israel, August 14, 2024 (GLOBE NEWSWIRE) -- '
           'PolyPid Ltd. (Nasdaq: PYPD) today announced</p></body></html>')
    b = S.body_of(pyp)
    st, _, k, _ = S.status_6k(S.text_of(b), "2024-08-14 07:05", S.first_block(b))
    if (st, k) != ("results", "2024Q2") or "ISSUED BY" in S.text_of(b):
        f.append(f"6-K: PolyPid-shaped exhibit read as {st} {k}")
    # Cellectis Q2 2026 as traced: the title, then bullets, then the dateline within reach of the headline cut
    cl = "Cellectis Reports Financial Results for the Second Quarter 2026"
    b = S.body_of("<TYPE>EX-99.1\n<SEQUENCE>2\n<FILENAME>exh_991.htm\n<DESCRIPTION>PRESS RELEASE\n<TEXT>\n<html><body>"
                  "<p>EXHIBIT 99.1</p><p><b>" + cl + "</b></p><ul><li>Lasme-cel: Pivotal Phase 2 in r/r B-ALL "
                  "(BALLI-01)</li><li>FDA RMAT designation received for lasme-cel</li></ul><p>NEW YORK, August 6, 2026 - "
                  "Cellectis (Nasdaq: CLLS) today reported</p></body></html>")
    st, _, k, _ = S.status_6k(S.text_of(b), "2026-08-06 16:35", S.first_block(b))
    if (st, k) != ("results", "2026Q2"):
        f.append(f"6-K: Cellectis-shaped exhibit read as {st} {k}")
    # Ascentage FY 2024 as the search showed its exhibit (2026-11-30): 'Unaudited' just before the results words is a
    # foreign filer's annual results release, not preliminary figures; 'Preliminary' or 'Selected' still are
    for head, want in (("Ascentage Pharma Reports Full Year 2024 Unaudited Financial Results and Business Updates",
                        ("results", "2024FY")),
                       ("Acme Reports Preliminary Unaudited Full Year 2024 Financial Results", ("preliminary", "2024FY")),
                       ("Acme Announces Selected Unaudited Full Year 2024 Financial Results", ("preliminary", "2024FY")),
                       # red team 2026-11-30: a qualified 'unaudited' still marks figures ahead of the results
                       ("Acme Announces Estimated Unaudited Financial Results for Full Year 2024", ("preliminary", "2024FY")),
                       ("Acme Announces Expected Unaudited Financial Results for Full Year 2024", ("preliminary", "2024FY")),
                       ("Acme Announces Anticipated Unaudited Financial Results for Full Year 2024",
                        ("preliminary", "2024FY")),
                       ("Acme Reports Full Year 2024 Pro Forma Unaudited Financial Results", ("preliminary", "2024FY"))):
        b = S.body_of("<TYPE>EX-99.1\n<SEQUENCE>2\n<FILENAME>ex99-1.htm\n<DESCRIPTION>PRESS RELEASE DATED MARCH 27, 2025"
                      "\n<TEXT>\n<html><body><p>Exhibit 99.1</p><p>" + head + "</p><p>ROCKVILLE, Md., March 27, 2025 "
                      "(GLOBE NEWSWIRE) -- x</p></body></html>")
        st, _, k, _ = S.status_6k(S.text_of(b), "2025-03-27 16:05", S.first_block(b))
        if (st, k) != want:
            f.append(f"6-K: {head[:50]!r} read as {st} {k}, expected {want}")
    # the block alone is read only as a results headline: a buyback or licensing title stays not results
    for t in ("BioNTech Announces New ADS Repurchase Program", "Alvotech Announces Licensing Agreement with Lotus"):
        st = S.status_6k(S.text_of("<p>" + t + "</p><ul><li>Q2 2026 results</li></ul><p>MAINZ, Germany, May 7, 2026 "
                                   "(GLOBE NEWSWIRE) -- x</p>"), "2026-05-07 08:20", t)[0]
        if st == "results":
            f.append(f"6-K: {t!r} read as results")
    # a header with no <TEXT> before untagged text keeps the text; a byte-order mark before the header is stripped too
    if S.text_of(S.body_of("<TYPE>EX-99.1\n<FILENAME>ex99.txt\n" + T26 + "\nmore")) != T26 + " more":
        f.append("6-K: an untagged release after a header with no <TEXT> was cut")
    if S.text_of(S.body_of("\ufeff<TYPE>EX-99.1\n<SEQUENCE>2\n<TEXT><p>" + T26 + "</p>")) != T26:
        f.append("6-K: a header after a byte-order mark was kept")
    # a body that only mentions the header words later is not cut
    if "<TYPE>" not in S.body_of("<html><p>x</p><pre><TYPE>EX-99.1</pre></html>"):
        f.append("6-K: a header-like tag inside the body was cut")
    if S.first_block("<p> - </p><p>|</p><div>" + T26 + "</div>") != T26:
        f.append("6-K: a separator line was taken as the first block")
    # a 6-K rules change re-reads only 6-Ks read as not results, preliminary or with no EX-99.1
    cache = {"rules_6k": 1, "tickers": {"ZZZ": {"filings": {
        "a": {"form": "6-K", "status": "not_results", "seen": {"text": "old"}}, "b": {"form": "6-K", "status": "results"},
        "c": {"form": "8-K", "status": "not_results"}, "d": {"form": "6-K", "status": "covered"},
        "e": {"form": "6-K", "status": "no_item"},
        "g": {"form": "6-K", "status": "preliminary", "period": "Q2 2025", "period_key": "2025Q2", "where": "EX-99.1"}}}}}
    S.reopen_6k(cache)
    got = {k: v.get("status") for k, v in cache["tickers"]["ZZZ"]["filings"].items()}
    if "seen" in cache["tickers"]["ZZZ"]["filings"]["a"] or set(cache["tickers"]["ZZZ"]["filings"]["g"]) != {"form"}:
        f.append("6-K: a re-opened 6-K kept what the old read saw")
    if got != {"a": None, "b": "results", "c": "not_results", "d": "covered", "e": None, "g": None} or \
            cache["rules_6k"] != S.RULES_6K:
        f.append(f"6-K: rules change re-opened {got}")
    # read_6k keeps what it read (the exhibit's name, opening text and first block), so a 6-K read as not results
    # can be traced in the cache
    idx = ('<table><tr><td>2</td><td>EX-99.1</td><td><a href="/Archives/edgar/data/1/000000000126000001/'
           'ex.htm">ex.htm</a></td><td>EX-99.1</td></tr></table>')
    pages = {"index": idx, "ex.htm": "<head><title>Document</title></head><div>Notice of General Meeting</div><p>"
             + "x " * 400 + "</p>"}
    real_get = S.get
    S.get = lambda u: pages["index"] if u.endswith("-index.htm") else pages["ex.htm"]
    try:
        S.LAST_SEEN.clear()
        st = S.read_6k("1", "0000000001-26-000001", "2026-10-22 08:20")[0]
    finally:
        S.get = real_get
    seen = S.LAST_SEEN[0] if S.LAST_SEEN else {}
    if st != "not_results" or seen.get("exhibit") != "ex.htm" or seen.get("block") != "Notice of General Meeting" \
            or not seen.get("text", "").startswith("Notice of General Meeting") or len(seen["text"]) > S.SEEN:
        f.append(f"6-K: read_6k kept {seen} ({st})")
    # a 6-K with no EX-99.1 file whose own document carries the release after its dated signature (Pharming, SEC
    # EDGAR 0001828316-24-000003, accepted 2024-03-14 06:33 ET: cover, exhibit index naming 99.1, signature, release)
    cover = ("<p>UNITED STATES SECURITIES AND EXCHANGE COMMISSION</p><p>FORM 6-K</p><p>REPORT OF FOREIGN PRIVATE "
             "ISSUER</p><table><tr><td>EXHIBIT INDEX</td></tr><tr><td>99.1</td><td>Pharming Group reports fourth "
             "quarter and full year 2023 financial results</td></tr></table>")
    sig = ("<p>SIGNATURE</p><p>Pursuant to the requirements of the Securities Exchange Act of 1934, the registrant has "
           "duly caused this report to be signed on its behalf by the undersigned, thereunto duly authorized.</p>"
           "<p>Pharming Group N.V.</p><p>By: /s/ Sijmen de Vries</p><p>Name: Sijmen de Vries</p><p>Title: CEO</p>"
           "<p>Date: March 14, 2024</p>")
    rel = ("<p>Pharming Group reports fourth quarter and full year 2023 financial results</p><p>Leiden, The "
           "Netherlands, March 14, 2024: Pharming Group N.V. (\u201cPharming\u201d or \u201cthe Company\u201d) presents "
           "its preliminary (unaudited) financial report for the three months and year ended December 31, 2023.</p>"
           + "<p>" + "x " * 150 + "</p>")
    idx6 = ('<table><tr><td>1</td><td>6-K</td><td><a href="/Archives/edgar/data/1828316/000182831624000003/'
            'pharminggroup4q2023financi.htm">pharminggroup4q2023financi.htm</a></td><td>6-K</td></tr><tr><td>2</td>'
            '<td>GRAPHIC</td><td><a href="/Archives/edgar/data/1828316/000182831624000003/img.jpg">img.jpg</a></td>'
            '<td>GRAPHIC</td></tr></table>')
    if S.ex991_of_index(idx6) or S.primary_of_index(idx6) != "pharminggroup4q2023financi.htm":
        f.append("6-K: the filing's own document was not found by its Type column")
    # as served (run 661): the page number opens the release and bullets, not the dateline, follow the headline
    rel_b = ("<p>2</p><p>Pharming Group reports fourth quarter and full year 2023 financial results</p><ul><li>\u2022 "
             "Full year 2023 total revenues increased by 19% to US$245.3 million</li><li>\u2022 Record fourth quarter "
             "RUCONEST\u00ae revenues of US$73.3 million</li><li>\u2022 Cash and marketable securities increased to "
             "US$215.0 million</li></ul><p>Leiden, The Netherlands, March 14, 2024: Pharming Group N.V. presents its "
             "preliminary (unaudited) financial report.</p>" + "<p>" + "x " * 150 + "</p>")
    for doc, want in ((cover + sig + rel, ("results", "2023Q4+FY", "6-K body")),
                      (cover + sig + rel_b, ("results", "2023Q4+FY", "6-K body")),
                      (cover + sig + rel_b.replace("reports fourth quarter and full year 2023 financial results",
                                                   "publishes its 2023 Annual Report"), ("not_results", None, "6-K")),
                      (cover + rel + sig, ("no_item", None, "6-K")),          # the usual order: release, then signature
                      (cover + sig.replace("/s/ ", "") + rel, ("no_item", None, "6-K")),   # no signed block
                      (sig + cover.replace("<p>UNITED STATES SECURITIES AND EXCHANGE COMMISSION</p><p>FORM 6-K</p><p>"
                                           "REPORT OF FOREIGN PRIVATE ISSUER</p>", "") + rel,
                       ("no_item", None, "6-K")),                            # an exhibit index right after it
                      (cover + "<p>" + "y " * 12000 + "</p>" + sig + rel, ("no_item", None, "6-K"))):   # signed late
        S.get = lambda u, d=doc: idx6 if u.endswith("-index.htm") else d
        try:
            st, _, k, where = S.read_6k("1828316", "0001828316-24-000003", "2024-03-14 06:33")
        finally:
            S.get = real_get
        if (st, k, where) != want:
            f.append(f"6-K: an embedded release read as {(st, k, where)}, expected {want}")
    # a non-results release after the signature stays not results
    S.get = lambda u: idx6 if u.endswith("-index.htm") else cover + sig + rel.replace(
        "reports fourth quarter and full year 2023 financial results", "publishes its 2023 Annual Report")
    try:
        st = S.read_6k("1828316", "0001828316-24-000003", "2024-03-14 06:33")[0]
    finally:
        S.get = real_get
    if st == "results":
        f.append("6-K: an annual report notice after the signature read as results")
    # only 6-Ks on or up to three days after an announced day are opened
    for day, want in (("2026-10-22", True), ("2026-10-25", True), ("2026-10-26", False), ("2026-10-21", False)):
        if S.near_announced(day, ["2026-10-22"]) != want:
            f.append(f"6-K: near_announced({day}) is not {want}")
    if S.near_announced("2026-10-22", None) or S.near_announced("bad", ["2026-10-22"]):
        f.append("6-K: near_announced true with no announced day or a bad date")
    # the time self-check: a 6-K six hours after the European release must not move the median
    wire = {"ZZZ": [("2025-10-30 02:00", "2025Q3")], "YYY": [("2025-10-29 16:05", "2025Q3")]}
    six = {"tickers": {"ZZZ": {"filings": {"a": {"form": "6-K", "accepted_et": "2025-10-30 08:04"}}},
                       "YYY": {"filings": {"b": {"form": "8-K", "accepted_et": "2025-10-29 16:10"}}}}}
    chk = S.self_check(six, wire)
    if chk["n"] != 1 or chk["median_min"] != 5.0:
        f.append(f"6-K entered the 8-K time self-check: {chk}")
    # builder: a 6-K results row stands in, marked 6-K; one not read from EX-99.1 never does
    wire_c = {"tickers": {"ZZZ": {"name": "Zeta SE", "releases": [
        R("schedule", "2025-10-10 08:00", "2025Q3", report_date="2025-10-30")]},
        "XXX": {"name": "Xi SE", "releases": [R("schedule", "2025-10-10 08:00", "2025Q3", report_date="2025-10-30")]}}}
    six_f = dict(F("0001697862-25-000059", "results", "2025Q3", "2025-10-30 08:04")["0001697862-25-000059"],
                 form="6-K", items="", where="EX-99.1")
    sec = {"check": {"n": 40, "median_min": 7.0, "dated": 200, "dated_bad": 0}, "tickers": {
        "ZZZ": {"filings": {"0001697862-25-000059": six_f}},
        "XXX": {"filings": {"0000000009-25-000001": dict(six_f, where="6-K")}}}}
    d = tempfile.mkdtemp()
    wp, sp = os.path.join(d, "w.json"), os.path.join(d, "s.json")
    json.dump(wire_c, io.open(wp, "w", encoding="utf-8"))
    json.dump(sec, io.open(sp, "w", encoding="utf-8"))
    c, T = B.load(wp, sp)
    r = T["ZZZ"]["P"]["2025Q3"]["results"]
    if not r or B.form_of(r) != "6-K" or "(6-K, accepted by EDGAR)" not in B.res_time(r) or \
            ">6-K</a>" not in B.rel_link(r) or B.days_after_end("2025Q3", r) is not None:
        f.append(f"6-K: argenx-shaped row not used or not marked 6-K: {r}")
    if T["XXX"]["P"]["2025Q3"]["results"]:
        f.append("6-K: a 6-K whose results were not read from its EX-99.1 was used")
    # a release read after the signature in the 6-K itself stands in the same way, titled so
    json.dump(dict(sec, tickers={"ZZZ": {"filings": {"0001697862-25-000059": dict(six_f, where="6-K body")}}}),
              io.open(sp, "w", encoding="utf-8"))
    _, T = B.load(wp, sp)
    r = T["ZZZ"]["P"]["2025Q3"]["results"]
    if not r or B.form_of(r) != "6-K" or "in the filing itself" not in str(r.get("title")):
        f.append(f"6-K: a release read in the 6-K itself was not used or not titled so: {r}")
    # red team 2026-11-29: a 6-K never stands in without an announced day, beside newswire results for the same
    # period in other words (H1 against Q2, nine months against Q3), or when two SEC rows claim it in other words
    def six_row(acc, k, a):
        return {acc: dict(F(acc, "results", k, a)[acc], form="6-K", items="", where="EX-99.1")}
    wire2 = {"tickers": {
        "NOD": {"name": "No Day SE", "releases": []},
        "HHH": {"name": "Half SE", "releases": [R("results", "2025-07-31 07:00", "2025Q2")]},
        "NNN": {"name": "Nine SE", "releases": [R("results", "2025-10-30 07:00", "2025Q3")]},
        "TWO": {"name": "Two SE", "releases": [R("schedule", "2025-07-10 07:00", "2025Q2", report_date="2025-08-04")]}}}
    sec2 = dict(sec, tickers={
        "NOD": {"filings": six_row("0000000011-25-000001", "2025Q3", "2025-11-04 08:00")},
        "HHH": {"filings": six_row("0000000012-25-000001", "2025H1", "2025-08-04 08:00")},
        "NNN": {"filings": six_row("0000000013-25-000001", "20259M", "2025-11-04 08:00")},
        "TWO": {"filings": {**six_row("0000000014-25-000001", "2025H1", "2025-08-04 08:00"),
                            **six_row("0000000014-25-000002", "2025H1", "2025-08-06 08:00")}}})
    json.dump(wire2, io.open(wp, "w", encoding="utf-8"))
    json.dump(sec2, io.open(sp, "w", encoding="utf-8"))
    _, T = B.load(wp, sp)
    for tk, why in (("NOD", "with no announced day"), ("HHH", "beside a newswire Q2 release (as H1)"),
                    ("NNN", "beside a newswire Q3 release (as nine months)"), ("TWO", "when two 6-Ks claim one half")):
        used = [k for k, p in T.get(tk, {}).get("P", {}).items() if B.is_8k(p["results"])]
        if used:
            f.append(f"6-K: {tk} used {used} {why}")
    if [k for k, p in T["HHH"]["P"].items() if p["results"]] != ["2025Q2"]:
        f.append(f"6-K: HHH shows periods {sorted(T['HHH']['P'])}, want only the newswire 2025Q2")
    return f


def day_of_checks():
    """An Item 2.02 8-K whose words name no period stands in for a missing results release only when EDGAR accepted it
    on the day the company itself had announced for that period (2026-11-29)."""
    f = []
    S_ = lambda d, k="2026Q3": R("schedule", "2026-10-20 08:00", k, report_date=d)   # noqa: E731
    wire = {"tickers": {
        "GGG": {"name": "G Inc.", "releases": [S_("2026-11-05")]},
        "HHH": {"name": "H Inc.", "releases": [S_("2026-11-05")]},
        "III": {"name": "I Inc.", "releases": [S_("2026-11-05")]},
        "JJJ": {"name": "J Inc.", "releases": [S_("2026-11-05")]},
        "KKK": {"name": "K Inc.", "releases": [S_("2026-11-05"), R("results", "2026-11-04 16:05", "2026Q3")]},
        "LLL": {"name": "L Inc.", "releases": [S_("2026-11-05"), R("postponed", "2026-11-04 08:00", "2026Q3")]},
        "MMM": {"name": "M Inc.", "releases": [S_("2026-11-05", "FY2027Q1")]},
        "NNN": {"name": "N Inc.", "releases": [S_("2026-11-05"), S_("2026-11-05", "2026Q2")]},
        "OOO": {"name": "O Inc.", "releases": [S_("2026-11-05")]},
    }}
    on = "2026-11-05 16:05"
    sec = {"check": {"n": 40, "median_min": 7.0, "dated": 200, "dated_bad": 0}, "tickers": {
        "GGG": {"filings": F("0000000011-26-000001", "not_results", None, on)},          # used
        "HHH": {"filings": F("0000000012-26-000001", "no_period", None, "2026-11-06 08:00")},   # the next day
        "III": {"filings": {**F("0000000013-26-000001", "no_period", None, on),          # two that day
                            **F("0000000013-26-000002", "not_results", None, "2026-11-05 16:30")}},
        "JJJ": {"filings": F("0000000014-26-000001", "preliminary", None, on)},
        "KKK": {"filings": F("0000000015-26-000001", "no_period", None, on)},            # the newswire has it
        "LLL": {"filings": F("0000000016-26-000001", "no_period", None, on)},            # postponed
        "MMM": {"filings": F("0000000017-26-000001", "no_period", None, on)},            # fiscal period
        "NNN": {"filings": F("0000000018-26-000001", "no_period", None, on)},            # two periods that day
        "OOO": {"filings": {"0000000019-26-000001": dict(F("x", "no_period", None, on)["x"], items="7.01,9.01")}},
    }}
    d = tempfile.mkdtemp()
    wp, sp = os.path.join(d, "w.json"), os.path.join(d, "s.json")
    json.dump(wire, io.open(wp, "w", encoding="utf-8"))
    json.dump(sec, io.open(sp, "w", encoding="utf-8"))
    _, T = B.load(wp, sp)
    g = [r for r in T["GGG"]["rel"] if B.is_8k(r)]
    if len(g) != 1 or g[0]["period_key"] != "2026Q3" or not g[0].get("day_of"):
        f.append(f"GGG: the 8-K on the announced day was not filed as 2026Q3 results with its announcement ({g})")
    if B.status_of(T["GGG"]["P"]["2026Q3"], B.d_of("2026-11-20"))[1] != "reported":
        f.append("GGG: the announced day still reads as passed")
    for tk, why in (("HHH", "a day late"), ("III", "two Item 2.02 8-Ks that day"), ("JJJ", "preliminary"),
                    ("KKK", "the newswire release exists"), ("LLL", "the period was postponed"),
                    ("MMM", "a fiscal period"), ("NNN", "two periods announced for that day"),
                    ("OOO", "no Item 2.02")):
        if any(B.is_8k(r) for r in T.get(tk, {}).get("rel", [])):
            f.append(f"{tk}: an 8-K was used though {why}")
    return f


def P10(acc, form, a, end):
    return {acc: {"form": form, "items": "", "accepted_et": a, "filing_date": a[:10], "report_date": end,
                  "status": "periodic", "url": f"https://www.sec.gov/Archives/edgar/data/1/{acc}-index.htm"}}


def periodic_checks():
    """A 10-Q or 10-K stands in for a missing results release only when EDGAR accepted it on the day the company had
    announced, for that period's last day, and nothing else covers the period (2026-11-30: Sarepta, Verastem)."""
    f = []
    S_ = lambda d, k="2026Q3": R("schedule", "2026-10-20 08:00", k, report_date=d)   # noqa: E731
    on, q3 = "2026-11-05 16:05", "2026-09-30"
    wire = {"tickers": {t: {"name": f"{t[0]} Inc.", "releases": [S_("2026-11-05")]} for t in
                        ("PAA", "PBB", "PCC", "PDD", "PEE", "PFF", "PGG", "PII")}}
    wire["tickers"]["PHH"] = {"name": "H Inc.", "releases": [S_("2026-11-05"), R("results", "2026-11-05 16:00", "2026Q3")]}
    wire["tickers"]["PJJ"] = {"name": "J Inc.", "releases": [S_("2027-02-25", "2026Q4+FY")]}
    wire["tickers"]["PKK"] = {"name": "K Inc.", "releases": [S_("2026-11-05", "FY2027Q1")]}
    wire["tickers"]["PLL"] = {"name": "L Inc.", "releases": [S_("2026-11-05", "2026H1")]}
    wire["tickers"]["PMM"] = {"name": "M Inc.", "releases": [S_("2026-11-05"), R("results", "2026-11-05 07:00", "")]}
    wire["tickers"]["PNN"] = {"name": "N Inc.", "releases": [S_("2026-11-05")]}
    sec = {"check": {"n": 40, "median_min": 7.0, "dated": 200, "dated_bad": 0}, "tickers": {
        "PAA": {"filings": P10("0000000021-26-000001", "10-Q", on, q3)},                        # used
        "PBB": {"filings": P10("0000000022-26-000001", "10-Q", "2026-11-06 08:00", q3)},        # the next day
        "PCC": {"filings": P10("0000000023-26-000001", "10-Q", on, "2026-06-30")},              # another period
        "PDD": {"filings": P10("0000000024-26-000001", "10-K", on, q3)},                        # annual for a quarter
        "PEE": {"filings": {**P10("0000000025-26-000001", "10-Q", on, q3),                      # an 8-K that day too
                            **F("0000000025-26-000002", "no_period", None, "2026-11-05 16:01")}},
        "PFF": {"filings": {**P10("0000000026-26-000001", "10-Q", on, q3),                      # two reports
                            **P10("0000000026-26-000002", "10-Q", "2026-11-05 17:00", q3)}},
        "PGG": {"filings": {"0000000027-26-000001": dict(P10("x", "10-Q", on, q3)["x"],         # not EDGAR
                                                          url="https://example.com/x")}},
        "PHH": {"filings": P10("0000000028-26-000001", "10-Q", on, q3)},                        # newswire has it
        "PII": {"filings": {"0000000029-26-000001": dict(P10("x", "10-Q", on, q3)["x"],         # not kept as periodic
                                                          status="covered")}},
        "PJJ": {"filings": P10("0000000030-26-000001", "10-K", "2027-02-25 16:10", "2026-12-31")},  # used: a year
        "PKK": {"filings": P10("0000000031-26-000001", "10-Q", on, q3)},                        # fiscal period
        "PLL": {"filings": P10("0000000032-26-000001", "10-Q", on, q3)},                        # H1 ends in June, not Sep
        "PMM": {"filings": P10("0000000033-26-000001", "10-Q", on, q3)},                        # unkeyed release that day
        "PNN": {"filings": {"0000000034-26-000001": dict(P10("x", "10-K", on, q3)["x"]),        # a June-year 10-K
                            "0000000034-26-000002": dict(P10("x", "10-Q/A", on, q3)["x"])}},    # an amendment
    }}
    d = tempfile.mkdtemp()
    wp, sp = os.path.join(d, "w.json"), os.path.join(d, "s.json")
    json.dump(wire, io.open(wp, "w", encoding="utf-8"))
    json.dump(sec, io.open(sp, "w", encoding="utf-8"))
    _, T = B.load(wp, sp)
    for tk, k, form in (("PAA", "2026Q3", "10-Q"), ("PJJ", "2026Q4", "10-K")):
        g = [r for r in T[tk]["rel"] if B.is_8k(r)]
        if len(g) != 1 or B.norm_key(g[0]["period_key"]) != k or B.form_of(g[0]) != form or not g[0].get("day_of"):
            f.append(f"{tk}: the {form} on the announced day was not filed as {k} results ({g})")
        elif B.status_of(T[tk]["P"][k], B.d_of("2027-03-20"))[1] != "reported":
            f.append(f"{tk}: the announced day still reads as passed")
        elif f"({form} filed; accepted by EDGAR" not in B.res_time(g[0]) or "filed with the SEC" not in B.sent_as(g[0]):
            f.append(f"{tk}: the page does not mark the row as a {form} filing")
    pee = [r for r in T["PEE"]["rel"] if B.is_8k(r)]
    if T["PJJ"]["P"]["2026Q4"]["results"]["period_key"] != "2026Q4+FY":
        f.append("PJJ: the 10-K row did not keep the announcement's own wording of the period")
    # a row filed for an announced day never stands where no announcement was read
    p0 = B.periods([dict(T["PAA"]["P"]["2026Q3"]["results"])])
    if any(p["results"] for p in p0.values()):
        f.append("a 10-Q row for an announced day stood with no announcement read")
    if [B.form_of(r) for r in pee] != ["8-K"]:
        f.append(f"PEE: an Item 2.02 8-K that day should stand in, not the 10-Q ({[B.form_of(r) for r in pee]})")
    for tk, why in (("PBB", "a day late"), ("PCC", "it is for another period"), ("PDD", "an annual report for a quarter"),
                    ("PFF", "two reports that day"), ("PGG", "the link is not EDGAR"), ("PHH", "the newswire release exists"),
                    ("PII", "it was not kept as a periodic report"), ("PKK", "a fiscal period"),
                    ("PLL", "the first half ends on June 30, not on the 10-Q's September 30"), ("PMM", "a newswire release went out that day"),
                    ("PNN", "an annual report for a quarter, and an amendment")):
        if any(B.form_of(r) in S.PERIODIC for r in T.get(tk, {}).get("rel", [])):
            f.append(f"{tk}: a 10-Q or 10-K was used though {why}")
    # the fetcher keeps a report only on an announced day, with EDGAR's period end, and drops one it kept before
    fl = {}
    S.periodic(fl, "0000000021-26-000009", "10-Q", "2026-11-05", on, q3, 1, ["2026-11-05"])
    S.periodic(fl, "0000000021-26-000010", "10-Q", "2026-11-06", "2026-11-06 08:00", q3, 1, ["2026-11-05"])
    S.periodic(fl, "0000000021-26-000011", "10-Q", "2026-11-05", on, "", 1, ["2026-11-05"])
    S.periodic(fl, "0000000021-26-000012", "10-Q", "2026-11-05", on, q3, 1, ["2026-11-05"], [("2026-11-05 16:00", "")])
    if sorted(fl) != ["0000000021-26-000009"] or fl["0000000021-26-000009"]["status"] != "periodic":
        f.append(f"fetch: periodic() kept {sorted(fl)}, want only the report accepted on the announced day with no "
                 "newswire results release")
    S.periodic(fl, "0000000021-26-000009", "10-Q", "2026-11-05", on, q3, 1, [])
    if fl:
        f.append("fetch: a report kept earlier stayed after its announced day went away")
    return f


def cache_checks():
    f = []
    if not os.path.isfile(S.CACHE):
        return f, "no _earnings_sec.json yet (written by the rebuild)"
    c = json.load(io.open(S.CACHE, encoding="utf-8"))
    n = 0
    for tk, ent in (c.get("tickers") or {}).items():
        for acc, x in (ent.get("filings") or {}).items():
            n += 1
            if not S.ACC.match(acc) or not (x.get("form") == "6-K" or
                                            (x.get("form") == "8-K" and "2.02" in str(x.get("items"))) or
                                            (x.get("form") in S.PERIODIC and x.get("status") == "periodic")):
                f.append(f"{tk} {acc}: not an 8-K with Item 2.02, a 6-K, or a kept 10-Q or 10-K")
            if x.get("form") in S.PERIODIC and not re.fullmatch(r"20\d\d-\d\d-\d\d", str(x.get("report_date") or "")):
                f.append(f"{tk} {acc}: {x.get('form')} kept without EDGAR's period end")
            if x.get("form") == "6-K" and x.get("status") == "results" and x.get("where") not in ("EX-99.1", "6-K body"):
                f.append(f"{tk} {acc}: 6-K results not read from its release's headline")
            if not str(x.get("url", "")).startswith("https://www.sec.gov/Archives/edgar/data/"):
                f.append(f"{tk} {acc}: link is not an EDGAR filing")
            if x.get("status") == "results" and not S.fresh(x.get("period_key"), B.d_of(x.get("accepted_et"))):
                f.append(f"{tk} {acc}: results for {x.get('period_key')} not ended within {S.MAX_DAYS} days "
                         f"before {x.get('accepted_et')}")
    dn, db = S.filing_date_check(c)
    if dn >= 20 and db > 0.05 * dn:
        # A cache written before a fix still holds misread times until the next fetch rewrites them. That is safe
        # only while the pages drop every 8-K row; it blocks the deploy only if a misread time would reach a page.
        rows, why = B.sec_rows(S.CACHE)
        if rows:
            f.append(f"{db} of {dn} stored 8-K times break EDGAR's filing-date rule: the time zone is being misread, "
                     f"and the earnings pages still use {len(rows)} tickers' 8-K rows")
        else:
            print(f"::warning::earnings 8-K: {db} of {dn} stored times break EDGAR's filing-date rule; "
                  f"the pages use no 8-K rows until a fetch fixes them ({why})")
    return f, f"{n} stored filings, check {c.get('check')}"


def cik_extra_checks():
    """sec_cik_extra.json only fills tickers the SEC's own file lacks, with a whole CIK and the EDGAR registrant name,
    and fetch_earnings_sec.same_company() accepts that name for the company the newswire cache names (2026-11-29)."""
    import json as _j
    out = []
    sec = {str(v["ticker"]).upper() for v in _j.load(open(os.path.join(HERE, "sec_company_tickers.json"))).values()}
    news = (_j.load(open(os.path.join(HERE, "_earnings_dates.json"))).get("tickers") or {})
    ex = _j.load(open(os.path.join(HERE, "sec_cik_extra.json"))).get("tickers") or {}
    for tk, v in ex.items():
        if tk.upper() in sec:
            out.append(f"sec_cik_extra.json {tk}: the SEC file has it; the extra entry would override nothing and is stale")
        if not isinstance(v.get("cik"), int) or v["cik"] <= 0:
            out.append(f"sec_cik_extra.json {tk}: CIK {v.get('cik')!r} is not a whole number")
        if tk in news and not S.same_company(v.get("edgar_name"), news[tk].get("name")):
            out.append(f"sec_cik_extra.json {tk}: EDGAR name {v.get('edgar_name')!r} is not {news[tk].get('name')!r}")
    return out


def main():
    plant = os.environ.get("PLANT") == "1"
    fails = parse_checks() + build_checks(plant) + day_of_checks() + six_k_checks() + periodic_checks() + \
        cik_extra_checks()
    cf, note = cache_checks()
    fails += cf
    if fails:
        print("FAIL test_earnings_sec:\n  " + "\n  ".join(fails[:40]))
        return 1
    print(f"ok test_earnings_sec: {len(PARSE)} Item 2.02 wordings read as filed; 8-K rows stand in only for missing "
          f"newswire results; {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
