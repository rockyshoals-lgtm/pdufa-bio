# -*- coding: utf-8 -*-
"""build_verification_ledger.py -- /verified: when each open date was last re-read against its source.

2026-12-28 (OMW moat item 4). _date_checks.json is the ledger of re-checks behind the date guard
(tests/test_date_checks_current.py): one entry per row with the day it was checked, the verdict and the newest source
looked at, plus the one check before it on some rows and the totals of the latest weekly sweep. This page publishes,
from that file only:

    * check records by day (latest and prior entries), split by verdict and by who did the reading;
    * the latest weekly sweep's totals;
    * every currently open PDUFA goal date and company-guided readout (recheck_upcoming_dates.open_rows, the rows the
      re-check covers) with its latest check day, verdict and the source link the check read, each row linked to its
      own /pdufa event page or its company's /ticker page.

It publishes the verdict, the day and the source link, never a note: a HELD or sweep reason quotes documents a person
has not read yet, so neither the ledger's notes nor the sweep's reasons reach the page or the CSV.

Two modes, because the day's re-checks run late in the rebuild (after the sitemap and the page normalisers):
    python build_verification_ledger.py            full page, CSV, and the links on /coverage and /methodology
    python build_verification_ledger.py --refresh  rewrite only the marked block, the description and the CSV of
                                                   the page already written (keeps what the normalisers added)
tests/test_verification_ledger.py recounts the page from the JSON.
"""
import argparse
import csv
import datetime as dt
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from recheck_upcoming_dates import open_rows      # noqa: E402  -- the rows the daily re-check and the sweep cover
from site_windows import window_label, readout_window_words  # noqa: E402
from apply_legal_footer import canonical          # noqa: E402  -- the site's one legal footer, as the normaliser writes it

LEDGER = os.path.join(HERE, "_date_checks.json")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
REL = "verified"
OUT = os.path.join(SITE, REL)
URL = "https://www.pdufa.bio/" + REL
CSV_NAME = "pdufa-verification-ledger.csv"
BEGIN, END = "<!--VLEDGER:BEGIN-->", "<!--VLEDGER:END-->"
LBEGIN, LEND = "<!--VERIFIEDLINK:BEGIN-->", "<!--VERIFIEDLINK:END-->"
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
VERDICTS = ["CONFIRMED", "FIXED", "RESOLVED", "HELD", "STOPPED"]
VLABEL = {"CONFIRMED": "Confirmed", "FIXED": "Fixed", "RESOLVED": "Resolved", "HELD": "Held", "STOPPED": "Stopped"}
SCRIPT_BY = "auto re-check"      # entries the build's re-check script wrote begin with this


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def pretty(iso):
    d = dt.date.fromisoformat(str(iso)[:10])
    return f"{MON[d.month]} {d.day}, {d.year}"


def short(s, k):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= k else s[:k].rsplit(" ", 1)[0].rstrip(",;:(") + "\u2026"


def eastern_today():
    from site_dates import eastern_today as et
    return et()


def load_ledger():
    return json.load(io.open(LEDGER, encoding="utf-8"))


def load_rows():
    src = io.open(DATASET, encoding="utf-8", errors="replace").read()
    return json.loads(src[src.index("["):src.rindex("]") + 1])


def by_script(e):
    return str(e.get("by") or "").startswith(SCRIPT_BY)


def check_records(checks):
    """Every check record on file: each row's latest entry and, where kept, the one before it."""
    out = []
    for rid, e in checks.items():
        out.append((rid, e))
        if isinstance(e.get("prior"), dict) and e["prior"].get("checked"):
            out.append((rid, e["prior"]))
    return out


def day_totals(checks):
    days = {}
    for _, e in check_records(checks):
        d = days.setdefault(e["checked"], {"n": 0, "script": 0, **{v: 0 for v in VERDICTS}})
        d["n"] += 1
        d[e.get("verdict")] = d.get(e.get("verdict"), 0) + 1
        d["script"] += 1 if by_script(e) else 0
    return dict(sorted(days.items(), reverse=True))


