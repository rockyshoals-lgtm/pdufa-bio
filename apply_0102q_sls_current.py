# -*- coding: utf-8 -*-
"""apply_0102q_sls_current.py -- bring /sls facts up to SELLAS's filings through Dec 28, 2026.

Read 2027-01-02 (dates are SEC filing dates and release datelines, Eastern):
  10-Q for Q3 2026 (filed Nov 12): cash $134,711K at Sep 30; cover 203,859,151 shares at Nov 11;
    Q3 net loss $10,091K vs $6,791K; 9M $28,103K vs $19,205K; accumulated deficit $303,091K;
    9M warrant exercises $85.1M from 50.4M at $1.69; 8,122K warrants left; 2026 ATM unused;
    33,740K shares reserved; twelve-month funding statement.
  8-K Nov 12 Ex 99.1 (Q3 release): R&D $7.0M vs $4.2M, BLA preparation.
  8-K Nov 17 Ex 99.1: REGAL topline; BLA submission for GPS in the first half of 2027.
  8-K Nov 20 (report date Nov 18): 11,538,462 shares at $13.00, option 1,730,769, ~$161.8M net.
  SELLAS release Nov 20: closing, 13,269,231 shares, $172.5M gross.
  SELLAS release Dec 7: J.P. Morgan talk Jan 13, 2027, 12:45 PM ET.
  GlobeNewswire Dec 14 (08:35 ET): SLS009 Group 4 preliminary data.
  8-K Dec 28 Ex 99.1 (shareholder letter): full REGAL data at a major meeting mid-2027; BLA targeted
    within the first half of 2027.
Idempotent: a pair is skipped when its new text is already present.
"""
import io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "build_sls_hub.py")
P = os.path.join(HERE, "pdufa_site_src", "sls", "index.html")

Q3 = "https://www.sec.gov/Archives/edgar/data/1390478/000139047826000020/sls-20260930.htm"
Q3PR = "https://www.sec.gov/Archives/edgar/data/1390478/000139047826000021/sls-202611128xkexhibit991.htm"
TOP = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926128825/tm2629947d1_ex99-1.htm"
PRICE8K = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926130331/tm2630303d1_8k.htm"
CLOSE = ("https://ir.sellaslifesciences.com/news/News-Details/2026/SELLAS-Life-Sciences-Announces-Closing-of-"
         "Underwritten-Public-Offering-and-Full-Exercise-of-the-Underwriters-Option-to-Purchase-Additional-Shares/default.aspx")
JPM = ("https://ir.sellaslifesciences.com/news/News-Details/2026/SELLAS-Life-Sciences-to-Present-at-the-45th-Annual-"
       "J-P--Morgan-Healthcare-Conference/default.aspx")
G4 = "https://www.globenewswire.com/news-release/2026/12/14/3420712/0/en/index.html"
LETTER = "https://www.sec.gov/Archives/edgar/data/1390478/000110465926140812/tm2632741d1_ex99-1.htm"

