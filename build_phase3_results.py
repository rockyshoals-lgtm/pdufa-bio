# -*- coding: utf-8 -*-
"""build_phase3_results.py -- /research/phase-3-results-2025: Phase 3 primary results announced in 2025.

2027-01-02 (David: "find more readouts we might have missed ... find source for everything and continue to build out
our moat"). Reads phase3_results_2025.json, read by hand from company releases and SEC filings and read a second time
by a reader who had not seen the first reading, and writes:

  pdufa_site_src/research/phase-3-results-2025/index.html
  pdufa_site_src/research/phase-3-results-2025/phase-3-results-2025.csv
and the card on /research (one marked block, <!--P3R:B--> ... <!--P3R:E-->).

Rules:
  * One row per trial, on the day its primary result was first public, as the release prints it. Where only a later
    document was found, the row says "by" that document's day.
  * Outcome is what the source says of the primary endpoint. "Mixed" means primary endpoints, doses or groups split.
  * Phase 3 and Phase 2/3 trials only. A trial with no formal test of its primary endpoint is not listed.
  * The counts describe this list. They do not measure how often trials succeed, and the page says so.
  * Facts only; not investment advice.

    python build_phase3_results.py [--site DIR] [--data FILE]
Guard: tests/test_phase3_results.py
"""
import argparse
import collections
import csv
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_crl_companies import BASE, page  # noqa: E402
from build_crl_facts import esc  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
DATA = os.path.join(HERE, "phase3_results_2025.json")
YEAR = 2025
PATH = f"/research/phase-3-results-{YEAR}"
CSVNAME = f"phase-3-results-{YEAR}.csv"
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
ORDER = ["met", "not met", "mixed", "stopped for futility", "stopped for efficacy"]
WORD = {"met": "Met", "not met": "Not met", "mixed": "Mixed", "stopped for futility": "Stopped for futility",
        "stopped for efficacy": "Stopped early for efficacy"}
COLOR = {"met": "#5fd39a", "stopped for efficacy": "#5fd39a", "mixed": "#e3ba5e", "not met": "#ff9a9a",
         "stopped for futility": "#ff9a9a"}
COLUMNS = ["id", "date", "date_is", "ticker", "partner_tickers", "company", "drug", "trial", "nct", "phase",
           "indication", "outcome", "primary_endpoint", "result", "note", "source_url", "source_label", "checked"]
MB, ME = "<!--P3R:B-->", "<!--P3R:E-->"
CSS = ('<style id="p3rcss">.p3 td{vertical-align:top}.p3 .m{color:#a7bcd9;font-size:13px}'
       '.p3 b.o{white-space:nowrap}.p3 tr:target td{background:#0d1f3a}</style>')


def load(path=DATA):
    return sorted(json.load(io.open(path, encoding="utf-8"))["results"], key=lambda d: (d["date"], d["ticker"], d["id"]))


def short(s):
    d = dt.date.fromisoformat(s)
    return f"{MON[d.month][:3]} {d.day}, {d.year}"


def when(d):
    return ("by " if d["date_is"] == "by" else "") + short(d["date"])


def company(d, site):
    name = f'{esc(d["company"])} ({esc(d["ticker"])})'
    hub = os.path.isfile(os.path.join(site, "ticker", d["ticker"], "index.html"))
    return f'<a href="/ticker/{esc(d["ticker"])}">{name}</a>' if hub else name


def row(d, site):
    nct = (f' &middot; <a href="https://clinicaltrials.gov/study/{esc(d["nct"])}" rel="noopener nofollow">{esc(d["nct"])}</a>'
           if d["nct"] else "")
    part = f'<br><span class="m">Partner: {esc(", ".join(d["partners"]))}</span>' if d["partners"] else ""
    note = f' <span class="m">{esc(d["note"])}</span>' if d["note"] else ""
    return (f'<tr id="{esc(d["id"])}" data-p3="{esc(d["outcome"])}"><td class="dt">{esc(when(d))}</td>'
            f'<td>{company(d, site)}{part}</td>'
            f'<td><b>{esc(d["drug"])}</b><br>{esc(d["indication"])}<br><span class="m">{esc(d["trial"])}, '
            f'Phase {esc(d["phase"])}{nct}</span></td>'
            f'<td><b class="o" style="color:{COLOR[d["outcome"]]}">{WORD[d["outcome"]]}</b></td>'
            f'<td>{esc(d["result"])}{note}<br><span class="m">Primary endpoint: {esc(d["endpoint"])}. '
            f'<a href="{esc(d["source"])}" rel="noopener nofollow">{esc(d["source_label"])}</a></span></td></tr>')


def counts(rows):
    c = collections.Counter(d["outcome"] for d in rows)
    return [(k, c[k]) for k in ORDER if c[k]]


def lede(rows):
    c = dict(counts(rows))
    return (f'This list holds {len(rows)} Phase 3 and Phase 2/3 trials whose primary result was announced in {YEAR} by '
            f'{len({d["ticker"] for d in rows})} publicly traded companies. The primary endpoint was met in {c["met"]}, '
            f'not met in {c["not met"]} and split in {c["mixed"]}; {c["stopped for futility"]} trials were stopped for '
            f'futility and {c["stopped for efficacy"]} were stopped early for efficacy. Every row '
            f'links to the company release or SEC filing it was read from.')


