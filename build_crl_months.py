# -*- coding: utf-8 -*-
"""build_crl_months.py -- /crl/{year}/{month}: FDA complete response letters by month (audit 2026-11-09 §5 item 5).

Bing shows 172 impressions and 0 clicks for "fda complete response letter {october|november} 2026": a month-dated
question with no month page to answer it. Each page states two counts for the month, from two different records,
and never blends them:

  1. letters in the FDA's own release (openFDA transparency/crl, the corpus /crl lists), by letter date;
  2. Complete Response Letters among the PDUFA decisions pdufa.bio tracked that month (/decisions/crl rows).

The FDA releases letters in batches and late; a month with no released letters says so, with the release's own
last-updated date, rather than implying the FDA issued none. Counts only, no rates. Facts only, not investment advice.
Months built: every month from January 2024 through the current Eastern month, plus any month a letter is dated in.

2026-11-28: a third record, CRLs companies announced themselves (crl_company_announced.json: each with the company's
own dated press release, stock-exchange disclosure or SEC filing, red-teamed against it). A month page lists the
announcements that are not already among its tracked decisions; day pages /crl/{year}/{month}/{day} list every record
dated that day (Bing: "fda complete response letter november 24 2026" ranked ~8 with only month pages to offer).

    python build_crl_months.py [--dry-run]
"""
import argparse
import collections
import datetime as dt
import html
import io
import json
import os
import re
import sys
from urllib.parse import quote as _q

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402
from capture_crl_corpus import newest_corpus  # noqa: E402

BASE = "https://www.pdufa.bio"
MON = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
       "december"]
B, E = "<!--CRLMONTHS:BEGIN-->", "<!--CRLMONTHS:END-->"
esc = lambda s: html.escape(str(s or "").strip(), quote=True)


def _text_pages():
    """{(PDF file, ISO date): /crl/letter slug}, the per-letter pages build_crl_letters.py writes (2026-11-23)."""
    from build_feeds import crl_letters            # a failure here fails the build: no silent loss of the links
    from build_crl_letters import by_file_date
    return by_file_date(crl_letters(include_rescinded=True)[0])


TEXT = _text_pages()


def corpus():
    p = newest_corpus() or os.path.join(HERE, "CRL_corpus_openFDA_2026-08-29.json")
    raw = json.load(io.open(p, encoding="utf-8"))
    recs = raw if isinstance(raw, list) else raw.get("records") or raw.get("results")
    upd = str((raw.get("meta") or {}).get("last_updated") or "") if isinstance(raw, dict) else ""
    out, seen = [], set()
    for r in recs:
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", str(r.get("letter_date") or ""))
        fn = str(r.get("file_name") or "").strip()
        if not m or not fn.lower().endswith(".pdf") or (fn, m.group(0)) in seen:
            continue           # same filter as build_crl_hub: no file yet, or a verbatim duplicate record
        seen.add((fn, m.group(0)))
        apps = r.get("application_number")
        out.append({"iso": f"{m.group(3)}-{m.group(1)}-{m.group(2)}", "company": str(r.get("company_name") or "").strip(),
                    "app": ", ".join(apps) if isinstance(apps, list) else str(apps or ""),
                    "status": str(r.get("approval_status") or "").strip(),
                    "url": "https://download.open.fda.gov/crl/" + _q(fn), "fn": fn,
                    "cr": str(r.get("letter_type") or "") == "COMPLETE RESPONSE"})
    return out, upd


