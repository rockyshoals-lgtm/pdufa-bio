# -*- coding: utf-8 -*-
"""fetch_earnings_sec.py -- results dates the newswire feed missed, from the company's own Form 8-K under Item 2.02
(Results of Operations and Financial Condition), as filed on the SEC's EDGAR system.

David, 2026-11-26 21:07 UTC: "Concurrently continue our moat increase add earning dates ...". 2026-11-27: fill the
report days that passed with no results release read (the newswire feed carried none) from primary sources.

A US-listed company that publishes its quarterly results furnishes the release to the SEC on Form 8-K, Item 2.02,
usually within minutes. For every tracked ticker this reads the company's EDGAR filing list (data.sec.gov
submissions) and keeps the 8-Ks whose item list includes 2.02. A filing is opened only when the newswire cache
(_earnings_dates.json) has no results release for that ticker within a day of it, so the work stays on the gaps:
  * the 8-K body's Item 2.02 paragraph names the period ("announcing its financial results for the quarter ended
    September 30, 2026"), read with fetch_earnings_dates.period_of; when it does not, the first lines of the
    EX-99.1 release are read the same way
  * a filing whose Item 2.02 text calls the figures preliminary (a January conference update) is kept as
    "preliminary" and never shown as the period's results
  * a filing whose Item 2.02 text names no period, or no results, is kept with that status and never shown

Times: EDGAR's acceptance time, which EDGAR's filing list gives in UTC, converted to US Eastern (CLAUDE.md RULE 1). It is when the SEC accepted the
filing, which can be minutes or hours after the release went out; the pages say so. A self-check compares 8-K times
with newswire times where both exist and stores the median difference; build_earnings_pages.py ignores every 8-K row
if that median is implausible (a time-zone error would show as a shift of hours).

Foreign private issuers have no Item 2.02: they furnish their results releases on Form 6-K, which carries no item list
(2026-11-29: 13 of 32 announced days with no results read were 6-K filers: argenx, Alvotech, Ascentage, Cellectis ...).
For a 6-K the filing's own index names each document's type; the EX-99.1 exhibit's headline is read by the newswire
rules (exhibit_status), and the 6-K counts as results only when that headline is a results headline naming one fresh
calendar period. A 6-K's body is never read, and a 6-K never stands in on the announced day alone (it may be anything).
Its time is when EDGAR accepted it, often hours after a European release; 6-K times are left out of the time self-check.
Only 6-Ks filed on an announced report day or up to three days after one are opened (2026-11-30: 4,687 were
waiting, and the pages count a 6-K only there). A headline on its own line, with a subtitle and bullets before the
dateline, is read from the exhibit's first block.

A company that furnishes no Item 2.02 8-K and whose release the newswire feed missed may still file its quarterly or
annual report (Form 10-Q or 10-K) on the day it announced. Such a filing is kept from EDGAR's filing list alone, with
the period end EDGAR records for it, only when EDGAR accepted it on an announced report day; it is never
opened (status "periodic"), and build_earnings_pages.py decides whether it stands in.

Writes _earnings_sec.json:
  {"fetched": "...Z", "check": {"n": 120, "median_min": 6.0},
   "tickers": {"BIIB": {"cik": 875045, "filings": {"0000875045-26-000094": {"accepted_et": "2026-10-28 06:07",
      "filing_date": "2026-10-28", "form": "8-K", "items": "2.02,9.01", "url": ".../...-index.htm",
      "status": "results"|"preliminary"|"no_period"|"not_results"|"covered"|"periodic", "period": "...",
      "period_key": "2026Q3", "report_date": "2026-09-30" (10-Q and 10-K only),
      "where": "8-K"|"EX-99.1"|"6-K body"}}}}}

Network only in CI (sec.gov is unreachable from the build sandbox); the parse rules are tested offline in
tests/test_earnings_sec.py.

    python fetch_earnings_sec.py [--tickers BIIB,ABCL] [--budget-min 8] [--max-docs 400]
"""
import argparse
import datetime as dt
import html
import io
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fetch_earnings_dates import is_results, period_end, period_of, plain_unaudited  # noqa: E402

CACHE = os.path.join(HERE, "_earnings_sec.json")
NEWSWIRE = os.path.join(HERE, "_earnings_dates.json")
TICKERS = os.path.join(HERE, "sec_company_tickers.json")
# tickers the SEC's file lacks (2026-11-29: Crinetics, BioXcel, Apellis, Nuvalent, Soleno ... were never read, so their
# announced days stayed 'passed' though each furnished an Item 2.02 8-K that day); see that file's _note
CIK_EXTRA = os.path.join(HERE, "sec_cik_extra.json")
UA = {"User-Agent": "pdufa.bio builder support@pdufa.bio", "Accept-Encoding": "identity"}
FROM = "2024-01-01"
PAUSE = 0.15                       # SEC asks for no more than 10 requests a second
RULES_VERSION = 4                  # bump when the parse rules change: every opened filing is re-read (4: UTC times)
# bump when only the 6-K rules change: 6-Ks read as not results are re-read, nothing else (2026-11-30, 2: a headline
# in its own block with no dateline within reach, as argenx's Q3 2026 release, title then subtitle then bullets)
# 3: the same rules, re-read once so each 6-K read as not results keeps what was read ('seen'), because argenx's Q3
# 2026 release still read as not results on run 639 and the exhibit cannot be fetched outside the runner
# 4: EDGAR's document header (<TYPE>EX-99.1 <SEQUENCE>2 <FILENAME>... <DESCRIPTION>...) opens the exhibit as served,
# and it was read as the headline: run 641's 'seen' showed every 6-K exhibit opening "EX-99.1 2 <file>.htm EX-99.1",
# so no 6-K was ever read as results (argenx Q1 and Q3 2026, Cellectis Q2 2026, PolyPid Q2 and Q3 2024). Those read as
# not results or preliminary are re-read once without it
# 5: 'unaudited' just before the results words no longer makes a 6-K headline preliminary (Ascentage, March 27, 2025)
# 6: a 6-K with no EX-99.1 file whose own document carries the release after its signature (Pharming, March 14, 2024:
# cover, exhibit index naming 99.1, signature dated that day, then the release) is read there; 6-Ks read as having
# no EX-99.1 are re-read once
# 7: in that case a leading page number is dropped and the text before the first bullet is the headline block (run
# 661 read Pharming's as not results: '2 Pharming Group reports ... results • Full year 2023 ...', no dateline in reach)
RULES_6K = 7
# bump when only the 8-K period rules change: 8-Ks read as results with no period are re-read (status kept meanwhile)
# (2026-11-30, 1: a fiscal quarter whose ordinal matches the calendar quarter ending that day is that calendar quarter,
# Incyte's 'first fiscal quarter ended March 31, 2024')
# (2026-12-02, 2: 'this Item 2.02' inside the paragraph no longer ends it; 8-Ks read as not results or with no Item 2.02
# text are re-read as well)
# (2026-12-03, 3: 'announcing its sales and earnings for the second quarter ended ...' reads as results, J&J's wording)
RULES_8K = 3
REOPEN_8K = ("no_period", "not_results", "no_item")
SEEN = 200                         # characters of the exhibit's opening text and first block kept on a not-results 6-K
PERIODIC = ("10-Q", "10-K")       # kept only when accepted on an announced report day, never opened (periodic())
GAP_6K = 3                         # days after the announced day a 6-K may land and still count (build_earnings_pages)
ACC = re.compile(r"^\d{10}-\d{2}-\d{6}$")
UTC, ET = dt.timezone.utc, ZoneInfo("America/New_York")


