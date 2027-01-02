# -*- coding: utf-8 -*-
"""build_acquisitions.py -- /acquisitions: mergers and acquisitions of drug, device and diagnostics companies, each read
from the companies' own releases and SEC filings, and tied to the FDA dates this site already holds.

2027-01-01 (David: "build out our into moat of 2027 pdufas, phase readouts, earnings, conferences, devices, mergers and
acquisitions"). Reads acquisitions.json (read by hand, every row with its source and the quote behind it) and the living
dataset, and writes:

  pdufa_site_src/acquisitions/index.html         hub: open deals, deal dates ahead, the largest stated, closed, ended
  pdufa_site_src/acquisitions/<YEAR>/index.html  the deals announced that year in full, and (from 2027) the ones carried in
  pdufa_site_src/acquisitions/data/biotech-acquisitions.csv
and one marked block (<!--DEAL:B--> ... <!--DEAL:E-->) on the ticker hubs, decision pages and goal-date
pages a deal touches (--links).

Rules:
  * Announced deals only, as a party's own release or filing states them. No rumors, no view on any deal.
  * Terms are in our words with the companies' numbers; a total always says what it measures (equity value, enterprise
    value, upfront, up to).
  * "Closed" needs a source that says so. A deal whose expected date has passed with no such source stays open, and its
    row says that nothing was found.
  * The FDA dates, readouts and decisions shown with a deal are this site's own rows, found by ticker, or by drug name
    under the deal's own tickers (site.all_rows_of / site.terms). They are never typed here, so they move with the calendar.
  * Facts only; not investment advice.

    python build_acquisitions.py [--links] [--site DIR] [--data FILE] [--today YYYY-MM-DD]
Guard: tests/test_acquisitions.py
"""
import argparse
import collections
import csv
import datetime as dt
import io
import json
import os
import re
import shutil
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_follow as FW  # noqa: E402
from build_crl_companies import BASE, page  # noqa: E402
from build_crl_facts import esc, pretty  # noqa: E402
from site_dates import eastern_today  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
DATA = os.path.join(HERE, "acquisitions.json")
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
FIRST_YEAR = 2026
RECENT_CLOSED = 40
MB, ME = "<!--DEAL:B-->", "<!--DEAL:E-->"
BLOCK = re.compile(re.escape(MB) + r".*?" + re.escape(ME), re.S)
WIRES = {"finviz.com": "finviz.com", "seekingalpha.com": "seekingalpha.com", "www.biospace.com": "biospace.com",
         "biospace.com": "biospace.com", "www.morningstar.com": "morningstar.com", "www.nasdaq.com": "nasdaq.com",
         "www.streetinsider.com": "streetinsider.com", "www.stockwatch.com": "stockwatch.com",
         "www.bnnbloomberg.ca": "bnnbloomberg.ca", "www.financialcontent.com": "financialcontent.com"}
COLUMNS = ["id", "kind", "buyer", "buyer_ticker", "target", "target_ticker", "announced", "status", "expected_close",
           "closed", "ended", "terms", "new_name_and_ticker", "drugs", "announcement_url", "latest_status_url", "checked"]
CSS = ('<style id="dealcss">.deal{border:1px solid #1a3358;border-radius:12px;padding:14px 16px;margin:12px 0}'
       '.deal h3{font-size:16px;margin:0 0 4px;line-height:1.3}.deal p{margin:6px 0;color:#c4d3ea;font-size:14.5px}'
       '.deal .m{color:#a7bcd9;font-size:13.5px}.deal ul{margin:6px 0;padding-left:18px;color:#c4d3ea;font-size:14px}'
       '.deal .s{font-size:13px;color:#a7bcd9}.deal:target{border-color:#e3ba5e}</style>')


def d_of(s):
    try:
        return dt.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def day(s):
    """'2026-07-15' -> 'July 15, 2026'; '2026-05' -> 'May 2026'."""
    d = d_of(s)
    if d:
        return pretty(d)
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(s or ""))
    return f"{MON[int(m.group(2))]} {m.group(1)}" if m else ""


def load(path=DATA):
    return json.load(io.open(path, encoding="utf-8"))["deals"]


def closed_words(d):
    return day(d["closed"]) or d.get("closed_text") or ""