def tracked():
    """{'YYYY-MM': [(iso, ticker, drug, href)]} from /decisions/crl's published rows; and decided-row counts by month."""
    crl = collections.defaultdict(list)
    doc = io.open(os.path.join(SITE, "decisions", "crl", "index.html"), encoding="utf-8").read()
    for href, t, iso, drug in re.findall(r'<a class="row" href="(/fda-decision/[^"]+)"><div class="t">([A-Z0-9.]+) '
                                         r'(?:&middot;|·) (\d{4}-\d{2}-\d{2}).*?class="d">.*?</span>:\s*(.*?)</div></a>', doc, re.S):
        drug = re.sub(r"<!--PV:B-->.*?<!--PV:E-->", "", drug, flags=re.S)   # the provenance badge is not drug text
        crl[iso[:7]].append((iso, t, html.unescape(re.sub(r"<[^>]+>", "", drug)).strip(), href))
        ACTION[href] = page_dates(href)
    alld = collections.Counter(re.findall(r'<a class="row" href="/fda-decision/[^"]+"><div class="t">[A-Z0-9.]+ '
                                          r'(?:&middot;|·) (\d{4}-\d{2})-\d{2}',
                                          io.open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8").read()))
    # 2026-11-26: /decisions/crl lists only CRLs read from a document. The price-inferred CRL rows still on /decisions
    # are counted here so a month page does not read "1 of 23 was a CRL" when two more are listed there as inferred.
    INFERRED.clear()
    INFERRED.update(re.findall(r'<a class="row" href="/fda-decision/[^"]+"><div class="t">[A-Z0-9.]+ (?:&middot;|·) '
                               r'(\d{4}-\d{2})-\d{2}[^<]*</div><div class="d"><span class="[a-z]+">CRL</span>[^<]*'
                               r'<!--PV:B--> <span class="pv pv-inferred"',
                               io.open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8").read()))
    return crl, alld


INFERRED = collections.Counter()
# 2026-12-01 (red team): a /decisions/crl row is filed under the company's announcement day when that comes later than
# the FDA's letter (Summit: letter Nov 13, announced Nov 15), and these pages printed that day as "FDA action". 30 of 46
# tracked CRLs carried the wrong day. Each row's own decision page states the FDA action day and the announcement day
# from their sources; the pages now print those. Rows stay filed (counted, matched, linked) under their listed day.
COMPANY = {}                           # href -> the company-announced record matched to it (set in main)
ACTION = {}                            # href -> (FDA action day or None, announcement day or None), from the page itself
_MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"), 1)}


def page_dates(href):
    """(FDA action day, announcement day) as the decision page's "Verified against" line states them, ISO or None."""
    p = os.path.join(SITE, href.strip("/"), "index.html")
    doc = io.open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""

    def one(label):
        m = re.search(label + r" (?:</?[^>]+>\s*)*([A-Z][a-z]+) (\d{1,2}), (\d{4})", doc)
        return dt.date(int(m.group(3)), _MONTHS[m.group(1)], int(m.group(2))).isoformat() \
            if m and m.group(1) in _MONTHS else None
    return one("FDA action day"), one("Announcement")


def act_label(iso, href, short=False):
    """What the FDA did when, for a tracked CRL filed under iso: "FDA action 2026-11-13", else the announcement day."""
    a, an = ACTION.get(href) or page_dates(href)
    if a:
        return a if short else f"FDA action {a}"
    # 2026-12-02 (CRL round 6): no FDA record of the day (supplements are not in openFDA's release), but the
    # red-teamed company announcement matched to this page prints the letter's date (Incyte: Feb 27, 2026) or its
    # own date. That is the company's word, labelled as such, never called the FDA's action day.
    rec = COMPANY.get(href)
    if rec and rec["crl_date"]:
        return (f"{rec['crl_date']} (letter, per {rec['company_short']})" if short
                else f"letter dated {rec['crl_date']}, per {rec['company_short']}")
    if rec and rec["announce_date"] == iso:
        an = iso
    if an == iso:
        return f"{iso} (announced)" if short else f"announced {iso}"
    return f"{iso} (no FDA action day on record)" if short else f"listed {iso}; no FDA action day on record"


def inferred_note(k, where):
    """One sentence for k price-inferred CRL rows, or nothing."""
    if not k:
        return ""
    return (f" A further {k} decision{'s' if k != 1 else ''} {where} {'is' if k == 1 else 'are'} listed on "
            f"/decisions as a CRL inferred from the share price rather than read from a filing, and "
            f"{'is' if k == 1 else 'are'} not counted here.")


TRACK_FROM = "January 2025"            # set from the data in main(): the first month with a tracked decision
START = (2024, 1)                      # 2026-11-28: was 2025-01; the company-announced record starts January 2024
ANN_PATH = os.path.join(HERE, "crl_company_announced.json")
_D = dt.date.fromisoformat


def announced():
    """Company-announced CRLs, newest first. A record without an https source or an ISO date fails the build."""
    recs = json.load(io.open(ANN_PATH, encoding="utf-8"))["records"]
    for r in recs:
        if not re.match(r"\d{4}-\d{2}-\d{2}$", r["announce_date"]) or not r["source_url"].startswith("https://"):
            raise SystemExit(f"crl_company_announced.json: bad record {r.get('id')}")
    return sorted(recs, key=lambda r: (r["announce_date"], r["id"]), reverse=True)


_GENERIC = {"insulin", "subcutaneous", "once", "proposed", "high", "biosimilar", "biosimilars", "candidate"}  # 2026-11-29: "biosimilar" alone matched Xbrane ranibizumab to Dr. Reddy's rituximab


def _toks(s):
    """Words of 4+ characters, plus each code with its hyphen dropped ('GTx-104' -> 'gtx104')."""
    s = str(s).lower()
    words = set(re.findall(r"[a-z0-9]+", s)) | {re.sub(r"[^a-z0-9]", "", w) for w in s.split()}
    return {w for w in words if len(w) >= 4 and w not in _GENERIC}


def match_tracked(r, trk, taken=None):
    """The /fda-decision page of the tracked CRL this announcement is, or '': within 7 days of the announcement, the
    drug named alike (a shared word of 4+ characters) and, where the announcement has a ticker, the same ticker. The
    nearest such decision wins; one in taken (already matched to another announcement) is skipped."""
    mine = _toks(r["drug"] + " " + r["drug_short"])
    best = None
    for iso, t, drug, href in trk:
        gap = abs((_D(iso) - _D(r["announce_date"])).days)
        if gap > 7 or (taken and href in taken) or (r["ticker"] and t != r["ticker"]):
            continue
        if not mine & _toks(drug + " " + page_drug(href)):
            continue
        if best is None or gap < best[0]:
            best = (gap, href)
    return best[1] if best else ""


def match_all(ann, trk):
    """{announcement id: decision href or ''}, one to one, oldest announcement first."""
    out, taken = {}, set()
    for r in sorted(ann, key=lambda r: (r["announce_date"], r["id"])):
        h = match_tracked(r, trk, taken)
        out[r["id"]] = h
        if h:
            taken.add(h)
    return out


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower().replace("'", "").replace("’", "")).strip("-")[:60].rstrip("-")


def links_for(r):
    """[(label, href)] for pages pdufa.bio already has on this drug and company; only pages that exist."""
    out = []
    cands = [r["drug_short"], r["drug"]] + re.findall(r"\(([^)]+)\)", r["drug_short"] + " " + r["drug"]) \
        + [re.split(r"\s*\(", r["drug_short"])[0]]
    for c in cands:
        sl = _slug(c)
        if len(sl) >= 4 and os.path.exists(os.path.join(SITE, "drug", sl, "index.html")):
            out.append(("drug page", f"/drug/{sl}")); break
    if r["ticker"] and os.path.exists(os.path.join(SITE, "ticker", r["ticker"], "index.html")):
        out.append((r["ticker"], f"/ticker/{r['ticker']}"))
    sl = _slug(short_company(r["company_short"]))
    if os.path.exists(os.path.join(SITE, "crl", "company", sl, "index.html")):
        out.append(("its FDA letters", f"/crl/company/{sl}"))
    return out


def title_item(r):
    """'Drug (TICKER)' or 'Drug (Company)' for a title, the company cut to a short form."""
    c = short_company(r["company_short"]).split(" and ")[0]
    if len(c) > 16:
        c = c.split()[0]
    return f"{short_drug(r['drug_short'])} ({r['ticker'] or c})"


def long_date(iso):
    d = _D(iso)
    return f"{MON[d.month - 1].capitalize()} {d.day}, {d.year}"


def day_href(iso):
    d = _D(iso)
    return f"/crl/{d.year}/{MON[d.month - 1]}/{d.day}"


def src_link(r):
    return (f'<a href="{esc(r["source_url"])}" rel="noopener">{esc(r["source_kind"])}</a>'
            + (" (SEC)" if r.get("sec_filing") and "SEC" not in r["source_kind"] else ""))


def ann_rows(recs, tracked_href=None):
    """Table rows for company announcements; the date links to its day page."""
    out = []
    for r in recs:
        app = " ".join(x for x in (r["application"], r["app_number"]) if x) or "not stated"
        drug = esc(r["drug_short"]) + (f'<br><span style="font-size:12px">{esc(r["indication_short"])}</span>'
                                       if r["indication_short"] else "")
        extra = list(links_for(r))
        th = (tracked_href or {}).get(r["id"])
        if th:
            extra.insert(0, ("decision page", th))
        out.append(f'<tr><td class="dt"><a href="{day_href(r["announce_date"])}">{r["announce_date"]}</a></td>'
                   f'<td class="dt">{r["crl_date"] or "not stated"}</td><td>{esc(r["company_short"])}</td><td>{drug}</td>'
                   f'<td>{esc(app)}</td><td>{src_link(r)}'
                   + "".join(f' &middot; <a href="{h}">{esc(l)}</a>' for l, h in extra) + '</td></tr>')
    return "".join(out)


ANN_HEAD = ('<tr><th>Announced</th><th>Letter dated</th><th>Company</th><th>Drug</th><th>Application</th>'
            '<th>Source</th></tr>')


def ann_sentence(r, with_date=True):
    app = f"the {r['application']} for " if r["application"] else ""
    ind = f" ({r['indication_short']})" if r["indication_short"] else ""
    on = f" on {long_date(r['announce_date'])}" if with_date else ""
    dated = (f"; the company says the letter is dated {long_date(r['crl_date'])}"
             if r["crl_date"] and r["crl_date"] != r["announce_date"] else "")
    k = int(r.get("letters") or 1)
    what = "a Complete Response Letter" if k == 1 else f"{k} Complete Response Letters"
    return f"{r['company_short']} announced{on} that the FDA issued {what} for {app}{r['drug_short']}{ind}{dated}."


def nlet(recs):
    """Complete Response Letters in a list of announcements (one release can report two)."""
    return sum(int(r.get("letters") or 1) for r in recs)


_SUFFIX = re.compile(r"[,.]?\s+(?:Inc|LLC|Ltd|Limited|Corp|Corporation|Co|L\.?P|AB|GmbH|S\.L|plc|SA|AG|N\.V)\.?$", re.I)


def short_company(c):
    """'Summit Therapeutics Inc.' -> 'Summit Therapeutics'; '(US)' style parentheticals dropped. Display only."""
    c = re.sub(r"\s*\([^)]*\)", "", str(c or "")).strip().rstrip(",")
    for _ in range(3):
        c2 = _SUFFIX.sub("", c).strip().rstrip(",")
        if c2 == c:
            break
        c = c2
    return c


def short_drug(d):
    """'ZYNYZ (retifanlimab-dlwr) - (POD1UM-304)' -> 'ZYNYZ'; whole words only, capitalised for a title."""
    d = re.split(r"\s*(?:[(/;]| - )", str(d or ""), maxsplit=1)[0].strip()
    words, out = d.split(), ""
    for w in words:
        if len(out) + len(w) + 1 > 28:
            break
        out = (out + " " + w).strip()
    out = re.sub(r"(?:\s+(?:with|and|plus|in|for|of|or))+$", "", out, flags=re.I)   # never end on a connector
    return (out[:1].upper() + out[1:]) if out else ""


_KV_DRUG = re.compile(r"<span>Drug(?: / candidate)?</span><b>(.*?)</b>", re.S)   # older pages: "Drug"


def page_drug(href):
    """The drug a decision page states in its own key facts, or '' (older pages without that row, and rows whose only
    text is a provenance label such as 'price-only', name no drug here rather than a wrong one)."""
    p = os.path.join(SITE, href.strip("/"), "index.html")
    if not os.path.exists(p):
        return ""
    m = _KV_DRUG.search(io.open(p, encoding="utf-8", errors="replace").read())
    d = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""
    if d.count("(") > d.count(")"):             # 2026-11-28: 'RP1 (...) and OPDIVO (' on a page; never print it open
        d = d[:d.rfind("(")].rstrip(" ,;:-")
    return d


_KV_CO = re.compile(r"<span>Company</span><b>(.*?)</b>", re.S)


def page_company(href):
    """The company a decision page states in its key facts, or ''."""
    p = os.path.join(SITE, href.strip("/"), "index.html")
    if not os.path.exists(p):
        return ""
    m = _KV_CO.search(io.open(p, encoding="utf-8", errors="replace").read())
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""


_PROV = re.compile(r"^(?:source-verified|price-only|inferred|verified)$", re.I)


def drug_cell(drug, href):
    """What a table's Drug cell shows: the decision page's own key fact; else the row's text (sometimes only a provenance
    label such as 'price-only', which is what the table showed before 2026-11-24)."""
    raw = str(drug or "").strip()
    d = page_drug(href) or ("" if _PROV.match(raw) else raw)
    return _short(d or raw)         # no named drug: the row's own text, as the table showed before


def _short(s, n=60):
    """Cut a long drug name at a word, never mid-parenthesis. 2026-11-26: a hard [:60] cut left
    'Columvi (glofitamab-gxbm) with gemcitabine and oxaliplatin (' on /crl/2025."""
    if len(s) <= n:
        return s
    t = s[:n].rsplit(" ", 1)[0]
    if t.count("(") > t.count(")"):
        t = t[:t.rfind("(")]
    return t.rstrip(" ,;:-") + "\u2026"


def fit_names(items, room, more_word="More", numbered=True):
    """The most names that fit in room with their own ' and N More' tail; one name cut at a word if even that is long.
    numbered=False: the tail is ' and More', no number."""
    def tail_for(k):
        n = len(items) - k
        return (f" and {n} {more_word}" if n else "") if numbered else (f" and {more_word}" if n else "")
    for k in range(len(items), 0, -1):
        tail = tail_for(k)
        line = ", ".join(items[:k]) + tail
        if len(line) <= room:
            return line
    tail = tail_for(1)
    return _short(items[0], max(12, room - len(tail))) + tail


def fit_title(heads, line_for, limit=70, brand=" | pdufa.bio"):
    """2026-12-07 (SEO thread: Bing cuts titles at 70): the first head whose names fit whole (no cut name), with the
    site name, then without it; heads go from the phrase people search ("FDA Complete Response Letters") to "FDA CRLs".
    line_for(room) gives the names that fit in room."""
    tries = [(h, b) for h in heads for b in (brand, "")]
    # every name whole before any "and N More": the second company is worth more than the site name
    for whole in (True, False):
        for h, b in tries:
            room = limit - len(h) - len(b)
            if room < 10:
                continue
            line = line_for(room)
            if len(line) <= room and "\u2026" not in line and not (whole and re.search(r"\band (?:\d+ )?More\b", line)):
                return h + line + b
    h = heads[-1]
    return h + line_for(max(10, limit - len(h))) if len(h) < limit - 10 else h.rstrip(": ")


def names_line(y_m_name, letters, ours, room, ann=()):
    """2026-11-24: Bing ranks these pages ~7-9 for 'fda complete response letter {month} 2026' with 0 clicks, and the
    title said only '1 Released, 0 Tracked'. The title now names what is on the page: the drugs among tracked CRLs
    (by FDA action date) and then those companies announced (2026-11-28), else the companies in the FDA's release (by
    letter date). Names only, never a blended count."""
    named = collections.OrderedDict()
    for iso, t, _, href in sorted(ours):
        d = short_drug(page_drug(href))
        if d:
            named.setdefault(d, [])
            if t not in named[d]:
                named[d].append(t)
    if ours:
        items = [f"{d} ({', '.join(ts)})" for d, ts in named.items()]
        for _, t, _, href in sorted(ours):              # a CRL whose page names no drug still counts, by ticker
            if not short_drug(page_drug(href)) and t not in items:
                items.append(t)
    if ann:                                             # 2026-11-28: then the CRLs companies announced themselves
        items = items if ours else []
        for r in sorted(ann, key=lambda r: r["announce_date"]):
            it = title_item(r)
            if it not in items:
                items.append(it)
    if ours or ann:
        pass                                            # drugs named above; the FDA-release companies only if none
    elif letters:
        items = []
        for l in sorted(letters, key=lambda x: x["iso"]):
            c = short_company(l["company"])
            if c and c not in items:
                items.append(c)
    else:
        return "None Released Yet"
    # 2027-01-01: no number. The title left the FDA's released letters out of "and 4 More" (December 2026: 5 over at least
    # 6), and the description counted some letters twice, because the FDA's letter can name a different applicant than
    # the company that announced it (Swedish Orphan Biovitrum for Sobi, Evergreen for Lantheus). The page's tables count.
    return fit_names(items, room, numbered=False)


def _md(iso):
    d = _D(iso)
    return f"{MON[d.month - 1][:3].capitalize()} {d.day}"


def _co_key(c):
    """First word of a company's short name, lower case: 'Summit Therapeutics Inc.' and 'Summit' match."""
    w = short_company(c).split()
    return w[0].lower().strip(",.") if w else ""


def desc_items(letters, ours, ann, ym=""):
    """2026-12-16 (SEO thread): Bing ranked /crl/2026/december 2.8 for 'fda complete response letter december 2026'
    with 0 clicks on 211 impressions; the description gave only counts ('1 released by the FDA, 1 among PDUFA
    decisions pdufa.bio tracked'). It now names each CRL on the page with its day, as the page itself states it:
    tracked decisions (the day act_label prints, only when it falls in this month: a row filed here by its announcement
    day with the FDA's action in an earlier month is named without a day, so the snippet never reads
    'in October: ... FDA action Sep 30'), then
    company announcements, then letters in the FDA's release from a company not already named (CR letters only).
    Named drugs first, then FDA-release companies, each by day. No blended count."""
    items, cos, apps = [], set(), set()
    for iso, t, _, href in sorted(ours):
        lab = act_label(iso, href, True)
        day = lab[:10]
        if not day[:4].isdigit() or (ym and day[:7] != ym):
            when, day = "", iso                         # the page prints a day outside this month (or none): no day
        elif "(announced)" in lab:
            when = f"announced {_md(day)}"
        elif "(letter" in lab:
            when = f"letter dated {_md(day)}"
        elif "(" in lab:
            when = ""                                   # no FDA action day on record: name it, no day
        else:
            when = f"FDA action {_md(day)}"
        d = short_drug(page_drug(href))
        text = f"{d} ({t}{', ' + when if when else ''})" if d else (f"{t} ({when})" if when else t)
        items.append((0, day, text))
        cos.add(_co_key(page_company(href)))
        rec = COMPANY.get(href)
        if rec:
            cos.add(_co_key(rec["company_short"]))
            apps.add(str(rec.get("app_number") or "").replace(" ", ""))
    for r in sorted(ann, key=lambda r: r["announce_date"]):
        c = short_company(r["company_short"])
        items.append((0, r["announce_date"], f"{short_drug(r['drug_short'])} ({r['ticker'] or c}, announced {_md(r['announce_date'])})"))
        cos.add(_co_key(c))
        apps.add(str(r.get("app_number") or "").replace(" ", ""))
    for l in sorted(letters, key=lambda x: x["iso"]):
        k = _co_key(l["company"])
        num = "".join(ch for ch in l["app"] if ch.isdigit())
        if not l.get("cr") or not k or k in cos or (num and any(num in a for a in apps if a)):
            continue
        cos.add(k)
        items.append((1, l["iso"], f"{short_company(l['company'])} ({l['app']}, letter dated {_md(l['iso'])})"))
    return [t for _, _, t in sorted(items)]


def repeat_note(letters, ours):
    """Which of the month's released letters are the same Complete Response Letters as tracked decisions just named.

    2027-01-01: ChatGPT, answering "which drugs received complete response letters in December 2026" from this page,
    counted Praxis twice (once as a tracked decision, once as a company in the FDA's release). A pair is stated only
    when the decision page itself links that letter's PDF (link_crl_letters.py), never on a name alone."""
    same = []
    for _, t, _, href in sorted(ours):
        p = os.path.join(SITE, href.strip("/"), "index.html")
        doc = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        for l in letters:
            if f"download.open.fda.gov/crl/{_q(l['fn'])}" in doc:
                d = short_drug(page_drug(href))
                same.append(f"{short_company(l['company'])}'s is the {d} letter ({t})" if d else
                            f"{short_company(l['company'])}'s is the {t} letter")
    same = list(dict.fromkeys(same))
    if not same:
        return ""
    lst = same[0] if len(same) == 1 else ", ".join(same[:-1]) + " and " + same[-1]
    return f" {lst} already named above, not {'a further one' if len(same) == 1 else 'further ones'}."


def page(y, m, letters, ours, n_dec, upd, prev_, next_, ann=(), days=(), tracking=True):
    name = f"{MON[m - 1].capitalize()} {y}"
    n = len(letters)
    url = f"{BASE}/crl/{y}/{MON[m - 1]}"
    head = f"FDA Complete Response Letters {name}: "
    title = fit_title([head, f"FDA CRLs {name}: ", f"CRLs {MON[m - 1].capitalize()[:3]} {y}: "],
                      lambda room: names_line(name, letters, ours, room, ann))
    first = (f"The FDA's public release of complete response letters holds {n} letter{'s' if n != 1 else ''} dated "
             f"{name}" + (f" (openFDA, last updated {upd})" if upd else "") + ". ")
    if n == 0:
        first += ("The FDA publishes these letters in batches after they are issued, so a month with none released "
                  "may still have letters the FDA has not yet published. ")
    if tracking:
        first += (f"Of the {n_dec} FDA decision{'s' if n_dec != 1 else ''} on PDUFA goal dates pdufa.bio tracked in {name}, "
                  f"{len(ours)} {'was a Complete Response Letter' if len(ours) == 1 else 'were Complete Response Letters'}."
                  + inferred_note(INFERRED.get(f"{y}-{m:02d}", 0), f"in {name}"))
    else:
        first += f"pdufa.bio's record of tracked PDUFA decisions starts in {TRACK_FROM}, so it holds none for this month."
    if ann:
        first += (f" Companies also announced {nlet(ann)} {'more ' if ours else ''}Complete Response "
                  f"Letter{'s' if nlet(ann) != 1 else ''} in {name} in their own press releases or filings"
                  + (", not among the tracked decisions" if ours else "") + "; each is listed below with its source.")
    k_ann = nlet(ann)
    items = desc_items(letters, ours, ann, f"{y}-{m:02d}")
    # 2026-12-16: the named snippet still says how many letters the companies announced themselves (the page's
    # "Announced by the company" table). tests/test_crl_company_announced.py holds every month page to that count.
    d0 = f"FDA complete response letters in {name}: "
    line = ""
    # Red team 2026-12-16 (/crl/2026/august): when the count leaves no room for an uncut name, drop "Sources linked."
    # before falling back to the count form, which can read as more letters than the page lists.
    for d1 in ([f"; {k_ann} announced by companies. Sources linked.", f"; {k_ann} announced by companies."]
               if k_ann else [". Sources linked."]):
        line = fit_names(items, 158 - len(d0) - len(d1), "more", numbered=False) if items else ""
        if line and "\u2026" not in line:
            break
    if line and "\u2026" not in line:                # never a cut name in the snippet; else the counts, as before
        desc = d0 + line + d1
    elif tracking:
        desc = (f"FDA complete response letters {name}: {n} released by the FDA, {len(ours)} among PDUFA decisions "
                f"pdufa.bio tracked" + (f", {k_ann} more announced by companies" if k_ann else "") + ". Sources linked.")
    else:
        desc = (f"FDA complete response letters {name}: {n} released by the FDA"
                + (f" and {k_ann} announced by companies" if k_ann else "") + ", each with its dated source.")
    which = []
    if ours:
        which.append(f"Among the PDUFA decisions pdufa.bio tracked in {name}, the FDA issued Complete Response Letters "
                     f"for " + "; ".join((f"{page_drug(href)} ({t}, {act_label(iso, href)})" if page_drug(href)
                                          else f"{t} ({act_label(iso, href)})") for iso, t, _, href in sorted(ours)) + ".")
    if letters:
        cos = []
        for l in sorted(letters, key=lambda x: x["iso"]):
            c = short_company(l["company"])
            if c and c not in cos:
                cos.append(c)
        which.append(f"The FDA's own release holds {n} letter{'s' if n != 1 else ''} dated {name}, sent to "
                     + ", ".join(cos) + "." + repeat_note(letters, ours))
    for r in sorted(ann, key=lambda r: r["announce_date"]):
        which.append(ann_sentence(r))
    if not which and not tracking:
        which.append(f"None so far: the FDA's release holds no letter dated {name}" + (f" as of {upd}" if upd else "")
                     + ", and pdufa.bio has no company announcement of one dated this month.")
    if not which:
        which.append(f"None so far: no tracked PDUFA decision in {name} was a Complete Response Letter, and the FDA's "
                     f"release holds no letter dated {name}" + (f" as of {upd}" if upd else "") + ".")
    dset = set(days)
    dcell = lambda iso: f'<a href="{day_href(iso)}">{iso}</a>' if iso in dset else iso
    rows = "".join(f'<tr><td class="dt">{dcell(l["iso"])}</td><td>{esc(l["company"][:48])}</td><td>{esc(l["app"][:28])}</td>'
                   f'<td>{esc(l["status"])}</td><td><a href="{esc(l["url"])}" rel="noopener">letter (PDF)</a>'
                   + (f' &middot; <a href="/crl/letter/{TEXT[(l["fn"], l["iso"])]}">its text</a>'
                      if l.get("cr") and (l.get("fn"), l["iso"]) in TEXT else '') + '</td></tr>'
                   for l in sorted(letters, key=lambda x: x["iso"], reverse=True))
    trows = "".join(f'<tr><td class="dt">{dcell(act_label(iso, href, True))}</td><td>{esc(t)}</td><td>{esc(drug_cell(drug, href))}</td>'
                    f'<td><a href="{href}">decision page</a></td></tr>' for iso, t, drug, href in sorted(ours, reverse=True))
    byday = " &middot; ".join(f'<a href="{day_href(d)}">{MON[m - 1][:3].capitalize()} {_D(d).day}</a>' for d in sorted(days))
    nav = " &middot; ".join(x for x in (
        f'<a href="/crl/{prev_[0]}/{MON[prev_[1] - 1]}">&larr; {MON[prev_[1] - 1].capitalize()} {prev_[0]}</a>' if prev_ else "",
        f'<a href="/crl/{next_[0]}/{MON[next_[1] - 1]}">{MON[next_[1] - 1].capitalize()} {next_[0]} &rarr;</a>' if next_ else "",
        f'<a href="/crl/{y}">all of {y}</a>', '<a href="/crl">all released letters</a>',
        '<a href="/decisions/crl">every CRL decision we tracked</a>') if x)
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "url": url, "mainEntity": [
        {"@type": "Question", "name": f"How many FDA complete response letters were issued in {name}?",
         "acceptedAnswer": {"@type": "Answer", "text": first}},
        {"@type": "Question", "name": f"Which companies and drugs received FDA complete response letters in {name}?",
         "acceptedAnswer": {"@type": "Answer", "text": " ".join(which)}}]}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "CRL letters", "item": f"{BASE}/crl"},
        {"@type": "ListItem", "position": 2, "name": str(y), "item": f"{BASE}/crl/{y}"},
        {"@type": "ListItem", "position": 3, "name": name, "item": url}]}
    css = ("*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;font-family:-apple-system,"
           "BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;line-height:1.55}a{color:#6fb6ff;"
           "text-decoration:none}a:hover{text-decoration:underline}.wrap{max-width:900px;margin:0 auto;padding:22px 18px 60px}"
           ".top{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1a3358;"
           "padding-bottom:12px}.brand{font-size:19px;font-weight:800}.brand b{color:#e3ba5e}.nav a{color:#a7bcd9;"
           "font-size:13px;margin-left:14px}h1{font-size:26px;line-height:1.2;margin:10px 0 8px}h2{font-size:17px;"
           "color:#e3ba5e;margin:24px 0 8px}.sub{color:#a7bcd9;font-size:15px;margin:6px 0 14px;max-width:76ch}"
           "table{width:100%;border-collapse:collapse;font-size:13.5px}th{text-align:left;color:#e3ba5e;font-size:11.5px;"
           "text-transform:uppercase;letter-spacing:.4px;padding:7px 6px;border-bottom:1px solid #294d80}td{padding:7px 6px;"
           "border-bottom:1px solid #14263f;color:#a7bcd9;vertical-align:top}td.dt{color:#f2f6fc;white-space:nowrap}")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{esc(title)}</title>'
            f'<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">'
            f'<meta name="robots" content="index,follow,max-image-preview:large"><meta property="og:type" content="website">'
            f'<meta property="og:site_name" content="pdufa.bio"><meta property="og:url" content="{url}">'
            f'<meta property="og:title" content="{esc(title.split(" | ")[0])}"><meta property="og:description" '
            f'content="{esc(desc)}"><script type="application/ld+json">{json.dumps(crumbs)}</script>'
            f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script><style>{css}</style></head>'
            f'<body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav">'
            f'<!--NAVC:BEGIN--><!--NAVC:END--></div></div>'
            f'<div style="font-size:12px;color:#94a9c9;margin:16px 0 4px"><a href="/" style="color:#94a9c9">Home</a> &rsaquo; '
            f'<a href="/crl" style="color:#94a9c9">CRL letters</a> &rsaquo; '
            f'<a href="/crl/{y}" style="color:#94a9c9">{y}</a> &rsaquo; {MON[m - 1].capitalize()}</div>'
            f'<h1>FDA complete response letters, {name}</h1>'
            f'<!--CRLLEDE:BEGIN--><p class="sub" style="color:#cfe0f5">{esc(first)}</p><!--CRLLEDE:END-->'
            f'<p class="sub">{esc(" ".join(which))}</p>'
            + (f'<div class="sub" style="font-size:13.5px">By day: {byday}</div>' if days else '')
            + (f'<h2>Announced by the company, {name} &middot; {nlet(ann)}</h2>'
               f'<table>{ANN_HEAD}{ann_rows(sorted(ann, key=lambda r: (r["announce_date"], r["id"]), reverse=True))}</table>'
               if ann else '')
            + f'<h2>Released by the FDA, dated {name} &middot; {n}</h2>'
            + (f'<table><tr><th>Letter date</th><th>Company</th><th>Application</th><th>openFDA status</th><th>Letter</th></tr>'
               f'{rows}</table>' if n else f'<div class="sub">None in the release as of its last update{(" (" + esc(upd) + ")") if upd else ""}.</div>')
            + ((f'<h2>Complete Response Letters among decisions pdufa.bio tracked &middot; {len(ours)}</h2>'
                + (f'<table><tr><th>FDA action</th><th>Ticker</th><th>Drug</th><th>Source</th></tr>{trows}</table>' if ours
                   else f'<div class="sub">None: the {n_dec} tracked decision{"s" if n_dec != 1 else ""} this month '
                        f'{"was an approval" if n_dec == 1 else "were approvals" if n_dec else "(no tracked decisions)"}.</div>'))
               if tracking else '')
            + f'<div class="sub" style="font-size:13px;margin-top:18px">A Complete Response Letter is the FDA&#x27;s notice that it '
              f'will not approve an application in its current form; it is not a permanent rejection, and the sponsor can '
              f'resubmit. The counts come from different records and are not added together; a company announcement that is '
              f'one of the tracked decisions is listed only once, with the decisions. {nav}</div>'
            + '</div></body></html>')