COMMON = [
    ('<div class="big">$138.3M</div><div class="note">Jun 30, 2026 (Q2 10-Q; was $71.8M at YE2025) &middot; $150M ATM unused</div>',
     '<div class="big">$134.7M</div><div class="note">Sep 30, 2026 (Q3 10-Q; was $71.8M at YE2025) &middot; does not include the Nov 20 offering (about $161.8M net, after this date)</div>'),
    ('<div class="note">Q2 2026 net loss</div><div class="big">$9.6M</div><div class="note">vs $6.6M in Q2 2025 &middot; R&amp;D $6.3M (BLA prep)</div>',
     '<div class="note">Q3 2026 net loss</div><div class="big">$10.1M</div><div class="note">vs $6.8M in Q3 2025 &middot; R&amp;D $7.0M (BLA prep)</div>'),
    ('<div class="note">Next dated catalyst</div><div class="big" style="font-size:20px">SLS009 Ph2 topline</div><div class="note">Q4 2026 guidance (28 enrolled, Aug 11 8-K)</div>',
     '<div class="note">Next company-guided milestone</div><div class="big" style="font-size:20px">GPS BLA, 1H 2027</div><div class="note">target in the Dec 28, 2026 letter &middot; full REGAL data at a mid-2027 meeting &middot; J.P. Morgan talk Jan 13, 12:45 PM ET</div>'),
    ('<div class="fact"><b>$138.3M cash</b> at Jun 30, 2026 (Q2 10-Q), up from $71.8M at year-end 2025; no debt disclosed. The 10-Q states cash is expected to fund planned operations <b>for at least the next twelve months</b> from its issuance.</div>',
     '<div class="fact"><b>$134.7M cash</b> at Sep 30, 2026 (Q3 10-Q), up from $71.8M at year-end 2025; no debt disclosed. The 10-Q states cash is expected to fund current planned operations <b>for at least the next twelve months</b> from its issuance. After the quarter, the Nov 20 offering raised <b>$172.5M gross, about $161.8M net</b>.</div>'),
    ('<div class="fact"><b>The cash came from warrant holders, not a new offering</b>: $82.9M received in H1 2026 from the exercise of 48.8M warrants at a weighted-average $1.70 per share (Q2 10-Q). Only 9.7M warrants remained outstanding at Jun 30.</div>',
     '<div class="fact"><b>Before November, the 2026 cash came from warrant holders</b>: $85.1M received in the first nine months of 2026 from the exercise of 50.4M warrants at a weighted-average $1.69 per share (Q3 10-Q). 8.1M warrants remained outstanding at Sep 30.</div>'),
    ('<div class="fact">A <b>$150M ATM is established and entirely unused</b>; the Q2 10-Q states the company has not sold any shares through it to date.</div>',
     '<div class="fact">The <b>$150M ATM was still unused</b> when the Q3 10-Q was filed on Nov 12, 2026; it states the company has not sold any shares through it to date.</div>'),
    ('<div class="fact">Q2 2026 R&amp;D rose to $6.3M from $3.9M ($11.4M vs $7.1M for the half), attributed primarily to manufacturing, regulatory consulting and trial costs in <b>preparation for a potential BLA</b> for GPS following the final analysis.</div>',
     '<div class="fact">Q3 2026 R&amp;D rose to $7.0M from $4.2M, attributed mainly to manufacturing, clinical and regulatory consulting and trial costs in <b>preparation for a potential BLA</b> for GPS following the final analysis (Nov 12, 2026 release).</div>'),
    ('<div class="fact">A second, independent catalyst: <b>Phase 2 of SLS009 in newly diagnosed first-line AML, topline expected Q4 2026</b> (28 patients enrolled per the Aug 11, 2026 8-K).</div>',
     '<div class="fact">SLS009 in newly diagnosed AML (Phase 2, Group 4, preliminary, Dec 14, 2026 release): in TP53-mutated patients, <b>89% ORR (8 of 9)</b> with SLS009 plus azacitidine/venetoclax vs 40% (4 of 10) with azacitidine/venetoclax alone; 75% vs 63% across all 39 evaluable. The groups are small and no survival data were reported; Group 5 is enrolling.</div>'),
    ('<div class="fact"><b>Share count roughly doubled year over year</b>: weighted-average shares 98.6M (Q2 2025) to 189.2M (Q2 2026); shares outstanding 153.1M at Dec 31, 2025 to <b>201.9M at Jun 30, 2026</b>, mostly from warrant exercises (Q2 10-Q).</div>',
     '<div class="fact"><b>The share count keeps growing</b>: shares outstanding 153.1M at Dec 31, 2025 to <b>203.5M at Sep 30, 2026</b>, mostly from warrant exercises (Q3 10-Q), then 13.3M more sold at $13.00 in the offering that closed Nov 20.</div>'),
    ('<div class="fact">The <b>unused $150M ATM</b> represents authorized future dilution on top of that increase, and 35.3M further shares are reserved for warrants, options, RSUs and plan issuance.</div>',
     '<div class="fact">The <b>$150M ATM</b> (unused as of Nov 12) is authorized future dilution on top of that increase, and 33.7M further shares were reserved for warrants, options, RSUs and plan issuance at Sep 30 (Q3 10-Q).</div>'),
    ('<div class="fact"><b>Losses are widening</b>: net loss $9.6M in Q2 2026 vs $6.6M in Q2 2025 ($18.0M vs $12.4M for the half); accumulated deficit $293.0M at Jun 30, 2026.</div>',
     '<div class="fact"><b>Losses are widening</b>: net loss $10.1M in Q3 2026 vs $6.8M in Q3 2025 ($28.1M vs $19.2M for the first nine months); accumulated deficit $303.1M at Sep 30, 2026.</div>'),
    ('<div class="kv"><span>SLS009 next catalyst</span><b>Phase 2 first-line AML topline expected Q4 2026 (28 enrolled, Aug 11 8-K)</b></div>',
     '<div class="kv"><span>REGAL next steps</span><b>Full data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027 (Dec 28, 2026 letter)</b></div>\n'
     '<div class="kv"><span>SLS009 newly diagnosed AML</span><b>Group 4 preliminary data reported Dec 14, 2026; Group 5 (randomized) enrolling</b></div>'),
    ('<h2>Primary sources</h2>\n<ul>\n',
     '<h2>Primary sources</h2>\n<ul>\n'
     f'<li><a href="{LETTER}">SEC 8-K Exhibit 99.1: shareholder letter (Dec 28, 2026)</a>: full REGAL data at a major medical meeting in mid-2027; BLA submission targeted within the first half of 2027; offering proceeds.</li>\n'
     f'<li><a href="{G4}">SELLAS: SLS009 Group 4 preliminary Phase 2 data (Dec 14, 2026)</a>: 89% response rate (8/9) with SLS009 added vs 40% (4/10) on aza/ven alone, among evaluable newly diagnosed patients with TP53-mutated AML.</li>\n'
     f'<li><a href="{JPM}">SELLAS: J.P. Morgan Healthcare Conference presentation (Dec 7, 2026)</a>: Jan 13, 2027, 12:45 PM ET.</li>\n'
     f'<li><a href="{CLOSE}">SELLAS: offering closed (Nov 20, 2026)</a>: 13,269,231 shares at $13.00, $172.5M gross, underwriters\' option exercised in full.</li>\n'
     f'<li><a href="{PRICE8K}">SEC Form 8-K, filed Nov 20, 2026 (Items 1.01, 8.01)</a>: underwriting agreement, 11,538,462 shares at $13.00 plus a 1,730,769-share option; about $161.8M net with the option.</li>\n'
     f'<li><a href="{TOP}">SEC 8-K Exhibit 99.1: REGAL topline (Nov 17, 2026)</a>: median OS 24.0 vs 14.7 months, HR 0.59, p=0.035; BLA preparation for the first half of 2027.</li>\n'
     f'<li><a href="{Q3}">SEC Form 10-Q for the quarter ended Sep 30, 2026 (filed Nov 12, 2026)</a>: $134.7M cash; 203,859,151 shares on the cover (Nov 11); $85.1M from 50.4M warrant exercises in nine months; 2026 ATM unused; twelve-month funding statement; accumulated deficit $303.1M.</li>\n'
     f'<li><a href="{Q3PR}">SEC 8-K Exhibit 99.1: Q3 2026 results (Nov 12, 2026)</a>: R&amp;D $7.0M vs $4.2M; BLA preparation.</li>\n'),
]

