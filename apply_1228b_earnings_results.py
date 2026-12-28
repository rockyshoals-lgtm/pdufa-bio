# -*- coding: utf-8 -*-
"""apply_1228b_earnings_results.py -- results releases the newswire feed missed for 12 still-listed companies.

OMW 2026-12-28. The Dec 27 earnings currency audit found 12 companies whose /earnings/<TICKER> page gave a stale
"latest results" line because the feed never read their later results releases (headlines with no year, "Financials"
in place of "Financial Results", a guidance headline, "Quarter Ended June 30" in place of a quarter name, or a
Mesoblast headline that names a product). Each entry below was read by hand on the company's own release
(GlobeNewswire, ACCESS Newswire, the company newsroom, or the SEC copy of the release, 8-K exhibit 99.1). Times are
Eastern: GlobeNewswire prints "ET"; Corcept's newsroom prints EST or EDT; Ironwood's newsroom feed prints the UTC
offset (-0400 in August, -0500 in November), so 07:05 is the local Eastern time printed. ACCESS Newswire prints a time
with no zone, so the Jaguar rows carry the day only; the AIM second-quarter 2026 row carries the day only (the SEC copy
prints no time). Mesoblast's GlobeNewswire URLs carry the next day's UTC date; the dates below are the printed ET dates.

Results releases added (ticker, period key, published ET, source):
  CORT 2025Q1    2025-05-05 16:05  ir.corcept.com "May 5, 2025 at 4:05 PM EDT"
  CORT 2025Q2    2025-07-31 16:05  ir.corcept.com "July 31, 2025 at 4:05 PM EDT"
  CORT 2025Q3    2025-11-04 16:05  ir.corcept.com "November 4, 2025 at 4:05 PM EST"
  CORT 2026Q2    2026-07-29 16:05  ir.corcept.com "July 29, 2026 at 4:05 PM EDT"
  CORT 2026Q3    2026-11-03 16:05  ir.corcept.com "November 3, 2026 at 4:05 PM EST"
  JAGX 2024FY    2025-03-31        ACCESS Newswire, "year ended December 31, 2024" (day only)
  JAGX 2025Q1    2025-05-15        ACCESS Newswire (day only)
  JAGX 2025Q2    2025-08-14        ACCESS Newswire (day only)
  JAGX 2025Q3    2025-11-17        ACCESS Newswire (day only)
  JAGX 2025FY    2026-04-07        ACCESS Newswire, "Jaguar Health Reports 2025 Financials" (day only)
  JAGX 2026Q1    2026-05-20        ACCESS Newswire (day only)
  JAGX 2026Q2    2026-08-19        ACCESS Newswire (day only)
  JAGX 2026Q3    2026-11-16        ACCESS Newswire (day only)
  CMPX 2024FY    2025-02-27 08:00  GlobeNewswire
  CMPX 2025Q1    2025-05-08 08:00  GlobeNewswire
  CMPX 2025FY    2026-03-05 07:30  GlobeNewswire
  CMPX 2026Q2    2026-08-06 07:30  GlobeNewswire
  CMPX 2026Q3    2026-11-09 08:00  GlobeNewswire
  IRWD 2026Q2    2026-08-06 07:05  investor.ironwoodpharma.com (feed pubDate 07:05 -0400)
  IRWD 2026Q3    2026-11-05 07:05  investor.ironwoodpharma.com (feed pubDate 07:05 -0500; text read on the 8-K EX-99.1)
  NAMS 2025Q1    2025-05-08 08:00  GlobeNewswire
  NAMS 2025Q2    2025-08-06 07:00  GlobeNewswire
  NAMS 2025Q3    2025-11-05 08:00  GlobeNewswire
  NAMS 2026Q1    2026-05-07 07:00  GlobeNewswire
  NAMS 2026Q2    2026-08-05 07:00  GlobeNewswire
  NAMS 2026Q3    2026-11-04 07:30  GlobeNewswire
  VYGR 2024Q4+FY 2025-03-11 16:01  GlobeNewswire
  VYGR 2025Q1    2025-05-06 16:01  GlobeNewswire
  VYGR 2025Q4+FY 2026-03-09 16:01  GlobeNewswire
  VYGR 2026Q2    2026-08-06 16:01  GlobeNewswire
  VYGR 2026Q3    2026-11-05 16:01  GlobeNewswire
  VTVT 2024Q4+FY 2025-03-20 17:35  GlobeNewswire
  VTVT 2025Q1    2025-05-15 16:01  GlobeNewswire
  VTVT 2026Q3    2026-11-05 16:01  GlobeNewswire
  AIM  2024Q4+FY 2025-03-27 08:05  GlobeNewswire
  AIM  2026Q2    2026-08-10        SEC 8-K EX-99.1 (day only)
  AIM  2026Q3    2026-11-13 08:30  GlobeNewswire
  IMVT FY2025Q3  2025-02-06 06:30  GlobeNewswire, fiscal third quarter ended December 31, 2024
  IMVT FY2026Q1  2025-08-11 07:00  GlobeNewswire, fiscal first quarter ended June 30, 2025
  IMVT FY2026Q2  2025-11-10 07:00  GlobeNewswire, second quarter ended September 30, 2025
  IMVT FY2026Q3  2026-02-06 07:00  GlobeNewswire, third quarter ended December 31, 2025
  IMVT FY2027Q1  2026-08-06 07:00  GlobeNewswire, first fiscal quarter ended June 30, 2026
  IMVT FY2027Q2  2026-11-09 07:00  GlobeNewswire, second fiscal quarter ended September 30, 2026
  MESO 2024H2    2025-02-26 17:30  GlobeNewswire, half-year ended December 31, 2024
  MESO FY2025Q3  2025-04-29 20:53  GlobeNewswire, Appendix 4C activity report, quarter ended March 31, 2025
  MESO FY2025    2025-08-28 20:24  GlobeNewswire, period ended June 30, 2025
  MESO FY2026Q1  2025-10-19 19:48  GlobeNewswire, Appendix 4C activity report, quarter ended September 30, 2025
  MESO 2025H2    2026-02-26 19:42  GlobeNewswire, half-year ended December 31, 2025
  MESO FY2026Q3  2026-04-29 20:55  GlobeNewswire, Appendix 4C activity report, quarter ended March 31, 2026
  MESO FY2026    2026-08-26 20:32  GlobeNewswire, period ended June 30, 2026 (FY2026)
  MESO FY2027Q1  2026-10-28 20:19  GlobeNewswire, Appendix 4C activity report, quarter ended September 30, 2026
  ADAG 2025H1    2025-08-12 16:05  GlobeNewswire, six months ended June 30, 2025
  ADAG 2026H1    2026-08-12 07:30  GlobeNewswire, six months ended June 30, 2026

Mesoblast (June fiscal year) reports half-year and full-year results and files an ASX quarterly activity report
(Appendix 4C) with revenue and cash flow each quarter. The half-year results are keyed as the calendar half they cover
(July to December, "2024H2"), the full year as "FY2025", and the September and March quarter activity reports as
fiscal quarters. The December and June quarter activity reports are left out: the half-year and full-year results
releases that follow them a month later cover those quarters, and two releases on one period would show the earlier,
thinner one.

Status: ARTV gets a "note". Artiva and Pinnacle Medicines announced a definitive all-stock merger agreement on
December 11, 2026 (GlobeNewswire 06:30 ET), the combined company to operate as Pinnacle Medicines, expected to close
in the first half of 2027. Artiva put out no third-quarter 2026 results release (its October 27, 2026 release halted
AlloNK and gave preliminary cash; the quarter was reported on Form 10-Q), so its "latest results release" line is
unchanged and gets no /corrections entry.

Not found: AIM put out no results release for Q1 2025, full year 2025 or Q1 2026 that this run could find (10-Q and
10-K only; the April 13, 2026 "Routine Update on Annual Filings" and the May 19, 2026 equity release are not results
releases). No company here has announced its next results day in a release read through December 28, 2026.

Each page whose "latest results" line changes gets one /corrections entry dated 2026-12-28.
Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2026-12-28"


def R(tk, key, period, pub, site, stem, title, url, read):
    return {"ticker": tk, "kind": "results", "period": period, "period_key": key, "published_et": pub,
            "report_date": None, "call_time": None, "timing": None, "timing_words": None, "site": site,
            "stem": stem, "title": title, "url": url, "read_by_hand": read.replace("{DAY}", DAY)}


RESULTS = [
    R('VYGR', '2024Q4+FY', 'Fourth Quarter and Full Year 2024', '2025-03-11 16:01', 'globenewswire.com', 'Voyager',
      'Voyager Reports Fourth Quarter and Full Year 2024 Financial and Operating Results',
      'https://www.globenewswire.com/news-release/2025/03/11/3040977/0/en/Voyager-Reports-Fourth-Quarter-and-Full-Year-2024-Financial-and-Operating-Results.html',
      '{DAY}: GlobeNewswire header "March 11, 2025 16:01 ET"; headline "Voyager Reports Fourth Quarter and Full Year 2024 Financial and Operating Results"; period line "today reported fourth quarter and full year 2024 financial and operating results"'),
    R('VYGR', '2025Q1', 'First Quarter 2025', '2025-05-06 16:01', 'globenewswire.com', 'Voyager',
      'Voyager Reports First Quarter 2025 Financial and Operating Results',
      'https://www.globenewswire.com/news-release/2025/05/06/3075495/36461/en/Voyager-Reports-First-Quarter-2025-Financial-and-Operating-Results.html',
      '{DAY}: GlobeNewswire header "May 06, 2025 16:01 ET"; headline "Voyager Reports First Quarter 2025 Financial and Operating Results"; period line "today reported first quarter 2025 financial and operating results."'),
    R('VYGR', '2025Q4+FY', 'Fourth Quarter and Full Year 2025', '2026-03-09 16:01', 'globenewswire.com', 'Voyager',
      'Voyager Reports Fourth Quarter and Full Year 2025 Financial and Operating Results',
      'https://www.globenewswire.com/news-release/2026/03/09/3252283/0/en/Voyager-Reports-Fourth-Quarter-and-Full-Year-2025-Financial-and-Operating-Results.html',
      '{DAY}: GlobeNewswire header "March 09, 2026 16:01 ET"; headline "Voyager Reports Fourth Quarter and Full Year 2025 Financial and Operating Results"; period line "today reported fourth quarter and full year 2025 financial and operating results"'),
    R('VYGR', '2026Q2', 'Second Quarter 2026', '2026-08-06 16:01', 'globenewswire.com', 'Voyager',
      'Voyager Reports Second Quarter 2026 Financial and Operating Results',
      'https://www.globenewswire.com/news-release/2026/08/06/3340674/36461/en/Voyager-Reports-Second-Quarter-2026-Financial-and-Operating-Results.html',
      '{DAY}: GlobeNewswire header "August 06, 2026 16:01 ET"; headline "Voyager Reports Second Quarter 2026 Financial and Operating Results"; period line "today reported second quarter 2026 financial and operating results."'),
    R('VYGR', '2026Q3', 'Third Quarter 2026', '2026-11-05 16:01', 'globenewswire.com', 'Voyager',
      'Voyager Reports Third Quarter 2026 Financial and Operating Results',
      'https://www.globenewswire.com/news-release/2026/11/05/3397004/0/en/voyager-reports-third-quarter-2026-financial-and-operating-results.html',
      '{DAY}: GlobeNewswire header "November 05, 2026 16:01 ET"; headline "Voyager Reports Third Quarter 2026 Financial and Operating Results"; period line "today reported third quarter 2026 financial and operating results."'),
    R('VTVT', '2024Q4+FY', 'Fourth Quarter and Full Year 2024', '2025-03-20 17:35', 'globenewswire.com', 'vTv Therapeutics',
      'vTv Therapeutics Announces 2024 Fourth Quarter and Full Year Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2025/03/20/3046773/0/en/vTv-Therapeutics-Announces-2024-Fourth-Quarter-and-Full-Year-Financial-Results-and-Provides-Corporate-Update.html',
      '{DAY}: GlobeNewswire header "March 20, 2025 17:35 ET"; headline "vTv Therapeutics Announces 2024 Fourth Quarter and Full Year Financial Results and Provides Corporate Update"; period line "today reported financial results for the fourth quarter and year ended December 31, 2024"'),
    R('VTVT', '2025Q1', 'First Quarter 2025', '2025-05-15 16:01', 'globenewswire.com', 'vTv Therapeutics',
      'vTv Therapeutics Announces 2025 First Quarter Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2025/5/15/3082626/0/en/vtv-therapeutics-announces-2025-first-quarter-financial-results-and-provides-corporate-update.html',
      '{DAY}: GlobeNewswire header "May 15, 2025 16:01 ET"; headline "vTv Therapeutics Announces 2025 First Quarter Financial Results and Provides Corporate Update"; period line "today reported financial results for the first quarter ended March 31, 2025"'),
    R('VTVT', '2026Q3', 'Third Quarter 2026', '2026-11-05 16:01', 'globenewswire.com', 'vTv Therapeutics',
      'vTv Therapeutics Reports Third Quarter 2026 Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2026/11/05/3397006/0/en/index.html',
      '{DAY}: GlobeNewswire header "November 05, 2026 16:01 ET"; headline "vTv Therapeutics Reports Third Quarter 2026 Financial Results and Provides Corporate Update"; period line "reported financial results for the third quarter ended September 30, 2026"'),
    R('CORT', '2025Q1', 'first quarter 2025', '2025-05-05 16:05', 'ir.corcept.com', 'Corcept Therapeutics',
      'Corcept Therapeutics Announces First Quarter Financial Results and Provides Corporate Update',
      'https://ir.corcept.com/news-releases/news-release-details/corcept-therapeutics-announces-first-quarter-financial-results-2',
      '{DAY}: ir.corcept.com "May 5, 2025 at 4:05 PM EDT"; headline "Corcept Therapeutics Announces First Quarter Financial Results and Provides Corporate Update"; period line "today reported its results for the quarter ended March 31, 2025."'),
    R('CORT', '2025Q2', 'second quarter 2025', '2025-07-31 16:05', 'ir.corcept.com', 'Corcept Therapeutics',
      'Corcept Therapeutics Announces Second Quarter Financial Results and Provides Corporate Update',
      'https://ir.corcept.com/news-releases/news-release-details/corcept-therapeutics-announces-second-quarter-financial-3',
      '{DAY}: ir.corcept.com "July 31, 2025 at 4:05 PM EDT"; headline "Corcept Therapeutics Announces Second Quarter Financial Results and Provides Corporate Update"; period line "today reported its results for the quarter ended June 30, 2025."'),
    R('CORT', '2025Q3', 'third quarter 2025', '2025-11-04 16:05', 'ir.corcept.com', 'Corcept Therapeutics',
      'Corcept Therapeutics Announces Third Quarter Financial Results, Oncology Development Programs and Provides Corporate Update',
      'https://ir.corcept.com/news-releases/news-release-details/corcept-therapeutics-announces-third-quarter-financial-results-4',
      '{DAY}: ir.corcept.com "November 4, 2025 at 4:05 PM EST"; headline "Corcept Therapeutics Announces Third Quarter Financial Results, Oncology Development Programs and Provides Corporate Update"; period line "today reported its results for the quarter ended September 30, 2025."'),
    R('CORT', '2026Q2', 'second quarter 2026', '2026-07-29 16:05', 'ir.corcept.com', 'Corcept Therapeutics',
      'Corcept Therapeutics Announces Second Quarter Financial Results and Provides Corporate Update',
      'https://ir.corcept.com/news-releases/news-release-details/corcept-therapeutics-announces-second-quarter-financial-4',
      '{DAY}: ir.corcept.com "July 29, 2026 at 4:05 PM EDT"; headline "Corcept Therapeutics Announces Second Quarter Financial Results and Provides Corporate Update"; period line "today reported its results for the quarter ended June 30, 2026."'),
    R('CORT', '2026Q3', 'third quarter 2026', '2026-11-03 16:05', 'ir.corcept.com', 'Corcept Therapeutics',
      'Corcept Therapeutics Announces Third Quarter Financial Results and Provides Corporate Update',
      'https://ir.corcept.com/news-releases/news-release-details/corcept-therapeutics-announces-third-quarter-financial-results-5',
      '{DAY}: ir.corcept.com "November 3, 2026 at 4:05 PM EST"; headline "Corcept Therapeutics Announces Third Quarter Financial Results and Provides Corporate Update"; period line "today reported its results for the third quarter." (no "quarter ended" line)'),
    R('IRWD', '2026Q2', 'second quarter 2026', '2026-08-06 07:05', 'investor.ironwoodpharma.com', 'Ironwood Pharmaceuticals',
      'Ironwood Pharmaceuticals Raises 2026 Full-Year Financial Guidance Building on Strong Second Quarter Results',
      'https://investor.ironwoodpharma.com/press-releases/press-release-details/2026/Ironwood-Pharmaceuticals-Raises-2026-Full-Year-Financial-Guidance-Building-on-Strong-Second-Quarter-Results/default.aspx',
      '{DAY}: IR RSS pubDate "Thu, 06 Aug 2026 07:05:00 -0400" (EDT); page "August 6, 2026"; headline "Ironwood Pharmaceuticals Raises 2026 Full-Year Financial Guidance Building on Strong Second Quarter Results"; period line "today reported its second quarter 2026 results and recent business performance."'),
    R('IRWD', '2026Q3', 'third quarter 2026', '2026-11-05 07:05', 'investor.ironwoodpharma.com', 'Ironwood Pharmaceuticals',
      'Ironwood Pharmaceuticals Raises Full-Year 2026 Financial Guidance Driven by Continued LINZESS U.S. Net Sales Growth and Strong Third Quarter Financial Performance',
      'https://investor.ironwoodpharma.com/press-releases/press-release-details/2026/Ironwood-Pharmaceuticals-Raises-Full-Year-2026-Financial-Guidance-Driven-by-Continued-LINZESS-U-S--Net-Sales-Growth-and-Strong-Third-Quarter-Financial-Performance/default.aspx',
      '{DAY}: IR RSS pubDate "Thu, 05 Nov 2026 07:05:00 -0500" (EST); 8-K EX-99.1 dateline "BOSTON, Mass., November 5, 2026"; headline "Ironwood Pharmaceuticals Raises Full-Year 2026 Financial Guidance Driven by Continued LINZESS U.S. Net Sales Growth and Strong Third Quarter Financial Performance"; period line "today reported its third quarter 2026 results and recent business performance update." (SEC copy https://www.sec.gov/Archives/edgar/data/1446847/000110465926123029/tm2629044d1_ex99-1.htm)'),
    R('CMPX', '2024FY', '2024 (full year)', '2025-02-27 08:00', 'globenewswire.com', 'Compass Therapeutics',
      'Compass Therapeutics Reports 2024 Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2025/02/27/3033812/0/en/Compass-Therapeutics-Reports-2024-Financial-Results-and-Provides-Corporate-Update.html',
      '{DAY}: GlobeNewswire header "February 27, 2025 08:00 ET"; headline "Compass Therapeutics Reports 2024 Financial Results and Provides Corporate Update"; period line "Net loss for the year ended December 31, 2024, was $49.4 million"'),
    R('CMPX', '2025Q1', 'first quarter 2025', '2025-05-08 08:00', 'globenewswire.com', 'Compass Therapeutics',
      'Compass Therapeutics Reports 2025 First Quarter Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2025/05/08/3077176/0/en/Compass-Therapeutics-Reports-2025-First-Quarter-Financial-Results-and-Provides-Corporate-Update.html',
      '{DAY}: GlobeNewswire header "May 08, 2025 08:00 ET"; headline "Compass Therapeutics Reports 2025 First Quarter Financial Results and Provides Corporate Update"; period line "for the quarter ended March 31, 2025"'),
    R('CMPX', '2025FY', '2025 (full year)', '2026-03-05 07:30', 'globenewswire.com', 'Compass Therapeutics',
      'Compass Therapeutics Reports 2025 Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2026/03/05/3250042/0/en/Compass-Therapeutics-Reports-2025-Financial-Results-and-Provides-Corporate-Update.html',
      '{DAY}: GlobeNewswire header "March 05, 2026 07:30 ET"; headline "Compass Therapeutics Reports 2025 Financial Results and Provides Corporate Update"; period line "Net loss for the year ended December 31, 2025, was $66.5 million"'),
    R('CMPX', '2026Q2', 'second quarter 2026', '2026-08-06 07:30', 'globenewswire.com', 'Compass Therapeutics',
      'Compass Therapeutics Reports 2026 Second Quarter Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2026/08/06/3340156/0/en/Compass-Therapeutics-Reports-2026-Second-Quarter-Financial-Results-and-Provides-Corporate-Update.html',
      '{DAY}: GlobeNewswire header "August 06, 2026 07:30 ET"; headline "Compass Therapeutics Reports 2026 Second Quarter Financial Results and Provides Corporate Update"; period line "Net loss for the quarter ended June 30, 2026, was $25.2 million"'),
    R('CMPX', '2026Q3', 'third quarter 2026', '2026-11-09 08:00', 'globenewswire.com', 'Compass Therapeutics',
      'Compass Therapeutics Reports 2026 Third Quarter Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2026/11/09/3398382/0/en/compass-therapeutics-reports-2026-third-quarter-financial-results-and-provides-corporate-update.html',
      '{DAY}: GlobeNewswire header "November 09, 2026 08:00 ET"; headline "Compass Therapeutics Reports 2026 Third Quarter Financial Results and Provides Corporate Update"; period line "today reported third quarter 2026 financial results and provided a business update."'),
    R('JAGX', '2024FY', 'year ended December 31, 2024', '2025-03-31', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports 2024 Financials: 2024 Net Revenue Up Approximately 20% Over 2023',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-2024-financials-2024-net-revenue-up-approximate-1007197',
      '{DAY}: ACCESS Newswire "Monday, 31 March 2025 08:00 AM" (no zone printed); headline "Jaguar Health Reports 2024 Financials: 2024 Net Revenue Up Approximately 20% Over 2023"; period line "today reported consolidated financial results for the year ended December 31, 2024." Day only (no time with a zone printed).'),
    R('JAGX', '2025Q1', 'first quarter 2025', '2025-05-15', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports First Quarter 2025 Financials',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-first-quarter-2025-financials-1028085',
      '{DAY}: ACCESS Newswire "Thursday, 15 May 2025 02:30 PM" (no zone printed); headline "Jaguar Health Reports First Quarter 2025 Financials"; period line "today reported its consolidated first-quarter 2025 financial results." Day only (no time with a zone printed).'),
    R('JAGX', '2025Q2', 'second quarter 2025', '2025-08-14', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports Second Quarter 2025 Financials: Net Q2 2025 Revenue Up Approximately 35% Versus Net Q1 2025 Revenue',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-second-quarter-2025-financials-net-q2-2025-reve-1060956',
      '{DAY}: ACCESS Newswire "Thursday, 14 August 2025 08:00 AM" (no zone printed); headline "Jaguar Health Reports Second Quarter 2025 Financials: Net Q2 2025 Revenue Up Approximately 35% Versus Net Q1 2025 Revenue"; period line "today reported its consolidated second-quarter 2025 financial results." Day only (no time with a zone printed).'),
    R('JAGX', '2025Q3', 'third quarter 2025', '2025-11-17', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports Third Quarter 2025 Financials: Net Q3 2025 Revenue Up Approximately 4% Versus Net Q2 2025 Revenue',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-third-quarter-2025-financials-net-q3-2025-reven-1102680',
      '{DAY}: ACCESS Newswire "Monday, 17 November 2025 08:00 AM" (no zone printed); headline "Jaguar Health Reports Third Quarter 2025 Financials: Net Q3 2025 Revenue Up Approximately 4% Versus Net Q2 2025 Revenue"; period line "today reported its consolidated third-quarter 2025 financial results." Day only (no time with a zone printed).'),
    R('JAGX', '2025FY', '2025 (year ended December 31, 2025)', '2026-04-07', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports 2025 Financials',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-2025-financials-1155412',
      '{DAY}: ACCESS Newswire "Tuesday, 07 April 2026 08:30 AM" (no zone printed); headline "Jaguar Health Reports 2025 Financials"; period line "approximately $3.2 million in the fourth quarter of 2025" / table "year ended December 31, 2025". Day only (no time with a zone printed).'),
    R('JAGX', '2026Q1', 'first quarter 2026', '2026-05-20', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports First Quarter 2026 Financials',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-first-quarter-2026-financials-1168577',
      '{DAY}: ACCESS Newswire "Wednesday, 20 May 2026 04:40 PM" (no zone printed); headline "Jaguar Health Reports First Quarter 2026 Financials"; period line "today reported its consolidated first-quarter 2026 financial results." Day only (no time with a zone printed).'),
    R('JAGX', '2026Q2', 'second quarter 2026', '2026-08-19', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports Second Quarter 2026 Financials',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-second-quarter-2026-financials-1209299',
      '{DAY}: ACCESS Newswire "Wednesday, 19 August 2026 04:00 PM" (no zone printed); headline "Jaguar Health Reports Second Quarter 2026 Financials"; period line "today reported its consolidated second-quarter 2026 financial results." Day only (no time with a zone printed).'),
    R('JAGX', '2026Q3', 'third quarter 2026', '2026-11-16', 'accessnewswire.com', 'Jaguar Health',
      'Jaguar Health Reports Third Quarter 2026 Financials',
      'https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/jaguar-health-reports-third-quarter-2026-financials-1251117',
      '{DAY}: ACCESS Newswire "Monday, 16 November 2026 09:00 AM" (no zone printed; page metadata 04:00 -05:00 disagrees); headline "Jaguar Health Reports Third Quarter 2026 Financials"; period line "for the quarter ended September 30, 2026". Day only (no time with a zone printed).'),
    R('NAMS', '2025Q1', 'quarter ended March 31, 2025', '2025-05-08 08:00', 'globenewswire.com', 'NewAmsterdam Pharma',
      'NewAmsterdam Pharma Provides Corporate Update and Reports First Quarter Financial Results',
      'https://www.globenewswire.com/news-release/2025/05/08/3077173/0/en/NewAmsterdam-Pharma-Provides-Corporate-Update-and-Reports-First-Quarter-Financial-Results.html',
      '{DAY}: GlobeNewswire header "May 08, 2025 08:00 ET"; headline "NewAmsterdam Pharma Provides Corporate Update and Reports First Quarter Financial Results"; period line "financial results for the quarter ended March 31, 2025"'),
    R('NAMS', '2025Q2', 'quarter ended June 30, 2025', '2025-08-06 07:00', 'globenewswire.com', 'NewAmsterdam Pharma',
      'NewAmsterdam Pharma Provides Corporate Update and Reports Second Quarter Financial Results',
      'https://www.globenewswire.com/news-release/2025/08/06/3128171/0/en/NewAmsterdam-Pharma-Provides-Corporate-Update-and-Reports-Second-Quarter-Financial-Results.html',
      '{DAY}: GlobeNewswire header "August 06, 2025 07:00 ET"; headline "NewAmsterdam Pharma Provides Corporate Update and Reports Second Quarter Financial Results"; period line "today announced financial results for the quarter ended June 30, 2025."'),
    R('NAMS', '2025Q3', 'quarter ended September 30, 2025', '2025-11-05 08:00', 'globenewswire.com', 'NewAmsterdam Pharma',
      'NewAmsterdam Pharma Provides Corporate Update and Reports Third Quarter Financial Results',
      'https://www.globenewswire.com/news-release/2025/11/05/3181391/0/en/NewAmsterdam-Pharma-Provides-Corporate-Update-and-Reports-Third-Quarter-Financial-Results.html',
      '{DAY}: GlobeNewswire header "November 05, 2025 08:00 ET"; headline "NewAmsterdam Pharma Provides Corporate Update and Reports Third Quarter Financial Results"; period line "for the quarter ended September 30, 2025"'),
    R('NAMS', '2026Q1', 'quarter ended March 31, 2026', '2026-05-07 07:00', 'globenewswire.com', 'NewAmsterdam Pharma',
      'NewAmsterdam Pharma Provides Corporate Update and Reports First Quarter Financial Results',
      'https://www.globenewswire.com/news-release/2026/05/07/3289808/0/en/NewAmsterdam-Pharma-Provides-Corporate-Update-and-Reports-First-Quarter-Financial-Results.html',
      '{DAY}: GlobeNewswire header "May 07, 2026 07:00 ET"; headline "NewAmsterdam Pharma Provides Corporate Update and Reports First Quarter Financial Results"; period line "for the quarter ended March 31, 2026"'),
    R('NAMS', '2026Q2', 'quarter ended June 30, 2026', '2026-08-05 07:00', 'globenewswire.com', 'NewAmsterdam Pharma',
      'NewAmsterdam Pharma Provides Corporate Update and Reports Second Quarter Financial Results',
      'https://www.globenewswire.com/news-release/2026/08/05/3339184/0/en/NewAmsterdam-Pharma-Provides-Corporate-Update-and-Reports-Second-Quarter-Financial-Results.html',
      '{DAY}: GlobeNewswire header "August 05, 2026 07:00 ET"; headline "NewAmsterdam Pharma Provides Corporate Update and Reports Second Quarter Financial Results"; period line "for the quarter ended June 30, 2026"'),
    R('NAMS', '2026Q3', 'quarter ended September 30, 2026', '2026-11-04 07:30', 'globenewswire.com', 'NewAmsterdam Pharma',
      'NewAmsterdam Pharma Provides Corporate Update and Reports Third Quarter Financial Results',
      'https://www.globenewswire.com/news-release/2026/11/04/3395208/0/en/newamsterdam-pharma-provides-corporate-update-and-reports-third-quarter-financial-results.html',
      '{DAY}: GlobeNewswire header "November 04, 2026 07:30 ET"; headline "NewAmsterdam Pharma Provides Corporate Update and Reports Third Quarter Financial Results"; period line "for the quarter ended September 30, 2026"'),
    R('AIM', '2024Q4+FY', 'fourth quarter and full year 2024', '2025-03-27 08:05', 'globenewswire.com', 'AIM ImmunoTech',
      'AIM ImmunoTech Reports Fourth Quarter and Full Year 2024 Financial Results and Provides Corporate Update',
      'https://www.globenewswire.com/news-release/2025/03/27/3050511/29489/en/AIM-ImmunoTech-Reports-Fourth-Quarter-and-Full-Year-2024-Financial-Results-and-Provides-Corporate-Update.html',
      '{DAY}: GlobeNewswire header "March 27, 2025 08:05 ET"; headline "AIM ImmunoTech Reports Fourth Quarter and Full Year 2024 Financial Results and Provides Corporate Update"; period line "its financial results for the fourth quarter and full year 2024"'),
    R('AIM', '2026Q2', 'second quarter ended June 30, 2026', '2026-08-10', 'sec.gov', 'AIM ImmunoTech',
      'AIM ImmunoTech Reports Second Quarter 2026 Financial Results and Highlights Significant Operational Execution Advancing Ampligen® Toward Planned Phase 3 Development in Pancreatic Cancer',
      'https://www.sec.gov/Archives/edgar/data/946644/000149315226036753/ex99-1.htm',
      '{DAY}: 8-K EX-99.1 dateline "OCALA, Fla., August 10, 2026", no time printed (GNW URL too long to open); headline "AIM ImmunoTech Reports Second Quarter 2026 Financial Results and Highlights Significant Operational Execution Advancing Ampligen® Toward Planned Phase 3 Development in Pancreatic Cancer"; period line "for the second quarter ended June 30, 2026". Day only (no time with a zone printed).'),
    R('AIM', '2026Q3', 'third quarter ended September 30, 2026', '2026-11-13 08:30', 'globenewswire.com', 'AIM ImmunoTech',
      'AIM ImmunoTech Approaches Major Clinical Inflection Point with Phase 2 Pancreatic Cancer Data Expected Q1 2027; Reports Third Quarter 2026 Financial Results',
      'https://www.globenewswire.com/news-release/2026/11/13/3402575/29489/en/aim-immunotech-approaches-major-clinical-inflection-point-with-phase-2-pancreatic-cancer-data-expected-q1-2027-reports-third-quarter-2026-financial-results.html',
      '{DAY}: GlobeNewswire header "November 13, 2026 08:30 ET"; headline "AIM ImmunoTech Approaches Major Clinical Inflection Point with Phase 2 Pancreatic Cancer Data Expected Q1 2027; Reports Third Quarter 2026 Financial Results"; period line "financial results for the third quarter ended September 30, 2026"'),
    R('IMVT', 'FY2025Q3', 'fiscal third quarter ended December 31, 2024', '2025-02-06 06:30', 'globenewswire.com', 'Immunovant',
      'Immunovant Reports Financial Results for the Quarter Ended December 31, 2024',
      'https://www.globenewswire.com/news-release/2025/02/06/3021851/0/en/Immunovant-Reports-Financial-Results-for-the-Quarter-Ended-December-31-2024.html',
      '{DAY}: GlobeNewswire header "February 06, 2025 06:30 ET"; headline "Immunovant Reports Financial Results for the Quarter Ended December 31, 2024"; period line "today reported financial results for its fiscal third quarter ended December 31, 2024"'),
    R('IMVT', 'FY2026Q1', 'fiscal first quarter ended June 30, 2025', '2025-08-11 07:00', 'globenewswire.com', 'Immunovant',
      'Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended June 30, 2025',
      'https://www.globenewswire.com/news-release/2025/08/11/3130764/0/en/Immunovant-Provides-Corporate-Updates-and-Reports-Financial-Results-for-the-Quarter-Ended-June-30-2025.html',
      '{DAY}: GlobeNewswire header "August 11, 2025 07:00 ET"; headline "Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended June 30, 2025"; period line "Financial Highlights for Fiscal First Quarter Ended June 30, 2025:"'),
    R('IMVT', 'FY2026Q2', 'second quarter ended September 30, 2025', '2025-11-10 07:00', 'globenewswire.com', 'Immunovant',
      'Immunovant Provides Corporate Updates and Reports Financial Results for the Second Quarter Ended September 30, 2025',
      'https://www.globenewswire.com/news-release/2025/11/10/3184399/0/en/Immunovant-Provides-Corporate-Updates-and-Reports-Financial-Results-for-the-Second-Quarter-Ended-September-30-2025.html',
      '{DAY}: GlobeNewswire header "November 10, 2025 07:00 ET"; headline "Immunovant Provides Corporate Updates and Reports Financial Results for the Second Quarter Ended September 30, 2025"; period line "reported its financial results for the second quarter ended September 30, 2025"'),
    R('IMVT', 'FY2026Q3', 'third quarter ended December 31, 2025', '2026-02-06 07:00', 'globenewswire.com', 'Immunovant',
      'Immunovant Provides Corporate Updates and Reports Financial Results for the Third Quarter Ended December 31, 2025',
      'https://www.globenewswire.com/news-release/2026/02/06/3233723/0/en/Immunovant-Provides-Corporate-Updates-and-Reports-Financial-Results-for-the-Third-Quarter-Ended-December-31-2025.html',
      '{DAY}: GlobeNewswire header "February 06, 2026 07:00 ET"; headline "Immunovant Provides Corporate Updates and Reports Financial Results for the Third Quarter Ended December 31, 2025"; period line "today reported its financial results for the third quarter ended December 31, 2025."'),
    R('IMVT', 'FY2027Q1', 'first fiscal quarter ended June 30, 2026', '2026-08-06 07:00', 'globenewswire.com', 'Immunovant',
      'Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended June 30, 2026',
      'https://www.globenewswire.com/news-release/2026/08/06/3340114/0/en/Immunovant-Provides-Corporate-Updates-and-Reports-Financial-Results-for-the-Quarter-Ended-June-30-2026.html',
      '{DAY}: GlobeNewswire header "August 06, 2026 07:00 ET"; headline "Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended June 30, 2026"; period line "reported corporate updates and financial results for its first fiscal quarter ended June 30, 2026."'),
    R('IMVT', 'FY2027Q2', 'second fiscal quarter ended September 30, 2026', '2026-11-09 07:00', 'globenewswire.com', 'Immunovant',
      'Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended September 30, 2026',
      'https://www.globenewswire.com/news-release/2026/11/09/3398263/0/en/immunovant-provides-corporate-updates-and-reports-financial-results-for-the-quarter-ended-september-30-2026.html',
      '{DAY}: GlobeNewswire header "November 09, 2026 07:00 ET"; headline "Immunovant Provides Corporate Updates and Reports Financial Results for the Quarter Ended September 30, 2026"; period line "reported corporate updates and financial results for its second fiscal quarter ended September 30, 2026"'),
    R('MESO', '2024H2', 'Half-Year Ended December 31, 2024', '2025-02-26 17:30', 'globenewswire.com', 'Mesoblast',
      'Mesoblast Sets Ryoncil® Price Based on Economic Value of Treatment With Planned Product Availability This Quarter',
      'https://www.globenewswire.com/news-release/2025/02/26/3033415/0/en/Mesoblast-Sets-Ryoncil-Price-Based-on-Economic-Value-of-Treatment-With-Planned-Product-Availability-This-Quarter.html',
      '{DAY}: GlobeNewswire header "February 26, 2025 17:30 ET"; headline "Mesoblast Sets Ryoncil® Price Based on Economic Value of Treatment With Planned Product Availability This Quarter"; period line "Financial Results and Operational Update for Half-Year Ended December 31, 2024"'),
    R('MESO', 'FY2025Q3', 'third quarter ended March 31, 2025 (Appendix 4C activity report)', '2025-04-29 20:53', 'globenewswire.com', 'Mesoblast',
      'Appendix 4c Quarterly Activity Report for Quarter Ended March 31, 2025',
      'https://www.globenewswire.com/news-release/2025/04/30/3070895/0/en/Appendix-4c-Quarterly-Activity-Report-for-Quarter-Ended-March-31-2025.html',
      '{DAY}: GlobeNewswire header "April 29, 2025 20:53 ET"; headline "Appendix 4c Quarterly Activity Report for Quarter Ended March 31, 2025"; period line "today provided highlights of its recent activities for the third quarter ended March 31, 2025."'),
    R('MESO', 'FY2025', 'period ended June 30, 2025 (fiscal year 2025)', '2025-08-28 20:24', 'globenewswire.com', 'Mesoblast',
      'Banner Year for Mesoblast With First FDA Product Approval and Successful Commercial Launch of Ryoncil®',
      'https://www.globenewswire.com/news-release/2025/08/29/3141237/0/en/Banner-Year-for-Mesoblast-With-First-FDA-Product-Approval-and-Successful-Commercial-Launch-of-Ryoncil.html',
      '{DAY}: GlobeNewswire header "August 28, 2025 20:24 ET"; headline "Banner Year for Mesoblast With First FDA Product Approval and Successful Commercial Launch of Ryoncil®"; period line "today provided financial results and an operational update for the period ended June 30, 2025."'),
    R('MESO', 'FY2026Q1', 'first quarter ended September 30, 2025 (Appendix 4C activity report)', '2025-10-19 19:48', 'globenewswire.com', 'Mesoblast',
      'Ryoncil® Net Revenues Increase 69% in Second Quarter Post Launch',
      'https://www.globenewswire.com/news-release/2025/10/19/3169045/0/en/Ryoncil-Net-Revenues-Increase-69-in-Second-Quarter-Post-Launch.html',
      '{DAY}: GlobeNewswire header "October 19, 2025 19:48 ET"; headline "Ryoncil® Net Revenues Increase 69% in Second Quarter Post Launch"; period line "today provided highlights of its recent activities for the first quarter ended September 30, 2025."'),
    R('MESO', '2025H2', 'Half-Year Ended December 31, 2025', '2026-02-26 19:42', 'globenewswire.com', 'Mesoblast',
      'Ryoncil® Profits Underpinning Substantial Growth Pipeline',
      'https://www.globenewswire.com/news-release/2026/02/27/3246245/0/en/Ryoncil-Profits-Underpinning-Substantial-Growth-Pipeline.html',
      '{DAY}: GlobeNewswire header "February 26, 2026 19:42 ET"; headline "Ryoncil® Profits Underpinning Substantial Growth Pipeline"; period line "Financial Results and Operational Update for Half-Year Ended December 31, 2025"'),
    R('MESO', 'FY2026Q3', 'third fiscal quarter ended March 31, 2026 (Appendix 4C activity report)', '2026-04-29 20:55', 'globenewswire.com', 'Mesoblast',
      'Mesoblast Reports Ryoncil® Net Revenues of US$30.3m and Improved Net Operating Cash Spend for the Quarter to US$4.1 Million',
      'https://www.globenewswire.com/news-release/2026/04/30/3284394/0/en/Mesoblast-Reports-Ryoncil-Net-Revenues-of-US-30-3m-and-Improved-Net-Operating-Cash-Spend-for-the-Quarter-to-US-4-1-Million.html',
      '{DAY}: GlobeNewswire header "April 29, 2026 20:55 ET"; headline "Mesoblast Reports Ryoncil® Net Revenues of US$30.3m and Improved Net Operating Cash Spend for the Quarter to US$4.1 Million"; period line "today provided highlights of its recent activities for the third fiscal quarter ended March 31, 2026."'),
    R('MESO', 'FY2026', 'period ended June 30, 2026 (FY2026)', '2026-08-26 20:32', 'globenewswire.com', 'Mesoblast',
      'Mesoblast Reports Substantial Revenue Growth to US$120M',
      'https://www.globenewswire.com/news-release/2026/08/27/3351749/0/en/mesoblast-reports-substantial-revenue-growth-to-us-120m.html',
      '{DAY}: GlobeNewswire header "August 26, 2026 20:32 ET"; headline "Mesoblast Reports Substantial Revenue Growth to US$120M"; period line "today provided financial results and an operational update for the period ended June 30, 2026 (FY2026)."'),
    R('MESO', 'FY2027Q1', 'first fiscal quarter ended September 30, 2026 (Appendix 4C activity report)', '2026-10-28 20:19', 'globenewswire.com', 'Mesoblast',
      'Activity Report for Quarter Ended September 30, 2026 (Appendix 4C)',
      'https://www.globenewswire.com/news-release/2026/10/29/3390883/0/en/activity-report-for-quarter-ended-september-30-2026-appendix-4c.html',
      '{DAY}: GlobeNewswire header "October 28, 2026 20:19 ET"; headline "Activity Report for Quarter Ended September 30, 2026 (Appendix 4C)"; period line "today provided its activity report for the first fiscal quarter ended September 30, 2026."'),
    R('ADAG', '2025H1', 'six months ended June 30, 2025', '2025-08-12 16:05', 'globenewswire.com', 'Adagene',
      'Adagene Reports Six Months 2025 Financial Results and Provides Corporate Updates',
      'https://www.globenewswire.com/news-release/2025/08/12/3132109/0/en/Adagene-Reports-Six-Months-2025-Financial-Results-and-Provides-Corporate-Updates.html',
      '{DAY}: GlobeNewswire header "August 12, 2025 16:05 ET"; headline "Adagene Reports Six Months 2025 Financial Results and Provides Corporate Updates"; period line "for the six months ended June 30, 2025"'),
    R('ADAG', '2026H1', 'six months ended June 30, 2026', '2026-08-12 07:30', 'globenewswire.com', 'Adagene',
      'Adagene Reports Six Months 2026 Financial Results and Provides Corporate Updates',
      'https://www.globenewswire.com/news-release/2026/08/12/3343553/0/en/adagene-reports-six-months-2026-financial-results-and-provides-corporate-updates.html',
      '{DAY}: GlobeNewswire header "August 12, 2026 07:30 ET"; headline "Adagene Reports Six Months 2026 Financial Results and Provides Corporate Updates"; period line "today reported financial results for the six months ended June 30, 2026, and provided corporate updates."'),
]


STATUS = {
    "ARTV": {
        "kind": "note",
        "date": "2026-12-11",
        "line": ("Artiva Biotherapeutics and Pinnacle Medicines announced on December 11, 2026 a definitive agreement to "
                 "combine in an all-stock transaction; the combined company is to operate as Pinnacle Medicines, and the "
                 "companies expect the transaction to close in the first half of 2027."),
        "url": ("https://www.globenewswire.com/news-release/2026/12/11/3419805/0/en/artiva-biotherapeutics-and-pinnacle-"
                "medicines-announce-merger-agreement-to-advance-a-pipeline-of-oral-macrocyclic-peptide-medicines-for-"
                "chronic-diseases.html"),
        "link_text": "joint release",
        "read_by_hand": (f"{DAY}: GlobeNewswire \"December 11, 2026 06:30 ET\": \"have entered into a definitive agreement "
                         "to combine the companies in an all-stock transaction\" / \"Combined company to operate as "
                         "Pinnacle Medicines\" / \"is expected to close in the first half of 2027\". Pre-merger Artiva "
                         "stockholders \"are expected to own approximately 2.2% of the combined company.\" No new ticker "
                         "named. Artiva 8-K (425) dated December 11, 2026 says the same."),
    },
}


def _latest(tk):
    rows = [e for e in RESULTS if e["ticker"] == tk]
    return max(rows, key=lambda e: e["published_et"])


def C(tk, was, now):
    return {"date": DAY, "page": f"/earnings/{tk}", "was": was, "now": now, "source": _latest(tk)["url"]}


CORRECTIONS = [
    C("CORT", "The page gave Corcept's first-quarter 2026 results (April 30, 2026) as its latest results release.",
      "The page adds Corcept's results releases for the first, second and third quarters of 2025 and the second and "
      "third quarters of 2026; the latest is the third quarter of 2026, released November 3, 2026, 4:05 p.m. ET."),
    C("JAGX", "The page gave Jaguar Health's third-quarter 2024 results (November 13, 2024) as its latest results release.",
      "The page adds Jaguar Health's eight results releases from March 31, 2025 to November 16, 2026 (full year 2024 "
      "through the third quarter of 2026); the latest is the third quarter of 2026, released November 16, 2026."),
    C("CMPX", "The page gave Compass Therapeutics' first-quarter 2026 results (May 5, 2026) as its latest results release.",
      "The page adds Compass Therapeutics' full-year 2024, first-quarter 2025, full-year 2025, and second- and "
      "third-quarter 2026 results releases; the latest is the third quarter of 2026, released November 9, 2026, "
      "8:00 a.m. ET."),
    C("IRWD", "The page gave Ironwood's first-quarter 2026 results (May 7, 2026) as its latest results release.",
      "The page adds Ironwood's second- and third-quarter 2026 results releases (August 6 and November 5, 2026, each "
      "7:05 a.m. ET); their headlines lead with the guidance raise."),
    C("NAMS", "The page gave NewAmsterdam Pharma's second-quarter 2026 results, from its Form 8-K of August 5, 2026, as "
              "its latest results, and showed no quarterly release for 2025.",
      "The page adds NewAmsterdam Pharma's six quarterly results releases from May 8, 2025 to November 4, 2026; the "
      "latest is the quarter ended September 30, 2026, released November 4, 2026, 7:30 a.m. ET."),
    C("VYGR", "The page gave Voyager's second-quarter 2026 results, from its Form 8-K of August 6, 2026, as its latest "
              "results.",
      "The page adds Voyager's full-year 2024, first-quarter 2025, full-year 2025, and second- and third-quarter 2026 "
      "results releases; the latest is the third quarter of 2026, released November 5, 2026, 4:01 p.m. ET."),
    C("VTVT", "The page gave vTv Therapeutics' second-quarter 2026 results (August 6, 2026) as its latest results release.",
      "The page adds vTv's full-year 2024, first-quarter 2025 and third-quarter 2026 results releases; the latest is "
      "the quarter ended September 30, 2026, released November 5, 2026, 4:01 p.m. ET."),
    C("AIM", "The page gave AIM ImmunoTech's second-quarter 2026 results, from its Form 8-K of August 10, 2026, as its "
             "latest results.",
      "The page adds AIM ImmunoTech's full-year 2024, second-quarter 2026 and third-quarter 2026 results releases; the "
      "latest is the third quarter ended September 30, 2026, released November 13, 2026, 8:30 a.m. ET."),
    C("IMVT", "The page gave Immunovant's fourth fiscal quarter and fiscal year ended March 31, 2026 (May 20, 2026) as "
              "its latest results release.",
      "The page adds Immunovant's six quarterly results releases from February 6, 2025 to November 9, 2026; the latest "
      "is the second fiscal quarter ended September 30, 2026, released November 9, 2026, 7:00 a.m. ET."),
    C("MESO", "The page gave Mesoblast's results for the fiscal year ended June 30, 2024 (August 28, 2024) as its latest "
              "results release.",
      "The page adds Mesoblast's half-year and full-year results releases for fiscal 2025 and 2026 and its quarterly "
      "activity reports for the September and March quarters; the latest is the activity report for the first fiscal "
      "quarter ended September 30, 2026, released October 28, 2026, 8:19 p.m. ET."),
    C("ADAG", "The page gave Adagene's full-year 2025 results (April 1, 2026) as its latest results release.",
      "The page adds Adagene's six-month results releases for 2025 and 2026; the latest is the six months ended June "
      "30, 2026, released August 12, 2026, 7:30 a.m. ET."),
]


def main():
    m = json.load(io.open(MANUAL, encoding="utf-8"))
    ch = 0
    urls = {r.get("url") for r in m["releases"]}
    for e in RESULTS:
        if e["url"] not in urls:
            m["releases"].append(e)
            urls.add(e["url"])
            ch += 1
            print(f"  + results {e['ticker']} {e['period_key']} {e['published_et']}")
    st = m.setdefault("status", {})
    for tk, v in STATUS.items():
        if st.get(tk) != v:
            st[tk] = v
            ch += 1
            print(f"  + status {tk} {v['kind']}")
    if ch:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
    c = json.load(io.open(CORR, encoding="utf-8"))
    cc = 0
    for cor in CORRECTIONS:
        cur = next((x for x in c["entries"] if x.get("page") == cor["page"] and x.get("date") == DAY), None)
        if cur is None:
            c["entries"].append(cor)
            cc += 1
            print(f"  + correction {cor['page']}")
        elif cur != cor:
            cur.clear()
            cur.update(cor)
            cc += 1
            print(f"  = correction {cor['page']} updated")
    if cc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {ch} manual changes, {cc} corrections")


if __name__ == "__main__":
    main()