def accepted_et(s):
    """EDGAR's acceptanceDateTime ('2026-10-28T20:07:33.000Z') -> '2026-10-28 16:07', the US Eastern clock time.
    The 'Z' is meant: the value is UTC (CLAUDE.md RULE 1). 2026-11-27: read as Eastern, 2056 of 4287 stored 8-K
    times broke EDGAR's filing-date rule (an after-close 16:05 filing read as 20:05 should carry the next day's date,
    and none did) and the 8-K times ran a median 254 minutes after the companies' own newswire releases, the 4-hour
    EDT offset plus the usual filing lag. zoneinfo handles the EDT/EST switch."""
    m = re.match(r"(20\d\d-\d\d-\d\d)T(\d\d):(\d\d)", str(s or ""))
    if not m:
        return ""
    try:
        u = dt.datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}", "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
    except ValueError:
        return ""
    return u.astimezone(ET).strftime("%Y-%m-%d %H:%M")


def text_of(raw):
    """HTML (or the submission's plain text) -> one line of readable text."""
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t).replace("\xa0", " ").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", t).strip()


P_ITEM = re.compile(r"\bItem\s*2\.02\.?\s*(?:[-:.]\s*)?Results\s+of\s+Operations\s+and\s+Financial\s+Condition\.?",
                    re.I)
P_NEXT = re.compile(r"\bItem\s*(?:[1-8]\.\d\d|9\.01)\b", re.I)
# figures that are not the period's reported results: preliminary or selected numbers (a January conference update, an
# offering), anything still subject to the audit
P_PRELIM = re.compile(r"\bpreliminary\b|\bestimated\s+(?:unaudited\s+)?(?:revenue|cash|net\s+product)|"
                      r"\bexpects?\s+to\s+report\b|\banticipates?\s+reporting\b|\bunaudited\b|\bselected\b|"
                      r"\bcertain\s+(?:\w+\s+){0,3}(?:results|information|figures)\b|\bsubject\s+to\b|"
                      r"\bin\s+connection\s+with\b|\boffering\b|\bprospectus\b|"
                      # 2026-12-04 (red team of #508): an estimate or a pre-announcement, said of the figures themselves
                      r"\b(?:expected|estimated|anticipated|projected)\s+(?:\w+\s+){0,2}(?:sales|earnings|results|revenues?)\b|"
                      r"\b(?:expects?|anticipates?)\s+(?:that\s+)?(?:its\s+)?(?:\w+\s+){0,3}(?:sales|earnings|results|revenues?)\b|"
                      r"\b(?:are|is|were|was)\s+(?:expected|anticipated|likely)\s+to\b|\blikely\b|"
                      r"\b(?:below|above|exceed\w*|short\s+of|lower\s+than|higher\s+than|relative\s+to)\s+(?:its\s+)?(?:prior\s+)?"
                      r"(?:guidance|expectations|consensus|outlook)\b|\bpre-?announc\w*", re.I)
# an 8-K that only mentions results: a notice of the report date or call, a presentation, a non-reliance, restatement
# or late-filing notice
P_NOT = re.compile(r"\bwill\b|\bto\s+(?:report|release|announce|host|present)\b|\bdate\s+of\b|\bconference\s+call\b|"
                   r"\bwebcast\b|\bscheduled?\b|\bplans?\s+to\b|\bpresentation\b|\bslides?\b|\bpreviously\s+issued\b|"
                   r"\bnon-?reliance\b|\brestate|\b12b-25\b|\blate\s+fil|\bunable\s+to\s+file\b|\bpreviously\s+reported\b|\berrors?\b|"
                   r"\brevised\b|\bcorrect(?:ed|ion|s)?\b|\bamend(?:ed|ment)\b|\bupdated\b|\bForm\s+10-[QK]\b|"
                   r"\b(?:quarterly|annual)\s+report\b|\brecast\b|\bsupplement(?:al|ary)?\b|\bdiffer\b|\breported\s+on\b|"
                   # 2026-12-04 (red team of #508): a conditional, a postponement, a notice of timing, a non-reliance in words
                   r"\bwould\b|\bpostpon\w*|\bdelay(?:ed|s)?\b|\bno\s+longer\s+be\s+relied\b|\btiming\s+of\b|"
                   r"\brelease\s+(?:day|date)\b|\bnext\s+week\b|\bahead\s+of\b|\bare\s+due\b|"
                   # someone else's figures, or an event's effect on the figures
                   r"\bpartner\b|\bsubsidiary\b|\bimpact\w*|\bcharge\s+(?:that|to)\b", re.I)
P_ABOUT = re.compile(r"\bresults\b|\bfinancial\s+information\b|\brevenues?\b|\bcash\b", re.I)
P_BOILER = re.compile(r"\bsubject\s+to\s+the\s+liabilit\w*|\bin\s+connection\s+with\s+(?:this|the)\s+(?:item|filing|report)",
                      re.I)
