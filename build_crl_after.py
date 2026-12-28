# -*- coding: utf-8 -*-
"""build_crl_after.py -- /crl/after: where every 2025-26 Complete Response Letter on this site stands now.

OMW, 2026-12-28 (moat map item 1). A reader who finds a CRL wants to know what happened next: did the sponsor
resubmit, did the FDA accept it, is there a new goal date, a Type A meeting, a formal dispute, an approval, or nothing
since? No free source answers that per application. This page does, one row per CRL decision page dated
2025-01-01 or later for a company with a US-traded ticker, from _crl_after.json:

  * the CRL date: the FDA's letter (or the action date a corrected letter or a later approval letter states) where
    the FDA has published it, else the sponsor's announcement date, labelled which
  * where the application stands, with the newest primary source quoted word for word (the FDA's letter, or the
    sponsor's own release or filing), its date and its address
  * days from the CRL to the resubmission, and from the CRL to the approval, only where a source states both dates
  * a link to the /pdufa page of the new goal date where the site has one, and to the later decision page

FACTS ONLY. No prediction, no probability, no prices, no view on any company. Each status is as of the "as_of" date
in _crl_after.json (the day its sources were last read); the OMW sweep re-reads them and updates the file.

    python build_crl_after.py
"""
import csv
import datetime as dt
import io
import json
import os
import statistics
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from build_crl_facts import CSS, NAV, esc, pretty  # noqa: E402
from cite_box import cite_box, long_date  # noqa: E402

DATA = os.path.join(HERE, "_crl_after.json")
OUT = os.path.join(SITE, "crl", "after", "index.html")
CSV_OUT = os.path.join(SITE, "crl", "data", "crl-after.csv")
CSV_PATH = "/crl/data/crl-after.csv"
BASE = "https://www.pdufa.bio"
CANON = "/crl/after"

# status key -> (section heading, one-line label used in the summary and the CSV). Order is the page order.
STATUS = [
    ("approved", "Approved after the CRL", "approved"),
    ("goal_date", "Resubmitted, with a new FDA goal date", "resubmitted, new goal date"),
    ("resubmitted", "Resubmitted, goal date not yet announced", "resubmitted, no goal date yet"),
    ("dispute", "Formal dispute resolution", "formal dispute"),
    ("meeting", "Type A meeting planned", "Type A meeting planned"),
    ("planned", "Resubmission planned, not yet made", "resubmission planned"),
    ("no_timing", "Working with the FDA, no resubmission timing stated", "no resubmission timing stated"),
    ("not_resubmitting", "Not resubmitting in the near term", "not resubmitting in the near term"),
    ("no_update", "No update found since the CRL", "no update found"),
]
LABEL = {k: lab for k, _, lab in STATUS}
COLUMNS = ["decision_page", "ticker", "company", "drug", "application", "crl_date", "crl_date_basis", "status",
           "resubmitted_on", "approved_on", "new_goal_date", "pdufa_page", "later_decision_page",
           "days_crl_to_resubmission", "days_crl_to_approval", "latest_quote", "latest_quote_source",
           "latest_quote_date", "latest_quote_url", "all_quotes", "all_quote_urls", "status_as_of"]


def d(s):
    return dt.date.fromisoformat(s) if s else None


def load():
    raw = json.load(io.open(DATA, encoding="utf-8"))
    rows = raw["rows"]
    for r in rows:
        c, rs, ap = d(r["crl_date"]), d(r.get("resubmitted_on")), d(r.get("approved_on"))
        r["days_resub"] = (rs - c).days if c and rs else None
        r["days_appr"] = (ap - c).days if c and ap else None
        r["basis"] = r.get("crl_basis") or "FDA letter"
    return raw["as_of"], rows


def day(s):
    return pretty(d(s)) if s else ""


def stat_line(xs, what):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return ""
    med = statistics.median(xs)
    return (f'{what}: {len(xs)} row{"s" if len(xs) != 1 else ""} with both dates sourced; median {med:g} days, '
            f'shortest {xs[0]}, longest {xs[-1]}.')


