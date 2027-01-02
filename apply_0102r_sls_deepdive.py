# -*- coding: utf-8 -*-
"""apply_0102r_sls_deepdive.py -- /research/sls-deep-dive: facts from SELLAS's filings through Dec 28, 2026,
and no trading-view lines.

Same sources as apply_0102q_sls_current.py (read 2027-01-02): 10-Q Q3 2026 (Nov 12), 8-K Ex 99.1 Q3 results
(Nov 12), 8-K Ex 99.1 REGAL topline (Nov 17), 8-K underwriting agreement (filed Nov 20), SELLAS release on the
offering closing (Nov 20), GlobeNewswire SLS009 Group 4 release (Dec 14, 08:35 ET), 8-K Ex 99.1 shareholder
letter (Dec 28).

Removed as opinion or trading view, not refreshed:
  - "Expectations are elevated going into the readout" (with a hand-typed "503%" trailing-year figure)
  - "Positive REGAL headlines have historically been sold" (the numbers stay in the reaction record)
  - "Part of the mid-2026 move was not clinical" (unnamed press coverage's reading of trader motive)
  - "bull case" / "bear case" labels; "were sold on the day" becomes "closed lower on the day"
Idempotent: a pair is skipped when its new text is already present.
"""
import io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "build_sls_deepdive.py")
P = os.path.join(HERE, "pdufa_site_src", "research", "sls-deep-dive", "index.html")

Q3 = "https://www.sec.gov/Archives/edgar/data/1390478/000139047826000020/sls-20260930.htm"
Q3PR = "https://www.sec.gov/Archives/edgar/data/1390478/000139047826000021/sls-202611128xkexhibit991.htm"
TOP = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926128825/tm2629947d1_ex99-1.htm"
PRICE8K = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926130331/tm2630303d1_8k.htm"
CLOSE = ("https://ir.sellaslifesciences.com/news/News-Details/2026/SELLAS-Life-Sciences-Announces-Closing-of-"
         "Underwritten-Public-Offering-and-Full-Exercise-of-the-Underwriters-Option-to-Purchase-Additional-Shares/default.aspx")
G4 = "https://www.globenewswire.com/news-release/2026/12/14/3420712/0/en/index.html"
LETTER = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926140812/tm2632741d1_ex99-1.htm"

