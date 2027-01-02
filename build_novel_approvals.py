# -*- coding: utf-8 -*-
"""build_novel_approvals.py -- /fda-approvals/novel: every novel drug CDER approved since 2009, one table per year.

2027-01-02 (David: "find more PDUFAs we might have missed ... find source for everything and continue to build out our
moat"). Reads novel_approvals_since_2009.json (2009-2025, read from FDA lists and each date checked against a second FDA
record; 2026 as read on January 2, 2027) and _fda_novel_approvals.json, the site's own copy of the FDA's current list
(sync_novel_approvals.py), so the running year stays current. Writes:

  pdufa_site_src/fda-approvals/novel/index.html
  pdufa_site_src/fda-approvals/novel/fda-novel-drug-approvals-since-2009.csv
and one marked line on /fda-approval-rate (<!--NOVELALL:B--> ... <!--NOVELALL:E-->).

Rules:
  * A row is one drug on the FDA's count, on the day the FDA approved it. CDER only: vaccines, cell and gene therapies
    and blood products are approved by CBER and are not in this count, and the page says so.
  * The use is printed only where the FDA's own list gives it in full (2021 on).
  * A cache that isn't numbered 1..N never replaces good rows.
  * Facts only; not investment advice.

    python build_novel_approvals.py [--site DIR]
Guard: tests/test_novel_approvals_since_2009.py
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
DATA = os.path.join(HERE, "novel_approvals_since_2009.json")
CACHE = os.path.join(HERE, "_fda_novel_approvals.json")
MONTHS = os.path.join(HERE, "_fda_approvals_months.json")
PATH = "/fda-approvals/novel"
CSVNAME = "fda-novel-drug-approvals-since-2009.csv"
OVERVIEW = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="
LIST = "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-"
HISTORY = "https://www.fda.gov/about-fda/histories-product-regulation/summary-nda-approvals-receipts-1938-present"
RAPS = "https://www.raps.org/resource/fda-approvals-strong-in-2013-but-far-from-highs-o.html"
# Drugs@FDA's page came back empty for these two: they link the FDA's own approval notice
NOTICE = {"BLA 761158": "https://www.fda.gov/drugs/drug-approvals-and-databases/fda-granted-accelerated-approval-belantamab-mafodotin-blmf-multiple-myeloma",
          "NDA 214383": "https://www.fda.gov/drugs/resources-information-approved-drugs/withdrawn-fda-grants-"
                        "accelerated-approval-melphalan-flufenamide-relapsed-or-refractory-multiple"}
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
COLUMNS = ["approval_date", "year", "brand", "active_ingredient", "application", "application_type", "fda_approved_use",
           "note", "fda_record", "fda_list", "license"]
MB, ME = "<!--NOVELALL:B-->", "<!--NOVELALL:E-->"
CSS = ('<style id="novcss">.nov td{vertical-align:top}.nov .m{color:#a7bcd9;font-size:13px}.nov .dt{white-space:nowrap}'
       '.nov tr:target td{background:#0d1f3a}</style>')


def current():
    """rows of the FDA's current list as the site last read it, or None when the copy doesn't hold together."""
    try:
        d = json.load(io.open(CACHE, encoding="utf-8"))
        rows, year = d["rows"], int(d["year"])
        if sorted(int(r["n"]) for r in rows) != list(range(1, len(rows) + 1)):
            return None
        if any(dt.date.fromisoformat(r["date"]).year != year for r in rows):
            return None
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return year, rows, d["read_at"], d["source"]


def app_of(brand, ingredient, date):
    """the application number, from the site's copy of Drugs@FDA, for a drug the FDA's list added since."""
    try:
        caches = json.load(io.open(MONTHS, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    w = lambda s: (re.findall(r"[a-z0-9]+", (s or "").lower()) or [""])[0]
    hits = sorted({i["app"] for i in (caches.get(date[:7]) or {}).get("items") or []
                   if str(i.get("sub") or "").startswith("ORIG") and i.get("date") == date
                   and (w(i.get("brand")) == w(brand) or w(i.get("generic")) == w(ingredient))})
    m = re.match(r"(NDA|BLA)(\d+)$", hits[0]) if hits else None
    return f"{m.group(1)} {m.group(2).zfill(6)}" if m else ""


def load(path=DATA):
    rows = json.load(io.open(path, encoding="utf-8"))["rows"]
    cur = current()
    if cur:
        year, lst, read, src = cur
        held = {r["brand"].lower(): r for r in rows if r["year"] == year}
        if year >= 2026 and len(lst) >= len(held):
            new = []
            for r in lst:
                h = held.get(r["brand"].lower())
                if h:
                    h = {**h, "n": int(r["n"]), "checked": read}
                    if not h["note"]:
                        h.update(date=r["date"], use=r["use"])
                else:
                    h = {"year": year, "n": int(r["n"]), "brand": r["brand"], "ingredient": r["ingredient"],
                         "date": r["date"], "application": app_of(r["brand"], r["ingredient"], r["date"]),
                         "use": r["use"], "listed_in": src, "checked": read, "note": ""}
                new.append(h)
            rows = [r for r in rows if r["year"] != year] + new
    for r in rows:   # the FDA's lists use long dashes now and then; the site prints hyphens
        for k in ("brand", "ingredient", "use"):
            r[k] = re.sub(r"\s*\u2014\s*", ", ", r[k]).replace("\u2013", "-")
    return sorted(rows, key=lambda r: (r["date"], r["n"]))


def day(s, full=True):
    d = dt.date.fromisoformat(s)
    return f"{MON[d.month] if full else MON[d.month][:3]} {d.day}, {d.year}"


def record(r):
    if r["application"] in NOTICE:
        return NOTICE[r["application"]]
    return OVERVIEW + r["application"][4:] if r["application"] else LIST + str(r["year"])


def counts(rows):
    return collections.Counter(r["year"] for r in rows)


def running(rows):
    """(year, read date) when the last year on file was still read before it could be complete, else None."""
    y = max(r["year"] for r in rows)
    read = max(r["checked"] for r in rows if r["year"] == y)
    return (y, read) if read < f"{y + 1}-01-15" else None


def lede(rows):
    c, run = counts(rows), running(rows)
    last = [r for r in rows if r["year"] == max(c)][-1]
    done = {y: n for y, n in c.items() if not (run and y == run[0])}
    top = max(done.values())
    s = (f"The FDA's drug center approved {len(rows)} novel drugs from January 2009 through {day(last['date'])}. "
         f"{' and '.join(str(y) for y, n in sorted(done.items()) if n == top)} had the most of any finished year, {top}, "
         f"and {' and '.join(str(y) for y, n in sorted(done.items()) if n == min(done.values()))} the fewest, "
         f"{min(done.values())}.")
    if run:
        s += (f" Its list for {run[0]} showed {c[run[0]]} when this site last read it on {day(run[1])}"
              f"{', more than any year before it here' if c[run[0]] > top else ''}.")
    return s


def row(r, site):
    slug = re.sub(r"[^a-z0-9]+", "-", r["brand"].lower()).strip("-")
    name = f'<b>{esc(r["brand"])}</b>'
    if os.path.isfile(os.path.join(site, "drug", slug, "index.html")):
        name = f'<a href="/drug/{slug}">{name}</a>'
    use = f'<br><span class="m">{esc(r["use"])}</span>' if r["use"] else ""
    note = f'<br><span class="m">{esc(r["note"])}</span>' if r["note"] else ""
    lab = r["application"] or "FDA list"
    return (f'<tr id="n{r["year"]}-{r["n"]}" data-nov="{r["date"]}"><td class="dt">{day(r["date"], False)}</td>'
            f'<td>{name}{use}{note}</td><td>{esc(r["ingredient"])}</td>'
            f'<td class="dt"><a href="{esc(record(r))}" rel="noopener nofollow">{esc(lab)}</a></td></tr>')


def body(rows, site):
    c, run = counts(rows), running(rows)
    years = sorted(c, reverse=True)
    kind = collections.Counter((r["year"], r["application"][:3]) for r in rows)
    B = [CSS, '<h1>Every novel drug the FDA has approved since 2009</h1>', f'<p class="sub" data-nov="lede">{esc(lede(rows))}</p>',
         '<p class="sub">In most cases a novel drug is one whose active ingredient the FDA had not approved before. This '
         'is the count the FDA\'s Center for Drug Evaluation and Research (CDER) publishes each year. Vaccines, cell and gene '
         'therapies and blood products go through another center (CBER) and are not in it.</p>',
         f'<p class="sub"><a href="{PATH}/{CSVNAME}">Download the whole list (CSV)</a></p>',
         '<h2>Novel drug approvals by year</h2>',
         '<table><tr><th>Year</th><th>Novel drugs</th><th>Drugs (NDA)</th><th>Biologics (BLA)</th></tr>']
    for y in years:
        tail = f' <span class="m">so far, read {day(run[1], False)}</span>' if run and run[0] == y else ""
        B.append(f'<tr data-novy="{y}"><td><a href="#y{y}">{y}</a></td><td>{c[y]}{tail}</td><td>{kind[y, "NDA"]}</td>'
                 f'<td>{kind[y, "BLA"]}</td></tr>')
    B.append('</table>')
    for y in years:
        B.append(f'<h2 id="y{y}">{y}: {c[y]} novel drugs</h2><table class="nov"><tr><th>Approved</th><th>Drug</th>'
                 f'<th>Active ingredient</th><th>FDA record</th></tr>')
        B += [row(r, site) for r in reversed([r for r in rows if r["year"] == y])]
        B.append('</table>')
    B += ['<h2>Where the list comes from</h2>',
          '<p class="sub">For 2015 on, the drugs are the ones on the FDA\'s own yearly lists of novel approvals. For 2009 to '
          '2014 they are the approvals that the Drugs@FDA monthly reports mark as new molecular entities, and new '
          'biologics. Every approval date from 2009 to 2025 was then checked against a second FDA record: the Orange '
          'Book, the approval letter, the application\'s Drugs@FDA page or the FDA\'s approval notice.</p>',
          f'<p class="sub">Each year\'s total from 2009 to 2022 matches the FDA\'s <a href="{HISTORY}" rel="noopener '
          f'nofollow">historical table</a> except 2013. That table shows 29 for 2013; the drug center\'s own summary of '
          f'2013, <a href="{RAPS}" rel="noopener nofollow">as reported at the time</a>, counted the 27 listed here.</p>',
          '<p class="sub">The date is the day the FDA approved the application. For a drug that also needs a controlled '
          'substance schedule, such as Briviact, Epidiolex or Quviviq, the Orange Book shows a later day, after the '
          'Drug Enforcement Administration acted. The approved use is the FDA\'s wording and is shown from 2021 on, where '
          'the FDA\'s list gives it in full. Some of these drugs were later withdrawn; the list says what was approved, '
          'not what is sold today.</p>',
          '<p class="sub">Related: <a href="/fda-approvals">every FDA approval by month</a>, '
          '<a href="/fda-approval-rate">the FDA approval rate</a> and <a href="/decisions">FDA decisions with their '
          'goal dates</a>. Spot a mistake? See <a href="/corrections">corrections</a>.</p>',
          '<p class="sub">Facts only; not investment advice.</p>',
          '<script type="application/ld+json">' + json.dumps({
              "@context": "https://schema.org", "@type": "Dataset", "name": "FDA novel drug approvals since 2009",
              "description": lede(rows), "url": BASE + PATH, "isAccessibleForFree": True,
              "license": "https://creativecommons.org/licenses/by/4.0/",
              "creator": {"@type": "Organization", "name": "pdufa.bio", "url": BASE},
              "dateModified": max(r["checked"] for r in rows), "temporalCoverage": f"2009-01-01/{rows[-1]['date']}",
              "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv",
                               "contentUrl": f"{BASE}{PATH}/{CSVNAME}"}}, ensure_ascii=False) + '</script>']
    return B


def write(path, text, newline=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=SITE)
    a = ap.parse_args(argv)
    rows = load()
    c, last = counts(rows), max(r["year"] for r in rows)
    title = f"FDA Novel Drug Approvals by Year, 2009 to {last}: Full List | pdufa.bio"
    desc = (f"All {len(rows)} novel drugs the FDA approved from 2009 to {last}, by year: brand, ingredient, approval date "
            f"and FDA record for each. {last}: {c[last]}.")
    root = os.path.join(a.site, *PATH.strip("/").split("/"))
    write(os.path.join(root, "index.html"), page(title, desc, PATH, body(rows, a.site)))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(COLUMNS)
    for r in rows:
        w.writerow([r["date"], r["year"], r["brand"], r["ingredient"], r["application"], r["application"][:3], r["use"],
                    r["note"], record(r), r["listed_in"], "CC BY 4.0 https://pdufa.bio"])
    write(os.path.join(root, CSVNAME), buf.getvalue(), newline="")
    rate = os.path.join(a.site, "fda-approval-rate", "index.html")
    if os.path.isfile(rate):
        doc = io.open(rate, encoding="utf-8", newline="").read()
        new = re.sub(re.escape(MB) + r".*?" + re.escape(ME), "", doc, flags=re.S)
        h = "<h2>CDER novel drug approvals by year</h2>"
        if h in new:
            new = new.replace(h, h + f'{MB}<p>Every one of them by name, back to 2009: <a href="{PATH}">novel drug '
                                     f'approvals by year</a>.</p>{ME}', 1)
            if new != doc:
                write(rate, new, newline="")
        else:
            print("::warning::/fda-approval-rate has no novel approvals heading; the link was not written")
    print(f"{PATH}: {len(rows)} novel drugs; " + ", ".join(f"{y}: {n}" for y, n in sorted(c.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