def year_page(y, months_here, by, ours, alld, upd, years, annm=None, tracking=True):
    """/crl/{year} (2026-11-24): the year a month page's breadcrumb names had no page. Two tables, two records, never
    added together: letters in the FDA's release by letter date, and CRLs among the PDUFA decisions pdufa.bio tracked
    by FDA action date. Counts per month link to each month page."""
    url = f"{BASE}/crl/{y}"
    keys = [f"{y}-{m:02d}" for m in months_here]
    letters = [l for k in keys for l in by.get(k, [])]
    trk = [o for k in keys for o in ours.get(k, [])]
    ndec = sum(alld.get(k, 0) for k in keys)
    last = MON[months_here[-1] - 1].capitalize()
    # 2026-12-30 (year-end audit): in January this read "dated January to January 2027"
    span = (f"{y}" if months_here[-1] == 12 else f"{last} {y}" if months_here[-1] == 1 else f"January to {last} {y}")
    annm = annm or {}
    ann = [r for k in keys for r in annm.get(k, [])]
    first = (f"The FDA's public release of complete response letters holds {len(letters)} letter"
             f"{'s' if len(letters) != 1 else ''} dated {span}" + (f" (openFDA, last updated {upd})" if upd else "")
             + (f". Of the {ndec} FDA decisions on PDUFA goal dates pdufa.bio tracked in {span}, {len(trk)} "
                + ("was a Complete Response Letter." if len(trk) == 1 else "were Complete Response Letters.")
                + inferred_note(sum(INFERRED.get(k, 0) for k in keys), f"in {span}") if tracking else
                f". pdufa.bio's record of tracked PDUFA decisions starts in {TRACK_FROM}, so it holds none for this year.")
             + (f" Companies also announced {nlet(ann)} {'more ' if trk else ''}Complete Response Letter"
                f"{'s' if nlet(ann) != 1 else ''} in {span} in their own press releases or filings"
                + (", not among the tracked decisions" if trk else "") + "." if ann else ""))
    from title_fit import fit
    title = fit([f"FDA Complete Response Letters {y}: {len(trk)} Tracked, {len(letters)} Released | pdufa.bio",
                 f"FDA Complete Response Letters {y}: {len(trk)} Tracked, {len(letters)} Released",
                 f"FDA CRLs {y}: {len(trk)} Tracked CRLs, {len(letters)} Released Letters | pdufa.bio"]
                if tracking else
                [f"FDA Complete Response Letters {y}: {len(letters)} Released, {nlet(ann)} Announced | pdufa.bio",
                 f"FDA Complete Response Letters {y}: {len(letters)} Released, {nlet(ann)} Announced",
                 f"FDA CRLs {y}: {len(letters)} Released, {nlet(ann)} Company-Announced | pdufa.bio"])
    desc = (f"FDA complete response letters of {y} by month: {len(letters)} in the FDA's release (openFDA), "
            f"{len(trk)} among PDUFA decisions pdufa.bio tracked" + (f", {nlet(ann)} more announced by companies."
                                                                    if nlet(ann) else ". Sources linked.")
            if tracking else f"FDA complete response letters of {y} by month: {len(letters)} in the FDA's release "
                             f"(openFDA) and {nlet(ann)} announced by companies, each with its dated source.")
    if len(desc) > 158:
        desc = f"FDA complete response letters {y} by month: {len(letters)} released, {len(trk)} tracked CRLs."
    mrows = "".join(f'<tr><td class="dt"><a href="/crl/{y}/{MON[m - 1]}">{MON[m - 1].capitalize()}</a></td>'
                    f'<td>{len(by.get(f"{y}-{m:02d}", []))}</td>'
                    f'<td>{len(ours.get(f"{y}-{m:02d}", [])) if tracking else "not tracked"}</td>'
                    f'<td>{alld.get(f"{y}-{m:02d}", 0) if tracking else "not tracked"}</td>'
                    f'<td>{nlet(annm.get(f"{y}-{m:02d}", []))}</td></tr>' for m in reversed(months_here))
    trows = "".join(f'<tr><td class="dt">{act_label(iso, href, True)}</td><td>{esc(t)}</td><td>{esc(drug_cell(drug, href))}</td>'
                    f'<td><a href="{href}">decision page</a></td></tr>' for iso, t, drug, href in sorted(trk, reverse=True))
    lrows = "".join(f'<tr><td class="dt">{l["iso"]}</td><td>{esc(l["company"][:48])}</td><td>{esc(l["app"][:28])}</td>'
                    f'<td><a href="{esc(l["url"])}" rel="noopener">letter (PDF)</a>'
                    + (f' &middot; <a href="/crl/letter/{TEXT[(l["fn"], l["iso"])]}">its text</a>'
                       if l.get("cr") and (l.get("fn"), l["iso"]) in TEXT else '') + '</td></tr>'
                    for l in sorted(letters, key=lambda x: x["iso"], reverse=True))
    other = " &middot; ".join(f'<a href="/crl/{yy}">{yy}</a>' for yy in years if yy != y)
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "url": url, "mainEntity": [
        {"@type": "Question", "name": f"How many FDA complete response letters were issued in {y}?",
         "acceptedAnswer": {"@type": "Answer", "text": first}}]}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "CRL letters", "item": f"{BASE}/crl"},
        {"@type": "ListItem", "position": 2, "name": str(y), "item": url}]}
    doc = page(y, months_here[-1], [], [], 0, upd, None, None)           # same shell, styles and nav slots
    head_end = doc.index("</head>")
    shell_head = doc[:head_end]
    shell_head = re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", shell_head, count=1, flags=re.S)
    for a_, b_ in ((r'<meta name="description" content="[^"]*"', f'<meta name="description" content="{esc(desc)}"'),
                   (r'<meta property="og:description" content="[^"]*"', f'<meta property="og:description" content="{esc(desc)}"'),
                   (r'<meta property="og:title" content="[^"]*"', f'<meta property="og:title" content="{esc(title.split(" | ")[0])}"'),
                   (r'<link rel="canonical" href="[^"]*"', f'<link rel="canonical" href="{url}"'),
                   (r'<meta property="og:url" content="[^"]*"', f'<meta property="og:url" content="{url}"')):
        shell_head = re.sub(a_, lambda _m, b_=b_: b_, shell_head, count=1)
    shell_head = re.sub(r'<script type="application/ld\+json">.*?</script><script type="application/ld\+json">.*?</script>',
                        lambda _m: f'<script type="application/ld+json">{json.dumps(crumbs)}</script>'
                                   f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>',
                        shell_head, count=1, flags=re.S)
    body = (f'<body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav">'
            f'<!--NAVC:BEGIN--><!--NAVC:END--></div></div>'
            f'<div style="font-size:12px;color:#94a9c9;margin:16px 0 4px"><a href="/" style="color:#94a9c9">Home</a> &rsaquo; '
            f'<a href="/crl" style="color:#94a9c9">CRL letters</a> &rsaquo; {y}</div>'
            f'<h1>FDA complete response letters, {y}</h1>'
            f'<!--CRLYEARLEDE:BEGIN--><p class="sub" style="color:#cfe0f5">{esc(first)}</p><!--CRLYEARLEDE:END-->'
            f'<h2>By month</h2><table><tr><th>Month</th><th>Released by the FDA</th><th>CRLs among tracked decisions</th>'
            f'<th>Tracked decisions</th><th>More announced by companies (on file)</th></tr>{mrows}</table>'
            + (f'<h2>Announced by the company, {y} &middot; {nlet(ann)}</h2><table>{ANN_HEAD}'
               f'{ann_rows(sorted(ann, key=lambda r: (r["announce_date"], r["id"]), reverse=True))}</table>' if ann else '')
            + ((f'<h2>Complete Response Letters among decisions pdufa.bio tracked &middot; {len(trk)}</h2>'
                + (f'<table><tr><th>FDA action</th><th>Ticker</th><th>Drug</th><th>Source</th></tr>{trows}</table>'
                   if trk else '<div class="sub">None.</div>')) if tracking else '')
            + f'<h2>Released by the FDA, dated {y} &middot; {len(letters)}</h2>'
            + (f'<table><tr><th>Letter date</th><th>Company</th><th>Application</th><th>Letter</th></tr>{lrows}</table>'
               if letters else '<div class="sub">None in the release as of its last update.</div>')
            + f'<div class="sub" style="font-size:13px;margin-top:18px">The FDA publishes these letters in batches after '
              f'they are issued, so the latest months may hold fewer released letters than were sent. The two counts come '
              f'from different records and are not added together. '
            + (f'Other years: {other} &middot; ' if other else '')
            + '<a href="/crl">all released letters</a> &middot; <a href="/decisions/crl">every CRL decision we tracked</a>'
              '</div></div></body></html>')
    return shell_head + "</head>" + body