def last_day(d):
    """Sort key for a closed or ended deal: the day, or the last day of a month-only closing, or the announcement."""
    s = d.get("closed") or d.get("ended") or ""
    if re.fullmatch(r"\d{4}-\d{2}", s):
        return s + "-28"
    return s or d["announced"]


def end_year(d):
    m = re.search(r"\b(20\d\d)\b", closed_words(d) if d["status"] == "closed" else str(d.get("ended") or ""))
    return int(m.group(1)) if m else None


class Site:
    """What this build has on disk: ticker hubs, decision pages, redirects and the living dataset."""

    def __init__(self, site, today):
        self.site, self.today = site, today
        src = io.open(os.path.join(site, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
        self.rows = json.loads(src[src.index("["):src.rindex("]") + 1])
        self.redir, self.hubs = FW.redirects(), set(FW.hub_tickers())
        self.dec = {}
        root = os.path.join(site, "fda-decision")
        for slug in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            p = os.path.join(root, slug, "index.html")
            m = re.fullmatch(r"(.+)-(\d{4}-\d{2}-\d{2})", slug)
            if not m or not os.path.isfile(p):
                continue
            head = io.open(p, encoding="utf-8").read(9000)
            t = re.search(r"<title>(.*?)</title>", head, re.S)
            if t and not re.search(r'name="robots"[^>]*noindex', head):
                self.dec[slug] = (m.group(1), m.group(2), t.group(1).replace("&amp;", "&"))

    def ticker(self, t):
        """' (<a>SNY</a>)' when the ticker has a hub, ' (XYZ)' when it has none, '' without a ticker."""
        if not t:
            return ""
        href = self.hub(t)
        return f' (<a href="{href}">{esc(t)}</a>)' if href else f" ({esc(t)})"

    def hub(self, t):
        h = self.redir.get(f"/ticker/{t}", f"/ticker/{t}")
        return h if t in self.hubs and FW.page_exists(h) else ""


def hit(terms, text):
    return any(re.search(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", text, re.I) for t in terms)


def site_items(d, S):
    """(upcoming FDA dates and readouts, decisions) this site holds for the business that changed hands."""
    s = d.get("site") or {}
    whole, home, terms = set(s.get("all_rows_of") or []), set(s.get("tickers") or []), s.get("terms") or []
    ahead, dec = [], {}
    for r in S.rows:
        t = str(r.get("t") or "").upper()
        if r.get("type") not in ("PDUFA", "Readout"):
            continue
        if not (t in whole or (t in home and hit(terms, str(r.get("name") or "")))):
            continue
        u = str(r.get("url") or "")
        if r["type"] == "PDUFA" and str(r.get("st")) == "Decided" and u.startswith("/fda-decision/"):
            slug = u.rsplit("/", 1)[1]
            if slug in S.dec:
                dec[slug] = S.dec[slug]
        elif FW.is_next(r, S.today) and (r["type"] == "PDUFA" or str(r.get("st")) == "Guided"):
            ahead.append(r)
    for slug, (t, _d, title) in S.dec.items():
        if t in whole or (t in home and hit(terms, title)):
            dec[slug] = S.dec[slug]
    ahead.sort(key=FW.sort_key)
    return ahead, sorted(dec.items(), key=lambda x: x[1][1], reverse=True)


def ahead_link(r, S):
    t = str(r.get("t") or "").upper()
    name = FW.P.drug_label(r) if r["type"] == "PDUFA" else str(r.get("name") or "")
    if len(name) > 100:
        name = name[:97].rsplit(" ", 1)[0] + "..."
    kind = "FDA goal date" if r["type"] == "PDUFA" else "readout"
    href = FW.link_for(r, t, S.redir, S.hubs)
    txt = f'<a href="{esc(href)}">{esc(name)}</a>' if href else esc(name)
    return f"{esc(FW.when_label(r))}, {kind}: {txt}"


def dec_link(slug, v):
    title = re.sub(r"\s*\|.*$", "", v[2]).strip()
    return f'FDA decision: <a href="/fda-decision/{esc(slug)}">{esc(title)}</a>'


def items_html(d, S, n=4):
    ahead, dec = site_items(d, S)
    out = [ahead_link(r, S) for r in ahead[:n]]
    out += [dec_link(k, v) for k, v in dec[:max(1, n - len(out))]]
    return out


def names(d, S=None):
    b, t = esc(d["buyer_short"]), esc(d["target_short"])
    if S:
        b += S.ticker(d["buyer_ticker"])
        t += S.ticker(d["target_ticker"])
    return b, t


def title_of(d, S=None):
    b, t = names(d, S)
    st = d["status"]
    if d["kind"] == "merger":
        return {"announced": f"{b} and {t} to merge", "closed": f"{b} and {t} merged",
                "ended": f"{b} and {t}: merger ended"}[st]
    if st == "ended":
        return f"{b} and {t}: deal ended"
    if st == "closed":
        return f"{b} bought {t}"
    return f"{b} offers to buy {t}" if d.get("verb") == "offer" else f"{b} to buy {t}"


def told_late(d):
    """True when a party first announced the deal after it had closed (the two days would otherwise read as an error)."""
    return bool(d["status"] == "closed" and d_of(d["closed"]) and d["closed"] < d["announced"])


def status_words(d):
    if told_late(d):
        return f"Closed {esc(closed_words(d))}, before it was announced"
    if d["status"] == "closed":
        return f"Closed {esc(closed_words(d))}" if d["closed"] or not d.get("closed_text") \
            else f"Closed ({esc(d['closed_text'])})"
    if d["status"] == "ended":
        return f"Ended {esc(day(d['ended']))}"
    e = expected(d)
    return f"Open. Expected to close: {e}" if e else "Open. No closing date stated"


def expected(d):
    """The newest closing time a party stated; when that time has passed with no closing found, it says so."""
    e = esc(d.get("expected_close") or "")
    return e + (" (that time has passed; no closing found)" if e and d.get("overdue") else "")


def src(s, label):
    u = (s or {}).get("url") or ""
    if not u.startswith("https://"):
        return ""
    host = urlparse(u).netloc
    what = ("SEC filing" if host.endswith("sec.gov") else
            f"company release, copy on {WIRES[host]}" if host in WIRES else "company release")
    return f'<a href="{esc(u)}" rel="noopener nofollow">{esc(label)}</a> ({esc(what)})'


def sources(d):
    parts, seen = [], set()
    for s, label in ((d["announced_source"], "announcement"), (d.get("closed_source"), "closing"),
                     (d.get("ended_source"), "end of the deal"), (d.get("expected_close_source"), "expected closing")):
        u = (s or {}).get("url")
        if u and u not in seen:
            seen.add(u)
            parts.append(src(s, label))
    return "; ".join(p for p in parts if p)


def latest_source(d):
    return (d.get("closed_source") or d.get("ended_source") or d.get("expected_close_source") or {}).get("url") \
        or d["announced_source"]["url"]


def year_path(d):
    return f"/acquisitions/{max(FIRST_YEAR, int(d['announced'][:4]))}#{d['id']}"


def card(d, S):
    out = [f'<div class="deal" id="{esc(d["id"])}" data-deal="{esc(d["id"])}"><h3>{title_of(d, S)}</h3>',
           f'<p class="m">Announced {esc(day(d["announced"]))}. {status_words(d)}.</p>', f'<p>{esc(d["terms"])}</p>']
    if d.get("ended_why"):
        out.append(f'<p>{esc(d["ended_why"])}</p>')
    if d["status"] == "announced" and d.get("status_note"):
        out.append(f'<p>{esc(d["status_note"])}</p>')
    if d.get("after"):
        out.append(f'<p>After the merger: {esc(d["after"])}.</p>')
    it = items_html(d, S)
    if it:
        out.append("<ul>" + "".join(f"<li>{x}</li>" for x in it) + "</ul>")
    out.append(f'<p class="s">Sources: {sources(d)}. Status checked {esc(day(d["checked"]))}.</p></div>')
    return "".join(out)


def checked_through(deals):
    return max(d["checked"] for d in deals)


def dates_ahead(deals, today):
    out = []
    for d in deals:
        if d["status"] != "announced":
            continue
        for n in d.get("next_dates") or []:
            if d_of(n["date"]) and d_of(n["date"]) >= today:
                out.append((n["date"], d, n))
    return sorted(out, key=lambda x: (x[0], x[1]["id"]))


def pl(n, one, many):
    return f"{n} {one if n == 1 else many}"


SCOPE = ("A deal is listed when it was announced, or was still open, on or after January 1, 2026, at least one side is "
         "publicly traded, and the business makes or supplies drugs, biologics, devices or diagnostics. Licenses, "
         "minority stakes, mergers with blank-check companies (SPACs) and rumors are not listed.")
NOTES = ('<h2>How to read this list</h2><p class="sub">' + SCOPE + ' The list is built by hand from company releases and '
         'SEC filings and is not complete.</p><p class="sub">Terms are in our words with the companies\' own figures. '
         'Equity value, enterprise value and "up to" totals measure different things, so each figure says which it is. '
         'Payments that depend on later events, such as milestones and contingent value rights, may never be made. A '
         'closing day is the one the source states, or the day of the release that announced the closing. A deal counts '
         'as closed only when a company or a filing says so.</p>')
TAIL = '<p class="sub">Facts only; not investment advice.</p>'


def hub_page(deals, S):
    today = S.today
    op = sorted((d for d in deals if d["status"] == "announced"), key=lambda d: d["announced"], reverse=True)
    cl = sorted((d for d in deals if d["status"] == "closed"), key=last_day, reverse=True)
    en = sorted((d for d in deals if d["status"] == "ended"), key=last_day, reverse=True)
    y1 = max(today.year, FIRST_YEAR + 1)
    title = f"Biotech Mergers and Acquisitions {FIRST_YEAR} and {y1} | pdufa.bio"
    desc = (f"{len(deals)} biotech, pharma and device deals with terms, status and sources: {len(op)} open, {len(cl)} "
            f"closed, {len(en)} ended, and the FDA dates that move with them.")
    B = [CSS, f'<h1>Biotech mergers and acquisitions, {FIRST_YEAR} and {y1}</h1>',
         f'<p class="sub" data-deal="lede">This list holds {len(deals)} mergers and acquisitions of drug, device and '
         f'diagnostics companies: {len(op)} still open, {len(cl)} closed and {len(en)} ended without closing, as of '
         f'{esc(day(checked_through(deals)))}. Each one links to the company release or SEC filing it was read from, and '
         f'to the FDA goal dates, readouts and decisions on this site that belong to the business being bought.</p>',
         f'<p class="sub">Full entries with terms: '
         + " &middot; ".join(f'<a href="/acquisitions/{y}">{y}</a>' for y in years(today)) + '</p>']
    nd = dates_ahead(deals, today)
    if nd:
        B += ['<h2 id="dates">Deal dates ahead</h2><p class="sub">Votes, hearings and deadlines the companies have set '
              'for open deals.</p><table><tr><th>Date</th><th>Deal</th><th>What happens</th></tr>']
        B += [f'<tr data-deal-date="{esc(x)}"><td class="dt">{esc(short(x))}</td><td><a href="{year_path(d)}">'
              f'{title_of(d)}</a></td><td>{esc(n["what"])} <a href="{esc(n["url"])}" rel="noopener nofollow">Source</a>'
              f'</td></tr>' for x, d, n in nd]
        B.append('</table>')
    B += [f'<h2 id="open">Open deals ({len(op)})</h2><p class="sub">Announced and not yet closed. The closing time is the '
          'newest one a party to the deal has stated.</p>'
          '<table><tr><th>Announced</th><th>Deal</th><th>Expected to close</th><th>FDA dates and decisions here</th></tr>']
    for d in op:
        it = items_html(d, S, 2)
        B.append(f'<tr data-deal-row="{esc(d["id"])}"><td class="dt">{esc(short(d["announced"]))}</td>'
                 f'<td><a href="{year_path(d)}">{title_of(d)}</a></td>'
                 f'<td>{expected(d) or "Not stated"}</td><td>{"<br>".join(it)}</td></tr>')
    B.append('</table>')
    big = sorted((d for d in deals if d.get("headline_usd_m") and d["announced"][:4] == str(FIRST_YEAR)),
                 key=lambda d: -d["headline_usd_m"])
    if big:
        B += [f'<h2 id="largest">Largest deals announced in {FIRST_YEAR}, by the figure the companies stated</h2>'
              '<p class="sub">Deals with a stated US dollar total of $5 billion or more. The totals are not all the same '
              'measure. Recordati, valued at EUR 10.7 billion in the first offer, was stated in euros and is not ranked.'
              '</p><table><tr><th>Deal</th><th>Stated total</th><th>What it measures</th><th>Status</th></tr>']
        B += [f'<tr data-deal-big="{esc(d["id"])}"><td><a href="{year_path(d)}">{title_of(d)}</a></td>'
              f'<td class="dt">${d["headline_usd_m"] / 1000:g} billion</td><td>{esc(d["headline_basis"][0].upper() + d["headline_basis"][1:])}</td>'
              f'<td>{status_words(d).split(".")[0]}</td></tr>' for d in big]
        B.append('</table>')
    B += [f'<h2 id="closed">Latest {min(RECENT_CLOSED, len(cl))} closed deals</h2>'
          '<table><tr><th>Closed</th><th>Deal</th><th>Announced</th><th>Source</th></tr>']
    B += [f'<tr data-deal-row="{esc(d["id"])}"><td class="dt">{esc(short(d["closed"]) or closed_words(d))}</td><td><a href="{year_path(d)}">'
          f'{title_of(d)}</a></td><td>{esc(short(d["announced"]))}{" (after it closed)" if told_late(d) else ""}</td><td><a href="{esc(latest_source(d))}" '
          f'rel="noopener nofollow">Source</a></td></tr>' for d in cl[:RECENT_CLOSED]]
    B.append('</table>')
    if en:
        B += [f'<h2 id="ended">Ended without closing ({len(en)})</h2>'
              '<table><tr><th>Ended</th><th>Deal</th><th>Why, as the companies or the filing said</th></tr>']
        B += [f'<tr data-deal-row="{esc(d["id"])}"><td class="dt">{esc(short(d["ended"]))}</td><td>'
              f'<a href="{year_path(d)}">{title_of(d)}</a></td><td>{esc(d["ended_why"])}</td></tr>' for d in en]
        B.append('</table>')
    B += [NOTES, '<h2>Download</h2><p><a href="/acquisitions/data/biotech-acquisitions.csv">biotech-acquisitions.csv</a>: '
          'every deal on these pages with its dates, terms and source links (CC BY 4.0, credit pdufa.bio).</p>',
          '<p class="sub">See also: <a href="/calendar">PDUFA calendar</a> &middot; <a href="/readouts">clinical '
          'readouts</a> &middot; <a href="/earnings">earnings dates</a> &middot; <a href="/devices/decisions">FDA device '
          'approvals</a></p>', TAIL]
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": f"Biotech mergers and acquisitions since {FIRST_YEAR}",
          "description": desc, "url": f"{BASE}/acquisitions", "license": "https://creativecommons.org/licenses/by/4.0/",
          "creator": {"@type": "Organization", "name": "pdufa.bio"}, "temporalCoverage": f"{FIRST_YEAR}-01-01/..",
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                            "contentUrl": f"{BASE}/acquisitions/data/biotech-acquisitions.csv"}]}
    B.append(f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    return page(title, desc, "/acquisitions", B)


def years(today):
    return list(range(max(today.year, FIRST_YEAR + 1), FIRST_YEAR - 1, -1))


def year_page(y, deals, S):
    new = sorted((d for d in deals if int(d["announced"][:4]) == y), key=lambda d: (d["announced"], d["id"]), reverse=True)
    old = [d for d in deals if int(d["announced"][:4]) < y]
    done = [d for d in old if end_year(d) == y]
    op = [d for d in old if d["status"] == "announced"] if y == S.today.year or y > FIRST_YEAR and y >= S.today.year else []
    op.sort(key=lambda d: (d["announced"], d["id"]), reverse=True)
    done.sort(key=last_day, reverse=True)
    st = collections.Counter(d["status"] for d in new)
    nav = " &middot; ".join([f'<a href="/acquisitions/{x}">{x}</a>' if x != y else f"<b>{x}</b>" for x in years(S.today)])
    title = f"Biotech Mergers and Acquisitions in {y} | pdufa.bio"
    if new:
        desc = (f"{len(new)} biotech, pharma and device deals announced in {y}, with terms, status and the source of each: "
                f"{st['closed']} closed, {st['announced']} open, {st['ended']} ended.")
        lede = (f"{pl(len(new), 'deal', 'deals')} on this list {'was' if len(new) == 1 else 'were'} announced in {y}: "
                f"{st['closed']} closed, {st['announced']} still open and {st['ended']} ended without closing. ")
    else:
        desc = (f"Biotech and pharma deals open or closing in {y}: {len(op)} announced earlier and still open, with terms, "
                f"expected closing dates and sources.")
        lede = f"No deal announced in {y} is on this list yet. "
    if op:
        lede += f"{pl(len(op), 'deal', 'deals')} announced before {y} {'is' if len(op) == 1 else 'are'} still open. "
    if done:
        lede += f"{pl(len(done), 'deal', 'deals')} announced before {y} closed or ended in {y}. "
    B = [CSS, f'<h1>Biotech mergers and acquisitions in {y}</h1>',
         f'<p class="sub" data-deal="lede">{lede}As of {esc(day(checked_through(deals)))}.</p>',
         f'<p class="sub"><a href="/acquisitions">All open and closed deals</a> &middot; {nav}</p>']
    nd = dates_ahead(deals, S.today) if y == S.today.year else []
    if nd:
        B.append(f'<h2>Deal dates ahead</h2><table><tr><th>Date</th><th>Deal</th><th>What happens</th></tr>')
        B += [f'<tr data-deal-date="{esc(x)}"><td class="dt">{esc(short(x))}</td><td>{title_of(d)}</td><td>{esc(n["what"])} '
              f'<a href="{esc(n["url"])}" rel="noopener nofollow">Source</a></td></tr>' for x, d, n in nd]
        B.append('</table>')
    if new:
        mon = None
        for d in new:
            m = int(d["announced"][5:7])
            if m != mon:
                B.append(f'<h2>Announced in {MON[m]} {y}</h2>')
                mon = m
            B.append(card(d, S))
    # a card (and its anchor) lives on one page only: the year it was announced, or the first year for older deals
    for head, lst in ((f"Announced before {y}, still open", op), (f"Announced before {y}, closed or ended in {y}", done)):
        if not lst:
            continue
        B.append(f'<h2>{head}</h2>')
        if y == FIRST_YEAR:
            B += [card(d, S) for d in lst]
        else:
            B.append('<table><tr><th>Announced</th><th>Deal</th><th>Status</th><th>FDA dates and decisions here</th></tr>')
            B += [f'<tr data-deal-row="{esc(d["id"])}"><td class="dt">{esc(short(d["announced"]))}</td><td>'
                  f'<a href="{year_path(d)}">{title_of(d)}</a></td><td>{status_words(d)}</td>'
                  f'<td>{"<br>".join(items_html(d, S, 3))}</td></tr>' for d in lst]
            B.append('</table>')
    B += [NOTES, '<p class="sub"><a href="/acquisitions/data/biotech-acquisitions.csv">CSV of every deal</a></p>', TAIL]
    return page(title, desc, f"/acquisitions/{y}", B)


def csv_row(d):
    return [d["id"], d["kind"], d["buyer"], d["buyer_ticker"], d["target"], d["target_ticker"], d["announced"],
            {"announced": "open"}.get(d["status"], d["status"]), d.get("expected_close") or "",
            d.get("closed") or d.get("closed_text") or "", d.get("ended") or "", d["terms"], d.get("after") or "",
            "; ".join(d.get("drugs") or []), d["announced_source"]["url"], latest_source(d), d["checked"]]


def write(path, text, newline=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(text)


def build(deals, S):
    root = os.path.join(S.site, "acquisitions")
    if os.path.isdir(root):
        for x in os.listdir(root):
            if re.fullmatch(r"20\d\d", x) and int(x) not in years(S.today):
                shutil.rmtree(os.path.join(root, x))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(COLUMNS)
    for d in sorted(deals, key=lambda d: (d["announced"], d["id"]), reverse=True):
        w.writerow(csv_row(d))
    write(os.path.join(root, "data", "biotech-acquisitions.csv"), buf.getvalue(), newline="")
    write(os.path.join(root, "index.html"), hub_page(deals, S))
    for y in years(S.today):
        write(os.path.join(root, str(y), "index.html"), year_page(y, deals, S))
    c = collections.Counter(d["status"] for d in deals)
    print(f"/acquisitions: {len(deals)} deals ({c['announced']} open, {c['closed']} closed, {c['ended']} ended), "
          f"year pages {', '.join(map(str, years(S.today)))}")


# ---- the block on ticker hubs and decision pages -------------------------------------------------------------------
def line(d):
    """One plain sentence on a deal: 'Sanofi to buy Insmed. Announced November 24, 2026. Open. Expected to close: ...'"""
    return f"{title_of(d)}. Announced {esc(day(d['announced']))}. {status_words(d)}"


def hub_block(t, deals):
    ds = sorted((d for d in deals if t in (d.get("site") or {}).get("tickers", [])), key=lambda d: d["announced"],
                reverse=True)
    if not ds:
        return ""
    ds.sort(key=lambda d: d["status"] != "announced")   # open deals first, newest first within each group
    rows = "".join(f'<a class="row" href="{year_path(d)}"><span class="t">{esc(short(d["announced"]))}</span>'
                   f'<span class="d">{title_of(d)}. {status_words(d)}</span></a>' for d in ds[:3])
    more = f'{len(ds)} deals on the list name {esc(t)}; see them and the rest, with terms and sources' if len(ds) > 3 else \
        "The full list, January 2026 to now, with terms and sources"
    return (f'{MB}<h2 id="deals">Mergers and acquisitions</h2>{rows}'
            f'<a class="row" href="/acquisitions"><span class="t">All deals</span><span class="d">{more}</span></a>{ME}')


def short(s):
    d = d_of(s)
    return f"{MON[d.month][:3]} {d.day}, {d.year}" if d else ""


def page_block(ds):
    if not ds:
        return ""
    return (f'{MB}<div class="dealn" style="margin:12px 0;font-size:14px;color:#a7bcd9">Deal: '
            + " ".join(f'<a href="{year_path(d)}">{title_of(d)}</a>. Announced {esc(day(d["announced"]))}. '
                       f'{status_words(d)}.' for d in ds) + f"</div>{ME}")


HUB_ANCHORS = ("<!--TXL:BEGIN-->", '<a class="cta" href="/calendar">', "<!--STOCKRUNUP:BEGIN-->", "<!--RELATED:BEGIN-->")
PAGE_ANCHORS = ("<!--FOLLOW:B-->", "<!--RELATED:BEGIN-->", "<!--SITELINKS:BEGIN-->")


def put(doc, blk, anchors):
    doc = BLOCK.sub("", doc)
    if not blk:
        return doc
    for a in anchors:
        i = doc.find(a)
        if i >= 0:
            return doc[:i] + blk + doc[i:]
    return doc


def links(deals, S):
    n = h = k = 0
    by = collections.defaultdict(list)      # page path -> the deals that carry that decision or goal date
    for d in sorted(deals, key=lambda d: d["announced"], reverse=True):
        ahead, dec = site_items(d, S)
        for path in [f"/fda-decision/{slug}" for slug, _v in dec] + \
                [u for u in (S.redir.get(str(r.get("url") or ""), str(r.get("url") or "")) for r in ahead
                             if r["type"] == "PDUFA") if u.startswith("/pdufa/")]:
            if d not in by[path]:
                by[path].append(d)
    jobs = [(os.path.join(S.site, "ticker", t, "index.html"), hub_block(t, deals), HUB_ANCHORS) for t in
            sorted(os.listdir(os.path.join(S.site, "ticker")))]
    for sub in ("fda-decision", "pdufa"):
        jobs += [(os.path.join(S.site, sub, s, "index.html"), page_block(by.get(f"/{sub}/{s}")), PAGE_ANCHORS)
                 for s in sorted(os.listdir(os.path.join(S.site, sub)))]
    for p, blk, anchors in jobs:
        if not os.path.isfile(p):
            continue
        doc = io.open(p, encoding="utf-8", newline="").read()
        if not blk and MB not in doc:
            continue
        new = put(doc, blk, anchors)
        h += MB in new and "/ticker/" in p.replace(os.sep, "/")
        k += MB in new and "/ticker/" not in p.replace(os.sep, "/")
        if new != doc:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            n += 1
    print(f"deal links: {n} page(s) changed; {h} ticker hubs and {k} decision and goal-date pages name a deal")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DATA)
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--today", default="")
    ap.add_argument("--links", action="store_true", help="write the block on ticker hubs, decision and goal-date pages instead")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.data):
        print("acquisitions: no data file; nothing written")
        return 0
    deals, S = load(a.data), Site(a.site, d_of(a.today) or eastern_today())
    (links if a.links else build)(deals, S)
    return 0


if __name__ == "__main__":
    sys.exit(main())
