# -*- coding: utf-8 -*-
"""build_crl_hub.py -- /crl: the FDA Complete Response Letter corpus, browsable.

Asked in three consecutive audits (09-01, 09-02c, 09-02d): we hold 458 FDA CRLs from
the agency's transparency program and had no page for them. This builds /crl from
CRL_corpus_openFDA_2026-08-29.json: every letter grouped by year, newest first, each
linking FDA's own hosted PDF -- and our decision page where one exists.

Counts, never rates (the corpus README discipline): letters released for pre-2024
applications exist BECAUSE those drugs were later approved (approved-by-construction),
and 2024+ letters are right-censored -- computing an "approval rate after a CRL" from
this corpus would be wrong in both directions, so the page states counts and says why.

Rebuilt daily from the corpus file; refresh the corpus and the page follows.
"""
import collections
import datetime as dt
import html as _html
import io
import json
import os
import re
import sys
from urllib.parse import quote as _urlq

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from capture_crl_corpus import newest_corpus  # noqa: E402  (the newest dated snapshot on disk)
from build_crl_letters import by_repeat_key, repeat_key  # noqa: E402  (2026-11-23: each letter's own page)
from build_feeds import crl_letters as _crl_letters  # noqa: E402
from cite_box import cite_box, long_date  # noqa: E402  (Dec 15 2026: search plan E, a citation line)

TEXT = by_repeat_key(_crl_letters(include_rescinded=True)[0])
CORPUS = newest_corpus() or os.path.join(HERE, "CRL_corpus_openFDA_2026-08-29.json")
BASE = "https://www.pdufa.bio"
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August",
       "September", "October", "November", "December"]


def esc(s):
    return _html.escape(str(s or "").strip())


_CO_SUFFIX = re.compile(r"[,\s]+(?:Inc|Incorporated|LLC|L\.L\.C|Ltd|Limited|Corp|Corporation|Co|GmbH|AG|S\.?A|"
                        r"PLC|plc|B\.?V|N\.?V|A/S|AB|SE|S\.?p\.?A|KK|K\.K|Pty)\.?$")


def newest_crl_desc(rows, n_cr, limit=158):
    """The /crl meta description: the count, by month and year, and the newest released Complete Response Letter."""
    # Month pages run from January 2024 (build_crl_months.START); older letters are filed by year only, so the
    # snippet says "since 2024" rather than "by month" for the whole corpus.
    base = (f"FDA complete response letter database: {n_cr} FDA-released CRLs (openFDA) with PDFs, "
            f"by year and since 2024 by month.")
    new = next((r for r in rows if r.get("cr")), None)     # rows are sorted newest letter first
    tails = []
    if new:
        y, mo, d = (int(x) for x in new["iso"].split("-"))
        when = f"{MON[mo][:3]} {d}, {y}"
        co = new.get("company") or ""
        for _ in range(3):
            co = _CO_SUFFIX.sub("", co).strip(" ,")
        if co and "," not in co and len(co) <= 40:
            tails.append(f" Newest: {co}, letter dated {when}.")
            tails.append(f" Newest: {co}, {when}.")
        tails.append(f" Newest letter dated {when}.")
    for t in tails + [""]:
        if len(base + t) <= limit:
            return base + t
    return (f"FDA complete response letter database: {n_cr} CRLs the FDA has released "
            f"(openFDA), by year, each linking the FDA's PDF.")