BUILDER = [
    ("""            '<p>Every SEC filing and company press release, newest first, with executive quotes '
            'taken verbatim from the source document. Updated daily. Nothing here is a third-party '
            'report: each item links to the filing or the release it came from.</p>'
            f'<div class="card acts">{act}</div>'
            f'<div class="note" style="margin-top:-4px">Sources: SEC EDGAR (CIK 1390478) and the '
            f'SELLAS investor newsroom. Last collected {PXDATE}.</div>')""",
     """            '<p>Every SEC filing and company press release recorded, newest first, with executive quotes '
            'taken verbatim from the source document. Nothing here is a third-party '
            'report: each item links to the filing or the release it came from.</p>'
            f'<div class="card acts">{act}</div>'
            f'<div class="note" style="margin-top:-4px">Sources: SEC EDGAR (CIK 1390478) and the '
            f'SELLAS investor newsroom. Newest item {NEWEST}; last collected {LAST_RUN}.</div>')"""),
    ("""    act = activity_html(events)
""",
     """    act = activity_html(events)
    # 2027-01-02: the feed said "Updated daily" while the page sat frozen on a Nov 4 item. It now states the
    # newest item it shows and the day the collector last ran, so a stale feed reads as stale.
    NEWEST = max((e.get("date", "") for e in events
                  if e.get("material") or e.get("kind") == "press_release"), default="")
    try:
        LAST_RUN = json.load(open(os.path.join(HERE, "_sls_activity.json"), encoding="utf-8")).get("last_run") or PXDATE
    except Exception:
        LAST_RUN = PXDATE
"""),
    ("""tracker, updated daily: REGAL 80th-event status, the executive""",
     """tracker: REGAL topline and 80th-event record, the executive"""),
    ("""    # Market value at the last close on the last SOURCED share count (Q2 10-Q cover, Jun 30,
    # 2026: 201,918,874 shares). Stated as such: the count is a quarter-end fact, the price is
    # today's, and the product is arithmetic, not a data-vendor field.
    SHARES_OUT = 201_918_874
    SHARES_ASOF = "Jun 30, 2026"
""",
     """    # Market value at the last close on the last SOURCED share count. Q3 10-Q cover: 203,859,151
    # shares at Nov 11, 2026; the offering that closed Nov 20 added 13,269,231 (SELLAS release). A close
    # from before Nov 20 uses the cover count alone. Stated as such: the product is arithmetic, not a
    # data-vendor field.
    if str(lastd)[:10] >= "2026-11-20":
        SHARES_OUT = 203_859_151 + 13_269_231
        SHARES_ASOF = "203,859,151 on the Q3 10-Q cover, Nov 11, 2026, plus 13,269,231 sold in the Nov 20 offering"
    else:
        SHARES_OUT = 203_859_151
        SHARES_ASOF = "Q3 10-Q cover, Nov 11, 2026"
"""),
    ("""{SHARES_OUT:,} shares (10-Q cover, {SHARES_ASOF})""", """{SHARES_OUT:,} shares ({SHARES_ASOF})"""),
]

