# -*- coding: utf-8 -*-
"""inject_quotable.py -- the facts other sites quote most, in a form a writer can lift and check.

2027-01-01 (David: "look at the quotes we are getting and buildout around that"). The list of who quotes pdufa.bio and
what (handoff: citations, 2027-01-01) puts goal-date extensions, the FDA's rejection letters, trial success rates and
the readout study behind the early-decision count. Each of those pages gets what it lacked, and nothing it had is
changed:

  /clinical-trial-success-rates   the overall figure as "N of 100", the likelihood of approval by disease area from the
                                  same report, a table as CSV, and a citation that names the report's authors first
  /research/readout-reaction      when its figures were computed, and that they have not been extended since
  /fda-decision/<page>, /crl/letter/<letter>   the letter's main point in one sentence and in the FDA's own words, for
                                  the letters in quotable_letters.json; printed only while the FDA's released text
                                  contains the quote word for word
  /decisions and its year pages   a paragraph that still said 307 records were unverified and the 2025 rows held no
                                  approvals (both true in August 2026, neither now) says what is true of the archive

(/pdufa-date-changes carries its own as-of date and citation from build_date_changes.py.)

Marker-bounded and idempotent. Facts only; not investment advice. tests/test_quotable.py.
    python inject_quotable.py
"""
import csv
import glob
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
from cite_box import long_date  # noqa: E402

B, E = "<!--QUOTABLE:BEGIN-->", "<!--QUOTABLE:END-->"
LETTERS = os.path.join(HERE, "quotable_letters.json")
PDF = "https://download.open.fda.gov/crl/"
BIO = "https://www.bio.org/clinical-development-success-rates-and-contributing-factors-2011-2020"
BIO_PDF = "https://go.bio.org/rs/490-EHZ-999/images/ClinicalDevelopmentSuccessRates2011_2020.pdf"
RATES_CSV = "/clinical-trial-success-rates/success-rates-2011-2020.csv"
# BIO, Informa Pharma Intelligence and QLS Advisors, Clinical Development Success Rates 2011-2020 (February 2021):
# phase transitions from Figure 2 (page 7), likelihood of approval from Phase 1 from Figure 5b (page 11). Read
# 2027-01-01. The last column is the product of the four before it; tests/test_quotable.py checks that, so a
# mistyped figure cannot stand.
AREAS = [
    ("Allergy", 56.4, 28.3, 64.7, 100.0, 10.3), ("Autoimmune", 55.2, 31.4, 65.3, 94.1, 10.7),
    ("Cardiovascular", 50.0, 21.0, 55.2, 82.5, 4.8), ("Endocrine", 43.3, 26.6, 66.2, 86.3, 6.6),
    ("Gastroenterology", 46.7, 34.2, 57.1, 90.9, 8.3), ("Hematology", 69.6, 48.1, 76.8, 93.1, 23.9),
    ("Infectious disease", 57.8, 38.4, 64.0, 92.9, 13.2), ("Metabolic", 61.8, 45.0, 63.6, 87.5, 15.5),
    ("Neurology", 47.7, 26.8, 53.1, 86.7, 5.9), ("Oncology", 48.8, 24.6, 47.7, 92.0, 5.3),
    ("Ophthalmology", 71.6, 35.5, 51.2, 91.1, 11.9), ("Psychiatry", 52.7, 26.8, 56.3, 91.2, 7.3),
    ("Respiratory", 55.9, 21.9, 64.5, 95.6, 7.5), ("Urology", 40.9, 15.0, 69.2, 84.6, 3.6),
]
ALL = ("All areas", 52.0, 28.9, 57.8, 90.6, 7.9)


def esc(s):
    return html.escape(str(s), quote=True)