def hold_empty(doc):
    """2026-12-31 (year turn): from Jan 1, 2027 the builder writes /crl/2027 and /crl/2027/january before any 2027 letter,
    announcement or tracked CRL exists. The current month or year page, while it holds no record, is kept out of search (noindex,follow; the sitemap
    skips noindex pages) until it holds one; its links still work. The tag goes back to index on the first record."""
    return doc.replace('<meta name="robots" content="index,follow,max-image-preview:large">',
                       '<meta name="robots" content="noindex,follow">', 1)


def _reshell(y, m, upd, title, desc, url, ld):
    """page()'s head (styles, nav slots) with this page's title, description, canonical and JSON-LD."""
    doc = page(y, m, [], [], 0, upd, None, None)
    head = doc[:doc.index("</head>")]
    head = re.sub(r"<title>.*?</title>", lambda _m: f"<title>{esc(title)}</title>", head, count=1, flags=re.S)
    for a_, b_ in ((r'<meta name="description" content="[^"]*"', f'<meta name="description" content="{esc(desc)}"'),
                   (r'<meta property="og:description" content="[^"]*"', f'<meta property="og:description" content="{esc(desc)}"'),
                   (r'<meta property="og:title" content="[^"]*"', f'<meta property="og:title" content="{esc(title.split(" | ")[0])}"'),
                   (r'<link rel="canonical" href="[^"]*"', f'<link rel="canonical" href="{url}"'),
                   (r'<meta property="og:url" content="[^"]*"', f'<meta property="og:url" content="{url}"')):
        head = re.sub(a_, lambda _m, b_=b_: b_, head, count=1)
    head = re.sub(r'<script type="application/ld\+json">.*?</script><script type="application/ld\+json">.*?</script>',
                  lambda _m: "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>'
                                     for x in ld), head, count=1, flags=re.S)
    return head + "</head>"