def _redirects():
    try:
        v = json.load(io.open(os.path.join(SITE, "vercel.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {r["source"]: r["destination"] for r in v.get("redirects", [])
            if ":" not in r.get("source", "") and "(" not in r.get("source", "")
            and r.get("destination", "").startswith("/")}


def page_exists(path):
    return os.path.isfile(os.path.join(SITE, *path.strip("/").split("/"), "index.html"))


def resolve(path, red):
    seen = set()
    while path in red and path not in seen and len(seen) < 5:
        seen.add(path)
        path = red[path]
    return path


def row_page(r, red, tg):
    """The row's own /pdufa event page, else its company's /ticker page; None when neither is built. The event link
    lands where retarget_event_links.py would send it (a redirected or duplicate event page goes to its primary), so
    a pass that runs before this page's --refresh has nothing left to rewrite."""
    cands = []
    u = str(r.get("url") or "")
    if u.startswith("/pdufa/"):
        cands.append(u)
    cands.append(f"/ticker/{str(r.get('t') or '').upper()}")
    for c in cands:
        c = resolve(c.split("#")[0].split("?")[0].rstrip("/"), red)
        c = tg.get(c, c)
        if page_exists(c):
            return c
    return None


def due_label(r):
    w = readout_window_words(r) if r.get("type") == "Readout" else None
    return w or window_label(r)


def collect(today=None):
    today = today or eastern_today()
    led = load_ledger()
    checks = led.get("checks") or {}
    sweep = led.get("sweep") or {}
    held_since = str(sweep.get("held_since") or "")
    held_ids = {h.get("id") for h in (sweep.get("held") or []) if isinstance(h, dict)}
    red = _redirects()
    try:
        from retarget_event_links import targets
        tg = targets(today.isoformat())
    except Exception:  # noqa: BLE001  -- no vercel.json or duplicate list: links still resolve through redirects
        tg = {}
    rows = []
    for r in open_rows(load_rows(), today):
        e = checks.get(r["id"]) or {}
        src = str(e.get("source") or "")
        listed = bool(r["id"] in held_ids and held_since and str(e.get("checked") or "") < held_since)
        rows.append({
            "id": r["id"], "type": r["type"], "t": str(r.get("t") or "").upper(), "company": r.get("company") or "",
            "name": r.get("name") or "", "d": r.get("d") or "", "dp": r.get("dp") or "day", "due": due_label(r),
            "page": row_page(r, red, tg), "checked": e.get("checked") or "", "verdict": e.get("verdict") or "",
            "by_script": by_script(e) if e else False,
            "source": src if src.startswith(("http://", "https://")) else "",
            "listed_since": held_since if listed else "",
        })
    rows.sort(key=lambda x: (x["d"], x["t"], x["id"]))
    return led, checks, sweep, rows, today


def build_block(led, checks, sweep, rows, today):
    recs = check_records(checks)
    days = day_totals(checks)
    tot = {v: sum(1 for _, e in recs if e.get("verdict") == v) for v in VERDICTS}
    n_rec = len(recs)
    n_script = sum(1 for _, e in recs if by_script(e))
    first, last = min(days), max(days)
    n_open = len(rows)
    n_chk = sum(1 for x in rows if x["checked"])
    n_30 = sum(1 for x in rows if x["checked"] and (today - dt.date.fromisoformat(x["checked"])).days <= 30)
    n_listed = sum(1 for x in rows if x["listed_since"])
    pd_rows = [x for x in rows if x["type"] == "PDUFA"]
    ro_rows = [x for x in rows if x["type"] == "Readout"]

    def day_row(d, c):
        return (f'<tr><td>{esc(pretty(d))}</td><td>{c["n"]}</td>'
                + "".join(f'<td>{c[v]}</td>' for v in VERDICTS) + f'<td>{c["script"]}</td></tr>')

    day_table = ('<div class="tw"><table><tr><th>Day checked</th><th>Check records</th>'
                 + "".join(f'<th>{VLABEL[v]}</th>' for v in VERDICTS) + '<th>By the re-check script</th></tr>'
                 + "".join(day_row(d, c) for d, c in days.items())
                 + f'<tr class="tot"><td>All days</td><td>{n_rec}</td>' + "".join(f'<td>{tot[v]}</td>' for v in VERDICTS)
                 + f'<td>{n_script}</td></tr></table></div>')

    if sweep.get("last"):
        sweep_p = (f'<p class="sub">Latest weekly sweep, {esc(pretty(sweep["last"]))}: the re-check script re-read '
                   f'<b>{int(sweep.get("read") or 0)}</b> open dates against their sources and confirmed '
                   f'<b>{int(sweep.get("confirmed") or 0)}</b>. <b>{int(sweep.get("for_a_person") or 0)}</b> rows were '
                   f'listed for a person to re-read at source (this count carries rows an earlier sweep listed that no '
                   f'one has re-read since), and <b>{int(sweep.get("left") or 0)}</b> were left for the next sweep. The '
                   f'reasons a row is listed are not published here, because they quote documents a person has not '
                   f'read yet. In the tables below, {n_listed} open rows whose latest check is older than that sweep '
                   f'are marked as listed for a person to re-read.</p>')
    else:
        sweep_p = ""

    def ver_cell(x):
        if not x["checked"]:
            return "Not yet re-checked"
        out = f'<b>{VLABEL.get(x["verdict"], esc(x["verdict"]))}</b>'
        if x["listed_since"]:
            out += f'<br><span class="p">listed for a person to re-read since {esc(pretty(x["listed_since"]))}</span>'
        return out

    def open_row(x):
        nm = esc(short(x["name"], 70))
        ev = f'<a href="{esc(x["page"])}">{nm}</a>' if x["page"] else nm
        src = (f'<a href="{esc(x["source"])}" rel="nofollow noopener">source</a>' if x["source"]
               else '<span class="p">none on file</span>')
        return (f'<tr><td>{esc(x["due"])}</td><td>{esc(x["t"])}</td><td>{ev}</td>'
                f'<td>{esc(pretty(x["checked"])) if x["checked"] else "never"}</td><td>{ver_cell(x)}</td>'
                f'<td class="s">{src}</td></tr>')

    head = ('<tr><th>Due</th><th>Ticker</th><th>Event</th><th>Last re-checked</th><th>Result</th>'
            '<th>Source read</th></tr>')
    pd_table = f'<div class="tw"><table class="full">{head}{"".join(open_row(x) for x in pd_rows)}</table></div>'
    ro_table = f'<div class="tw"><table class="full">{head}{"".join(open_row(x) for x in ro_rows)}</table></div>'

    lede = (f'<b>{n_chk}</b> of the <b>{n_open}</b> open PDUFA goal dates and company-guided readouts on pdufa.bio '
            f'have a re-check on file, <b>{n_30}</b> of them within the last 30 days. The ledger holds <b>{n_rec}</b> '
            f'check records from {esc(pretty(first))} to {esc(pretty(last))}: <b>{tot["CONFIRMED"]}</b> confirmed, '
            f'<b>{tot["FIXED"]}</b> fixed, <b>{tot["RESOLVED"]}</b> resolved, <b>{tot["HELD"]}</b> held and '
            f'<b>{tot["STOPPED"]}</b> stopped. Updated {esc(pretty(today.isoformat()))}.')

    block = (
        f'{BEGIN}<div class="sub" id="vl-lede">{lede}</div>'
        '<div class="box note"><b class="g">What a check is.</b> On the day shown, the build&rsquo;s re-check script '
        'or a reviewer opened the newest source for the row (the company release, SEC filing or FDA record linked in '
        'the last column) and compared it with the date and status pdufa.bio publishes. A check covers the date and '
        'status only. It is not a review of the science and says nothing about how a decision or a trial will turn '
        'out. <b>Confirmed</b>: the source read that day still stated the date shown. <b>Fixed</b>: the row disagreed '
        'with its source and was corrected (corrections to published facts are listed on '
        '<a href="/corrections">/corrections</a>). <b>Resolved</b>: the event happened or the row was retired. '
        '<b>Held</b>: something newer needs a closer read; the row stays as published until a person reads it. '
        '<b>Stopped</b>: the source says the trial or program stopped. Open dates due in the next 30 days are re-read '
        'on each daily rebuild and the rest in a weekly sweep; anything the script cannot confirm is listed for a '
        'person to re-read at source.</div>'
        f'<h2>Check records by day</h2>{day_table}'
        f'<p class="note">One record per row per check. The ledger keeps each row&rsquo;s latest check and, for some '
        f'rows, the one before it, so earlier re-reads that were replaced are not counted here. &ldquo;By the re-check '
        f'script&rdquo; counts records the build&rsquo;s automatic re-check wrote ({n_script} of {n_rec}); the others '
        f'were recorded by a reviewer.</p>'
        f'{sweep_p}'
        f'<h2>Open PDUFA goal dates ({len(pd_rows)})</h2>'
        f'<p class="note">Every open PDUFA row, soonest first, with its latest check. The event links go to the '
        f'row&rsquo;s own page; the source link is the document the latest check read.</p>{pd_table}'
        f'<h2>Open company-guided readouts ({len(ro_rows)})</h2>'
        f'<p class="note">Every company-guided readout whose window has not ended, with its latest check. Each links '
        f'to its company&rsquo;s page on pdufa.bio, which lists the readout.</p>{ro_table}'
        f'<div class="box note"><b class="g">Download (CSV, CC BY 4.0):</b> <a href="/{REL}/{CSV_NAME}">{CSV_NAME}</a>. '
        f'One row per open date: ticker, event, due date, the page on pdufa.bio, last check day, result and the source '
        f'link. Cite as &ldquo;pdufa.bio verification ledger, {URL}&rdquo;.</div>'
        f'<h2>Related</h2><p class="note"><a href="/corrections">Corrections</a> &middot; '
        f'<a href="/changes">Dataset changes</a> &middot; <a href="/pdufa-date-changes">PDUFA date changes</a> '
        f'&middot; <a href="/methodology">Methodology</a> &middot; <a href="/coverage">Coverage</a></p>'
        f'<p class="note">A record of when each date was re-read and what the source said. Not a prediction about any '
        f'application or trial, and not investment advice.</p>{END}')
    # the site's dash pass (strip_dashes.py) runs on every page before --refresh; a dataset name with an em or en dash
    # gets the same rewrite here, so a refresh cannot bring one back
    from collections import Counter
    from strip_dashes import sweep
    block = sweep(block, Counter())
    desc = (f"When each open FDA date on pdufa.bio was last re-read at its source: {n_chk} of {n_open} open dates "
            f"checked, {n_rec} check records, each with its result and source link.")
    if len(desc) > 158:
        desc = desc[:158].rsplit(" ", 1)[0].rstrip(",;:") + "."
    stats = {"open": n_open, "checked": n_chk, "within_30": n_30, "records": n_rec, "script": n_script,
             "first": first, "last": last, **{v.lower(): tot[v] for v in VERDICTS}, "listed": n_listed,
             "pdufa": len(pd_rows), "readout": len(ro_rows)}
    return block, desc, stats


def write_csv(rows):
    os.makedirs(OUT, exist_ok=True)
    with io.open(os.path.join(OUT, CSV_NAME), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["row_id", "type", "ticker", "company", "event", "due", "due_date", "date_precision",
                    "page", "last_checked", "result", "checked_by", "source_url", "listed_for_person_since", "license"])
        for x in rows:
            w.writerow([x["id"], x["type"], x["t"], x["company"], x["name"], x["due"], x["d"], x["dp"],
                        ("https://www.pdufa.bio" + x["page"]) if x["page"] else "", x["checked"],
                        VLABEL.get(x["verdict"], "") if x["checked"] else "not yet re-checked",
                        ("re-check script" if x["by_script"] else "reviewer") if x["checked"] else "",
                        x["source"], x["listed_since"], "CC BY 4.0 https://pdufa.bio"])


TITLE = "Verification ledger: open FDA dates re-checked at source"

CSS = ("*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;font-family:-apple-system,"
       "BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;line-height:1.55}a{color:#6fb6ff;"
       "text-decoration:none}a:hover{text-decoration:underline}.wrap{max-width:960px;margin:0 auto;padding:22px 18px 60px}"
       ".top{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #1a3358;padding-bottom:12px}"
       ".brand{font-size:19px;font-weight:800}.brand b{color:#e3ba5e}.nav a{color:#a7bcd9;font-size:13px;margin-left:14px}"
       "h1{font-size:27px;line-height:1.18;margin:10px 0 6px}h1 .g,b.g{color:#e3ba5e}h2{font-size:18px;color:#e3ba5e;"
       "margin:26px 0 8px}.sub{color:#cfe0f5;font-size:15px;margin:6px 0 14px}.note{font-size:13px;color:#9db3d4;"
       "line-height:1.65}.box{background:#0c1d38;border:1px solid #1e3a63;border-radius:12px;padding:13px 15px;margin:12px 0}"
       "table{border-collapse:collapse;width:100%;font-size:13.5px;margin:6px 0}th,td{border-bottom:1px solid #1a3358;"
       "padding:7px 8px;text-align:left;vertical-align:top}th{color:#a7bcd9;font-weight:600}tr.tot td{font-weight:700;"
       "color:#eef4fc}.p{color:#94a9c9;font-size:12px}.s{font-size:12px}.tw{overflow-x:auto}.full td{font-size:12.5px}"
       "footer{border-top:1px solid #1a3358;margin-top:34px;padding-top:16px;font-size:11.5px;color:#94a9c9;line-height:1.6}"
       "footer b{color:#a7bcd9}")


def full_page(block, desc, stats):
    crumbs = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
        {"@type": "ListItem", "position": 2, "name": "Verification ledger", "item": URL}]}, ensure_ascii=False)
    ds_ld = json.dumps({
        "@context": "https://schema.org", "@type": "Dataset", "name": "pdufa.bio verification ledger",
        "description": ("Every open PDUFA goal date and company-guided readout on pdufa.bio with the day it was last "
                        "re-read against its source, the result of that check and the source link."),
        "url": URL, "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
        "creator": {"@type": "Organization", "name": "pdufa.bio", "url": "https://www.pdufa.bio/"},
        "variableMeasured": ["due_date", "last_checked", "result", "source_url"],
        "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{URL}/{CSV_NAME}"}]},
        ensure_ascii=False)
    footer = canonical("Not affiliated with or endorsed by the FDA.", "")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{esc(TITLE)} | pdufa.bio</title>'
            f'<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{URL}">'
            f'<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">'
            f'<meta name="theme-color" content="#02060d"><link rel="icon" type="image/svg+xml" href="/favicon.svg">'
            f'<meta property="og:type" content="article"><meta property="og:title" content="{esc(TITLE)}">'
            f'<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{URL}">'
            f'<style>{CSS}</style><script type="application/ld+json">{crumbs}</script>'
            f'<script type="application/ld+json">{ds_ld}</script></head><body><div class="wrap">'
            f'<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav"><!--NAVC:BEGIN-->'
            f'<!--NAVC:END--></div></div>'
            f'<div style="font-size:12px;color:#94a9c9;margin:16px 0 4px"><a href="/" style="color:#94a9c9">Home</a> '
            f'&rsaquo; Verification ledger</div>'
            f'<h1>Verification ledger: <span class="g">every open FDA date, last re-checked at its source</span></h1>'
            f'{block}<footer>{footer}</footer></div></body></html>')