def row_html(r):
    links = [f'<a href="/fda-decision/{esc(r["slug"])}">the CRL decision page</a>']
    if r.get("later_page"):
        links.append(f'<a href="/fda-decision/{esc(r["later_page"])}">the later decision page</a>')
    if r.get("pdufa_page"):
        links.append(f'<a href="/pdufa/{esc(r["pdufa_page"])}">'
                     f'{"the new goal date" if r.get("goal") else "the resubmission"} on our calendar</a>')
    qs = "".join(
        f'<div style="margin:0 0 6px">&ldquo;{esc(q["text"])}&rdquo; <span style="font-size:12.5px">'
        f'(<a href="{esc(q["url"])}" rel="noopener">{esc(q["source"])}</a>, {esc(day(q["date"]))})</span></div>'
        for q in r["quotes"])
    facts = []
    if r.get("resubmitted_on"):
        facts.append(f'Resubmitted {esc(day(r["resubmitted_on"]))}.')
    if r.get("goal"):
        facts.append(f'Goal date: {esc(r["goal"])}.')
    if r.get("approved_on"):
        facts.append(f'Approved {esc(day(r["approved_on"]))}.')
    if r.get("note"):
        facts.append(esc(r["note"]))
    days = []
    if r["days_resub"] is not None:
        days.append(f'{r["days_resub"]} to resubmission')
    if r["days_appr"] is not None:
        days.append(f'{r["days_appr"]} to approval')
    return (f'<tr data-crl-row="{esc(r["slug"])}"><td class="dt"><b>{esc(r["drug"])}</b><br>{esc(r["company"])} '
            f'(<a href="/ticker/{esc(r["ticker"])}">{esc(r["ticker"])}</a>)<br>'
            f'<span style="font-size:12.5px">{esc(r["application"])}</span></td>'
            f'<td>{esc(day(r["crl_date"]))}<br><span style="font-size:12px">{esc(r["basis"])}</span></td>'
            f'<td>{" ".join(facts)}{"<br>" if facts else ""}{qs}<span style="font-size:12.5px">'
            f'{" &middot; ".join(links)}</span></td>'
            f'<td>{"<br>".join(days) if days else "not both sourced"}</td></tr>')