def day_sentence(iso, t, drug, href):
    """One tracked CRL listed under day iso, in words: the FDA's letter day where the page has it, else the company's."""
    a, an = ACTION.get(href) or page_dates(href)
    when = long_date(iso)
    if a == iso:
        return f"Among the PDUFA decisions pdufa.bio tracked, the FDA's action on {drug} ({t}) dated {when} was a Complete Response Letter."
    if a and an and an not in (iso, a):
        # 2026-12-24 (red team, EYLEA HD): a page keyed to the first US trading day after a market-closed announcement
        # (letter Apr 17, announced Good Friday Apr 18, page Apr 21) is listed under that trading day, not announced on it
        return (f"Among the PDUFA decisions pdufa.bio tracked, the Complete Response Letter on {drug} ({t}) is dated "
                f"{long_date(a)} and was announced on {long_date(an)}; it is listed under {when}, the first US trading "
                f"day after that announcement.")
    if a:
        return (f"Among the PDUFA decisions pdufa.bio tracked, the Complete Response Letter on {drug} ({t}) is dated "
                f"{long_date(a)}, and was announced on {when}.")
    if an == iso:
        return (f"Among the PDUFA decisions pdufa.bio tracked, a Complete Response Letter on {drug} ({t}) was announced "
                f"on {when}; the FDA's action day is not in a public FDA record.")
    return (f"Among the PDUFA decisions pdufa.bio tracked, a Complete Response Letter on {drug} ({t}) is listed under "
            f"{when}; the FDA's action day is not in a public FDA record.")