def set_desc(doc, desc):
    for pat in (r'(<meta name="description" content=")[^"]*(")', r'(<meta property="og:description" content=")[^"]*(")',
                r'(<meta name="twitter:description" content=")[^"]*(")'):
        doc = re.sub(pat, lambda m: m.group(1) + esc(desc) + m.group(2), doc, count=1)
    return doc


COV_ANCHOR = 'See <a href="/sources">/sources</a>.</p></div>'
METH_ANCHOR = "<!--PRICES:END-->"
COV_BLOCK = (f'{LBEGIN}<div class="prose"><p>Every open goal date and guided readout is re-read against its newest '
             f'source before it matters. The <a href="/{REL}">verification ledger</a> lists, for each open row, the '
             f'day it was last re-checked, the result and the source read.</p></div>{LEND}')
METH_BLOCK = (f'{LBEGIN}<h2 style="margin-top:22px">How open dates are re-checked</h2><p class="sub">Open PDUFA goal '
              f'dates and company-guided readouts due in the next 30 days are re-read against their sources on each '
              f'daily rebuild, and the rest in a weekly sweep. Anything the re-check cannot confirm is listed for a '
              f'person to re-read at source. The <a href="/{REL}">verification ledger</a> shows each open row&rsquo;s '
              f'latest check: the day, the result and the source read.</p>{LEND}')