P_FURNISH = re.compile(r"\bshall\s+not\s+be\s+deemed\b|\bSection\s+18\b", re.I)
# the company says it put the results out: "issued a press release announcing its financial results for ..."
P_DID = re.compile(r"\b(?:issued|released|published|disseminated|announced|reported|announcing|reporting)\b"
                   r"[^.]{0,160}?\b(?:financial|operating|quarterly|annual|fiscal|earnings)\s+results\b|"
                   r"\b(?:announced|reported|announcing|reporting)\s+(?:its\s+)?results\s+of\s+operations\b|"
                   # Johnson & Johnson's own wording: 'announcing its sales and earnings for the second quarter ended
                   # June 30, 2024' (8-K 0000200406-24-000071, read 2026-12-03)
                   r"\b(?:issued|released|announced|reported|announcing|reporting)\b[^.]{0,160}?\b(?:its\s+)?"
                   r"sales\s+and\s+earnings\s+for\s+the\b", re.I)
P_ENDED = re.compile(r"\bended\s+(january|february|march|april|may|june|july|august|september|october|november|"
                     r"december)\s+(\d{1,2}),?\s+(20\d\d)\b", re.I)
MAX_DAYS = 135                     # a quarter's results come within weeks of its end; a 10-K filer's within 90 days
P_RESULTS = re.compile(r"\b(?:financial|operating|quarterly|annual|fiscal|earnings)\s+results\b|"
                       r"\bresults\s+of\s+operations\s+for\b|\breport(?:ed|ing)?\s+(?:its\s+)?(?:financial\s+)?results\b|"
                       r"\bfinancial\s+condition\s+(?:as\s+of|for)\b|\bsales\s+and\s+earnings\s+for\s+the\b", re.I)


# 2026-12-02: a reference to an item inside the text ('The information in this Item 2.02, including Exhibit 99.1 ...',
# 'incorporated by reference into this Item 2.02') is not the next item's heading. Eli Lilly's Q1 2024 8-K (accepted
# 2024-04-30) and J&J's Q2 2024 8-K (2024-07-17) open Item 2.02 with that sentence, so the paragraph was cut to 'The
# information in this' and read as not results.
P_REF_BEFORE = re.compile(r"\b(?:this|such|said|under|in|into|to|of|by|with|pursuant|and|or|the|see|per)\s*$", re.I)


def next_heading(rest):
    """The first 'Item N.NN' in rest that is a heading, not a reference preceded by 'this', 'under', 'into' ..."""
    for n in P_NEXT.finditer(rest):
        if not P_REF_BEFORE.search(rest[max(0, n.start() - 12):n.start()]):
            return n
    return None


def item_202(body):
    """The Item 2.02 paragraph of an 8-K body (text), or '' when the body has no Item 2.02 heading. The body's
    first Item 2.02 heading with words after it (a table of contents can print the heading twice)."""
    best = ""
    for m in P_ITEM.finditer(body):
        rest = body[m.end():m.end() + 4000]
        n = next_heading(rest)
        seg = rest[:n.start()] if n else rest[:1500]
        if len(seg.strip()) > len(best.strip()):
            best = seg
        if len(best.strip()) > 80:
            break
    return best.strip()


MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"])}
ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4}
P_Q_ENDED = re.compile(r"\b(?:(first|second|third|fourth)\s+(fiscal\s+)?)?quarter\s+(?:(and\s+(?:the\s+)?(full\s+|fiscal\s+)?"
                       r"year)\s+)?ended\s+(january|february|march|april|may|june|july|august|september|october|"
                       r"november|december)\s+(\d{1,2}),?\s+(20\d\d)\b", re.I)


def period_202(s, pub):
    """(printed period, key) from an 8-K's Item 2.02 sentence. 8-Ks usually name the quarter by its last day ('the
    third quarter ended September 30, 2026', 'the quarter and year ended December 31, 2025'), which the newswire
    headline parser does not read. A day that does not end a calendar quarter, or an ordinal that does not match the
    calendar quarter (a fiscal year), gives no key: the period is the company's own and its year is not printed."""
    m = P_Q_ENDED.search(s)
    if m:
        o, fisc, yr_and, yr_kind, mon, day, y = m.groups()
        mon, day = MONTHS[mon.lower()], int(day)
        if (pub and int(y) > pub.year) or (mon, day) not in ((3, 31), (6, 30), (9, 30), (12, 31)):
            return m.group(0), None
        q = mon // 3
        # 'fiscal' alone leaves the quarter the company's own. With an ordinal that matches the calendar quarter
        # ending that day ('first fiscal quarter ended March 31, 2024', Incyte; 'fourth fiscal quarter and year
        # ended December 31, 2023'), the fiscal year is the calendar year and the quarter is that calendar quarter.
        # Replimune's 'first fiscal quarter ended June 30, 2024' (ordinal 1, calendar quarter 2) still gives no key.
        # 'fiscal' just before the match counts as well ('fiscal first quarter ended', 'fiscal quarter ended'), and
        # so does a fiscal-year label anywhere in the sentence ('third quarter of fiscal 2025, the quarter ended March
        # 31, 2025', where only the bare 'quarter ended' matches): red team 2026-11-30
        near = re.search(r"\bfiscal\s+(?:year\s+)?(?:20\d\d\s+)?$", s[max(0, m.start() - 30):m.start()], re.I) or \
            re.search(r"\bof\s+fiscal\s+(?:year\s+)?20\d\d\b", s, re.I)
        if (o and ORD[o.lower()] != q) or \
                ((fisc or near or (yr_kind or "").strip().lower() == "fiscal") and not o):
            return m.group(0), None
        if yr_and and q != 4:
            return m.group(0), None            # 'quarter and year ended June 30': a June fiscal year
        return m.group(0), f"{y}Q{q}" + ("+FY" if q == 4 and yr_and else "")
    return period_of(s, pub)


