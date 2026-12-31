#!/usr/bin/env python3
"""build_device_decisions.py -- /devices/decisions: FDA device approvals (PMA) and De Novo grants, from the FDA's own
records.

2026-11-26 (David: "add ... Device pdufas and releases ... increase the moat"). Reads _fda_devices.json (written by
fetch_fda_devices.py from openFDA's device endpoints) and _fda_hde.json (fetch_fda_hde.py, the FDA's listing of HDE
approvals, rows from the same first year) and writes:

  pdufa_site_src/devices/decisions/index.html          hub: counts and review days by year, latest decisions, key
  pdufa_site_src/devices/decisions/<YEAR>/index.html   every decision of that year
  pdufa_site_src/devices/decisions/data/device-decisions.csv

Rules:
  * Every row is one FDA record, linked to the FDA database page it came from. Nothing is inferred or scored.
  * The decision is shown in words only where the FDA defines its code: openFDA's PMA field reference
    (open.fda.gov/fields/devicepma_reference.pdf) defines APPR "Approval", APWD "Withdrawal after approval" and APRL
    "Reclassification after approval"; the FDA's De Novo record pages print DENG as "Decision granted". A code the
    reference does not define (APCB) is shown as the code, with that said.
  * Only decisions that approved a device (PMA originals and panel-track supplements) or granted it (De Novo) are
    listed. 510(k) clearances are not.
  * Review days are calendar days from the FDA's received date to its decision date, both as the FDA records them.
  * A ticker is shown only where fetch_fda_devices.py matched the applicant exactly (see the cache's ticker_basis).
  * openFDA can trail the FDA's databases by weeks. A decision the FDA's own PMA or De Novo record page shows but
    openFDA lacks may be listed from device_fda_records_manual.json (2026-12-27, GRAIL's Galleri); it drops out
    the day openFDA carries the id, and the source line says how many such rows there are.
  * Facts only; not investment advice.

    python build_device_decisions.py [--cache _fda_devices.json] [--site pdufa_site_src]
Guard: tests/test_device_decisions.py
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
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_crl_companies import BASE, page  # noqa: E402
from build_crl_facts import esc, pretty  # noqa: E402
from fetch_fda_devices import c1_fix  # noqa: E402

CACHE = os.path.join(HERE, "_fda_devices.json")
HDE_CACHE = os.path.join(HERE, "_fda_hde.json")    # fetch_fda_hde.py: the FDA's listing of HDE approvals
# decisions read from the FDA's own record page while openFDA trails the FDA's databases (see manual_rows)
MANUAL = os.path.join(HERE, "device_fda_records_manual.json")
HDE_LISTING = "https://www.fda.gov/medical-devices/hde-approvals/listing-cdrh-humanitarian-device-exemptions"
SITE = os.path.join(HERE, "pdufa_site_src")
RECENT = 50
TICKER_OK = re.compile(r"^(?!NONE$)[A-Z]{1,5}(?:[.-][A-Z])?$")   # not the SEC list's placeholders ('NONE.')
FIELD_REF = "https://open.fda.gov/fields/devicepma_reference.pdf"

# decision code -> words, only as the FDA defines them (see the module docstring)
DECISION = {
    "APPR": "Approved",
    "APWD": "Approved; withdrawn after approval",
    "APRL": "Approved; reclassified after approval",
    "DENG": "Granted",
}
SHOWN_CODES = {"PMA": {"APPR", "APWD", "APRL", "APCB"}, "PMA panel-track supplement": {"APPR", "APWD", "APRL", "APCB"},
               "De Novo": {"DENG"}}
PATHWAYS = ["PMA", "PMA panel-track supplement", "De Novo", "HDE"]
PATH_LABEL = {"PMA": "PMA original", "PMA panel-track supplement": "PMA panel-track supplement", "De Novo": "De Novo",
              "HDE": "HDE (humanitarian device exemption)"}
# HDE rows come only from the FDA's HDE approvals listing (_fda_hde.json), never from an openFDA code: every row of
# that listing is an approval, so it is shown as "Approved". SHOWN_CODES holds no HDE code on purpose.

COLUMNS = ["decision_date", "pathway", "fda_number", "trade_name", "applicant", "ticker", "decision_code",
           "decision", "date_received", "review_days", "product_code", "advisory_committee", "supplement_reason",
           "fda_record_url"]


def d_of(s):
    try:
        return dt.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def ok_url(u):
    return isinstance(u, str) and u.startswith("https://www.accessdata.fda.gov/")


def decision_words(code):
    return DECISION.get(code) or f"Approved (FDA code {code}, which openFDA's field reference does not define)"


def review_days(r):
    a, b = d_of(r.get("date_received")), d_of(r.get("decision_date"))
    return (b - a).days if a and b and a <= b else None


P_HDE_ID = re.compile(r"^H\d{6}$")


def hde_rows(path, since):
    """(cache, rows) from the FDA's HDE approvals listing, approvals dated `since` or later (the PMA and De Novo
    pull's first year, so every page covers the same years for every pathway). ({}, []) when there is no cache."""
    if not path or not os.path.isfile(path):
        return {}, []
    h = json.load(io.open(path, encoding="utf-8"))
    out = []
    for r in h.get("rows") or []:
        if not isinstance(r, dict) or r.get("pathway") != "HDE" or not P_HDE_ID.match(str(r.get("id") or "")):
            continue
        d = d_of(r.get("decision_date"))
        if not d or (since and d.year < since):
            continue
        out.append(dict(r, decision_code="APPR", date_received=None, source="hde_listing"))
    return h, out