def body(rows, site):
    by = collections.defaultdict(list)
    for d in rows:
        by[int(d["date"][5:7])].append(d)
    B = [CSS, f'<h1>Phase 3 trial results announced in {YEAR}</h1>', f'<p class="sub" data-p3r="lede">{lede(rows)}</p>',
         f'<p class="sub">Jump to: ' + " &middot; ".join(f'<a href="#{MON[m].lower()}">{MON[m]}</a>' for m in sorted(by))
         + f' &middot; <a href="{PATH}/{CSVNAME}">download the list (CSV)</a></p>',
         '<table><tr><th>Month</th><th>Results</th><th>Met</th><th>Not met</th><th>Mixed</th><th>Stopped</th></tr>']
    for m in sorted(by):
        c = collections.Counter(d["outcome"] for d in by[m])
        B.append(f'<tr data-p3r="month"><td><a href="#{MON[m].lower()}">{MON[m]}</a></td><td>{len(by[m])}</td>'
                 f'<td>{c["met"]}</td><td>{c["not met"]}</td><td>{c["mixed"]}</td>'
                 f'<td>{c["stopped for futility"] + c["stopped for efficacy"]}</td></tr>')
    B.append('</table>')
    for m in sorted(by):
        B.append(f'<h2 id="{MON[m].lower()}">{MON[m]} {YEAR}</h2><table class="p3"><tr><th>Announced</th><th>Company</th>'
                 f'<th>Drug and trial</th><th>Primary endpoint</th><th>Result and source</th></tr>')
        B += [row(d, site) for d in by[m]]
        B.append('</table>')
    checked = max(d["checked"] for d in rows)
    B += ['<h2>How to read this list</h2>',
          '<p class="sub">One row is one trial, on the day its primary result was first public, as the release prints '
          'it. "By" a day means the result was found in a report of that day and may have been public earlier. The '
          'company is the one that runs the trial or, where a partner ran it, the one that reported it. Results first '
          'seen in 2024, later follow-up data, subgroup data and trials without a formal test of the primary endpoint '
          'are not listed.</p>',
          '<p class="sub">"Mixed" means that one primary endpoint, dose or patient group met and another did not. Where a '
          'trial has two primary endpoints and only one had been read, the row says so. An endpoint that was met does not '
          'mean that the FDA approved the drug.</p>',
          f'<p class="sub">The list was built by hand and is not complete, so the counts describe this list and do '
          f'not measure how often trials succeed. Each source was read twice, the second time without sight of the first reading. Checked '
          f'{esc(short(checked))}. Spot a mistake or a missing trial? See <a href="/corrections">corrections</a>. Related: '
          f'<a href="/readouts">readouts ahead</a>, <a href="/decisions/2025">FDA decisions of 2025</a> and '
          f'<a href="/clinical-trial-success-rates">how often trials move from one phase to the next</a>.</p>',
          '<p class="sub">Facts only; not investment advice.</p>',
          '<script type="application/ld+json">' + json.dumps({
              "@context": "https://schema.org", "@type": "Dataset", "name": f"Phase 3 trial results announced in {YEAR}",
              "description": re.sub(r"<[^>]+>", "", lede(rows)), "url": BASE + PATH, "isAccessibleForFree": True,
              "license": "https://creativecommons.org/licenses/by/4.0/",
              "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE}, "dateModified": checked,
              "temporalCoverage": f"{YEAR}-01-01/{YEAR}-12-31",
              "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv",
                               "contentUrl": f"{BASE}{PATH}/{CSVNAME}"}}, ensure_ascii=False) + '</script>']
    return B


def write(path, text, newline=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(text)


def card(rows):
    c = dict(counts(rows))
    return (f'{MB}<a class="row" href="{PATH}"><div class="t">Phase 3 trial results of {YEAR}</div><div class="d">'
            f'{len(rows)} trials whose primary result was announced in {YEAR}: {c["met"]} met the primary endpoint and '
            f'{c["not met"]} did not, each with its company release or SEC filing.</div></a>{ME}')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--data", default=DATA)
    a = ap.parse_args(argv)
    rows = load(a.data)
    c = dict(counts(rows))
    title = f"Phase 3 Trial Results {YEAR}: {len(rows)} Trials, Met or Missed | pdufa.bio"
    desc = (f"{len(rows)} Phase 3 trials that reported in {YEAR}: {c['met']} met the primary endpoint, {c['not met']} did "
            f"not. Drug, company, date, result and source for each.")
    root = os.path.join(a.site, *PATH.strip("/").split("/"))
    write(os.path.join(root, "index.html"), page(title, desc, PATH, body(rows, a.site)))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(COLUMNS)
    for d in rows:
        w.writerow([d["id"], d["date"], d["date_is"], d["ticker"], " ".join(d["partners"]), d["company"], d["drug"],
                    d["trial"], d["nct"], d["phase"], d["indication"], d["outcome"], d["endpoint"], d["result"],
                    d["note"], d["source"], d["source_label"], d["checked"]])
    write(os.path.join(root, CSVNAME), buf.getvalue(), newline="")
    hub = os.path.join(a.site, "research", "index.html")
    if os.path.isfile(hub):
        doc = io.open(hub, encoding="utf-8", newline="").read()
        new = re.sub(re.escape(MB) + r".*?" + re.escape(ME), "", doc, flags=re.S)
        i = new.find("<div class='grid'>")
        if i >= 0:
            i += len("<div class='grid'>")
            new = new[:i] + card(rows) + new[i:]
            if new != doc:
                write(hub, new, newline="")
        else:
            print("::warning::/research has no card grid; the Phase 3 results card was not written")
    print(f"{PATH}: {len(rows)} trials; " + ", ".join(f"{n} {k}" for k, n in counts(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