def put_link(path, anchor, block):
    if not os.path.exists(path):
        print(f"  {os.path.relpath(path, HERE)}: not built, link skipped")
        return
    t = io.open(path, encoding="utf-8").read()
    t2 = re.sub(re.escape(LBEGIN) + ".*?" + re.escape(LEND), "", t, flags=re.S)
    if t2.count(anchor) != 1:
        print(f"  {os.path.relpath(path, HERE)}: anchor not found once, link skipped")
        return
    t2 = t2.replace(anchor, anchor + block, 1)
    if t2 != t:
        io.open(path, "w", encoding="utf-8").write(t2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    led, checks, sweep, rows, today = collect()
    block, desc, st = build_block(led, checks, sweep, rows, today)
    print(f"/verified: {st['open']} open rows ({st['pdufa']} PDUFA, {st['readout']} readouts), {st['checked']} checked, "
          f"{st['within_30']} within 30 days, {st['listed']} listed for a person | {st['records']} check records "
          f"{st['first']}..{st['last']}: confirmed {st['confirmed']}, fixed {st['fixed']}, resolved {st['resolved']}, "
          f"held {st['held']}, stopped {st['stopped']}; by script {st['script']}")
    if a.dry_run:
        return 0
    page = os.path.join(OUT, "index.html")
    os.makedirs(OUT, exist_ok=True)
    if a.refresh and os.path.exists(page):
        cur = io.open(page, encoding="utf-8").read()
        if BEGIN in cur and END in cur:
            doc = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), lambda m: block, cur, count=1, flags=re.S)
            doc = set_desc(doc, desc)
        else:
            doc = full_page(block, desc, st)
    else:
        doc = full_page(block, desc, st)
    io.open(page, "w", encoding="utf-8").write(doc)
    write_csv(rows)
    if not a.refresh:
        put_link(os.path.join(SITE, "coverage", "index.html"), COV_ANCHOR, COV_BLOCK)
        put_link(os.path.join(SITE, "methodology", "index.html"), METH_ANCHOR, METH_BLOCK)
    print(f"wrote /{REL}" + (" (refresh)" if a.refresh else "") + f" and {CSV_NAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