def fresh(k, pub):
    """A calendar period (quarter, half or calendar year) that ended before the filing and no more than MAX_DAYS
    before it. A fiscal key is never used from an 8-K: its end is the company's own and cannot be checked."""
    end = period_end(k) if k and pub else None
    return bool(end) and end < pub and (pub - end).days <= MAX_DAYS


def one_period(s):
    """Two different 'ended <day>' periods in one sentence (a year and a later half year) leave the period unclear;
    the same day a year apart is a prior-year comparison and is fine."""
    days = {(m.group(1).lower(), int(m.group(2)), int(m.group(3))) for m in P_ENDED.finditer(s)}
    return len({(mo, d) for mo, d, _ in days}) <= 1 and len(days) <= 2


def classify(seg, accepted):
    """(status, printed period, period key) for an Item 2.02 paragraph. Results only from a sentence in which the
    company says it put its results out (past tense), for one period that ended within MAX_DAYS before the filing."""
    if not seg:
        return "no_item", None, None
    pub = dt.date.fromisoformat(accepted[:10]) if accepted else None
    sent = [P_BOILER.sub(" ", x) for x in re.split(r"(?<=[a-z0-9\)])\.\s+(?=[A-Z])", seg)]
    for x in sent[:3]:
        # the furnishing disclaimer ('... including the unaudited financial information in Exhibit 99.1, shall not be
        # deemed "filed" for purposes of Section 18 ...') describes the item, not the figures: red team 2026-12-02,
        # once 'this Item 2.02' stopped cutting the paragraph before it
        if P_FURNISH.search(x) and not re.search(r"\bpreliminary\b|\bestimated\b", x, re.I):
            continue
        # a sentence about the figures themselves (not forward-looking boilerplate or a non-GAAP note)
        if (P_DID.search(x) or re.search(r"\bfinancial\s+information\b|\brevenues?\b|\bcash\b", x, re.I)) and \
                not re.search(r"\bnon-GAAP\b|\bforward-looking\b", x, re.I) and P_PRELIM.search(x):
            p, k = period_202(x, pub)
            return "preliminary", p, k
    if not P_RESULTS.search(seg):
        return "not_results", None, None
    for s in sent[:4]:
        if not P_DID.search(s):
            continue
        if P_NOT.search(s):
            return "not_results", None, None
        if not one_period(s):
            return "no_period", None, None
        p, k = period_202(s, pub)
        if k and fresh(k, pub):
            return "results", p, k
        return "no_period", p, None
    return "not_results", None, None


def get(url, as_json=False, tries=2):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
                b = r.read()
            time.sleep(PAUSE)
            return json.loads(b.decode("utf-8", "replace")) if as_json else b.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code not in (429, 500, 502, 503) or i == tries - 1:
                raise
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise
        time.sleep(2)
    return None