def put(rel, block, place, tag=""):
    """Write the block between its markers, or at place(text) the first time. One block per tag on a page."""
    p = os.path.join(SITE, *rel.split("/"), "index.html")
    if not os.path.exists(p):
        return 0
    b, e = (B.replace("QUOTABLE", "QUOTABLE" + tag), E.replace("QUOTABLE", "QUOTABLE" + tag))
    t = io.open(p, encoding="utf-8", errors="replace").read()
    blk = b + block + e
    if b in t:
        t2 = re.sub(re.escape(b) + ".*?" + re.escape(e), lambda m: blk, t, flags=re.S)
    else:
        k = place(t)
        if k < 0:
            print(f"::warning::/{rel}: no place found for its quotable block")
            return 0
        t2 = t[:k] + blk + t[k:]
    if t2 != t:
        io.open(p, "w", encoding="utf-8").write(t2)
        return 1
    return 0


def rates():
    top = (f'<p class="sub" data-quotable="of100">Put plainly: of 100 drug programs that entered Phase 1, about {ALL[5]:.0f} went on to '
           f'FDA approval (7.9%), at the rates recorded in 2011 to 2020. That is the whole industry&rsquo;s past average, not odds for any '
           f'one drug.</p>')
    rows = "".join(f'<tr{" style=font-weight:700" if r is ALL else ""}><td>{esc(r[0])}</td><td>{r[5]:.1f}%</td><td>{r[2]:.1f}%</td></tr>'
                   for r in sorted(AREAS, key=lambda r: -r[5]) + [ALL])
    tab = (f'<h2>Approval from Phase 1, by disease area</h2><p class="sub">Hematology programs reached approval most often (23.9%) and '
           f'urology least (3.6%); oncology was 5.3%. All figures are for 2011 to 2020, from Figures 2 and 5b of the '
           f'<a href="{BIO_PDF}" rel="noopener">BIO, Informa and QLS report</a>.</p><table data-quotable="areas"><tr>'
           f'<th style="text-align:left">Disease area</th><th style="text-align:left">Phase 1 to approval</th>'
           f'<th style="text-align:left">Phase 2 to Phase 3</th></tr>{rows}</table>'
           f'<div data-cite style="margin:26px 0 8px;padding:12px 15px;border:1px solid #294d80;border-radius:10px;background:#0b1626;'
           f'font-size:13.5px;line-height:1.6;color:#a7bcd9"><b style="color:#e3ba5e">Citing these figures</b><br>They are not pdufa.bio&rsquo;s '
           f'own. Please name the report first: <span data-cite-line style="color:#f2f6fc">BIO, Informa Pharma Intelligence and QLS Advisors, '
           f'&ldquo;Clinical Development Success Rates and Contributing Factors 2011-2020,&rdquo; February 2021, as tabulated at '
           f'<a href="https://www.pdufa.bio/clinical-trial-success-rates">https://www.pdufa.bio/clinical-trial-success-rates</a></span>. '
           f'The report covers 2011 to 2020, so it is not a current-year rate. All five columns: '
           f'<a href="{RATES_CSV}">success-rates-2011-2020.csv</a>.</div>')
    rel = "clinical-trial-success-rates"
    if not os.path.isdir(os.path.join(SITE, rel)):
        return 0
    with io.open(os.path.join(SITE, *RATES_CSV.strip("/").split("/")), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["disease_area", "phase1_to_phase2_pct", "phase2_to_phase3_pct", "phase3_to_filing_pct",
                    "filing_to_approval_pct", "phase1_to_approval_pct", "period", "source", "source_url"])
        for r in AREAS + [ALL]:
            w.writerow(list(r) + ["2011-2020", "BIO, Informa Pharma Intelligence and QLS Advisors, Clinical Development "
                                  "Success Rates 2011-2020 (February 2021), Figures 2 and 5b", BIO_PDF])
    return (put(rel, top, lambda t: t.find("<h2>Probability a program advances"), "-TOP")
            + put(rel, tab, lambda t: t.find("<h2>Why Phase 2")))


def readouts():
    blk = ('<p class="note" data-quotable="asof"><b>As of July 2026.</b> These figures were computed in July 2026 on the 1,752 readouts '
           'then on file, and have not been extended since. The FDA-decision row in the comparison below is from the same month, '
           'before that study was re-checked in November 2026; its current figures are on <a href="/runup-by-year">the run-up study</a>. '
           'Later results are on <a href="/readouts">the readouts pages</a>.</p>')
    return put("research/readout-reaction", blk, lambda t: t.find("<h2", t.find("<h1")))