def day_page(iso, A, A2, T, F, upd, prev_, next_, thref):
    """/crl/{year}/{month}/{day} (2026-11-28): every record dated that day, each with its own source, never blended.
    A: company announcements dated that day; A2: announced later, letter dated that day (company's word); T: tracked
    CRL decisions listed under that day (the FDA's day, or the company's where later), less any already in A; F: letters in the FDA's release dated that day."""
    d = _D(iso)
    y, m = d.year, d.month
    when = long_date(iso)
    url = BASE + day_href(iso)
    items, named = [], set()          # named: first words of companies already named, so one letter is named once
    first_word = lambda c: (short_company(c).lower().split() or [""])[0]
    for r in A + A2:
        it = title_item(r)
        if it not in items:
            items.append(it)
        named.add(first_word(r["company_short"]))
        named.add(first_word(r["company"]))
    for _, t, drug, href in sorted(T):
        it = f"{short_drug(page_drug(href) or drug)} ({t})" if short_drug(page_drug(href) or drug) else t
        if it not in items:
            items.append(it)
        named.add(first_word(page_company(href)))
    for l in F:                         # FDA-released letters to a company not already named are named too
        c = short_company(l["company"])
        if c and first_word(c) not in named and c not in items:
            items.append(c)
    many = len(items) > 1 or nlet(A) + nlet(A2) > 1
    head = f"FDA Complete Response Letter{'s' if many else ''} {when}: "
    from title_fit import short_date
    title = fit_title([head, f"FDA CRL{'s' if many else ''} {when}: ", f"FDA CRL{'s' if many else ''} {short_date(when)}: "],
                      lambda room: fit_names(items, room))
    d0 = f"FDA complete response letter{'s' if many else ''} {when}: "
    srcs = (["the company's dated release or filing"] if A or A2 else []) + (["the FDA's own letter"] if F else []) \
        + (["pdufa.bio's decision page"] if T and not (A or A2 or F) else [])
    d1 = ", with " + ", or ".join(srcs) + "."
    desc = d0 + fit_names(items, 158 - len(d0) - len(d1), "more") + d1
    lede = [ann_sentence(r, with_date=False) for r in A]
    lede += [f"The Complete Response Letter that {r['company_short']} announced on {long_date(r['announce_date'])} for "
             f"{r['drug_short']} is dated {when}, according to the company." for r in A2]
    lede += [day_sentence(iso, t, page_drug(href) or drug, href) for _, t, drug, href in sorted(T)]
    if F:
        cos = []
        for l in F:
            c = short_company(l["company"])
            if c and c not in cos:
                cos.append(c)
        lede.append(f"The FDA's public release of complete response letters holds {len(F)} letter"
                    f"{'s' if len(F) != 1 else ''} dated {when}, sent to {', '.join(cos)}"
                    + (f" (openFDA, last updated {upd})" if upd else "") + ".")
    frows = "".join(f'<tr><td>{esc(l["company"][:48])}</td><td>{esc(l["app"][:28])}</td><td>{esc(l["status"])}</td>'
                    f'<td><a href="{esc(l["url"])}" rel="noopener">letter (PDF)</a>'
                    + (f' &middot; <a href="/crl/letter/{TEXT[(l["fn"], l["iso"])]}">its text</a>'
                       if l.get("cr") and (l.get("fn"), l["iso"]) in TEXT else '') + '</td></tr>' for l in F)
    trows = "".join(f'<tr><td>{esc(t)}</td><td>{esc(drug_cell(drug, href))}</td><td>{act_label(iso, href, True)}</td>'
                    f'<td><a href="{href}">decision page</a></td></tr>' for _, t, drug, href in sorted(T))
    mname = f"{MON[m - 1].capitalize()} {y}"
    nav = " &middot; ".join(x for x in (
        f'<a href="{day_href(prev_)}">&larr; {long_date(prev_)}</a>' if prev_ else "",
        f'<a href="{day_href(next_)}">{long_date(next_)} &rarr;</a>' if next_ else "",
        f'<a href="/crl/{y}/{MON[m - 1]}">all of {mname}</a>', f'<a href="/crl/{y}">all of {y}</a>',
        '<a href="/crl">all released letters</a>') if x)
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "url": url, "mainEntity": [
        {"@type": "Question", "name": f"Which FDA complete response letters are dated {when}?",
         "acceptedAnswer": {"@type": "Answer", "text": " ".join(lede)}}]}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "CRL letters", "item": f"{BASE}/crl"},
        {"@type": "ListItem", "position": 2, "name": str(y), "item": f"{BASE}/crl/{y}"},
        {"@type": "ListItem", "position": 3, "name": mname, "item": f"{BASE}/crl/{y}/{MON[m - 1]}"},
        {"@type": "ListItem", "position": 4, "name": when, "item": url}]}
    body = (f'<body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav">'
            f'<!--NAVC:BEGIN--><!--NAVC:END--></div></div>'
            f'<div style="font-size:12px;color:#94a9c9;margin:16px 0 4px"><a href="/" style="color:#94a9c9">Home</a> &rsaquo; '
            f'<a href="/crl" style="color:#94a9c9">CRL letters</a> &rsaquo; <a href="/crl/{y}" style="color:#94a9c9">{y}</a>'
            f' &rsaquo; <a href="/crl/{y}/{MON[m - 1]}" style="color:#94a9c9">{MON[m - 1].capitalize()}</a> &rsaquo; {d.day}</div>'
            f'<h1>FDA complete response letter{"s" if many else ""}, {when}</h1>'
            f'<!--CRLDAYLEDE:BEGIN--><p class="sub" style="color:#cfe0f5">{esc(" ".join(lede))}</p><!--CRLDAYLEDE:END-->'
            + (f'<h2>Announced by the company on {when} &middot; {nlet(A)}</h2><table>{ANN_HEAD}{ann_rows(A, thref)}</table>'
               if A else '')
            + (f'<h2>Letters dated {when}, announced later &middot; {nlet(A2)}</h2><table>{ANN_HEAD}{ann_rows(A2, thref)}</table>'
               if A2 else '')
            + (f'<h2>Complete Response Letters among decisions pdufa.bio tracked, listed {when} &middot; {len(T)}</h2>'
               f'<table><tr><th>Ticker</th><th>Drug</th><th>FDA action</th><th>Source</th></tr>{trows}</table>' if T else '')
            + (f'<h2>Released by the FDA, dated {when} &middot; {len(F)}</h2><table><tr><th>Company</th>'
               f'<th>Application</th><th>openFDA status</th><th>Letter</th></tr>{frows}</table>' if F else '')
            + f'<div class="sub" style="font-size:13px;margin-top:18px">A Complete Response Letter is the FDA&#x27;s notice '
              f'that it will not approve an application in its current form; it is not a permanent rejection, and the '
              f'sponsor can resubmit. Company announcements are the company&#x27;s own words, dated as printed on the '
              f'release or filing; the FDA publishes its own copies of letters in batches, later. {nav}</div>'
            + '</div></body></html>')
    return _reshell(y, m, upd, title, desc, url, (crumbs, faq)) + body