COMMON = [
    ('<div class="big">78 / 80</div><div class="note">as of May 11, 2026</div>',
     '<div class="big">80 / 80</div><div class="note">reached Oct 28, 2026 (78 as of May 11, 2026)</div>'),
    ('<div class="big">$107.1M</div><div class="note">at Mar 31, 2026 (+$7.5M warrants)</div>',
     '<div class="big">$134.7M</div><div class="note">at Sep 30, 2026 (Q3 10-Q) &middot; does not include the Nov 20 offering (about $161.8M net, after this date)</div>'),
    ('<h2>Documented bull and bear facts</h2>',
     '<h2>Documented facts, grouped</h2>'),
    ('<h3>Facts cited by the bull case</h3>', '<h3>Program strengths on record</h3>'),
    ('<h3>Facts cited by the bear case</h3>', '<h3>Risks and costs on record</h3>'),
]
# Multi-line builder text; the page carries the same words on one line after whitespace collapse, so the
# page gets its own list below.
BUILDER = [
    ("""<div class="fact">The two <b>most positive-sounding REGAL headlines were sold on the day</b>: the 60th-event interim""",
     """<div class="fact">The two <b>most positive-sounding REGAL headlines closed lower on the day</b>: the 60th-event interim"""),
    ("""<p>Both columns contain only statements traceable to a primary source or computed from market data. They are
presented without weighting; neither column is a recommendation.</p>""",
     """<p>Both columns contain only statements traceable to a primary source or computed from market data, grouped
without weighting. Neither column is a recommendation, and neither says what the stock will do.</p>"""),
    ("""<div class="fact"><b>Balance sheet:</b> $107.1M cash and equivalents at Mar 31, 2026, plus $7.5M of warrant
proceeds received in Q2 2026 to date; total liabilities of $6.8M and no debt disclosed.</div>
<div class="fact"><b>A $150M ATM facility is established and entirely unused</b>: the company states it has not
sold any shares through it to date.</div>
<div class="fact"><b>R&amp;D spend is being directed at launch readiness:</b> Q1 2026 R&amp;D rose to $5.1M from
$3.2M, which the company attributes partly to preparation for a potential Biologics License Application for GPS
following the REGAL final analysis.</div>""",
     """<div class="fact"><b>REGAL met its primary endpoint</b> (Nov 17, 2026 8-K): median overall survival 24.0 months
with GPS vs 14.7 months with best available therapy, hazard ratio 0.59, two-sided p=0.035, 126 patients randomized.
These are the company's figures; it intends to present the full data at a major medical meeting in mid-2027.</div>
<div class="fact"><b>Balance sheet:</b> $134.7M cash and equivalents at Sep 30, 2026 and no debt disclosed (Q3 10-Q).
After the quarter, the offering that closed Nov 20 raised $172.5M gross, about $161.8M net.</div>
<div class="fact"><b>The $150M ATM was still unused</b> when the Q3 10-Q was filed on Nov 12, 2026: the company states
it has not sold any shares through it to date.</div>
<div class="fact"><b>R&amp;D rose with BLA preparation:</b> Q3 2026 R&amp;D was $7.0M vs $4.2M in Q3 2025, which the
company attributes mainly to manufacturing, clinical and regulatory consulting and trial costs in preparation for a
potential Biologics License Application for GPS. It targets a BLA submission within the first half of 2027 (Dec 28
letter).</div>"""),
    ("""<div class="fact"><b>A second, independent catalyst is scheduled:</b> an 80-patient Phase 2 of SLS009 in newly
diagnosed first-line AML began dosing, with topline data expected in Q4 2026.</div>""",
     """<div class="fact"><b>SLS009 in newly diagnosed AML (Phase 2, Group 4, preliminary, Dec 14, 2026):</b> in
TP53-mutated patients, 89% ORR (8 of 9) with SLS009 plus azacitidine/venetoclax vs 40% (4 of 10) with
azacitidine/venetoclax alone; 75% vs 63% across all 39 evaluable. The groups are small and no survival data were
reported; Group 5 (randomized) is enrolling.</div>"""),
    ("""<div class="fact"><b>Share count roughly doubled year over year.</b> Weighted-average shares outstanding rose from
87.8M in Q1 2025 to 172.5M in Q1 2026; shares outstanding grew from 153.1M at Dec 31, 2025 to 181.3M at Mar 31,
2026.</div>
<div class="fact"><b>The unused $150M ATM represents authorized future dilution</b> on top of that increase.</div>
<div class="fact"><b>Losses are widening.</b> Net loss was $8.4M in Q1 2026 versus $5.8M in Q1 2025; accumulated
deficit stood at $283.4M at Mar 31, 2026.</div>""",
     """<div class="fact"><b>The share count keeps growing.</b> Shares outstanding grew from 153.1M at Dec 31, 2025 to
203.5M at Sep 30, 2026, mostly from warrant exercises (Q3 10-Q), then 13.3M more were sold at $13.00 in the offering
that closed Nov 20.</div>
<div class="fact"><b>The $150M ATM (unused as of Nov 12) is authorized future dilution</b> on top of that increase.</div>
<div class="fact"><b>Losses are widening.</b> Net loss was $10.1M in Q3 2026 versus $6.8M in Q3 2025 ($28.1M vs
$19.2M for the first nine months); accumulated deficit stood at $303.1M at Sep 30, 2026.</div>"""),
    ("""<div class="fact"><b>Positive REGAL headlines have historically been sold.</b> The interim-analysis pass closed
&minus;13.3% on the day on 17.4x volume; the 60-event trigger closed &minus;4.6% and fell 17.8% over the next
session.</div>
<div class="fact"><b>Part of the mid-2026 move was not clinical.</b> Coverage of the June 25, 2026 surge attributed
it substantially to amended change-of-control executive agreements being read as merger preparation, and to
retail/WallStreetBets momentum, rather than to trial data.</div>
<div class="fact"><b>Expectations are elevated going into the readout.</b> The stock closed at ${last:.2f} on
{rows[-1][0] if rows else ''}, against a 52-week range of ${lo52:.2f} to ${hi52:.2f}, having risen roughly 503%
over the trailing year.</div>
""", ""),
    ("""SLS daily closes, Oct 2024 to Aug 2026 (split-adjusted).""",
     """SLS daily closes, {_mon(rows[0][0])} to {_mon(rows[-1][0])} (split-adjusted)."""),
    ("""def main():
    key = load_key()""",
     """def _mon(iso):
    import calendar
    return f"{calendar.month_abbr[int(iso[5:7])]} {iso[:4]}"


def main():
    key = load_key()"""),
]