def corpus():
    """{file name: letter text with runs of space collapsed} from the newest openFDA release on file."""
    fs = sorted(glob.glob(os.path.join(HERE, "CRL_corpus_openFDA_*.json")))
    if not fs:
        return {}
    raw = json.load(io.open(fs[-1], encoding="utf-8"))
    return {str(r.get("file_name") or ""): re.sub(r"\s+", " ", str(r.get("text") or ""))
            for r in (raw.get("results") if isinstance(raw, dict) else raw)}


def letter_page(f):
    """/crl/letter page for a letter file: CRL_BLA761524_20261113.pdf -> bla-761524-2026-11-13 (an address that exists)."""
    m = re.match(r"CRL_([A-Z]+)(\d+)_(\d{4})(\d\d)(\d\d)", f)
    if not m:
        return ""
    for k in (m.group(1).lower(), m.group(1).lower()[:2]):
        s = f"{k}-{m.group(2)}-{m.group(3)}-{m.group(4)}-{m.group(5)}"
        if os.path.exists(os.path.join(SITE, "crl", "letter", s, "index.html")):
            return s
    return ""


def letters():
    texts, n = corpus(), 0
    for L in json.load(io.open(LETTERS, encoding="utf-8"))["letters"]:
        if L["quote"] not in texts.get(L["file"], ""):
            print(f"::warning::{L['page']}: the FDA's released text no longer contains the quote; nothing printed")
            continue
        m = re.search(r"_(\d{4})(\d\d)(\d\d)", L["file"])
        day = long_date("-".join(m.groups()))
        lp = letter_page(L["file"])

        def blk(more):
            return (f'<div data-quotable="letter" style="background:#0c1d38;border:1px solid #2a496f;border-radius:10px;padding:11px 14px;'
                    f'margin:10px 0 14px;font-size:14px;line-height:1.6"><b style="color:#e3ba5e">The letter&rsquo;s main point</b><br>'
                    f'{esc(L["plain"])}<br><span style="color:#a7bcd9">In the FDA&rsquo;s words: &ldquo;{esc(L["quote"])}&rdquo; '
                    f'(<a href="{PDF}{esc(L["file"])}" rel="noopener">FDA letter of {esc(day)}, PDF</a>{more})</span></div>')
        full = f'; <a href="/crl/letter/{lp}">the letter&rsquo;s full text</a>' if lp else ""
        n += put("fda-decision/" + L["page"], blk(full), lambda t: t.find("<!--CRLSRC:END-->") + len("<!--CRLSRC:END-->")
                 if "<!--CRLSRC:END-->" in t else -1)
        # a quote with the FDA's "reasonably likely to predict" stays off the letter page, whose guard bars forecast
        # words outside the letter's own text (tests/test_crl_letters.py)
        if lp and not L.get("decision_page_only"):
            n += put("crl/letter/" + lp, blk(""), lambda t: (lambda i: t.find("</p>", i) + 4 if i >= 0 else -1)(
                t.find('data-crl-letter="answer"')))
    return n


STALE = re.compile(r"We verify recent and notable decisions first, so the verified subset is selected, not representative: its 2025 slice "
                   r"is .*?Averaging either one would produce a confident number the evidence does not support\.", re.S)
NOW = ("It holds the decisions this site tracked and could source, and a Complete Response Letter gets in only once the company or "
       "the FDA has made it public, so a share worked out from these rows would describe what we recorded, not what the FDA does.")


def archive():
    n = 0
    for p in glob.glob(os.path.join(SITE, "decisions", "**", "index.html"), recursive=True):
        t = io.open(p, encoding="utf-8", errors="replace").read()
        t2 = STALE.sub(lambda m: NOW, t)
        if t2 != t:
            io.open(p, "w", encoding="utf-8").write(t2)
            n += 1
    return n


def main():
    print(f"quotable: success rates {rates()}, readout study {readouts()}, letters {letters()}, archive note {archive()} "
          f"block(s) changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