from thin_pages import mark  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    letters, upd = corpus()
    ours, alld = tracked()
    by = collections.defaultdict(list)
    for l in letters:
        by[l["iso"][:7]].append(l)
    td = eastern_today()
    ann = announced()
    trk_all = [o for v in ours.values() for o in v]
    thref = match_all(ann, trk_all)
    byid = {r["id"]: r for r in ann}
    COMPANY.update({h: byid[i] for i, h in thref.items() if h})
    track_start = min(alld) if alld else "9999-99"
    global TRACK_FROM
    if alld:
        TRACK_FROM = f"{MON[int(track_start[5:]) - 1].capitalize()} {track_start[:4]}"
    annm = collections.defaultdict(list)          # month -> announcements not already among its tracked decisions
    for r in ann:
        if not thref[r["id"]]:
            annm[r["announce_date"][:7]].append(r)
    start = f"{START[0]}-{START[1]:02d}-01"
    days = set(r["announce_date"] for r in ann) | {r["crl_date"] for r in ann if r["crl_date"]} \
        | {o[0] for o in trk_all} | {l["iso"] for l in letters if l.get("cr")}   # CR letters only (not provisional etc.)
    days = sorted(d for d in days if start <= d <= td.isoformat())
    months, (y, m) = [], START
    while (y, m) <= (td.year, td.month):
        months.append((y, m)); m += 1
        if m == 13:
            y, m = y + 1, 1
    months = sorted(set(months) | {(int(k[:4]), int(k[5:])) for k in by if k >= start[:7]})
    written = []
    for i, (y, m) in enumerate(months):
        k = f"{y}-{m:02d}"
        doc = page(y, m, by.get(k, []), ours.get(k, []), alld.get(k, 0), upd,
                   months[i - 1] if i else None, months[i + 1] if i + 1 < len(months) else None,
                   annm.get(k, []), [d for d in days if d[:7] == k], k >= track_start)
        if k >= f"{td.year}-{td.month:02d}" and not (by.get(k) or ours.get(k) or annm.get(k)
                                                       or any(d[:7] == k for d in days)):
            doc = hold_empty(doc)
        p = os.path.join(SITE, "crl", str(y), MON[m - 1], "index.html")
        written.append((y, m, len(by.get(k, [])), len(ours.get(k, []))))
        if not a.dry_run:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            io.open(p, "w", encoding="utf-8").write(doc)
    years = sorted({y for y, _ in months})
    for y in years:
        here = [m for yy, m in months if yy == y]
        doc = year_page(y, here, by, ours, alld, upd, years, annm, f"{y}-12" >= track_start)
        if y >= td.year and not any(by.get(f"{y}-{m:02d}") or ours.get(f"{y}-{m:02d}") or annm.get(f"{y}-{m:02d}")
                                    for m in here) and not any(d[:4] == str(y) for d in days):
            doc = hold_empty(doc)
        if not a.dry_run:
            io.open(os.path.join(SITE, "crl", str(y), "index.html"), "w", encoding="utf-8").write(doc)
        print(f"  /crl/{y}: {sum(len(by.get(f'{y}-{m:02d}', [])) for m in here)} released, "
              f"{sum(len(ours.get(f'{y}-{m:02d}', [])) for m in here)} tracked CRLs")
    # day pages (2026-11-28): every day since START with a record dated on it; a day no longer backed is removed
    for i, d in enumerate(days):
        A = [r for r in ann if r["announce_date"] == d]
        A2 = [r for r in ann if r["crl_date"] == d and r["announce_date"] != d]
        hrefs = {thref[r["id"]] for r in A + A2 if thref[r["id"]]}
        T = [o for o in trk_all if o[0] == d and o[3] not in hrefs]
        F = sorted((l for l in letters if l["iso"] == d and l.get("cr")), key=lambda l: (l["company"], l["app"]))
        doc = day_page(d, A, A2, T, F, upd, days[i - 1] if i else None, days[i + 1] if i + 1 < len(days) else None,
                       thref)
        doc = mark(doc, day_href(d))   # 2026-12-24: noindex only under thin_pages.MODE "noindex" (draft)
        if not a.dry_run:
            p = os.path.join(SITE, day_href(d).strip("/"), "index.html")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            io.open(p, "w", encoding="utf-8").write(doc)
    want = {day_href(d) for d in days}
    for y, m in months:
        md = os.path.join(SITE, "crl", str(y), MON[m - 1])
        for sub in (os.listdir(md) if os.path.isdir(md) else []):
            if sub.isdigit() and f"/crl/{y}/{MON[m - 1]}/{sub}" not in want and not a.dry_run:
                import shutil
                shutil.rmtree(os.path.join(md, sub))
    print(f"  day pages: {len(days)}" + (f" ({days[0]} to {days[-1]})" if days else "") + f"; company announcements {len(ann)}, "
          f"{sum(1 for v in thref.values() if v)} matched to tracked decisions")
    # month index on /crl
    hub = os.path.join(SITE, "crl", "index.html")
    h = io.open(hub, encoding="utf-8").read()
    chips = " ".join(f'<a href="/crl/{y}/{MON[m - 1]}" style="display:inline-block;padding:4px 9px;margin:2px;'
                     f'border:1px solid #1a3358;border-radius:7px;font-size:12.5px">{MON[m - 1][:3].capitalize()} {y} '
                     f'<b>{n}</b>{(" / " + str(o)) if o else ""}</a>' for y, m, n, o in reversed(written))
    ylinks = " &middot; ".join(f'<a href="/crl/{y}">{y}</a>' for y in reversed(years))
    blk = (f'{B}<h2>By month</h2><div class="sub" style="font-size:13px">By year: {ylinks}. Letters in the FDA release dated each month '
           f'(after the slash: CRLs among the decisions pdufa.bio tracked that month).</div><div>{chips}</div>{E}')
    h = re.sub(re.escape(B) + ".*?" + re.escape(E), lambda _: blk, h, flags=re.S) if B in h else \
        h.replace("<h2>What the FDA has released", blk + "<h2>What the FDA has released", 1)
    if not a.dry_run:
        io.open(hub, "w", encoding="utf-8").write(h)
    for y, m, n, o in written[-4:]:
        print(f"  /crl/{y}/{MON[m - 1]:9s} released {n}, tracked CRLs {o}")
    print(f"crl month pages: {len(written)} (release last updated {upd})" + (" [dry run]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