def newswire(with_days=False):
    """ticker -> [(published day, period key)] of newswire results releases, and ticker -> name; with `with_days`,
    also ticker -> the companies' announced report days (from their schedule releases)."""
    try:
        c = json.load(io.open(NEWSWIRE, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return ({}, {}, {}) if with_days else ({}, {})
    res, names, days = {}, {}, {}
    for tk, v in (c.get("tickers") or {}).items():
        if not isinstance(v, dict):
            continue
        names[tk] = v.get("name") or tk
        res[tk] = [(str(r.get("published_et") or ""), r.get("period_key") or "")
                   for r in (v.get("releases") or []) if isinstance(r, dict) and r.get("kind") == "results"]
        days[tk] = sorted({str(r.get("report_date"))[:10] for r in (v.get("releases") or [])
                           if isinstance(r, dict) and r.get("kind") == "schedule" and r.get("report_date")})
    return (res, names, days) if with_days else (res, names)


def near_announced(day, announced, gap=GAP_6K):
    """The filing day is an announced report day or up to `gap` days after one. A 6-K counts on the results pages only
    there (build_earnings_pages: the announced day is required), so no other 6-K is opened."""
    try:
        d = dt.date.fromisoformat(str(day)[:10])
    except ValueError:
        return False
    for a in announced or []:
        try:
            if 0 <= (d - dt.date.fromisoformat(str(a)[:10])).days <= gap:
                return True
        except ValueError:
            continue
    return False


def covered(day, wire):
    """A newswire results release went out within a day of this 8-K: the gap is not here."""
    try:
        d = dt.date.fromisoformat(day[:10])
    except ValueError:
        return False
    for pub, _ in wire:
        try:
            if abs((dt.date.fromisoformat(pub[:10]) - d).days) <= 1:
                return True
        except ValueError:
            continue
    return False


def self_check(cache, wire_all):
    """Median minutes from the newswire results release to the 8-K accepted for the same day, over covered filings
    whose times are both known. A few minutes is normal; hours mean a time-zone reading error."""
    diffs = []
    for tk, ent in (cache.get("tickers") or {}).items():
        for f in (ent.get("filings") or {}).values():
            a = f.get("accepted_et") or ""
            if len(a) < 16 or f.get("form", "8-K") != "8-K":
                continue                       # a 6-K can follow a European release by hours: not a time-zone sign
            ta = dt.datetime.strptime(a, "%Y-%m-%d %H:%M")
            best = None
            for pub, _ in wire_all.get(tk, []):
                if len(pub) < 16:
                    continue
                d = (ta - dt.datetime.strptime(pub[:16], "%Y-%m-%d %H:%M")).total_seconds() / 60
                if abs(d) <= 18 * 60 and (best is None or abs(d) < abs(best)):
                    best = d
            if best is not None:
                diffs.append(best)
    return {"n": len(diffs), "median_min": round(statistics.median(diffs), 1) if diffs else None}


def filing_date_check(cache):
    """EDGAR dates a filing accepted after 17:30 Eastern on the next business day, and accepts none before 06:00. Read
    in the right zone, every 8-K obeys that; read in the wrong one (UTC taken for Eastern), many would not. Returns
    (filings checked, filings that break it)."""
    n = bad = 0
    for ent in (cache.get("tickers") or {}).values():
        for f in (ent.get("filings") or {}).values():
            a, fd = str(f.get("accepted_et") or ""), str(f.get("filing_date") or "")
            if len(a) < 16 or len(fd) < 10:
                continue
            n += 1
            late = a[11:16] >= "17:30"
            if a[11:13] < "06" or (late and fd <= a[:10]) or (not late and fd != a[:10]):
                bad += 1
    return n, bad


def same_company(a, b):
    """The SEC registrant and the company the newswire names share their first word (a reused ticker or a rename
    fails, and that ticker is not read)."""
    def first(x):
        w = [t for t in re.findall(r"[a-z0-9]+", (x or "").lower()) if t not in ("the", "inc", "corp")]
        return w[0] if w else ""
    return bool(first(a)) and first(a) == first(b)


def doc_url(cik, acc, name):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{name}"


def exhibit_status(text, accepted):
    """(status, period, key) from the EX-99.1 release's headline, or None. The headline (its first words after the
    exhibit label) is read by the newswire rules, so a schedule notice, topline data, a presentation or a preliminary
    update is not a results headline."""
    head = re.sub(r"^(?:EX-99\.?1\s+)?(?:\S+\.html?\s+)?(?:Exhibit\s+99\.?1\s+)?", "", text[:600], flags=re.I)[:220]
    pub = dt.date.fromisoformat(accepted[:10]) if accepted else None
    # 'Ascentage Pharma Reports Full Year 2024 Unaudited Financial Results and Business Updates': 'unaudited' right
    # before the results words is the state a foreign filer's annual results release is in when it goes out (the
    # audit comes with the 20-F), as the newswire rules already read it; 'Preliminary', 'Selected' or 'Estimated'
    # still mark preliminary figures. 2026-11-30: Ascentage's 6-K of March 27, 2025, the day it had announced, was
    # read as preliminary and its full year 2024 stayed on /earnings as passed with no results.
    plain = plain_unaudited(head)
    if P_PRELIM.search(plain):
        p, k = period_of(head, pub)
        return "preliminary", p, k
    if is_results(head):
        p, k = period_of(head, pub)
        if k and fresh(k, pub):
            return "results", p, k
    return None


P_ROW = re.compile(r"(?is)<tr[^>]*>(.*?)</tr>")
P_HREF = re.compile(r'(?i)href="(/Archives/edgar/data/\d+/\d+/([^"/]+\.html?))"')
P_EX991 = re.compile(r"(?i)^EX-99(?:\.0?1)?$")


def ex991_of_index(idx_html):
    """The EX-99.1 document's file name from a filing's -index.htm, read from its own Type column (a 6-K's exhibits
    are named freely: argenx's Q3 2025 release was 'a02earningspressreleaseq3.htm'), or None."""
    for row in P_ROW.findall(idx_html or ""):
        h = P_HREF.search(row)
        cells = [text_of(c) for c in re.findall(r"(?is)<td[^>]*>(.*?)</td>", row)]
        if h and any(P_EX991.match(c) for c in cells):
            return h.group(2)
    return None


def primary_of_index(idx_html):
    """The file name of a filing's own 6-K document (Type '6-K' exactly, never an amendment), or None."""
    for row in P_ROW.findall(idx_html or ""):
        h = P_HREF.search(row)
        cells = [text_of(c) for c in re.findall(r"(?is)<td[^>]*>(.*?)</td>", row)]
        if h and any(c.upper() == "6-K" for c in cells):
            return h.group(2)
    return None


# the signature block of a 6-K whose release follows it in the same document: 'SIGNATURE', the attestation, the
# registrant, 'By: /s/ ...', name and title, then 'Date: March 14, 2024' (Pharming, 0001828316-24-000003)
P_SIGNED = re.compile(r"\bSIGNATURES?\b.{0,600}?/s/.{0,300}?\bDate:?\s*(?:(?:January|February|March|April|May|June|"
                      r"July|August|September|October|November|December)\s+\d{1,2},?\s+20\d\d|\d{1,2}\s+(?:January|"
                      r"February|March|April|May|June|July|August|September|October|November|December)\s+20\d\d|"
                      r"20\d\d-\d\d-\d\d)\s*", re.S)


P_BULLET = re.compile(r"[\u2022\u25aa\u25cf\u25e6\u2023\u2043]")   # a bullet ends a headline set on its own
SIGN_WITHIN = 20000   # characters from the document's start in which the signature must close the cover
P_INDEX_AFTER = re.compile(r"^(?:EXHIBIT\s+INDEX|INDEX\s+TO\s+EXHIBITS|Exhibit\s+(?:No\.?|Number|Index))", re.I)


def after_signature(text):
    """The text after a 6-K's dated signature block, where the release is the rest of the document, or ''. Nothing
    is read where the signature closes the document (the usual order: the block must come within the first
    SIGN_WITHIN characters, which also bounds the search on a long filing), where no dated, signed block is found, or
    where an exhibit index follows it (its row would read as the headline; red team #470)."""
    head = (text or "")[:SIGN_WITHIN]
    m = P_SIGNED.search(head)
    rest = (text or "")[m.end():].strip() if m else ""
    if P_INDEX_AFTER.match(rest):
        return ""
    return rest if len(rest) >= 200 else ""


# Red team 2026-11-29: a 6-K's exhibit is read by its headline alone, never by the body's opening lines (Pharming's
# "publishes 2024 Annual Report ... includes its full year 2024 financial results" read as 2024 results).
P_LEAD6 = re.compile(r"^(?:\s*(?:EX-99\.?0?1|Exhibit\s+99\.?0?1|PRESS\s+RELEASE|Press\s+release|News\s+release|"
                     r"Regulated\s+information|Inside\s+information|Ad\s+hoc\s+announcement)\b[\s:|.-]*)+", re.I)
P_DATELINE = re.compile(r"\b(?:(?:January|February|March|April|May|June|July|August|September|October|November|"
                        r"December)\s+\d{1,2},?\s+20\d\d|\d{1,2}\s+(?:January|February|March|April|May|June|July|"
                        r"August|September|October|November|December)\s+20\d\d|20\d\d-\d\d-\d\d|"
                        r"(?:Jan|Feb|Mar|Apr|Aug|Sept?|Oct|Nov|Dec)\.\s+\d{1,2},?\s+20\d\d)\b|\s[-–—|]\s|--|"
                        r"/\s*PRNewswire|\(\s*GLOBE\s+NEWSWIRE|\(\s*BUSINESS\s+WIRE|ACCESSWIRE|"
                        r"(?-i:\b[A-Z]{3,}(?:[ -][A-Z]{2,})*,\s)|"   # an upper-case place: 'BOSTON, ' (case kept: the rest is re.I)
                        r"\b[A-Z][a-z]+,\s+(?:the\s+)?(?:Netherlands|Belgium|France|Switzerland|"
                        r"Iceland|Israel|Denmark|Germany|Austria|Sweden|Ireland|Japan|China|Hong\s+Kong|United\s+Kingdom|UK)\b", re.I)
P_NOT6 = re.compile(r"\bannual\s+report\b|\b20-F\b|\bcorrect(?:ion|ed|s)?\b|\brestat\w*|\bamend\w*|\brevised\b|"
                    r"\bgeneral\s+meeting\b|\bAGM\b|\btransparency\b|\bshare\s+(?:buy-?back|repurchase)\b|"
                    r"\binterim\s+management\s+statement\b|\bprospectus\b", re.I)


def headline_6k(text):
    """(headline, the headline with the next words) of the EX-99.1 release: its opening words, cut at the first
    dateline, date or dash lead-in. The longer form is only for the rejection words (a headline cut inside 'Annual
    Report', a correction said in the opening sentence)."""
    t = P_LEAD6.sub("", (text or "")[:500]).strip()
    m = P_DATELINE.search(t)
    if not m or m.start() > 200:
        return "", t[:240]              # no dateline where a headline ends: the body may be in reach, so nothing is read
    end = m.start()
    return t[:end].strip(" ,;:"), t[:end + 160]   # the dateline and opening sentence: 'today issued a correction'


P_BLOCK_END = re.compile(r"(?is)</(?:p|div|h[1-6]|td|th|tr|li|table|center)\s*>|<br\s*/?>")


P_HEAD = re.compile(r"(?is)<(head|title|script|style)\b[^>]*>.*?</\1\s*>")
# EDGAR's SGML header of one document of a submission, as an exhibit can be served with it (run 641, 2026-11-30):
# <DOCUMENT> <TYPE>EX-99.1 <SEQUENCE>2 <FILENAME>a02earningspressreleaseq3.htm <DESCRIPTION>EX-99.1 <TEXT>
# Each value is one line, so a header with no <TEXT> before untagged text never eats the text (red team, #449).
P_SGML = re.compile(r"(?is)^\ufeff?\s*(?:<DOCUMENT>\s*)?(?=<TYPE>)"
                    r"(?:<(TYPE|SEQUENCE|FILENAME|DESCRIPTION)>[^<\r\n]*(?:</\1>)?\s*)+(?:<TEXT>)?")


def body_of(raw):
    """The exhibit without EDGAR's document header (type, sequence, file name and description, which would read as
    'EX-99.1 2 a02earningspressreleaseq3.htm EX-99.1' ahead of the headline) and without its <head>, <title>, scripts
    and styles (a title such as 'Document' or the file name would otherwise open the text)."""
    return P_HEAD.sub(" ", P_SGML.sub(" ", raw or "", count=1))


def first_block(raw):
    """The text of the exhibit's first block (paragraph, heading, cell or line) with a letter in it that is not only
    an exhibit or press release label: where a release puts its headline on its own, with a subtitle and bullets
    before the dateline. `raw` is the exhibit's body (body_of)."""
    pos = 0
    for m in list(P_BLOCK_END.finditer(raw or "")) + [None]:
        chunk = raw[pos:m.start()] if m else (raw or "")[pos:]
        pos = m.end() if m else pos
        t = P_LEAD6.sub("", text_of(chunk)).strip()
        if re.search(r"[A-Za-z]", t):
            return t
    return ""


def reopen_6k(cache):
    """On a RULES_6K change, 6-Ks read as not results are re-read; nothing else is touched (8-Ks, 6-K results, filings
    covered by a newswire release). 6-Ks read as preliminary are re-read too: a header's description ('PRESS RELEASE
    DATED ...') could have been read as the headline. 6-Ks with no EX-99.1 are re-read since rules 6, as one can carry
    its release in its own document after the signature."""
    if cache.get("rules_6k") == RULES_6K:
        return
    for ent in (cache.get("tickers") or {}).values():
        for f in (ent.get("filings") or {}).values():
            if f.get("form") == "6-K" and f.get("status") in ("not_results", "preliminary", "no_item"):
                for x in ("status", "seen", "period", "period_key", "where"):
                    f.pop(x, None)
    cache["rules_6k"] = RULES_6K


def reopen_8k(cache):
    """On a RULES_8K change, 8-Ks read as results with no period, as not results or with no Item 2.02 text are marked to
    be re-read; nothing else is touched.
    The status is kept until the re-read lands (red team 2026-11-30: build_earnings_pages' day-of-8-K rows need
    no_period, so a run that hit its time budget before the re-read would have dropped six published periods)."""
    if cache.get("rules_8k") == RULES_8K:
        return
    for ent in (cache.get("tickers") or {}).values():
        for f in (ent.get("filings") or {}).values():
            if f.get("form") == "8-K" and f.get("status") in REOPEN_8K:
                f["reread"] = True
    cache["rules_8k"] = RULES_8K


def periodic(fl, acc, form, fdate, acc_et, rdate, cik, announced, wire=()):
    """Keep a quarterly or annual report (Form 10-Q or 10-K) that EDGAR accepted on an announced report day, with
    the period end EDGAR gives for it ('reportDate'); nothing is opened. 2026-11-30: Sarepta (Q3 2024, Q1 2025) and
    Verastem (Q2 2025) put out no Item 2.02 8-K and no newswire release was read, but each filed its 10-Q after the
    close on the announced day (SEC EDGAR via FMP: SRPT 10-Q accepted 2024-11-06 16:01 and 2025-05-06 16:01, VSTM
    10-Q 2025-08-07 16:06). build_earnings_pages.periodic_rows decides whether one stands in. One with a newswire
    results release within a day is not kept (the release is the record), so the cache holds only the gaps. Returns
    True if kept."""
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", str(rdate or "")) or not acc_et or \
            not near_announced(acc_et, announced, gap=0) or covered(acc_et, list(wire)):
        fl.pop(acc, None)
        return False
    fl[acc] = {"form": form, "items": "", "filing_date": fdate, "accepted_et": acc_et, "report_date": str(rdate),
               "url": doc_url(cik, acc, f"{acc}-index.htm"), "status": "periodic"}
    return True


LAST_SEEN = []   # what read_6k read last: kept on a 6-K read as not results, so a miss can be traced in the cache


def read_6k(cik, acc, accepted):
    """(status, period, period key, where) for one 6-K: its EX-99.1 headline only, or, with no EX-99.1 file, the
    headline of a release that follows the signature in the filing's own document ('6-K body')."""
    idx = get(doc_url(cik, acc, f"{acc}-index.htm"))
    name = ex991_of_index(idx)
    if not name:
        prim = primary_of_index(idx)
        rest = after_signature(text_of(body_of(get(doc_url(cik, acc, prim)) or ""))) if prim else ""
        if not rest:
            return "no_item", None, None, "6-K"
        # run 661: Pharming's release opens with the page number ('2 Pharming Group reports ...') and puts bullets,
        # not a dateline, after the headline, so the headline is what comes before the first bullet
        rest = re.sub(r"^\d{1,3}\s+(?=[A-Z])", "", rest)
        b = P_BULLET.search(rest[:201])
        block = rest[:b.start()].strip() if b else ""
        LAST_SEEN[:] = [{"exhibit": prim, "text": rest[:SEEN], "block": block[:SEEN]}]
        st, p, k, where = status_6k(rest, accepted, block)
        return st, p, k, ("6-K body" if where == "EX-99.1" else where)
    rel = body_of(get(doc_url(cik, acc, name)) or "")
    text, block = text_of(rel), first_block(rel)
    LAST_SEEN[:] = [{"exhibit": name, "text": text[:SEEN], "block": block[:SEEN]}]
    return status_6k(text, accepted, block)



def status_6k(text, accepted, block=""):
    """(status, period, period key, where) from a 6-K's EX-99.1 text: results only from a results headline naming one
    fresh period, and never from an annual report, a 20-F, a correction, a restatement or an amendment.

    The headline is the opening words cut at the dateline. Where no dateline is within reach (a subtitle and bullets
    come first), the headline is the exhibit's first block when that is no longer than a headline (200 characters),
    holds no dateline itself (a body that opens 'BOSTON, October 24 -' is never read) and the text opens with it; the
    rejection words are then read over the first 500 characters (subtitle, bullets and the dateline sentence)."""
    head, wider = headline_6k(text)
    if not head and block and len(block) <= 200 and not P_DATELINE.search(block):
        t = P_LEAD6.sub("", (text or "")[:500]).strip()
        if t.startswith(block):
            head, wider = block.strip(" ,;:"), t
    if not head or P_NOT6.search(wider):
        return "not_results", None, None, "6-K"
    r = exhibit_status(head, accepted)
    if r:
        return r + ("EX-99.1",)
    # the headline cut at the dateline can run on into bullets (Cellectis Q2 2026: title, then 'Lasme-cel: Pivotal
    # Phase 2 ...', then the dateline): when the exhibit opens with a first block shorter than that, holding no
    # dateline, the block alone is read; the rejection words were already read over the wider text
    if block and len(block) < len(head) and len(block) <= 200 and not P_DATELINE.search(block) and \
            head.startswith(block.strip(" ,;:")):
        r = exhibit_status(block.strip(" ,;:"), accepted)
        if r:
            return r + ("EX-99.1",)
    return "not_results", None, None, "6-K"


def read_filing(cik, acc, primary, accepted):
    """(status, period, period key, where) for one 8-K."""
    raw = get(doc_url(cik, acc, primary)) if primary else None
    seg = item_202(text_of(raw)) if raw else ""
    st, p, k = classify(seg, accepted)
    if st not in ("no_period", "no_item") or not raw:
        return st, p, k, "8-K"            # a notice, a presentation or a preliminary update: its exhibit is not read
    # the body names no period: the release itself (EX-99.1), first lines only
    idx = get(doc_url(cik, acc, "index.json"), as_json=True) or {}
    items = ((idx.get("directory") or {}).get("item")) or []
    ex = [i.get("name") for i in items if re.search(r"(?i)ex[-_]?99|exhibit99|ex991|pressrel",
                                                    str(i.get("name") or "")) and
          str(i.get("name") or "").lower().endswith((".htm", ".html", ".txt"))]
    if not ex:
        return st, p, k, "8-K"
    rel = get(doc_url(cik, acc, sorted(ex)[0]))
    if not rel:
        return st, p, k, "8-K"
    r = exhibit_status(text_of(rel), accepted)
    if r:
        return r + ("EX-99.1",)
    return st, p, k, "8-K"


def save(cache):
    tmp = CACHE + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cache, fh, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, CACHE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default="")
    ap.add_argument("--budget-min", type=float, default=7.0)
    ap.add_argument("--max-docs", type=int, default=400)
    a = ap.parse_args()
    if not os.environ.get("CI") and not os.environ.get("EARNINGS_SEC_LOCAL"):
        print("earnings 8-K: not in CI (sec.gov is reachable only from the rebuild); cache untouched")
        return 0
    wire, names, announced = newswire(with_days=True)
    try:
        cmap = {str(v["ticker"]).upper(): int(v["cik_str"])
                for v in json.load(io.open(TICKERS, encoding="utf-8")).values()}
    except Exception as e:  # noqa: BLE001
        print(f"::warning::earnings 8-K: {os.path.basename(TICKERS)} unreadable ({type(e).__name__}); nothing read")
        return 0
    try:
        extra = json.load(io.open(CIK_EXTRA, encoding="utf-8")).get("tickers") or {}
    except Exception:  # noqa: BLE001
        extra = {}
    for tk, v in extra.items():
        if tk.upper() not in cmap and isinstance(v, dict) and isinstance(v.get("cik"), int):
            cmap[tk.upper()] = v["cik"]            # only where the SEC file has no entry; same_company() still applies
    try:
        cache = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
        if not isinstance(cache, dict):
            raise ValueError("not an object")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::earnings 8-K: {os.path.basename(CACHE)} unreadable ({type(e).__name__}); starting it again")
        cache = {}
    before = json.dumps({k: v for k, v in cache.items() if k != "fetched"}, sort_keys=True)
    if cache.get("rules_version") != RULES_VERSION:
        for ent in (cache.get("tickers") or {}).values():
            for f in (ent.get("filings") or {}).values():
                if f.get("form") in PERIODIC:
                    continue                       # never opened: rewritten from the filing list, not re-read
                if f.get("status") != "covered":
                    f.pop("status", None)          # re-open under the new rules
                f.pop("accepted_et", None)         # times read under older rules are dropped, not kept
        cache["rules_version"] = RULES_VERSION
    reopen_6k(cache)
    reopen_8k(cache)
    tks = cache.setdefault("tickers", {})
    want = sorted(a.tickers.split(",")) if a.tickers else sorted(names)
    t0, docs, docs6, lists, fails = time.time(), 0, 0, 0, 0
    stats = {"results": 0, "preliminary": 0, "no_period": 0, "not_results": 0, "no_item": 0, "covered": 0,
             "periodic": 0}
    for tk in want:
        if time.time() - t0 > a.budget_min * 60:
            print(f"earnings 8-K: time budget reached after {lists} filing lists; the rest next run")
            break
        cik = cmap.get(tk) or cmap.get(tk.replace(".", "-"))
        if not cik:
            continue
        try:
            sub = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", as_json=True)
        except Exception as e:  # noqa: BLE001
            fails += 1
            print(f"  {tk}: EDGAR filing list unreadable ({type(e).__name__})")
            if fails >= 8 and lists == 0:
                print("::warning::earnings 8-K: EDGAR unreachable; cache untouched")
                return 3
            continue
        lists += 1
        if not same_company((sub or {}).get("name"), names.get(tk)):
            tks.pop(tk, None)
            print(f"  {tk}: EDGAR registrant {str((sub or {}).get('name'))[:40]!r} is not {names.get(tk)!r}; skipped")
            continue
        rec = ((sub or {}).get("filings") or {}).get("recent") or {}
        cols = ["accessionNumber", "form", "items", "filingDate", "acceptanceDateTime", "primaryDocument"]
        if not all(isinstance(rec.get(c), list) for c in cols):
            continue
        rdates = rec.get("reportDate") if isinstance(rec.get("reportDate"), list) and \
            len(rec["reportDate"]) == len(rec["accessionNumber"]) else [""] * len(rec["accessionNumber"])
        ent = tks.setdefault(tk, {"cik": cik, "filings": {}})
        ent["cik"] = cik
        fl = ent.setdefault("filings", {})
        tk6 = 0
        for (acc, form, items, fdate, acct, prim), rdate in zip(zip(*(rec[c] for c in cols)), rdates):
            if form in PERIODIC and str(fdate) >= FROM and ACC.match(str(acc)):
                periodic(fl, acc, form, fdate, accepted_et(acct), rdate, cik, announced.get(tk), wire.get(tk, []))
                continue
            if not (form == "6-K" or (form == "8-K" and "2.02" in str(items or ""))) or str(fdate) < FROM or \
                    not ACC.match(str(acc)):
                continue
            f = fl.setdefault(acc, {})
            f.update({"form": form, "items": items, "filing_date": fdate, "accepted_et": accepted_et(acct),
                      "url": doc_url(cik, acc, f"{acc}-index.htm")})
            if f.get("status") and f["status"] != "covered" and not f.get("reread"):
                continue
            if covered(f["accepted_et"] or fdate, wire.get(tk, [])):
                f["status"] = "covered"
                f.pop("seen", None)
                f.pop("reread", None)
                continue
            if not f.get("reread"):
                f.pop("status", None)          # was covered by a newswire row that is gone: open it
            if form == "6-K" and not near_announced(f["accepted_et"] or fdate, announced.get(tk)):
                continue                       # not on or just after an announced day: it could never count
            # 6-Ks are many (share notices, AGM papers): only those on or just after an announced day are opened, at
            # most a third of the openings and 8 a company a run, newest first (EDGAR's order)
            if docs >= a.max_docs or time.time() - t0 > a.budget_min * 60 or \
                    (form == "6-K" and (docs6 >= a.max_docs // 3 or tk6 >= 8)):
                continue                       # opened on a later run
            LAST_SEEN.clear()
            try:
                st, p, k, where = (read_6k(cik, acc, f["accepted_et"]) if form == "6-K" else
                                   read_filing(cik, acc, prim, f["accepted_et"]))
            except Exception as e:  # noqa: BLE001
                print(f"  {tk} {acc}: filing unreadable ({type(e).__name__}); next run")
                continue
            docs += 1
            docs6 += form == "6-K"
            tk6 += form == "6-K"
            f.update({"status": st, "period": p, "period_key": k, "where": where})
            f.pop("reread", None)
            if form == "6-K" and st == "not_results" and LAST_SEEN:
                f["seen"] = LAST_SEEN[0]       # the public exhibit's opening words, to trace a miss
            else:
                f.pop("seen", None)
            if docs % 25 == 0:
                save(cache)                    # a step cut off by its timeout keeps what it opened
    for ent in tks.values():
        for f in (ent.get("filings") or {}).values():
            if f.get("status") in stats:
                stats[f["status"]] += 1
    cache["check"] = self_check(cache, {tk: [(p, k) for p, k in v] for tk, v in wire.items()})
    cache["check"]["dated"], cache["check"]["dated_bad"] = filing_date_check(cache)
    if lists == 0:
        print("::warning::earnings 8-K: no filing list read; cache untouched")
        return 3
    if json.dumps({k: v for k, v in cache.items() if k != "fetched"}, sort_keys=True) != before:
        cache["fetched"] = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
        save(cache)                            # unchanged: not rewritten, so the commit carries no churn
    print(f"earnings 8-K/6-K: {lists} filing lists, {docs} filings opened ({docs6} 6-K); " +
          ", ".join(f"{v} {k}" for k, v in stats.items()) +
          f"; 8-K minus newswire median {cache['check']['median_min']} min over {cache['check']['n']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