def main():
    raw = json.load(io.open(CORPUS, encoding="utf-8"))
    recs = raw if isinstance(raw, list) else raw.get("records") or raw.get("results")
    rows, seen, no_file, dupes = [], set(), 0, 0
    n_records = len(recs)
    n_approved = sum(1 for r in recs if str(r.get("approval_status") or "").strip() == "Approved")
    n_unapproved = sum(1 for r in recs if str(r.get("approval_status") or "").strip() == "Unapproved")
    last_updated = str((raw.get("meta") or {}).get("last_updated") or "") if isinstance(raw, dict) else ""
    for r in recs:
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", str(r.get("letter_date") or ""))
        fn = str(r.get("file_name") or "").strip()
        # Audit 09-20b: the old filter (\w.- only) silently dropped 13 letters whose FDA file
        # names carry spaces or commas ("Pages from 214835Orig1s000_ORIGINAL_APPROVAL_PACKAGE.pdf",
        # "215973,215974Orig1s000OtherActionLtrs.pdf"); all resolve on FDA's server once
        # URL-encoded (HEAD 200, checked 2026-09-20). One record ("Under Review for Release")
        # has no file yet and is counted, not listed.
        if not m or not fn.lower().endswith(".pdf"):
            no_file += 1
            continue
        # 2026-11-22 (CRL red team): keying on (file, date) merged two different applications that share one combined
        # PDF (NDA 215973/215974, NDA 212887/212888) and kept a true repeat filed under a second name (BLA 761215,
        # "Pages from 761215Orig2s000.pdf"). A record repeats another only when its date, application numbers and
        # text are the same; tests/test_crl_hub_counts.py checks the count with the same rule.
        key = (m.group(0), tuple(sorted(str(a).strip() for a in (r.get("application_number") or []))),
               re.sub(r"\s+", " ", str(r.get("text") or "")).strip().lower())
        if key in seen:
            dupes += 1          # the same letter released twice
            continue
        seen.add(key)
        apps = r.get("application_number")
        rows.append({
            "iso": f"{m.group(3)}-{m.group(1)}-{m.group(2)}",
            "year": m.group(3),
            "company": str(r.get("company_name") or "").strip(),
            "app": ", ".join(apps) if isinstance(apps, list) else str(apps or ""),
            "status": str(r.get("approval_status") or "").strip(),
            "cr": str(r.get("letter_type") or "") == "COMPLETE RESPONSE",
            "type": str(r.get("letter_type") or "").strip(),
            "url": "https://download.open.fda.gov/crl/" + _urlq(fn),
            "text_page": TEXT.get(repeat_key(f"{m.group(3)}-{m.group(1)}-{m.group(2)}", apps if isinstance(apps, list)
                                             else [], r.get("text"))) if r.get("letter_type") == "COMPLETE RESPONSE"
            else None,
        })
    rows.sort(key=lambda x: x["iso"], reverse=True)
    by_year = collections.OrderedDict()
    for r in rows:
        by_year.setdefault(r["year"], []).append(r)

    # our decision pages that already cite a specific letter (link_crl_letters cards)
    ours = {}
    import glob
    for p in glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html")):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        mm = re.search(r'href="https://download\.open\.fda\.gov/crl/([\w.\-]+\.pdf)"',
                       doc)
        if mm:
            ours[mm.group(1)] = "/" + os.path.relpath(
                os.path.dirname(p), SITE).replace("\\", "/")

    n = len(rows)
    # 2026-11-22: the release also holds other FDA actions (tentative approvals, a refusal to file, a rescission of a
    # CRL, provisional determinations, and records with no letter type). Only letters openFDA types COMPLETE RESPONSE
    # are counted as CRLs; tests/test_crl_hub_counts.py checks the count.
    n_cr = sum(1 for r in rows if r["cr"])
    n24 = sum(1 for r in rows if r["year"] >= "2024")
    today = dt.date.today()
    # Audit 2026-10-11 section 4b item 6: the grounding query is "fda complete response letter
    # database" (36 citations, 15.79% share); the phrase now sits in the title, the h1 and the first
    # sentence, with the count and the FDA release-policy caveat.
    from title_fit import fit   # 2026-12-07: Bing cuts titles at 70
    title = fit([f"FDA Complete Response Letter Database: {n_cr} Released CRLs | pdufa.bio",
                 f"FDA Complete Response Letter Database: {n_cr} Released CRLs"])
    # 2026-12-16 (OMW item 7, Bing Webmaster, Pages, 3 M to Dec 14): /crl ranked about 7 for month queries such as
    # "fda complete response letter october 2026" (91 impressions, 0 clicks) and drew 12 clicks from 1.4K
    # impressions (0.88%). The snippet now says the letters are filed by month and names the newest released CRL,
    # read from the corpus itself (letter date, company as openFDA spells it, legal suffix dropped).
    # tests/test_crl_hub_snippet.py checks it against the corpus. The fallbacks keep the old first sentence.
    desc = newest_crl_desc(rows, n_cr)
    # by-year split of openFDA's approval_status -- the shape that shows the release policy
    split = collections.OrderedDict()
    for r in sorted(rows, key=lambda x: x["year"], reverse=True):
        d_ = split.setdefault(r["year"], {"Approved": 0, "Unapproved": 0})
        if r["status"] in d_:
            d_[r["status"]] += 1

    qa = [
        ("What is a Complete Response Letter?",
         "A Complete Response Letter (CRL) is the FDA's formal notice that it will not "
         "approve a drug application in its current form. It lists the deficiencies "
         "the sponsor must address; it is not a permanent rejection. Of the "
         f"{n_records} records in the FDA's release, openFDA labels {n_approved} as issued to "
         "applications the FDA has since approved."),
        ("How many FDA Complete Response Letters are published here?",
         f"{n_records} records in the FDA's release (openFDA transparency/crl, last updated "
         f"{last_updated}): {n} distinct letters with a hosted PDF are listed, {dupes} "
         f"record{'s' if dupes != 1 else ''} repeat{'s' if dupes == 1 else ''} another verbatim and "
         f"{no_file} {'is' if no_file == 1 else 'are'} still marked under review for release. "
         f"openFDA types {n_cr} of the listed letters as Complete Response Letters; the rest are other "
         f"actions the release also holds or carry no type. "
         f"{n24} of the listed letters were issued in 2024 or later; the rest go back to 2002."),
        ("How many CRLs are later approved?",
         f"This corpus cannot say. openFDA labels {n_approved} of the {n_records} released "
         f"records as belonging to applications the FDA has since approved and {n_unapproved} "
         f"as not approved, but the split follows the FDA's release policy, not the odds: the "
         f"agency released archived letters only for applications it had approved, then every "
         f"letter from 2024 on. Nearly every letter dated 2023 or earlier is on an approved "
         f"application and nearly every letter from 2025 on is not. Counts are stated here; a "
         f"rate from this data would measure what the FDA chose to publish."),
    ]
    faq_ld = ('<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "FAQPage", "url": f"{BASE}/crl",
         "mainEntity": [{"@type": "Question", "name": q,
                         "acceptedAnswer": {"@type": "Answer", "text": ans}}
                        for q, ans in qa]}, separators=(",", ":")) + "</script>")

    CSS = ("*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;"
           "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,"
           "Arial,sans-serif;line-height:1.55}a{color:#6fb6ff;text-decoration:none}"
           "a:hover{text-decoration:underline}.wrap{max-width:900px;margin:0 auto;"
           "padding:22px 18px 60px}.top{display:flex;align-items:center;"
           "justify-content:space-between;border-bottom:1px solid #1a3358;"
           "padding-bottom:12px}.brand{font-size:19px;font-weight:800}"
           ".brand b{color:#e3ba5e}.nav a{color:#a7bcd9;font-size:13px;margin-left:14px}"
           "h1{font-size:27px;line-height:1.18;margin:10px 0 6px}h1 .g{color:#e3ba5e}"
           "h2{font-size:18px;color:#e3ba5e;margin:26px 0 8px}"
           ".sub{color:#a7bcd9;font-size:15px;margin:6px 0 14px;max-width:76ch}"
           "table{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:6px}"
           "th{text-align:left;color:#e3ba5e;font-size:11.5px;text-transform:uppercase;"
           "letter-spacing:.4px;padding:7px 6px;border-bottom:1px solid #294d80}"
           "td{padding:7px 6px;border-bottom:1px solid #14263f;color:#a7bcd9;"
           "vertical-align:top}td.dt{color:#f2f6fc;white-space:nowrap}"
           # 2026-11-27 phone pass: at 375-500px the six-column letter table scrolled sideways and hid the
           # sections each letter addresses (the column a reader came for) off the right edge. On phones each
           # letter is now a small card: date and decision link on top, company, application and the letter's
           # links, then its sections. Empty cells (no sections read, no decision page) are left out there.
           # tests/test_crl_hub_phone_rows.py checks every row carries the cell classes this needs.
           "@media(max-width:640px){table.crlt,table.crlt tbody{display:block}"
           "table.crlt tr:first-child{display:none}"
           "table.crlt tr{display:grid;grid-template-columns:minmax(0,1fr) auto;"
           "grid-template-areas:'dt ds' 'co co' 'ap lk' 'sc sc';gap:3px 12px;padding:11px 0;"
           "border-bottom:1px solid #14263f}"
           "table.crlt td{display:block;border:0;padding:0}"
           "table.crlt td.dt{grid-area:dt}table.crlt td.ds{grid-area:ds;text-align:right}"
           "table.crlt td.co{grid-area:co;color:#f2f6fc;font-size:14.5px}"
           "table.crlt td.ap{grid-area:ap}table.crlt td.lk{grid-area:lk;text-align:right}"
           "table.crlt td.sc{grid-area:sc}table.crlt td.sc:before{content:'Sections: ';color:#94a9c9}"
           "table.crlt td.nos,table.crlt td.noour{display:none}}"
           "footer{border-top:1px solid #1a3358;margin-top:34px;padding-top:16px;"
           "font-size:11.5px;color:#94a9c9;line-height:1.6}")

    NAV = ('<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a>'
           '<div class="nav"><!--NAVC:BEGIN--><!--NAVC:END--></div></div>')

    body = [f'<div style="font-size:12px;color:#94a9c9;margin:16px 0 4px">'
            f'<a href="/" style="color:#94a9c9">Home</a> &rsaquo; '
            f'<a href="/decisions" style="color:#94a9c9">Decisions</a> &rsaquo; '
            f'CRL letters</div>'
            f'<h1>FDA complete response letter database: <span class="g">{n_cr} released '
            f'CRLs</span></h1>'
            f'<div class="sub">This is a database of the letters the FDA '
            f'has released under its CRL transparency program, published through openFDA; the FDA '
            f'releases letters selectively, so the set is not every CRL ever issued. This page lists every '
            f'released letter with a hosted file ({n} distinct letters from {n_records} '
            f'records), newest first, each linking the original PDF on FDA&#x27;s servers. openFDA types '
            f'{n_cr} of them as complete response letters; the other {n - n_cr} are other actions the '
            f'release also holds (tentative approvals, a refusal to file, a letter rescinding two earlier '
            f'CRLs, provisional determinations) or carry no type; they are listed and marked in the '
            f'Letter column but not counted as CRLs. '
            f'{n24} listed letters are from 2024 or later; the archive reaches back to 2002. '
            f'Where a letter matches a decision this site tracked, the decision page '
            f'(with the run-up chart and outcome) is linked beside it. This page '
            f'states counts, never approval rates; the section below explains why a rate '
            f'from this data would mislead.</div>'
            f'<h2>What the FDA has released, and what it does and does not show</h2>'
            f'<div class="sub" style="max-width:82ch">A complete response letter is the FDA&#x27;s '
            f'formal notice, at the end of a review cycle, that it will not approve an application '
            f'in its current form. The letter lists the deficiencies. It is not a permanent '
            f'rejection: the sponsor can resubmit, and the same application is often approved on '
            f'a later cycle.<br><br>'
            f'<b style="color:#f2f6fc">{n_records} records</b> in the FDA&#x27;s release '
            f'(<a href="https://api.fda.gov/transparency/crl.json?count=approval_status" '
            f'rel="noopener">openFDA transparency/crl</a>, last updated {esc(last_updated)}). '
            f'openFDA labels <b style="color:#f2f6fc">{n_approved}</b> of them as letters to '
            f'applications the FDA has since approved and <b style="color:#f2f6fc">'
            f'{n_unapproved}</b> as letters to applications not approved as of the release. '
            f'The FDA described its first batch (July 10, 2025) as decision letters '
            f'&ldquo;associated with since-approved applications&rdquo;; later batches added '
            f'letters for applications still unapproved.<br><br>'
            f'<b style="color:#e3ba5e">Read the split by year before drawing anything from it.</b> '
            f'Nearly every letter dated 2023 or earlier is on a since-approved application, and '
            f'nearly every letter from 2025 on is not. That is the shape of a release policy '
            f'(archived letters for approved applications first, then everything from 2024 '
            f'onward), not the shape of the odds. The corpus shows that an application which '
            f'receives a CRL can be approved later, {n_approved} times over; it cannot say how '
            f'often that happens, and this site does not compute a rate from it.</div>'
            + '<table style="max-width:520px"><tr><th>Letter year</th><th>Since approved</th>'
              '<th>Not approved</th><th>Total</th></tr>'
            + "".join(f'<tr><td class="dt">{yr}</td><td>{v["Approved"]}</td><td>{v["Unapproved"]}</td>'
                      f'<td>{v["Approved"] + v["Unapproved"]}</td></tr>' for yr, v in split.items())
            + f'<tr><td class="dt">All</td><td>{sum(v["Approved"] for v in split.values())}</td>'
              f'<td>{sum(v["Unapproved"] for v in split.values())}</td><td>{n}</td></tr></table>'
            + f'<div style="font-size:12px;color:#94a9c9;margin:6px 0 10px">Counts of listed letters by '
              f'openFDA&#x27;s approval_status field; the {no_file} record without a hosted file and '
              f'the {dupes} duplicate record{"s" if dupes != 1 else ""} are not in the table.</div>']

    # the release as a series (capture_crl_corpus.py): one row per capture that changed the set
    try:
        ser = json.load(io.open(os.path.join(HERE, "_crl_capture_series.json"), encoding="utf-8")).get("rows") or []
    except Exception:
        ser = []
    seen_tot, series_rows = None, []
    for r_ in ser:
        if (r_.get("total"), r_.get("approved"), r_.get("unapproved")) != seen_tot:
            series_rows.append(r_); seen_tot = (r_.get("total"), r_.get("approved"), r_.get("unapproved"))
    last_check = ser[-1]["checked"] if ser else ""
    if series_rows:
        body.append('<h2>The release over time</h2>'
                    '<div class="sub">The FDA adds letters to the release in batches. Each row is a '
                    'dated capture of openFDA transparency/crl on which the record set differed from '
                    f'the previous capture; last checked {esc(last_check)}.</div>'
                    '<table style="max-width:560px"><tr><th>Captured</th><th>Records</th>'
                    '<th>Since approved</th><th>Not approved</th><th>Added since prior</th></tr>')
        prev = None
        for r_ in series_rows:
            delta = "" if prev is None else f"+{int(r_['total']) - int(prev)}"
            body.append(f'<tr><td class="dt">{esc(r_["checked"])}</td><td>{r_["total"]}</td>'
                        f'<td>{r_.get("approved") if r_.get("approved") is not None else "&mdash;"}</td>'
                        f'<td>{r_.get("unapproved") if r_.get("unapproved") is not None else "&mdash;"}</td>'
                        f'<td>{delta}</td></tr>')
            prev = r_["total"]
        body.append('</table>')

    # audit 2026-10-03 item 4.5: each letter's deficiency sections, its own headings read from the PDF
    try:
        sys.path.insert(0, HERE)
        from extract_crl_headings import substantive_sections, OUT as _HP
        _hc = json.load(io.open(_HP, encoding="utf-8")) if os.path.exists(_HP) else {}
    except Exception:
        substantive_sections, _hc = None, {}
    from urllib.parse import unquote as _uq

    def _secs(url):
        if not substantive_sections:
            return []
        v = substantive_sections(_uq(url.rsplit("/", 1)[1]), _hc)
        return v if v else (["no text layer (scanned PDF)"] if v is None and _uq(url.rsplit("/", 1)[1]) in _hc else [])

    for yr, yrows in by_year.items():
        body.append(f'<h2>{yr} &middot; {len(yrows)} letter'
                    f'{"s" if len(yrows) != 1 else ""}</h2>'
                    '<table class="crlt"><tr><th>Date</th><th>Company</th><th>Application</th>'
                    '<th>Letter</th><th>Sections addressed (from the PDF)</th><th>On this site</th></tr>')
        for r in yrows:
            d = dt.date.fromisoformat(r["iso"])
            our = ours.get(r["url"].rsplit("/", 1)[1])
            secs = esc("; ".join(_secs(r["url"])))
            body.append(
                f'<tr><td class="dt">{MON[d.month][:3]} {d.day}, {d.year}</td>'
                f'<td class="co">{esc(r["company"][:44])}</td><td class="ap">{esc(r["app"][:28])}</td>'
                f'<td class="lk"><a href="{esc(r["url"])}" rel="noopener">'
                + ("letter (PDF)" if r["cr"] else (f'{esc("rescission of earlier CRLs" if "RESCIND" in r["type"].upper() else r["type"].lower())}, not a CRL (PDF)' if r["type"]
                                                    else "no letter type given (PDF)")) + '</a>'
                + (f' &middot; <a href="/crl/letter/{r["text_page"]}">its text</a>' if r.get("text_page") else '')
                + '</td>'
                f'<td class="sc{"" if secs else " nos"}" style="font-size:12.5px">{secs or "&middot;"}</td>'
                f'<td class="ds{"" if our else " noour"}">' + (f'<a href="{our}">decision page</a>' if our else "&mdash;")
                + '</td></tr>')
        body.append("</table>")

    body.append('<h2>Questions</h2>')
    for q, ans in qa:
        body.append(f'<p><b style="color:#f2f6fc">{esc(q)}</b><br>'
                    f'<span style="color:#a7bcd9">{esc(ans)}</span></p>')
    body.append(cite_box("FDA Complete Response Letter database", "/crl",
                         f"{long_date(last_updated)} (openFDA release)" if last_updated else "the latest openFDA release",
                         '<a href="https://open.fda.gov/apis/transparency/completeresponseletters/" rel="noopener">'
                         'openFDA Complete Response Letters (transparency/crl)</a>, with each letter\'s PDF from the FDA',
                         csv_path="/crl/data/crl-letters.csv"))
    body.append('<p><a href="/crl/facts">Facts from the released letters</a> (sections cited, repeat CRLs, days to '
                'approval) &middot; <a href="/crl/companies">every CRL, by company</a> &middot; '
                '<a href="/crl/offices">which FDA office signed each CRL</a> &middot; '
                '<a href="/crl/phrases">what the letters say, term by term</a> &middot; '
                '<a href="/crl/review-clock">days from receipt to each CRL, by the letters\' own dates</a> &middot; '
                '<a href="/crl/after">where each 2025-26 CRL stands now</a> &middot; '
                '<a href="/crl/capricor-deramiocel">Capricor\'s two deramiocel CRLs</a> &middot; '
                '<a href="/feed">follow new letters by feed</a></p>')
    body.append('<p><a href="/decisions/crl">CRL decisions tracked by this site</a> '
                '&middot; <a href="/decisions">the full decisions archive</a> &middot; '
                '<a href="/learn/what-is-a-pdufa-date">what a PDUFA date is</a></p>')

    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width,initial-scale=1,'
           f'viewport-fit=cover"><title>{esc(title)}</title>'
           f'<meta name="description" content="{esc(desc)}">'
           f'<link rel="canonical" href="{BASE}/crl">'
           f'<meta name="robots" content="index,follow,max-image-preview:large">'
           f'<meta name="theme-color" content="#02060d">'
           f'<meta property="og:type" content="website">'
           f'<meta property="og:site_name" content="pdufa.bio">'
           f'<meta property="og:url" content="{BASE}/crl">'
           f'<meta property="og:title" content="{esc(title)}">'
           f'<meta property="og:description" content="{esc(desc)}">{faq_ld}'
           f'<style>{CSS}</style></head><body><div class="wrap">{NAV}'
           + "".join(body) + "</div></body></html>")

    out = os.path.join(SITE, "crl", "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    io.open(out, "w", encoding="utf-8").write(doc)
    print(f"/crl: {n_records} records -> {n} listed letters ({dupes} duplicate, {no_file} without a file) "
          f"across {len(by_year)} years; approved {n_approved} / unapproved {n_unapproved}; "
          f"{len(ours)} letter(s) cross-linked to our decision pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
