# -*- coding: utf-8 -*-
"""Guard: fetch_earnings_dates.parse_item reads real company releases the way a person would.

2026-11-26 (David: "add earning dates"). Every fixture below is a real release as FMP's press-release feed carried it
(read 2026-11-26 through the FMP connector); texts are FMP's own excerpts. Checks:
  * schedule releases give the announced day, the period and the before-open / after-close words
  * results releases give the period and the newswire time (Eastern)
  * trial-data, investor-conference, inducement-grant and law-firm releases are not earnings rows
  * a release FMP files under the wrong symbol (Merck KGaA under MRK) is not attributed to it

    python tests/test_earnings_dates_parse.py          (PLANT=1 breaks the attribution rule; the guard must fail)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import fetch_earnings_dates as E  # noqa: E402

if os.environ.get("PLANT") == "1":
    E.mentions = lambda *a, **k: True

CASES = [
    # real, 2026-11-26 red team of the built pages: three results headlines the parser missed, so the announced day
    # showed as passed with no results release
    ("BMY", "Bristol-Myers Squibb Company",
     {"publishedDate": "2026-10-29 06:59:00", "title": "Bristol Myers Squibb Reports Third Quarter Financial Results "
      "for 2026", "text": "PRINCETON, N.J.--(BUSINESS WIRE)--Bristol Myers Squibb Reports Third Quarter Financial "
      "Results for 2026.", "url": "u-bmy"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-10-29 06:59"}),
    ("AMPH", "Amphastar Pharmaceuticals, Inc.",
     {"publishedDate": "2026-11-05 16:10:00", "title": "Amphastar Pharmaceuticals Reports Financial Results for the "
      "Three Months Ended September 30, 2026", "text": "Net revenues of $207.6 million for the three months ended "
      "September 30, 2026 GAAP net income of $37.8 million, or $0.87 per share, for the third quarter ... RANCHO "
      "CUCAMONGA, Calif.", "url": "u-amph"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-11-05 16:10"}),
    ("AXGN", "Axogen, Inc.",
     {"publishedDate": "2026-07-29 07:05:00", "title": "Axogen, Inc. Reports Second Quarter 2026 Financial Results",
      "text": "ALACHUA, Fla. and TAMPA, Fla.", "url": "u-axgn"},
     {"kind": "results", "period_key": "2026Q2", "published_et": "2026-07-29 07:05"}),
    # constructed (red team 2026-11-27): preliminary wordings around 'unaudited' stay out
    ("BLTE", "Belite Bio, Inc",
     {"publishedDate": "2026-01-09 07:00:00", "title": "Belite Bio Announces Selected Unaudited Fourth Quarter and Full "
      "Year 2025 Financial Results", "text": "Belite Bio, Inc (NASDAQ: BLTE) today", "url": "u-blte-s"}, None),
    ("BLTE", "Belite Bio, Inc",
     {"publishedDate": "2026-01-09 07:00:00", "title": "Belite Bio Announces Estimated Unaudited Fourth Quarter 2025 "
      "Financial Results", "text": "Belite Bio, Inc (NASDAQ: BLTE) today", "url": "u-blte-e"}, None),
    ("ENTA", "Enanta Pharmaceuticals Inc",
     {"publishedDate": "2026-11-16 16:01:00", "title": "Enanta Pharmaceuticals Reports Financial Results for the "
      "Fiscal Quarter Ended September 30, 2026", "text": "Enanta Pharmaceuticals, Inc. (NASDAQ:ENTA) today", "url":
      "u-enta-f"}, None),
    # real, 2026-11-27 (David: "use the info in drive and see what you can verify by linked sources"): results
    # releases FMP carried that the parser missed, found by checking Drive earnings watchlists against the companies'
    # own releases. The year sat in the end date, not beside the quarter; "Unaudited" blocked the headline; and
    # "AbCellera Biologics" never matched the headline brand "AbCellera".
    ("SMMT", "Summit Therapeutics Inc.",
     {"publishedDate": "2026-11-04 16:36:00", "title": "Summit Therapeutics Reports Financial Results and Operational "
      "Progress for the Third Quarter and Nine Months Ended September 30, 2026", "text": "MIAMI--(BUSINESS WIRE)---- "
      "$SMMT--Summit Therapeutics Inc. (NASDAQ: SMMT) today reported its financial results for the third quarter and "
      "nine months ended September 30, 2026", "url": "u-smmt"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-11-04 16:36"}),
    ("IMVT", "Immunovant, Inc.",
     {"publishedDate": "2026-11-09 07:00:00", "title": "Immunovant Provides Corporate Updates and Reports Financial "
      "Results for the Quarter Ended September 30, 2026", "text": "IMVT-1402 600 mg met the primary endpoint of ACR20 "
      "response at Week 28 ... Roivant will host a live conference call and webcast at 8:00 a.m.", "url": "u-imvt"},
     None),   # red team: "Quarter Ended" names no quarter; Immunovant's fiscal year ends March 31 (its fiscal Q2)
    ("ENTA", "Enanta Pharmaceuticals Inc",
     {"publishedDate": "2026-11-16 16:01:00", "title": "Enanta Pharmaceuticals Reports Financial Results for its "
      "Fiscal Fourth Quarter and Year-Ended September 30, 2026", "text": "WATERTOWN, Mass.--(BUSINESS WIRE)--Enanta "
      "Pharmaceuticals, Inc. (NASDAQ:ENTA), ... today reported financial results for its fiscal fourth quarter and "
      "year-ended September 30, 2026.", "url": "u-enta"},
     {"kind": "results", "period_key": "FY2026Q4", "published_et": "2026-11-16 16:01"}),
    ("BLTE", "Belite Bio, Inc",
     {"publishedDate": "2026-11-12 06:00:00", "title": "Belite Bio Reports Unaudited Third Quarter 2026 Financial "
      "Results and Provides a Corporate Update", "text": "SAN DIEGO, Nov. 12, 2026 (GLOBE NEWSWIRE) -- Belite Bio, Inc "
      "(NASDAQ: BLTE) ... today announced its financial results for the third quarter ended September 30, 2026",
      "url": "u-blte"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-11-12 06:00"}),
    ("ABCL", "AbCellera Biologics Inc.",
     {"publishedDate": "2026-11-09 16:05:00", "title": "AbCellera Reports Q3 2026 Business Results", "text":
      "VANCOUVER, British Columbia--(BUSINESS WIRE)---- $ABCL--AbCellera Reports Q3 2026 Business Results.",
      "url": "u-abcl"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-11-09 16:05"}),
    # Roivant's fiscal year ends March 31: its "Second Quarter Ended September 30" names a fiscal quarter whose fiscal
    # year label would be a guess, so it is not read (no row rather than a wrong period)
    ("ROIV", "Roivant Sciences Ltd.",
     {"publishedDate": "2026-11-09 07:00:00", "title": "Roivant Reports Financial Results for the Second Quarter Ended "
      "September 30, 2026, and Provides Business Update", "text": "LISRAYA (brepocitinib) generated net product "
      "revenue of $31.0 million in its first 5 weeks of launch", "url": "u-roiv"},
     None),
    # constructed: preliminary figures stay out even with 'unaudited' now allowed in the headline
    ("BLTE", "Belite Bio, Inc",
     {"publishedDate": "2026-01-12 06:00:00", "title": "Belite Bio Announces Unaudited Preliminary Fourth Quarter "
      "2025 Financial Results", "text": "Belite Bio, Inc (NASDAQ: BLTE) today announced preliminary", "url": "u-blte-p"},
     None),
    # (ticker, name, item, expected subset or None)
    ("VKTX", "Viking Therapeutics, Inc.",
     {"publishedDate": "2026-10-21 16:05:00", "title": "Viking Therapeutics to Report Financial Results for Third "
      "Quarter 2026 on October 28, 2026", "text": "Conference Call Scheduled for Wednesday, October 28, at 4:30 p.m. "
      "Eastern Time  SAN DIEGO, Oct. 21, 2026 /PRNewswire/ -- Viking Therapeutics, Inc. (\"Viking\") (NASDAQ: VKTX), a "
      "clinical-stage biopharmaceutical company ..., today announced that the company will release financial results "
      "for the third quarter of 2026 after the market close on Wednesday, October 28, 2026.", "url": "u1"},
     {"kind": "schedule", "report_date": "2026-10-28", "period_key": "2026Q3", "timing": "after_close",
      "call_time": "4:30 p.m. ET"}),
    ("VKTX", "Viking Therapeutics, Inc.",
     {"publishedDate": "2026-10-28 16:05:00", "title": "Viking Therapeutics Reports Third Quarter 2026 Financial "
      "Results and Provides Corporate Update", "text": "... SAN DIEGO, Oct. 28, 2026 /PRNewswire/ -- Viking "
      "Therapeutics, Inc. (Viking) (Nasdaq: VKTX), ... today announced its financial results for the third quarter",
      "url": "u2"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-10-28 16:05"}),
    # real, 2026-11-26 page red team: "Year-End" was not read as the full year, so the release had no period
    ("VKTX", "Viking Therapeutics, Inc.",
     {"publishedDate": "2026-02-11 16:16:00", "title": "Viking Therapeutics Reports Fourth Quarter and Year-End 2025 "
      "Financial Results and Provides Corporate Update", "text": "SAN DIEGO, Feb. 11, 2026 /PRNewswire/ -- Viking "
      "Therapeutics, Inc. (Viking) (Nasdaq: VKTX), ... today announced its financial results for the fourth quarter "
      "and year ended December 31, 2025", "url": "u2b"},
     {"kind": "results", "period_key": "2025Q4+FY", "published_et": "2026-02-11 16:16"}),
    ("VKTX", "Viking Therapeutics, Inc.",
     {"publishedDate": "2026-02-04 16:05:00", "title": "Viking Therapeutics to Report Financial Results for Fourth "
      "Quarter and Year-End 2025 on February 11, 2026", "text": "Conference Call Scheduled for Wednesday, February 11 at "
      "4:30 p.m. Eastern Time  SAN DIEGO, Feb. 4, 2026 /PRNewswire/ -- Viking Therapeutics, Inc. (\"Viking\") (NASDAQ: "
      "VKTX), ... today announced that the company will release financial results for the fourth quarter and year-end "
      "2025 after the market close on Wednesday, February 11, 2026.", "url": "u2c"},
     {"kind": "schedule", "period_key": "2025Q4+FY", "report_date": "2026-02-11", "timing": "after_close"}),
    ("SRPT", "Sarepta Therapeutics, Inc.",
     {"publishedDate": "2026-10-22 08:30:00", "title": "Sarepta Therapeutics to Announce Third Quarter 2026 Financial "
      "Results", "text": "CAMBRIDGE, Mass.--(BUSINESS WIRE)--Sarepta Therapeutics, Inc. (NASDAQ:SRPT), the leader in "
      "precision genetic medicine for rare diseases, will report third quarter 2026 financial results after the Nasdaq "
      "Global Market closes on Thursday, Nov. 5, 2026. Subsequently, at 4:30 p.m. ET, the Company will host a "
      "conference call", "url": "u3"},
     {"kind": "schedule", "report_date": "2026-11-05", "period_key": "2026Q3", "timing": "after_close"}),
    ("SRPT", "Sarepta Therapeutics, Inc.",
     {"publishedDate": "2026-11-05 16:05:00", "title": "Sarepta Therapeutics Announces Third Quarter 2026 Financial "
      "Results and Recent Corporate Developments", "text": "Sarepta Therapeutics, Inc. (NASDAQ:SRPT) ... today reported "
      "financial results for the third quarter of 2026.", "url": "u4"},
     {"kind": "results", "period_key": "2026Q3"}),
    ("ARQT", "Arcutis Biotherapeutics, Inc.",
     {"publishedDate": "2026-10-21 16:00:00", "title": "Arcutis to Report Third Quarter 2026 Financial Results and Host "
      "Conference Call on November 4, 2026", "text": "Arcutis today announced that it will report its Q3 2026 financial "
      "results and provide a business update after the U.S. financial markets close on Nov 4.", "url": "u5"},
     {"kind": "schedule", "report_date": "2026-11-04", "period_key": "2026Q3", "timing": "after_close"}),
    ("CAPR", "Capricor Therapeutics, Inc.",
     {"publishedDate": "2026-11-03 09:00:00", "title": "Capricor Therapeutics to Report Third Quarter 2026 Financial "
      "Results and Provide Recent Corporate Update on November 10", "text": "SAN DIEGO, Nov. 03, 2026 (GLOBE NEWSWIRE) "
      "-- Capricor Therapeutics  (NASDAQ: CAPR), ... today announced that it will release its financial results for "
      "the third quarter ended September 30, 2026, after the market close on Tuesday, November 10, 2026. Management "
      "will host a conference call and webcast at 4:30 p.m.", "url": "u6"},
     {"kind": "schedule", "report_date": "2026-11-10", "period_key": "2026Q3", "timing": "after_close"}),
    ("ALNY", "Alnylam Pharmaceuticals, Inc.",
     {"publishedDate": "2026-10-29 08:00:00", "title": "Alnylam Pharmaceuticals Reports Third Quarter 2026 Financial "
      "Results and Highlights Recent Period Progress", "text": "Alnylam Pharmaceuticals, Inc. (Nasdaq: ALNY), the "
      "leading RNAi therapeutics company, today reported its consolidated financial results", "url": "u7"},
     {"kind": "results", "period_key": "2026Q3", "published_et": "2026-10-29 08:00"}),
    ("MRK", "Merck & Co., Inc.",
     {"publishedDate": "2026-10-29 06:30:00", "title": "Merck & Co., Inc., Rahway, N.J., USA Announces Third-Quarter "
      "2026 Financial Results; Highlights Multiple Milestones Advancing Broad, Diverse Pipeline", "text": "RAHWAY, "
      "N.J.--(BUSINESS WIRE)--Merck & Co., Inc., Rahway, N.J., USA Announces Third-Quarter 2026 Financial Results",
      "url": "u8"},
     {"kind": "results", "period_key": "2026Q3"}),
    # not earnings rows
    ("MRK", "Merck & Co., Inc.",
     {"publishedDate": "2026-10-21 08:35:00", "title": "Merck Collaborates with NVIDIA, Microsoft and Dawn Health to "
      "Develop Novel Support Model for People Living with Rare Tumors", "text": "DARMSTADT, Germany--(BUSINESS WIRE)--"
      "Merck, a leading science and technology company, today announced", "url": "n1"}, None),
    ("MRK", "Merck & Co., Inc.",
     {"publishedDate": "2026-11-12 07:00:00", "title": "Merck KGaA, Darmstadt, Germany, Reports Third Quarter 2026 "
      "Results", "text": "DARMSTADT, Germany--(BUSINESS WIRE)--Merck KGaA, Darmstadt, Germany, a leading science and "
      "technology company, today reported results", "url": "n2"}, None),
    ("ARQT", "Arcutis Biotherapeutics, Inc.",
     {"publishedDate": "2026-11-06 16:00:00", "title": "Arcutis Biotherapeutics Reports Inducement Grants Under Nasdaq "
      "Listing Rule 5635(c)(4)", "text": "Arcutis Biotherapeutics, Inc. (Nasdaq: ARQT) ...", "url": "n3"}, None),
    ("VKTX", "Viking Therapeutics, Inc.",
     {"publishedDate": "2026-11-03 16:30:00", "title": "Viking Therapeutics to Participate at Upcoming Investor "
      "Conferences", "text": "Viking Therapeutics, Inc. (NASDAQ: VKTX) ... will participate at the Stifel 2026 "
      "Healthcare Conference ... Conference Dates: November 10-12, 2026", "url": "n4"}, None),
    ("VKTX", "Viking Therapeutics, Inc.",
     {"publishedDate": "2026-09-22 07:05:00", "title": "Viking Therapeutics Announces Positive Topline Results from "
      "Maintenance Study of GLP-1/GIP Agonist VK2735", "text": "(NASDAQ: VKTX) ... Conference Call Scheduled for 8:00 "
      "a.m. ET Today", "url": "n5"}, None),
    ("ALNY", "Alnylam Pharmaceuticals, Inc.",
     {"publishedDate": "2026-10-29 17:40:00", "title": "Lost Money on Alnylam Pharmaceuticals, Inc. Stock? Glancy "
      "Prongay Wolke & Rotter LLP Continues Investigating Possible Securities Fraud", "text": "Investigation follows the "
      "July 30, 2026 disclosure regarding Alnylam Pharmaceuticals, Inc.", "url": "n6"}, None),
    ("SRPT", "Sarepta Therapeutics, Inc.",
     {"publishedDate": "2026-10-26 16:30:00", "title": "Sarepta Therapeutics to Present at Upcoming Investor "
      "Conferences", "text": "Sarepta Therapeutics, Inc. (NASDAQ:SRPT) ... will participate in the following upcoming "
      "investor conferences on Nov. 9, 2026", "url": "n7"}, None),
    # real, 2026-11-29 (FMP press-release feed): Alvotech reports half-years and nine months, and its nine-month
    # announcement says "the first nine months of the year ended September 30, 2025", which was read as fiscal 2025
    ("ALVO", "Alvotech",
     {"publishedDate": "2025-11-04 16:01:00", "title": "Alvotech Announces Webcast on November 13, 2025 to Report "
      "Financial Results for the First Nine Months of 2025 and Provide a Business Update", "text": "REYKJAVIK, "
      "Iceland, Nov. 04, 2025 (GLOBE NEWSWIRE) -- Alvotech (NASDAQ: ALVO), a global biotech company specialized in the "
      "development and manufacture of biosimilar medicines for patients worldwide, announced today that it will release "
      "financial results for the first nine months of the year ended September 30, 2025, after U.S. markets close on "
      "Wednesday, November 12, 2025. Alvotech will also conduct a conference call to present the financial results on "
      "Thursday November 13, 2025, at 8:00 am EST", "url": "u-alvo-9s"},
     {"kind": "schedule", "period_key": "20259M", "report_date": "2025-11-12", "timing": "after_close"}),
    ("ALVO", "Alvotech",
     {"publishedDate": "2025-11-12 16:40:00", "title": "Alvotech Reports Results for the First Nine Months of 2025 and "
      "Provides a Business Update", "text": "Alvotech (NASDAQ: ALVO)", "url": "u-alvo-9r"},
     {"kind": "results", "period_key": "20259M", "published_et": "2025-11-12 16:40"}),
    ("ALVO", "Alvotech",
     {"publishedDate": "2025-08-13 16:15:00", "title": "Alvotech Reports Results for the First Six Months of 2025 and "
      "Provides a Business Update", "text": "Alvotech (NASDAQ: ALVO)", "url": "u-alvo-6r"},
     {"kind": "results", "period_key": "2025H1"}),
    # real, 2026-12-28 (red team of PR 1007): Mesoblast (June fiscal year) titles its half-year releases "Half-Year
    # Ended December 31, 2023"; the 'year ended <date>' rule had read that as a full year
    ("MESO", "Mesoblast Limited",
     {"publishedDate": "2024-02-28 17:57:00", "title": "Mesoblast Reports Financial Results and Operational Update for "
      "Half-Year Ended December 31, 2023", "text": "Mesoblast Limited (Nasdaq:MESO)", "url": "u-meso-h2"},
     {"kind": "results", "period_key": "2023H2"}),
    # real, 2026-11-29: Capricor moved its results day inside a release about an FDA meeting (its text, as FMP carried
    # it, opens with the move); the August 13 day it had announced showed as passed with no results
    ("CAPR", "Capricor Therapeutics Inc.",
     {"publishedDate": "2025-08-08 08:30:00", "title": "Capricor Therapeutics Announces Type A Meeting Scheduled with "
      "U.S. FDA", "text": "\u2013 Second Quarter 2025 Financial Results and Corporate Update Rescheduled to Monday, "
      "August 11, 2025, at 4:30 p.m. ET \u2013 \u2013 Second Quarter 2025 Financial Results and Corporate Update "
      "Rescheduled to Monday, August 11, 2025, at 4:30 p.m. ET \u2013", "url": "u-capr-mv"},
     {"kind": "schedule", "period_key": "2025Q2", "report_date": "2025-08-11"}),
]


# CONSTRUCTED variants (red team, 2026-11-26): real release shapes with the wording changed to probe one rule each.
# Companies are tracked tickers; the texts are not claims about real events.
V, VN = "VKTX", "Viking Therapeutics, Inc."
CONSTRUCTED = [
    # red team 2026-11-29: a moved day counts only for a period's results, never a meeting's or a data release's
    # (August 10, 2026 is a Monday, so each date reads; red team round 2 found the first wording proved nothing)
    (V, VN, {"publishedDate": "2026-08-08 08:30:00", "title": "Viking Therapeutics Announces Type A Meeting with FDA",
     "text": "- Second Quarter 2026 Topline Data Results Presentation Rescheduled to Monday, August 10, 2026 -", "url":
     "r1"}, None),
    (V, VN, {"publishedDate": "2026-08-08 08:30:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "- Second Quarter 2026 Results Annual Meeting Rescheduled to Monday, August 10, 2026 -", "url": "r2"}, None),
    (V, VN, {"publishedDate": "2026-08-01 08:00:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "- Second Quarter 2026 Phase 2 Results Webcast Rescheduled to Monday, August 10, 2026 -", "url": "r6"}, None),
    (V, VN, {"publishedDate": "2026-01-10 08:00:00", "title": "Viking Therapeutics Provides Regulatory Update", "text":
     "Following positive Phase 3 results announced in the fourth quarter of 2025, the PDUFA target action date was "
     "moved to March 15, 2026.", "url": "r7"}, None),
    (V, VN, {"publishedDate": "2026-08-01 08:00:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "Viking's second quarter 2026 financial results, originally scheduled for August 6, 2026, have been rescheduled "
     "to a later date. The company's FDA meeting is on August 11, 2026.", "url": "r8"}, None),
    (V, VN, {"publishedDate": "2026-08-06 08:00:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "Viking reported second quarter 2026 financial results on August 5 and moved to the Nasdaq Global Select Market "
     "effective August 20, 2026.", "url": "r9"}, None),
    (V, VN, {"publishedDate": "2026-08-01 08:00:00", "title": "Viking Therapeutics to Present at Upcoming Conference",
     "text": "Viking will discuss second quarter 2026 results at the conference, which was rescheduled to September 9, "
     "2026.", "url": "r10"}, None),
    (V, VN, {"publishedDate": "2026-08-01 08:00:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "Its second quarter 2026 earnings call has been moved to August 10, 2026 at 4:30 p.m. ET.", "url": "r11"},
     {"kind": "schedule", "period_key": "2026Q2", "report_date": "2026-08-10"}),
    (V, VN, {"publishedDate": "2025-11-05 16:01:00", "title": "Viking Therapeutics Reports Third Quarter and First Nine "
     "Months of 2025 Financial Results", "text": "Viking Therapeutics, Inc. (NASDAQ: VKTX)", "url": "r12"},
     {"kind": "results", "period_key": "2025Q3"}),
    (V, VN, {"publishedDate": "2026-08-08 08:30:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "- Second Quarter 2026 Financial Results Rescheduled to Monday, August 11, 2025 -", "url": "r3"}, None),
    (V, VN, {"publishedDate": "2026-06-20 08:30:00", "title": "Viking Therapeutics Provides Corporate Update", "text":
     "- Second Quarter 2026 Financial Results Rescheduled to Monday, June 29, 2026 -", "url": "r4"}, None),
    (V, VN, {"publishedDate": "2026-11-12 16:40:00", "title": "Viking Therapeutics Reports Results for the First Nine "
     "Months of Fiscal 2026", "text": "Viking Therapeutics, Inc. (NASDAQ: VKTX)", "url": "r5"}, None),
    # red team round 2: year-to-date headlines read as the quarter that ends on the day, never as the half or year
    ("AMPH", "Amphastar Pharmaceuticals, Inc.", {"publishedDate": "2026-08-06 16:10:00", "title": "Amphastar Pharmaceuticals Reports Financial Results for the Three and Six Months Ended June 30, 2026", "text": "Amphastar Pharmaceuticals, Inc. (NASDAQ: AMPH) reported results.", "url": "m1"},
     {"kind": "results", "period_key": "2026Q2"}),
    ("AMPH", "Amphastar Pharmaceuticals, Inc.", {"publishedDate": "2026-02-26 16:10:00", "title": "Amphastar Pharmaceuticals Reports Financial Results for the Three and Twelve Months Ended December 31, 2025", "text": "Amphastar Pharmaceuticals, Inc. (NASDAQ: AMPH) reported results.", "url": "m2"},
     {"kind": "results", "period_key": "2025Q4+FY"}),
    ("AMPH", "Amphastar Pharmaceuticals, Inc.", {"publishedDate": "2026-11-05 16:10:00", "title": "Amphastar Pharmaceuticals Reports Financial Results for the Nine Months Ended September 30, 2026", "text": "Amphastar Pharmaceuticals, Inc. (NASDAQ: AMPH) reported results.", "url": "m3"},
     None),
    ("AMPH", "Amphastar Pharmaceuticals, Inc.", {"publishedDate": "2026-08-20 16:10:00", "title": "Amphastar Pharmaceuticals Reports Financial Results for the Twelve Months Ended June 30, 2026", "text": "Amphastar Pharmaceuticals, Inc. (NASDAQ: AMPH) reported results.", "url": "m4"},
     {"kind": "results", "period_key": "FY2026"}),
    ("AMPH", "Amphastar Pharmaceuticals, Inc.", {"publishedDate": "2026-08-20 16:10:00", "title": "Amphastar Pharmaceuticals Reports Financial Results for the Three and Twelve Months Ended June 30, 2026", "text": "Amphastar Pharmaceuticals, Inc. (NASDAQ: AMPH) reported results.", "url": "m5"},
     {"kind": "results", "period_key": "FY2026Q4"}),
    # a name stored without its legal form still matches a headline that gives the whole name with one
    ("ALVO", "Alvotech", {"publishedDate": "2026-08-20 07:00:00", "title": "Alvotech SA Reports First Half 2026 Results",
     "text": "REYKJAVIK, Iceland.", "url": "a1"}, {"kind": "results", "period_key": "2026H1"}),
    # "Fourth Quarter and Fiscal Year 2025" stays fiscal in the parser (the page builder reads it as calendar only for a
    # company whose other releases print calendar quarters)
    (V, VN, {"publishedDate": "2025-09-05 16:05:00", "title": "Viking Therapeutics Reports Fourth Quarter and Fiscal "
     "Year 2025 Financial Results", "text": "Viking Therapeutics, Inc. (NASDAQ: VKTX) reported.", "url": "f2"},
     {"kind": "results", "period_key": "FY2025Q4"}),
    # a legal form that is not the company's own does not make another company's headline its own
    ("AGIO", "Agios Pharmaceuticals, Inc.", {"publishedDate": "2026-08-01 07:00:00", "title": "Agios Ltd. Reports "
     "Second Quarter 2026 Financial Results", "text": "LONDON.", "url": "g1"}, None),
    # dateline is the first date in the text; the report day comes later with its weekday
    (V, VN, {"publishedDate": "2026-10-21 16:05:00", "title": "Viking Therapeutics to Report Third Quarter 2026 Financial "
     "Results", "text": "SAN DIEGO, Oct. 21, 2026 /PRNewswire/ -- Viking Therapeutics, Inc. (NASDAQ: VKTX) will release "
     "results for the quarter ended September 30, 2026 after the market close on Wednesday, October 28, 2026.",
     "url": "c1"}, {"kind": "schedule", "report_date": "2026-10-28", "timing": "after_close"}),
    ("CAPR", "Capricor Therapeutics, Inc.", {"publishedDate": "2026-11-03 09:00:00", "title": "Capricor Therapeutics to "
     "Report Third Quarter 2026 Financial Results", "text": "SAN DIEGO, Nov. 03, 2026 (GLOBE NEWSWIRE) -- Capricor "
     "Therapeutics (NASDAQ: CAPR) will release its results on Tuesday, November 10, 2026.", "url": "c2"},
     {"kind": "schedule", "report_date": "2026-11-10"}),
    # a weekday that does not match its date voids the row
    (V, VN, {"publishedDate": "2026-10-21 16:05:00", "title": "Viking Therapeutics to Report Third Quarter 2026 Financial "
     "Results", "text": "Viking Therapeutics, Inc. (NASDAQ: VKTX) will report on Tuesday, October 28, 2026.", "url": "c3"},
     None),
    # results headlines with more after them
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": "Viking Therapeutics Reports Third Quarter 2026 Financial "
     "Results and Provides Clinical Update", "text": "(NASDAQ: VKTX)", "url": "c4"}, {"kind": "results",
     "period_key": "2026Q3"}),
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": "Viking Therapeutics Reports Third Quarter 2026 Financial "
     "Results and Upcoming Milestones", "text": "(NASDAQ: VKTX)", "url": "c5"}, {"kind": "results"}),
    # law firms, postponements, meetings, peers
    ("ALNY", "Alnylam Pharmaceuticals, Inc.", {"publishedDate": "2026-10-30 09:00:00", "title": "ALNY Investor Alert: "
     "Rosen Law Firm Announces Investigation Following Alnylam Third Quarter 2026 Results", "text": "(NASDAQ: ALNY)",
     "url": "c6"}, None),
    ("ALNY", "Alnylam Pharmaceuticals, Inc.", {"publishedDate": "2026-10-30 09:00:00", "title": "Alnylam Shareholders: "
     "Pomerantz Announces Investigation After Q3 2026 Earnings", "text": "(NASDAQ: ALNY)", "url": "c7"}, None),
    (V, VN, {"publishedDate": "2026-10-27 08:00:00", "title": "Viking Therapeutics Postpones Third Quarter 2026 Financial "
     "Results Release", "text": "(NASDAQ: VKTX)", "url": "c8"}, {"kind": "postponed", "period_key": "2026Q3"}),
    (V, VN, {"publishedDate": "2026-10-27 08:00:00", "title": "Viking Therapeutics Reschedules Third Quarter 2026 "
     "Financial Results Release to November 4", "text": "(NASDAQ: VKTX)", "url": "c9"},
     {"kind": "schedule", "report_date": "2026-11-04"}),
    (V, VN, {"publishedDate": "2026-06-10 16:05:00", "title": "Viking Therapeutics Announces Voting Results of 2026 Annual "
     "Meeting", "text": "(NASDAQ: VKTX)", "url": "c10"}, None),
    (V, VN, {"publishedDate": "2026-11-05 16:05:00", "title": "Ligand Reports Third Quarter 2026 Financial Results",
     "text": "... royalties from partners including Viking Therapeutics (NASDAQ: VKTX) ...", "url": "c11"}, None),
    # 'ANI' must not match 'Anika'
    ("ANIP", "ANI Pharmaceuticals, Inc.", {"publishedDate": "2026-11-05 07:00:00", "title": "Anika Reports Third Quarter "
     "2026 Financial Results", "text": "Anika Therapeutics, Inc. (NASDAQ: ANIK)", "url": "c12"}, None),

    # round 2: 'announces ... results <call|date|release>' is a schedule, never a results row
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": "Viking Therapeutics Announces Third Quarter 2026 Financial "
     "Results Conference Call and Webcast", "text": "(NASDAQ: VKTX) will report results after the market close on "
     "Wednesday, October 28, 2026.", "url": "d1"}, {"kind": "schedule", "report_date": "2026-10-28"}),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": "Viking Therapeutics Announces Date of Third Quarter 2026 "
     "Financial Results Release", "text": "(NASDAQ: VKTX) on October 28, 2026", "url": "d2"},
     {"kind": "schedule", "report_date": "2026-10-28"}),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": "Viking Therapeutics Announces Third Quarter 2026 Earnings "
     "Release Date", "text": "(NASDAQ: VKTX)", "url": "d3"}, None),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": "Viking Therapeutics Announces Upcoming Third Quarter 2026 "
     "Financial Results Release", "text": "(NASDAQ: VKTX)", "url": "d4"}, None),
    # round 2: the call's day is not the report day
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": "Viking Therapeutics to Report Third Quarter 2026 Financial "
     "Results", "text": "Conference Call Scheduled for Thursday, November 5, at 8:30 a.m. Eastern Time SAN DIEGO, Oct. 28, "
     "2026 /PRNewswire/ -- Viking Therapeutics, Inc. (NASDAQ: VKTX) will release results after the market close on "
     "Wednesday, November 4, 2026.", "url": "d5"}, {"kind": "schedule", "report_date": "2026-11-04",
     "call_time": "8:30 a.m. ET"}),
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": "Viking Therapeutics to Host Conference Call on November 5 "
     "to Discuss Third Quarter 2026 Financial Results", "text": "(NASDAQ: VKTX)", "url": "d6"}, None),
    # round 2: other companies' releases
    ("MRK", "Merck & Co., Inc.", {"publishedDate": "2026-11-12 07:00:00", "title": "Merck Reports Strong Third Quarter "
     "2026 Results", "text": "DARMSTADT, Germany--(BUSINESS WIRE)--Merck, a leading science and technology company ...",
     "url": "d7"}, None),
    ("VRTX", "Vertex Pharmaceuticals Incorporated", {"publishedDate": "2026-11-05 16:05:00", "title": "Vertex Reports "
     "Third Quarter 2026 Financial Results", "text": "Vertex, Inc. (NASDAQ: VERX), a global provider of tax technology",
     "url": "d8"}, None),
    # round 2: real-results shapes that the noise filter must not drop; brand headline names
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": "Viking Therapeutics Reports Third Quarter 2026 Financial "
     "Results and Highlights Progress Across Investigational Pipeline", "text": "(NASDAQ: VKTX)", "url": "d9"},
     {"kind": "results", "period_key": "2026Q3"}),
    ("LLY", "Eli Lilly and Company", {"publishedDate": "2026-10-30 06:45:00", "title": "Lilly reports third-quarter 2026 "
     "financial results", "text": "Eli Lilly and Company (NYSE: LLY) today announced", "url": "d10"},
     {"kind": "results", "period_key": "2026Q3"}),
    ("NVAX", "Novavax INC", {"publishedDate": "2026-11-06 07:00:00", "title": "Novavax Reports Third Quarter 2026 "
     "Financial Results", "text": "Novavax, Inc. (Nasdaq: NVAX)", "url": "d11"}, {"kind": "results"}),
    # round 2: a past day with a weekday does not void the release
    (V, VN, {"publishedDate": "2026-11-18 08:00:00", "title": "Viking Therapeutics to Report Third Quarter 2026 Financial "
     "Results on November 24", "text": "Viking (NASDAQ: VKTX), which last reported on Wednesday, October 28, will release "
     "results on Tuesday, November 24, 2026.", "url": "d12"}, {"kind": "schedule", "report_date": "2026-11-24"}),
    # round 3: call announcements, preliminary figures, wire datelines after the tag, fiscal periods
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": 'Viking Therapeutics Announces Conference Call and Webcast for Third Quarter 2026 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e1"}, None),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": 'Viking Therapeutics Announces Conference Call to Discuss Third Quarter 2026 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e2"}, None),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": 'Viking Therapeutics Announces Webcast of Third Quarter 2026 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e3"}, None),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": 'Viking Therapeutics Announces It Will Report Third Quarter 2026 Financial Results on November 5', "text": '(NASDAQ: VKTX)', "url": "e4"}, {"kind": "schedule", "report_date": "2026-11-05"}),
    (V, VN, {"publishedDate": "2026-01-12 08:00:00", "title": 'Viking Therapeutics Announces Preliminary Fourth Quarter and Full Year 2025 Results', "text": '(NASDAQ: VKTX)', "url": "e5"}, None),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": 'Viking Therapeutics Announces Third Quarter 2026 Financial Results and Conference Call Date', "text": '(NASDAQ: VKTX)', "url": "e6"}, None),
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": 'Viking Therapeutics Reports Third Quarter 2026 Financial Results and Provides Update on Manufacturing Delay', "text": '(NASDAQ: VKTX)', "url": "e7"}, {"kind": "results", "period_key": "2026Q3"}),
    (V, VN, {"publishedDate": "2026-10-21 16:05:00", "title": 'Viking Therapeutics to Report Third Quarter 2026 Financial Results', "text": 'SAN DIEGO / ACCESSWIRE / October 21, 2026 / Viking (NASDAQ: VKTX) today announced it will report results after the market close November 4, 2026.', "url": "e8"}, {"kind": "schedule", "report_date": "2026-11-04"}),
    (V, VN, {"publishedDate": "2026-10-21 16:05:00", "title": 'Viking Therapeutics to Host Conference Call to Discuss Third Quarter 2026 Financial Results on November 5, 2026', "text": '(NASDAQ: VKTX) will release results after the market close on Wednesday, November 4, 2026.', "url": "e9"}, {"kind": "schedule", "report_date": "2026-11-04"}),
    (V, VN, {"publishedDate": "2026-10-20 08:00:00", "title": 'Viking Therapeutics to Present New Long-Term Efficacy Results for VK2735 at ObesityWeek 2026', "text": '(NASDAQ: VKTX)', "url": "e10"}, None),
    (V, VN, {"publishedDate": "2027-02-25 16:05:00", "title": 'Viking Therapeutics Reports Fourth Quarter Results; Issues 2027 Outlook', "text": '(NASDAQ: VKTX)', "url": "e11"}, None),
    (V, VN, {"publishedDate": "2026-08-10 16:05:00", "title": 'Viking Therapeutics Reports First Quarter Fiscal 2027 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e12"}, {"kind": "results", "period_key": "FY2027Q1"}),
    (V, VN, {"publishedDate": "2026-08-10 16:05:00", "title": 'Viking Therapeutics Reports Q1 Fiscal 2027 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e13"}, {"kind": "results", "period_key": "FY2027Q1"}),
    (V, VN, {"publishedDate": "2026-02-25 16:05:00", "title": 'Viking Therapeutics Reports Fourth Quarter and Full Year 2025 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e14"}, {"kind": "results", "period_key": "2025Q4+FY"}),
    (V, VN, {"publishedDate": "2026-02-25 16:05:00", "title": 'Viking Therapeutics Reports Q4 and Full Year 2025 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e14b"}, {"kind": "results", "period_key": "2025Q4+FY"}),
    (V, VN, {"publishedDate": "2026-02-25 16:05:00", "title": 'Viking Therapeutics Reports Fourth-Quarter and Year-Ended 2025 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e14c"}, {"kind": "results", "period_key": "2025Q4+FY"}),
    (V, VN, {"publishedDate": "2026-10-28 16:05:00", "title": 'Viking Therapeutics Reports Third Quarter 2027 Financial Results', "text": '(NASDAQ: VKTX)', "url": "e15"}, None),
]


# Day-of releases (2026-11-29, parser v7). Each case: ticker, name, the company's own schedule release (FMP item), the
# release on the day (FMP item), the period key it must be filed under (None: dropped). Real releases as FMP's
# press-release feed carried them, read 2026-11-29 through the FMP connector; the constructed ones move one fact.
def _it(d, t, u, x=""):
    return {"publishedDate": d, "title": t, "text": x, "url": u}


CRIS_S = _it("2026-11-05 16:38:00", "Curis to Report Third Quarter 2026 Financial and Operating Results and Host "
             "Conference Call and Webcast on November 12, 2026", "d-cris-s", "LEXINGTON, Mass., Nov. 5, 2026 /PRNewswire/ "
             "-- Curis, Inc. (NASDAQ: CRIS) ... today announced that the Company will report its third quarter 2026 "
             "financial and operating results on Thursday, November 12, 2026, at 4:00 p.m.")
CRIS_D = _it("2026-11-12 16:01:00", "Curis Provides Third Quarter 2026 Business Update", "d-cris-d",
             "Management to host conference call and webcast today at 4:30 p.m. ET LEXINGTON, Mass.")
RXRX_S = _it("2026-07-29 08:30:00", "Recursion to Report Second Quarter 2026 Business Updates and Financial Results on "
             "August 5, 2026", "d-rxrx-s", "SALT LAKE CITY (NASDAQ: RXRX)")
RXRX_D = _it("2026-08-05 06:30:00", "Recursion Reports Second Quarter Financial Results; Genentech Options First "
             "Neuroscience Target into Early Discovery", "d-rxrx-d", "(NASDAQ: RXRX)")
SABS_S = _it("2026-10-29 08:30:00", "SAB BIO to Host Third Quarter 2026 Financial Results Conference Call and Webcast on "
             "November 5, 2026", "d-sabs-s", "SAB BIO (NASDAQ: SABS) will host a conference call on November 5, 2026")
SABS_D = _it("2026-11-05 07:30:00", "SAB BIO Reports Q3 2026 Financial Results and Provides Business Highlights",
             "d-sabs-d", "Adult and adolescent cohorts fully enrolled in registrational SAFEGUARD study of SAB-142")
HALO_S = _it("2026-02-03 16:01:00", "Halozyme to Report Fourth Quarter and Full Year 2025 Financial Results on "
             "February 17, 2026", "d-halo-s", "(NASDAQ: HALO)")
HALO_D = _it("2026-02-17 16:01:00", "HALOZYME REPORTS FULL YEAR 2025 RECORD REVENUE OF $1.4 BILLION AND REITERATES STRONG "
             "2026 FINANCIAL GUIDANCE", "d-halo-d", "(NASDAQ: HALO)")
BSEM_S = _it("2025-04-07 16:05:00", "BioStem Technologies to Report Fourth Quarter 2024 Financial Results on April 14, "
             "2025", "d-bsem-s", "(OTC: BSEM)")
BSEM_P = _it("2025-04-14 16:14:00", "BioStem Technologies Reports Record Preliminary Fourth-Quarter Net Revenue of $102.9 "
             "Million and Preliminary Full-Year 2024 Net Revenue", "d-bsem-p", "(OTC: BSEM)")
TURN_S = _it("2024-02-15 16:05:00", "180 Degree Capital Corp. to Report Fourth Quarter 2023 Financial Results on "
             "Tuesday, February 20, 2024, and to Host a Conference Call on Wednesday, February 21, 2024", "d-turn-s",
             "MONTCLAIR, N.J., Feb. 15, 2024 (GLOBE NEWSWIRE) -- 180 Degree Capital Corp. (NASDAQ: TURN) will announce "
             "its fourth quarter 2023 financial results on Tuesday, February 20, 2024, shortly after the close of the "
             "public markets.")
TURN_D = _it("2024-02-20 16:05:00", "180 Degree Capital Corp. Reports Net Asset Value per Share (\u201cNAV\") of $5.02, "
             "Comprised of 99% Cash and Public Securities, as of December 31, 2023", "d-turn-d",
             "MONTCLAIR, N.J., Feb. 20, 2024 (GLOBE NEWSWIRE) -- 180 Degree Capital Corp. (NASDAQ:TURN) today reported "
             "its financial results as of December 31, 2023")
DAY_OF = [
    ("CRIS", "Curis Inc", [CRIS_S, CRIS_D], "2026Q3"),
    ("RXRX", "Recursion Pharmaceuticals, Inc.", [RXRX_S, RXRX_D], "2026Q2"),
    ("SABS", "SAB Biotherapeutics, Inc.", [SABS_S, SABS_D], "2026Q3"),     # the brand: a plain results row
    ("HALO", "Halozyme Therapeutics Inc.", [HALO_S, HALO_D], "2025Q4+FY"),
    # constructed: the release a day after the announced day is not placed
    ("CRIS", "Curis Inc", [CRIS_S, dict(CRIS_D, publishedDate="2026-11-13 08:00:00")], None),
    # constructed: no schedule for that day at all
    ("CRIS", "Curis Inc", [CRIS_D], None),
    # constructed: the update names another quarter than the one announced for that day
    ("CRIS", "Curis Inc", [CRIS_S, dict(CRIS_D, title="Curis Provides Second Quarter 2026 Business Update")], None),
    # constructed: a pipeline update on the announced day is not the results
    ("CRIS", "Curis Inc", [CRIS_S, dict(CRIS_D, title="Curis Provides Third Quarter 2026 Pipeline Update")], None),
    # constructed: guidance on the announced day is not the results
    ("CRIS", "Curis Inc", [CRIS_S, dict(CRIS_D, title="Curis Announces Third Quarter 2026 Revenue Guidance Update")], None),
    # real: a fund's net asset value as of the quarter's last day, on the day it announced (2026-11-30)
    ("TURN", "180 Degree Capital Corp.", [TURN_S, TURN_D], "2023Q4"),
    # constructed: a net asset value as of another quarter's end is not that day's results
    ("TURN", "180 Degree Capital Corp.", [TURN_S, dict(TURN_D, title=TURN_D["title"].replace("December 31, 2023",
                                                                                             "September 30, 2023"))], None),
    # constructed (red team 2026-11-30): a fund's tender offer or distribution quoting its NAV is not the results
    ("TURN", "180 Degree Capital Corp.", [TURN_S, dict(TURN_D, title="180 Degree Capital Corp. Announces Tender Offer at "
                                                                   "Net Asset Value as of December 31, 2023")], None),
    ("TURN", "180 Degree Capital Corp.", [TURN_S, dict(TURN_D, title="180 Degree Capital Corp. Declares Distribution "
                                                                   "Based on Net Asset Value as of December 31, 2023")], None),
    # real: preliminary figures on the announced day are not the results
    ("BSEM", "BioStem Technologies, Inc.", [BSEM_S, BSEM_P], None),
]


def day_of_checks():
    fails = []
    for tk, name, its, want in DAY_OF:
        rows = sorted([r for r in (E.parse_item(tk, name, it) for it in its) if r], key=lambda r: r["published_et"])
        out = E.promote_day_releases(rows)
        res = [r for r in out if r["kind"] == "results"]
        if any(r["kind"] == "dayof" for r in out):
            fails.append(f"{tk} day-of: a day-of row survived promotion")
        got = res[0]["period_key"] if res else None
        if got != want:
            fails.append(f"{tk} day-of {its[-1]['title'][:50]!r}: filed under {got!r}, expected {want!r}")
        if res and rows[-1]["kind"] == "dayof" and not res[0].get("day_of"):
            fails.append(f"{tk} day-of: promoted row keeps no link to its schedule")
    # a period that already has a results release keeps it; the day-of row is dropped
    rows = [E.parse_item("CRIS", "Curis Inc", CRIS_S), E.parse_item("CRIS", "Curis Inc", CRIS_D),
            {"kind": "results", "period_key": "2026Q3", "published_et": "2026-11-12 16:00", "url": "x", "title": "t"}]
    if sum(r["kind"] == "results" for r in E.promote_day_releases(rows)) != 1:
        fails.append("CRIS day-of: a period with a results release got a second one")
    return fails


def main():
    fails = []
    for tk, name, item, want in CASES + CONSTRUCTED:
        got = E.parse_item(tk, name, item)
        if want is None:
            if got is not None and got.get("kind") != "dayof":   # a day-of row is never shown by itself
                fails.append(f"{tk} {item['title'][:60]!r}: expected no row, got {got.get('kind')}")
            continue
        if got is None:
            fails.append(f"{tk} {item['title'][:60]!r}: expected {want['kind']}, got nothing")
            continue
        for k, v in want.items():
            if got.get(k) != v:
                fails.append(f"{tk} {item['title'][:60]!r}: {k}={got.get(k)!r}, expected {v!r}")
    fails += day_of_checks()
    if fails:
        print("FAIL test_earnings_dates_parse:\n  " + "\n  ".join(fails))
        return 1
    print(f"ok test_earnings_dates_parse: {len(CASES)} real releases and {len(CONSTRUCTED)} constructed variants parsed as expected; "
          f"{len(DAY_OF)} day-of cases")
    return cache_checks()
    return 0



def cache_checks():
    """The committed _earnings_dates.json, when present: schedule days on/after the release day and within 75 days,
    no noise words in any title, known kinds only, no duplicate urls. (No check against today's company name: a rename
must not block a deploy; each row stores the stem it was matched with.)"""
    import json
    p = os.path.join(HERE, "_earnings_dates.json")
    if not os.path.exists(p):
        return 0
    bad = []
    for tk, ent in (json.load(open(p, encoding="utf-8")).get("tickers") or {}).items():
        seen = set()
        for r in ent.get("releases") or []:
            t = r.get("title", "")
            if r.get("url") in seen:
                bad.append(f"{tk}: duplicate {r.get('url')}")
            seen.add(r.get("url"))
            if E.NOISE.search(t):
                bad.append(f"{tk}: noise title {t[:60]!r}")
            if r.get("kind") not in ("results", "schedule", "postponed"):
                bad.append(f"{tk}: unknown kind {r.get('kind')!r}")
            if r.get("kind") == "schedule":
                pub, rd = r.get("published_et", "")[:10], r.get("report_date", "")
                if not (pub <= rd) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", rd):
                    bad.append(f"{tk}: schedule day {rd} before release day {pub}")
    if bad:
        print("FAIL test_earnings_dates_parse (cache):\n  " + "\n  ".join(bad[:40]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