KV_OLD = """<div class="kv"><span>Events disclosed</span><b>60 (Dec 2024) &rarr; 72 (Dec 26, 2025) &rarr; 78 (May 11, 2026)</b></div>"""
KV_NEW = ("""<div class="kv"><span>Events disclosed</span><b>60 (Dec 2024) &rarr; 72 (Dec 26, 2025) &rarr; 78 (May 11, 2026) &rarr; 80 (Oct 28, 2026)</b></div>\n"""
          """<div class="kv"><span>REGAL result</span><b>Met its primary endpoint: median OS 24.0 vs 14.7 months, HR 0.59, two-sided p=0.035 (Nov 17, 2026; company figures)</b></div>\n"""
          """<div class="kv"><span>REGAL next steps</span><b>Full data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027 (Dec 28, 2026 letter)</b></div>""")
KV = [
    (KV_OLD, KV_NEW),
    ("""<div class="kv"><span>SLS009 next catalyst</span><b>Phase 2, newly diagnosed 1L AML, 80 patients: topline expected Q4 2026</b></div>""",
     """<div class="kv"><span>SLS009 newly diagnosed AML</span><b>Phase 2: Group 4 preliminary data reported Dec 14, 2026; Group 5 (randomized) enrolling</b></div>"""),
    ("""<div class="kv"><span>Q1 2026 net loss</span><b>$8.4M ($0.05/share)</b></div>""",
     """<div class="kv"><span>Q3 2026 net loss</span><b>$10.1M ($0.05/share)</b></div>"""),
    ("""<div class="kv"><span>Cash at Mar 31, 2026</span><b>$107.1M (+$7.5M warrant proceeds in Q2 to date)</b></div>""",
     """<div class="kv"><span>Cash at Sep 30, 2026</span><b>$134.7M; the Nov 20 offering then raised $172.5M gross, about $161.8M net</b></div>"""),
    ("""<h2>Primary sources</h2>\n<ul>\n""",
     """<h2>Primary sources</h2>\n<ul>\n"""
     f"""<li><a href="{LETTER}">SEC 8-K Exhibit 99.1: shareholder letter (Dec 28, 2026)</a>: full REGAL data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027.</li>\n"""
     f"""<li><a href="{G4}">SELLAS: SLS009 Group 4 preliminary Phase 2 data (Dec 14, 2026)</a>: 89% response rate (8/9) with SLS009 added vs 40% (4/10) on aza/ven alone, among evaluable newly diagnosed patients with TP53-mutated AML.</li>\n"""
     f"""<li><a href="{CLOSE}">SELLAS: offering closed (Nov 20, 2026)</a>: 13,269,231 shares at $13.00, $172.5M gross.</li>\n"""
     f"""<li><a href="{PRICE8K}">SEC Form 8-K, filed Nov 20, 2026</a>: underwriting agreement; about $161.8M net with the underwriters' option.</li>\n"""
     f"""<li><a href="{TOP}">SEC 8-K Exhibit 99.1: REGAL topline (Nov 17, 2026)</a>: median OS 24.0 vs 14.7 months, HR 0.59, p=0.035; 126 patients randomized.</li>\n"""
     f"""<li><a href="{Q3}">SEC Form 10-Q for the quarter ended Sep 30, 2026 (filed Nov 12, 2026)</a>: $134.7M cash; shares; Q3 and nine-month losses; accumulated deficit $303.1M; ATM unused.</li>\n"""
     f"""<li><a href="{Q3PR}">SEC 8-K Exhibit 99.1: Q3 2026 results (Nov 12, 2026)</a>: R&amp;D $7.0M vs $4.2M; BLA preparation.</li>\n"""),
]