P_MANUAL_ID = re.compile(r"^(?:P\d{6}(?:S\d{1,4})?|DEN\d{6})$")


def manual_rows(path, seen):
    """Rows read from the FDA's own PMA or De Novo record page that openFDA does not carry yet
    (device_fda_records_manual.json). A row whose id is already in the openFDA cache (`seen`) is skipped, so openFDA's
    record replaces it the day it appears. Kept only with a valid id, a listed pathway and code, a date, and the FDA
    record link exactly as fetch_fda_devices.record_url builds it. The ticker comes from fetch_fda_devices' own rules."""
    if not path or not os.path.isfile(path):
        return []
    import fetch_fda_devices as F
    m = json.load(io.open(path, encoding="utf-8"))
    sec, aliases = None, None
    out = []
    for r in m.get("rows") or []:
        if not isinstance(r, dict):
            continue
        rid, p, code = str(r.get("id") or ""), r.get("pathway"), (r.get("decision_code") or "").strip()
        if not P_MANUAL_ID.match(rid) or rid in seen or p not in SHOWN_CODES or code not in SHOWN_CODES[p]:
            continue
        if (p == "De Novo") != rid.startswith("DEN") or (p == "PMA panel-track supplement") != ("S" in rid[1:]):
            continue
        if not d_of(r.get("decision_date")) or not d_of(r.get("read_on")) or r.get("fda_url") != F.record_url(rid):
            continue
        if sec is None:
            sec, aliases = F.sec_index(), F.load_aliases()
        tk, how = F.ticker_for(r.get("applicant"), sec, aliases, r["decision_date"])
        out.append(dict(r, ticker=tk, ticker_match=how, source="fda_record_page"))
    return out


def load(path, hde=HDE_CACHE, manual=None):
    """`manual` defaults to device_fda_records_manual.json only when `path` is the committed cache, so a test's own
    cache file is never mixed with real rows."""
    if manual is None and os.path.abspath(path) == os.path.abspath(CACHE):
        manual = MANUAL
    c = json.load(io.open(path, encoding="utf-8"))
    rows, seen = [], set()
    for r in c.get("rows") or []:
        if not isinstance(r, dict):
            continue
        p, code = r.get("pathway"), (r.get("decision_code") or "").strip()
        if p not in SHOWN_CODES or code not in SHOWN_CODES[p]:
            continue
        if not d_of(r.get("decision_date")) or not ok_url(r.get("fda_url")) or not r.get("id") or r["id"] in seen:
            continue
        seen.add(r["id"])
        rows.append(r)
    mrows = manual_rows(manual, seen)
    for r in mrows:
        seen.add(r["id"])
        rows.append(r)
    since = int(c.get("since") or 0) or (min(int(r["decision_date"][:4]) for r in rows) if rows else 0)
    h, hrows = hde_rows(hde, since)
    for r in hrows:
        if ok_url(r.get("fda_url")) and r["id"] not in seen:
            seen.add(r["id"])
            rows.append(r)
    c = dict(c, hde_listing={k: h.get(k) for k in ("fetched", "content_current_as_of")} if h else None,
             record_page_rows=len(mrows))
    rows.sort(key=lambda r: (r["decision_date"], r["id"]), reverse=True)
    return c, rows


def fetched_day(c):
    s = str(c.get("fetched") or "")
    try:
        t = dt.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
        from zoneinfo import ZoneInfo
        return pretty(t.astimezone(ZoneInfo("America/New_York")).date())
    except (ValueError, ImportError):
        return ""


def name_of(r):
    # fetch_fda_devices.c1_fix repairs new fetches; this repairs rows cached before it ("SEISMIQ\x99" -> "SEISMIQ™")
    return c1_fix(r.get("trade_name") or r.get("generic_name") or r.get("id") or "")