PAGE = [
    ("""<p>Every SEC filing and company press release, newest first, with executive quotes taken verbatim from the source document. Updated daily. Nothing here is a third-party report: each item links to the filing or the release it came from.</p>""",
     """<p>Every SEC filing and company press release recorded, newest first, with executive quotes taken verbatim from the source document. Nothing here is a third-party report: each item links to the filing or the release it came from.</p>"""),
    ("""SELLAS investor newsroom. Last collected 2026-11-12.""",
     """SELLAS investor newsroom. Newest item 2026-11-04; last collected 2026-11-12. Later releases (Nov 12 to Dec 28, 2026) are summarized above and listed under Primary sources until this feed is rebuilt."""),
    ("""tracker, updated daily: REGAL 80th-event status, the executive""",
     """tracker: REGAL topline and 80th-event record, the executive"""),
    ("""<div class="big">$1.64B</div><div class="note">201,918,874 shares (10-Q cover, Jun 30, 2026) &times; $8.12 close of 2026-11-12""",
     """<div class="big">$1.66B</div><div class="note">203,859,151 shares (Q3 10-Q cover, Nov 11, 2026) &times; $8.12 close of 2026-11-12"""),
]


MULTI = {"tracker, updated daily: REGAL 80th-event status, the executive"}   # meta description and its og copy


def swap(path, pairs):
    s = io.open(path, encoding="utf-8").read()
    o = s
    for a, b in pairs:
        if b in s:
            continue
        if s.count(a) != 1 and not (a in MULTI and s.count(a) > 1):
            sys.exit(f"{os.path.basename(path)}: expected 1 of {a[:80]!r}, found {s.count(a)}")
        s = s.replace(a, b)
    if s != o:
        io.open(path, "w", encoding="utf-8", newline="").write(s)
    return s != o