def main():
    as_of, rows = load()
    n = len(rows)
    counts = {k: sum(1 for r in rows if r["status"] == k) for k, _, _ in STATUS}
    unknown = [r["slug"] for r in rows if r["status"] not in LABEL]
    if unknown:
        raise SystemExit(f"build_crl_after: unknown status on {unknown}")
    asof_h = long_date(as_of)
    first, last = min(r["crl_date"] for r in rows), max(r["crl_date"] for r in rows)

    title = "After the CRL: Where Each 2025-26 FDA CRL Stands Now | pdufa.bio"
    desc = (f"{n} FDA Complete Response Letters from 2025-26: {counts['approved']} approved since, "
            f"{counts['goal_date'] + counts['resubmitted']} resubmitted. Each status quoted from the FDA or the sponsor.")

    B = [f'<h1>After the CRL: <span class="g">where each 2025-26 Complete Response Letter stands now</span></h1>',
         f'<p class="sub">Updated {esc(asof_h)}. Every Complete Response Letter on this site\'s decision pages dated '
         f'{esc(day(first))} through {esc(day(last))} for a company with a US-traded ticker: {n} letters. For each, '
         f'the newest primary source we found, quoted word for word: the FDA\'s own letter, or the sponsor\'s own release '
         f'or filing, never news coverage. Status as of {esc(asof_h)}. Days are counted only where a source states both '
         f'dates. Facts only: no forecast, no probability. <a href="/crl">Every released CRL, by year</a>; '
         f'<a href="/crl/facts">facts from the FDA\'s release</a>; <a href="/decisions/crl">CRL decisions on this site</a>.</p>',
         '<h2>Where the letters stand</h2><table><tr><th>Status</th><th>Letters</th></tr>']
    for k, head, _ in STATUS:
        if counts[k]:
            B.append(f'<tr><td class="dt"><a href="#{k}">{esc(head)}</a></td><td>{counts[k]}</td></tr>')
    B.append(f'<tr><td class="dt"><b>Total</b></td><td><b>{n}</b></td></tr></table>')
    B.append('<p class="sub">An application with two CRLs in 2025-26 has a row for each letter; both rows show where '
             'that application stands now, and the earlier row links the later letter.</p>')

    ap = [r for r in rows if r["status"] == "approved"]
    # 2026-12-28 (red team of PR 1007): a median over only the approvals so far leaves out every application still
    # open, which are the slower cases, so each figure says how many rows it leaves out and what that means.
    n_ap = sum(1 for r in ap if r.get("days_appr") is not None)
    n_rs = sum(1 for r in rows if r.get("days_resub") is not None)
    lines = []
    a_line = stat_line([r["days_appr"] for r in ap], "Days from the CRL to approval")
    if a_line:
        lines.append(a_line + f" These are the {n_ap} approved so far with both dates sourced; the other {n - n_ap} of the {n} have "
                     "not been approved, so this median does not show how long approval usually takes after a CRL.")
    r_line = stat_line([r["days_resub"] for r in rows], "Days from the CRL to resubmission")
    if r_line:
        lines.append(r_line + f" These are the {n_rs} resubmissions with both dates sourced; {n - n_rs} of the {n} have "
                     "no dated resubmission yet, so this median does not show how long resubmission usually takes.")
    if lines:
        B.append('<p class="sub">' + " ".join(esc(x) for x in lines) +
                 ' Counts of past letters on this page only, not a forecast for any application.</p>')

    for k, head, _ in STATUS:
        rs = sorted((r for r in rows if r["status"] == k), key=lambda r: r["crl_date"], reverse=True)
        if not rs:
            continue
        B.append(f'<h2 id="{k}">{esc(head)} ({len(rs)})</h2>'
                 '<table><tr><th>Drug and company</th><th>CRL date</th><th>Where it stands, in the source\'s words</th>'
                 '<th>Days</th></tr>')
        B.extend(row_html(r) for r in rs)
        B.append('</table>')

    B.append('<h2>How this page is made</h2><p class="sub">Rows: every /fda-decision page on this site whose outcome is a '
             'Complete Response Letter, dated 2025-01-01 or later, for a company whose shares trade in the US under a '
             'ticker. CRL date: the date of the FDA\'s letter where the FDA has published it (for a corrected letter, the '
             'action date it states; where the letter is unpublished but a later FDA approval letter names it, that date); '
             'otherwise the date the sponsor announced it, labelled as such. Status: the sponsor\'s newest release or SEC '
             'filing on the application, or the FDA\'s own later letter, read on or before the as-of date; a row says '
             '"no update found" only after the sponsor\'s releases and filings since the CRL were read. Resubmission and '
             'approval dates come from the FDA\'s letters ("We acknowledge receipt of your resubmission dated ...") or '
             'the sponsor\'s own words; an announcement that does not date the resubmission gives no day count. The '
             f'rows behind this page, every quote and its address: <a href="{CSV_PATH}">crl-after.csv</a>.</p>')
    B.append(cite_box("After the CRL: where each 2025-26 Complete Response Letter stands now", CANON, asof_h,
                      'the FDA\'s Complete Response and approval letters, and each sponsor\'s own releases and SEC filings, '
                      'linked on every row', csv_path=CSV_PATH))

    items = [{"@type": "ListItem", "position": i + 1, "name": f'{r["drug"]} ({r["ticker"]}): {LABEL[r["status"]]}',
              "url": f'{BASE}/fda-decision/{r["slug"]}'}
             for i, r in enumerate(sorted(rows, key=lambda r: r["crl_date"], reverse=True))]
    ld_list = {"@context": "https://schema.org", "@type": "ItemList",
               "name": "Where each 2025-26 FDA Complete Response Letter stands now", "numberOfItems": n,
               "itemListElement": items}
    ld_ds = {"@context": "https://schema.org", "@type": "Dataset",
             "name": "After the CRL: status of 2025-26 FDA Complete Response Letters (pdufa.bio)",
             "description": (f"{n} Complete Response Letters from 2025-26 on pdufa.bio's decision pages, each with its "
                             "CRL date and basis, where the application stands now quoted from the FDA or the sponsor "
                             "with the source address, and days to resubmission and approval where both dates are sourced."),
             "url": BASE + CANON, "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
             "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE + "/"},
             "temporalCoverage": f"{first}/{as_of}", "dateModified": as_of,
             "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + CSV_PATH}]}
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>'
                 for x in (ld_ds, ld_list))

    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
           f'<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">'
           f'<link rel="canonical" href="{BASE}{CANON}">'
           f'<meta name="robots" content="index,follow,max-image-preview:large">'
           f'<meta name="theme-color" content="#02060d"><meta property="og:type" content="website">'
           f'<meta property="og:site_name" content="pdufa.bio"><meta property="og:url" content="{BASE}{CANON}">'
           f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">'
           f'<style>{CSS}</style>{ld}</head><body><div class="wrap">{NAV}' + "".join(B) + "</div></body></html>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(doc)

    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    with io.open(CSV_OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for r in sorted(rows, key=lambda r: r["crl_date"], reverse=True):
            q = r["quotes"][-1]
            w.writerow([f'{BASE}/fda-decision/{r["slug"]}', r["ticker"], r["company"], r["drug"], r["application"],
                        r["crl_date"], r["basis"], LABEL[r["status"]], r.get("resubmitted_on") or "",
                        r.get("approved_on") or "", r.get("goal") or "",
                        f'{BASE}/pdufa/{r["pdufa_page"]}' if r.get("pdufa_page") else "",
                        f'{BASE}/fda-decision/{r["later_page"]}' if r.get("later_page") else "",
                        "" if r["days_resub"] is None else r["days_resub"],
                        "" if r["days_appr"] is None else r["days_appr"],
                        q["text"], q["source"], q["date"], q["url"],
                        " | ".join(x["text"] for x in r["quotes"]), " | ".join(x["url"] for x in r["quotes"]), as_of])
    print(f"/crl/after: {n} CRLs ({first} to {last}), status as of {as_of}: " +
          ", ".join(f"{LABEL[k]} {counts[k]}" for k, _, _ in STATUS if counts[k]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