def ticker_of(r):
    tk = r.get("ticker") or ""
    return tk if TICKER_OK.match(tk) else ""


def co(r, tickers):
    a = esc((r.get("applicant") or "").strip())
    tk = ticker_of(r)
    if tk:
        if tk in tickers:
            return f'{a} (<a href="/ticker/{esc(tk)}">{esc(tk)}</a>)'
        return f"{a} ({esc(tk)})"
    return a


def row_html(r, tickers, year_col=True):
    n = review_days(r)
    sup = (r.get("supplement_reason") or "").strip()
    what = esc(name_of(r)) + (f'<br><span class="sub">{esc(sup)}</span>' if sup else "")
    return (f'<tr data-dev="{esc(r["id"])}"><td>{esc(pretty(d_of(r["decision_date"])))}</td>'
            f'<td>{esc(PATH_LABEL[r["pathway"]])}</td><td>{what}</td><td>{co(r, tickers)}</td>'
            f'<td>{esc(decision_words(r["decision_code"]))}</td><td>{"" if n is None else n}</td>'
            f'<td><a href="{esc(r["fda_url"])}" rel="noopener nofollow">{esc(r["id"])}</a></td></tr>')


TABLE_HEAD = ('<table><tr><th>Decision date</th><th>Pathway</th><th>Device</th><th>Applicant</th><th>Decision</th>'
              '<th>Review days</th><th>FDA record</th></tr>')

KEY = ('<h2>How to read the decision column</h2><p class="sub">PMA decisions use the FDA\'s own four-letter codes. '
       f'openFDA\'s <a href="{FIELD_REF}" rel="noopener nofollow">PMA field reference</a> defines APPR as approval, '
       'APWD as withdrawal after approval and APRL as reclassification after approval. Every PMA row here carries an '
       'FDA approval order dated the decision date shown; the FDA record page shows any later status. A code the '
       'reference does not define (APCB) is printed with that note. The FDA\'s De Novo record pages print DENG as "Decision granted". Review days are '
       'calendar days from the date the FDA records the submission as received to its decision date; for a '
       'supplement they count from the supplement\'s own receipt.</p>')
KEY_HDE = ('<p class="sub">An HDE (humanitarian device exemption) is the FDA\'s approval pathway for devices for rare '
           f'conditions. HDE rows come from the FDA\'s <a href="{HDE_LISTING}" rel="noopener nofollow">listing of HDE '
           'approvals</a>, which gives the approval date and the company as the listing names it, but no received '
           'date, so HDE rows have no review days. The FDA record page may name a later holder and shows any later '
           'status.</p>')


def has_hde(rows):
    """HDE wording appears only where HDE rows are listed (no '0 HDE approvals' when the HDE cache is missing)."""
    return any(r["pathway"] == "HDE" for r in rows)


def key(rows):
    return KEY + (KEY_HDE if has_hde(rows) else "")


def counts_text(cnt, hde, sep=","):
    """'a PMA original approvals, b PMA panel-track supplement approvals[,] c De Novo grants[ and d HDE approvals]'."""
    f = (lambda n: f"{n:,}") if sep == "," else str
    t = f'{f(cnt["PMA"])} PMA original approvals, {f(cnt["PMA panel-track supplement"])} PMA panel-track supplement ' \
        'approvals'
    return t + (f', {f(cnt["De Novo"])} De Novo grants and {f(cnt["HDE"])} HDE approvals' if hde
                else f' and {f(cnt["De Novo"])} De Novo grants')


def manual_note(n):
    """Says how many rows were read from the FDA record page itself because openFDA did not carry them yet."""
    if not n:
        return ""
    what = "One decision was" if n == 1 else f"{n} decisions were"
    return (f"{what} read from the FDA's own PMA or De Novo record page, because openFDA had not added "
            f"{'it' if n == 1 else 'them'} yet. ")


def source_para(c):
    basis = esc(str(c.get("ticker_basis") or ""))
    f = fetched_day(c)
    h = c.get("hde_listing") or {}
    hf, cur = fetched_day(h) if h.get("fetched") else "", d_of(h.get("content_current_as_of"))
    hde = (f' and the FDA\'s <a href="{HDE_LISTING}" rel="noopener nofollow">listing of HDE approvals</a>'
           + (f' (content current as of {esc(pretty(cur))}' if cur else '') + (f', read {esc(hf)}' if hf else '')
           + (')' if cur else '')) if h else ''
    return (f'<p class="sub">Source: the FDA\'s device databases through openFDA (PMA and De Novo records)'
            + (f', read {esc(f)},' if f and h else f', read {esc(f)}' if f else '') + hde + '. '
            + (manual_note(c.get("record_page_rows") or 0)) + 'Each row links to its FDA record. 510(k) clearances are '
            f'not listed. Tickers: {basis}. Facts only; not investment advice.</p>')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def write_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for r in rows:
            w.writerow(csv_row(r))