S = os.path.join(HERE, "_sls_verified_through.json")
SINCE = [
    {"date": "2026-11-20",
     "text": "SELLAS closed the offering: 13,269,231 shares at $13.00, $172.5 million gross, with the underwriters' option exercised in full",
     "url": CLOSE},
    {"date": "2026-12-28",
     "text": "SELLAS's shareholder letter said it intends to present the full REGAL data at a major medical meeting in mid-2027 and targets a BLA submission within the first half of 2027",
     "url": LETTER},
]
READ_NOTE = ("2027-01-02: read every material SELLAS filing after 2026-09-06 that the Jan 2 CI run of "
             "check_sls_filings.py listed (22 filings, 5 material): 10-Q Q3 2026 and 8-K Q3 results (both Nov 12), "
             "8-K REGAL topline (Nov 17), 8-K underwriting agreement (filed Nov 20), 8-K shareholder letter (Dec 28). "
             "The other 17 are Forms 4 and 144 and offering documents. Nothing after Dec 28 was read, so the date stops there; "
             "the check advances it only when EDGAR shows nothing material since.")


def state():
    import json
    d = json.load(io.open(S, encoding="utf-8"))
    o = json.dumps(d, indent=1)
    if d.get("verified_through", "") < "2026-12-28":
        d["verified_through"] = "2026-12-28"
        d["last_checked"] = "2027-01-02"
    have = {x.get("url") for x in d.get("since") or []}
    d["since"] = (d.get("since") or []) + [x for x in SINCE if x["url"] not in have]
    d["_read_note"] = READ_NOTE
    n = json.dumps(d, indent=1)
    if n != o:
        io.open(S, "w", encoding="utf-8", newline="").write(n)
    return n != o


def box_line(x):
    import sls_resolution as R
    return f'<p><b>{R.pretty(x["date"])}:</b> {x["text"]} (<a href="{x["url"]}">release</a>).</p>'


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    print("state", state())
    OFFER = ('<p><b>Nov 17, 2026:</b> After the close, SELLAS announced a proposed $150.0 million underwritten public '
             'offering of common stock (<a href="https://www.globenewswire.com/news-release/2026/11/17/3405168/0/en/'
             'sellas-life-sciences-announces-proposed-150-0-million-underwritten-public-offering.html">release</a>).</p>')
    PAGE.append((OFFER, OFFER + "".join(box_line(x) for x in SINCE)))
    import json
    CP = os.path.join(HERE, "_corrections.json")
    c = json.load(io.open(CP, encoding="utf-8"))
    if not any(e.get("page") == "/sls" and e.get("date") == "2027-01-02" for e in c["entries"]):
        c["entries"].append({
            "date": "2027-01-02",
            "page": "/sls",
            "was": "The SELLAS tracker said its activity feed was \"Updated daily\", but its newest item was a Nov 4, 2026 release, and its facts stopped at the June 30, 2026 report: $138.3M cash, a Q2 net loss of $9.6M, 201,918,874 shares, an unused ATM, and \"SLS009 Ph2 topline, Q4 2026\" as the next dated catalyst. Its rebuild had been on hold since SELLAS filed its Q3 10-Q on Nov 12, because the page's EDGAR check waits for someone to read new material filings.",
            "now": "The facts come from the Q3 10-Q and the 8-Ks filed through Dec 28, 2026: $134.7M cash at Sep 30, a Q3 net loss of $10.1M (vs $6.8M), 203,859,151 shares on the 10-Q cover, then 13,269,231 shares sold at $13.00 in the offering that closed Nov 20 ($172.5M gross, about $161.8M net). The SLS009 Group 4 preliminary data (Dec 14) replace the Q4 topline line, and the next milestone shown is the company's target of a BLA within the first half of 2027, with full REGAL data at a mid-2027 meeting. The feed no longer says \"Updated daily\": it states its newest item and the day it was last collected.",
            "source": "10-Q for Q3 2026: https://www.sec.gov/Archives/edgar/data/1390478/000139047826000020/sls-20260930.htm ; 8-K Q3 results: https://www.sec.gov/Archives/edgar/data/1390478/000139047826000021/sls-202611128xkexhibit991.htm ; 8-K underwriting agreement: https://www.sec.gov/Archives/edgar/data/1390478/000110465926130331/tm2630303d1_8k.htm ; offering closed: " + CLOSE + " ; SLS009 Group 4: " + G4 + " ; 8-K shareholder letter: " + LETTER,
        })
        json.dump(c, io.open(CP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        io.open(CP, "a", encoding="utf-8").write("\n")
        print("corrections: added")
    print("builder", swap(B, COMMON + BUILDER))
    print("page", swap(P, COMMON + PAGE))