def norm(s):
    return re.sub(r"\s+", " ", s)


def swap(path, pairs, collapse=False):
    s = io.open(path, encoding="utf-8").read()
    o = s
    for a, b in pairs:
        if collapse:
            a, b = norm(a), norm(b)
        if b and b in s:
            continue
        if s.count(a) != 1:
            if not b and s.count(a) == 0:
                continue
            sys.exit(f"{os.path.basename(path)}: expected 1 of {a[:90]!r}, found {s.count(a)}")
        s = s.replace(a, b)
    if s != o:
        io.open(path, "w", encoding="utf-8", newline="").write(s)
    return s != o


def page_removals(s):
    """The three removed facts as rendered (values filled in)."""
    pats = [r'<div class="fact"><b>Positive REGAL headlines have historically been sold\.</b>.*?</div>\s*',
            r'<div class="fact"><b>Part of the mid-2026 move was not clinical\.</b>.*?</div>\s*',
            r'<div class="fact"><b>Expectations are elevated going into the readout\.</b>.*?</div>\s*']
    for p in pats:
        s = re.sub(p, "", s, flags=re.S)
    return s


def corrections():
    import json
    CP = os.path.join(HERE, "_corrections.json")
    c = json.load(io.open(CP, encoding="utf-8"))
    page = "/research/sls-deep-dive"
    if any(e.get("page") == page and e.get("date") == "2027-01-02" for e in c["entries"]):
        return False
    c["entries"].append({
        "date": "2027-01-02",
        "page": page,
        "was": "The SELLAS deep dive stopped at the March 31, 2026 report: $107.1M cash, a Q1 net loss of $8.4M, 181.3M shares, \"78 / 80\" REGAL events, and SLS009 topline \"expected in Q4 2026\". It also carried three lines that were a market view rather than a fact: \"Expectations are elevated going into the readout\" (with a fixed 503% trailing-year figure), \"Positive REGAL headlines have historically been sold\", and \"Part of the mid-2026 move was not clinical\" (press coverage's reading of why traders bought), under \"bull case\" and \"bear case\" headings.",
        "now": "The facts come from the Q3 10-Q and the 8-Ks filed through Dec 28, 2026: 80 of 80 events (Oct 28), the REGAL topline (median OS 24.0 vs 14.7 months, HR 0.59), $134.7M cash at Sep 30, a Q3 net loss of $10.1M, 203.5M shares at Sep 30 plus 13.3M sold in the Nov 20 offering ($172.5M gross), the SLS009 Group 4 preliminary data (Dec 14) and the company's BLA target for the first half of 2027. The three market-view lines are removed, not refreshed; the reaction figures they cited stay in the reaction record. The columns are now headed \"Program strengths on record\" and \"Risks and costs on record\".",
        "source": "10-Q for Q3 2026: " + Q3 + " ; 8-K REGAL topline: " + TOP + " ; offering closed: " + CLOSE + " ; SLS009 Group 4: " + G4 + " ; 8-K shareholder letter: " + LETTER,
    })
    json.dump(c, io.open(CP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    io.open(CP, "a", encoding="utf-8").write("\n")
    return True


if __name__ == "__main__":
    print("corrections", corrections())
    print("builder", swap(B, COMMON + BUILDER + KV))
    s = io.open(P, encoding="utf-8").read()
    n = page_removals(s)
    if n != s:
        io.open(P, "w", encoding="utf-8", newline="").write(n)
    # The page's HTML kept the builder's line breaks or collapsed them; try as-is first, then collapsed.
    page_pairs = [x for x in BUILDER if "{" not in x[0] + x[1] and x[1]]
    try:
        swap(P, COMMON + KV + page_pairs)
    except SystemExit:
        swap(P, COMMON + KV + page_pairs, collapse=True)
    print("page done")