def csv_row(r):
    n = review_days(r)
    return [r["decision_date"], PATH_LABEL[r["pathway"]], r["id"], name_of(r), r.get("applicant") or "",
            ticker_of(r), r["decision_code"], decision_words(r["decision_code"]), r.get("date_received") or "",
            "" if n is None else str(n), r.get("product_code") or "", r.get("advisory_committee") or "",
            r.get("supplement_reason") or "", r["fda_url"]]


def year_stats(rows):
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        by[r["decision_date"][:4]][r["pathway"]].append(review_days(r))
    return by


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def fmt_med(x):
    return "" if x is None else f"{x:g}"


def hub(c, rows, tickers, years):
    n = len(rows)
    cnt = collections.Counter(r["pathway"] for r in rows)
    first, last = rows[-1]["decision_date"][:4], rows[0]["decision_date"]
    title = "FDA Device Approvals and De Novo Grants Since 2010 | pdufa.bio"
    hde = has_hde(rows)
    desc = (("FDA device approvals since 2010: PMA originals, panel-track supplements, De Novo grants and HDEs, with "
             "dates, applicants, review days, FDA links.") if hde else
            ("FDA PMA device approvals, panel-track supplements and De Novo grants since 2010 as openFDA lists them: "
             "dates, applicants, review days, FDA links."))
    B = ['<h1>FDA device approvals and De Novo grants</h1>',
         f'<p class="sub" data-dev="lede">The FDA\'s device records list {n:,} device approvals and grants '
         f'from {first} through {esc(pretty(d_of(last)))}: {counts_text(cnt, hde)}. Each row links to the FDA record '
         f'it comes from.</p>',
         source_para(c),
         '<h2>By year</h2><p class="sub">Decisions by the year of the FDA decision date, and the median review days '
         '(received to decision) for PMA originals and De Novo grants.</p>',
         '<table><tr><th>Year</th><th>PMA originals</th><th>Panel-track supplements</th><th>De Novo grants</th>'
         + ('<th>HDE approvals</th>' if hde else '') + '<th>Total</th><th>Median review days, PMA originals</th><th>Median review days, De Novo</th></tr>']
    ys = year_stats(rows)
    for y in years:
        s = ys[y]
        tot = sum(len(v) for v in s.values())
        B.append(f'<tr data-dev-year="{y}"><td><a href="/devices/decisions/{y}">{y}</a></td><td>{len(s["PMA"])}</td>'
                 f'<td>{len(s["PMA panel-track supplement"])}</td><td>{len(s["De Novo"])}</td>'
                 + (f'<td>{len(s["HDE"])}</td>' if hde else '') + f'<td>{tot}</td>'
                 f'<td>{fmt_med(med(s["PMA"]))}</td><td>{fmt_med(med(s["De Novo"]))}</td></tr>')
    B.append('</table>')
    if years and still_filling(years[0]):
        B.append(f'<p class="sub">{years[0]} runs through {esc(pretty(d_of(last)))}, the latest FDA decision in the '
                 f'data.</p>')
    B += [f'<h2>The latest {min(RECENT, n)} decisions</h2>', TABLE_HEAD]
    B += [row_html(r, tickers) for r in rows[:RECENT]]
    B.append('</table>')
    tk = collections.Counter(ticker_of(r) for r in rows if ticker_of(r))
    if tk:
        B += ['<h2>Listed applicants</h2><p class="sub">Applicants matched to a company listed today, with their '
              'number of decisions here. Most applicants are private or not matched, so this is not a market '
              'share.</p><p>']
        B.append(" &middot; ".join(
            (f'<a href="/ticker/{esc(t)}">{esc(t)}</a>' if t in tickers else esc(t)) + f" {k}"
            for t, k in sorted(tk.items(), key=lambda x: (-x[1], x[0]))))
        B.append('</p>')
    B += [key(rows),
          '<h2>Download</h2><p><a href="/devices/decisions/data/device-decisions.csv">device-decisions.csv</a>: every '
          'row on these pages, with the FDA number, dates, product code, panel and the FDA record link (CC BY 4.0, '
          'credit pdufa.bio). Its ticker column is the company that owns the applicant today, which for a decision '
          'made before an acquisition or spin-off is not the company that held the approval then.</p>',
          '<p class="sub">See also: <a href="/devices">upcoming device milestones</a> &middot; '
          '<a href="/fda-approvals">FDA drug approvals by month</a> &middot; <a href="/crl">CRL database</a></p>']
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "FDA device approvals and De Novo grants",
          "description": desc, "url": f"{BASE}/devices/decisions",
          "license": "https://creativecommons.org/licenses/by/4.0/",
          "creator": {"@type": "Organization", "name": "pdufa.bio"},
          "isBasedOn": ["https://open.fda.gov/apis/device/"] + ([HDE_LISTING] if hde else []),
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                            "contentUrl": f"{BASE}/devices/decisions/data/device-decisions.csv"}]}
    B.append(f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    return page(title, desc, "/devices/decisions", B)


def year_page(c, y, yrows, tickers, years, all_rows=None):
    """`all_rows` (every listed row) decides whether HDE is named, so every year page names the same pathways."""
    cnt = collections.Counter(r["pathway"] for r in yrows)
    hde = has_hde(all_rows if all_rows is not None else yrows)
    title = f"FDA Device Approvals and De Novo Grants in {y} | pdufa.bio"
    kinds = "PMA, panel-track, De Novo and HDE" if hde else "PMA, panel-track and De Novo"
    desc = (f"The {len(yrows)} FDA device approvals and grants dated {y} ({kinds}) in the FDA's records, each linked "
            f"to its FDA record.")
    if len(desc) > 155:
        desc = f"FDA device approvals and grants dated {y} ({kinds}), each linked to its FDA record."
    nav = " &middot; ".join(f'<a href="/devices/decisions/{x}">{x}</a>' if x != y else f"<b>{x}</b>" for x in years)
    B = [f'<h1>FDA device approvals and De Novo grants in {y}</h1>',
         f'<p class="sub" data-dev="lede">The FDA\'s device records list {len(yrows)} device approvals and '
         f'grants dated {y}'
         + (f" through {esc(pretty(d_of(yrows[0]['decision_date'])))}" if y == years[0] and still_filling(y) else "")
         + f': {counts_text(cnt, hde, sep="")}. Newest first.</p>',
         source_para(c), TABLE_HEAD]
    B += [row_html(r, tickers) for r in yrows]
    B += ['</table>', KEY + (KEY_HDE if hde else ""), f'<p class="sub">Other years: {nav}</p>',
          '<p class="sub"><a href="/devices/decisions">All device decisions</a> &middot; '
          '<a href="/devices/decisions/data/device-decisions.csv">CSV</a></p>']
    return page(title, desc, f"/devices/decisions/{y}", B)


def still_filling(y):
    """True for the newest year in the data while the FDA's records for it may still be filling in: the Eastern
    year now, and the year just ended (openFDA trails the FDA's databases by weeks, so on January 1 the past year's
    late-December decisions are not in yet). Such a year's pages say the date they run through, so a partial year
    never reads as a whole one. 2026-12-31 (OMW audit): before this, the note dropped at midnight on January 1."""
    return str(y) in (str(eastern_year()), str(eastern_year() - 1))


def eastern_year():
    try:
        from site_dates import eastern_today
        return eastern_today().year
    except Exception:  # noqa: BLE001
        return dt.date.today().year


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=CACHE)
    ap.add_argument("--site", default=SITE)
    a = ap.parse_args(argv)
    if not os.path.isfile(a.cache):
        print(f"device decisions: {os.path.basename(a.cache)} not found; nothing written")
        return 0
    c, rows = load(a.cache)
    if not rows:
        print("device decisions: no approval or grant rows; nothing written")
        return 0
    root = os.path.join(a.site, "devices", "decisions")
    tdir = os.path.join(a.site, "ticker")
    tickers = {t for t in (os.listdir(tdir) if os.path.isdir(tdir) else [])
               if os.path.isfile(os.path.join(tdir, t, "index.html"))}
    years = sorted({r["decision_date"][:4] for r in rows}, reverse=True)
    # year pages the data no longer backs are removed
    if os.path.isdir(root):
        for d in os.listdir(root):
            if re.fullmatch(r"20\d\d", d) and d not in years:
                shutil.rmtree(os.path.join(root, d))
    write_csv(os.path.join(root, "data", "device-decisions.csv"), rows)
    write(os.path.join(root, "index.html"), hub(c, rows, tickers, years))
    for y in years:
        write(os.path.join(root, y, "index.html"),
              year_page(c, y, [r for r in rows if r["decision_date"][:4] == y], tickers, years, rows))
    print(f"/devices/decisions: {len(rows)} decisions, {len(years)} year pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
