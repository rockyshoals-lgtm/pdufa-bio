# -*- coding: utf-8 -*-
"""build_fda_approvals_months.py -- /fda-approvals/{year}/{month}: every FDA drug approval of the month, one sentence each.

Audit 2026-11-11 order 4(b): "FDA approvals {month} {year}" is search demand we already see, and Drugs@FDA lists every
approval. Each month page is built from openFDA's drugsfda endpoint (the Drugs@FDA data): original applications
(NDA/BLA, submission type ORIG) and efficacy supplements (class EFFICACY) with status AP and an action date in the
month. One sentence per approval: brand (generic), sponsor, application, type, the FDA's action day, and the action
letter when Drugs@FDA posts one. Counts are what openFDA returns for the month (openFDA trails Drugs@FDA by about a
week, and the page says so). Generics (ANDA) are out of scope and said to be. Facts only, not investment advice.

Months: January 2025 through the current Eastern month. The two most recent months are re-fetched every run; older
months come from _fda_approvals_months.json once fetched.

    python build_fda_approvals_months.py [--refetch-all] [--dry-run]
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
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

CACHE = os.path.join(HERE, "_fda_approvals_months.json")
BASE = "https://www.pdufa.bio"
MON = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
       "december"]
SKIP_CAP = 25000
LABEL_BACKFILL_PER_RUN = 4   # extra months a run re-read to pick up the label fields (2026-11-27)
RECHECK_PER_RUN = 3   # older months cached before completeness was recorded, re-read a few a run
UA = {"User-Agent": "pdufa.bio-research-script/1.0"}
esc = lambda s: html.escape(str(s or ""), quote=True)


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"results": []}
            time.sleep(2 + 3 * i)
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * i)
    return None


def products(prods):
    """Distinct (dosage form, route, strength) of the products Drugs@FDA lists as marketed on the application, in the
    FDA's own words, at most eight. Discontinued products are left out."""
    out = []
    for p in prods:
        if "discontinued" in str(p.get("marketing_status", "")).lower():
            continue
        st = "; ".join(f'{i.get("strength", "")}'.strip() for i in p.get("active_ingredients") or [] if i.get("strength"))
        row = {"form": str(p.get("dosage_form") or "").strip(), "route": str(p.get("route") or "").strip(), "strength": st}
        if (row["form"] or row["route"]) and row not in out:
            out.append(row)
    return out[:8]


# 2026-12-28 (red team of PR 1006): openFDA can list a submission as AP when the FDA's own letter is a TENTATIVE
# approval (NDA218328: openFDA "AP" Dec 18, 2026; its letter 218328Orig1s000TAltr.pdf is headed "TENTATIVE APPROVAL",
# says "It is tentatively approved under 21 CFR 314.105(a)", e-signed 08/17/2026). A tentatively approved drug can't be
# marketed until a final approval letter, so it is not an approval. Any record whose letter file is a TA letter is
# taken out of the approvals list and counts and shown in a separate note. tests/test_fda_approvals_month_names.py guards it.
TA_LETTER = re.compile(r"TAltr\.pdf$", re.I)


def is_tentative(x):
    return bool(TA_LETTER.search(str(x.get("letter") or "")))


# Names for records where openFDA gives no brand and no generic, read from the FDA's own letter for that record.
LETTER_NAMES = {
    "NDA218328": ("Sehippy", "vortioxetine"),   # 218328Orig1s000TAltr.pdf: "SEHIPPY (vortioxetine) tablets"
    "BLA761495": ("", "pembrolizumab and berahyaluronidase alfa-pmph"),   # 761495Orig1s000ltr.pdf, e-signed 10/15/2025
}
# The day the FDA e-signed a tentative-approval letter, as printed on it.
TA_SIGNED = {"NDA218328": "August 17, 2026"}


def split_tentative(entry):
    """Move TA-letter records out of a month's items into entry["tentative"]; returns True if anything moved."""
    its = entry.get("items") or []
    ta = [x for x in its if is_tentative(x)]
    if not ta:
        return False
    entry["items"] = [x for x in its if not is_tentative(x)]
    have = {(x["app"], x["sub"]) for x in entry.get("tentative") or []}
    entry["tentative"] = (entry.get("tentative") or []) + [x for x in ta if (x["app"], x["sub"]) not in have]
    return True


def fetch_month(y, m):
    lo = f"{y}{m:02d}01"
    hi = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).strftime("%Y%m%d")
    q = f"submissions.submission_status_date:[{lo}+TO+{hi}]+AND+submissions.submission_status:AP"
    out, skip = [], 0
    while True:
        j = get(f"https://api.fda.gov/drug/drugsfda.json?search={q}&limit=100&skip={skip}")
        if j is None:
            return None
        res = j.get("results") or []
        for a in res:
            appno = a.get("application_number", "")
            if appno.startswith("ANDA"):
                continue
            of = a.get("openfda") or {}
            prods = a.get("products") or []
            brand = (of.get("brand_name") or [p.get("brand_name") for p in prods if p.get("brand_name")] or [""])[0]
            generic = (of.get("generic_name") or [", ".join(i.get("name", "") for i in (prods[0].get("active_ingredients")
                                                                                      or []))] if prods else [""])[0]
            for s in a.get("submissions") or []:
                d = str(s.get("submission_status_date") or "")
                if s.get("submission_status") != "AP" or not (lo <= d <= hi):
                    continue
                orig = s.get("submission_type") == "ORIG"
                if not orig and s.get("submission_class_code") != "EFFICACY":
                    continue
                letter = next((x.get("url") for x in s.get("application_docs") or []
                               if "letter" in str(x.get("type", "")).lower()), "")
                # 2026-11-27 (label facts): the label the FDA approved with this submission, its review priority and
                # the products Drugs@FDA lists on the application, for the "Drugs@FDA record" block on each
                # /fda-decision page (link_fda_label_record.py). Copied from the FDA's own record, never inferred.
                # only a PDF in the label folder: openFDA files some labels under appletter/ with no file type
                label = next((x.get("url") for x in s.get("application_docs") or []
                              if str(x.get("type", "")).lower() == "label"
                              and re.search(r"/drugsatfda_docs/label/\d{4}/[^\s]+\.pdf$", str(x.get("url") or ""), re.I)), "")
                out.append({"app": appno, "brand": str(brand).title() if str(brand).isupper() else brand,
                            "generic": str(generic).lower(), "sponsor": str(a.get("sponsor_name") or "").title(),
                            "kind": "new application" if orig else "efficacy supplement",
                            "sub": f"{s.get('submission_type')}-{s.get('submission_number')}",
                            "class": s.get("submission_class_code_description") or "",
                            "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}", "letter": letter, "label": label,
                            "priority": str(s.get("review_priority") or ""), "products": products(prods)})
        skip += len(res)
        total = ((j.get("meta") or {}).get("results") or {}).get("total", 0)
        # 2026-11-23 red team: the query matches every application with any submission in the month (ANDAs too),
        # so the old 1,000-result stop could cut a month short with no sign. Read to openFDA's total (its skip
        # ceiling is 25,000) and say whether every result was read.
        if not res or skip >= total or skip >= SKIP_CAP:
            break
        time.sleep(0.3)
    out.sort(key=lambda x: (x["date"], x["brand"]))
    return out, total, skip >= total


def crumbs(items):
    return ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u}
                                for i, (n, u) in enumerate(items)]}) + "</script>")


def sentence(x):
    """One approval as one list item. 2026-12-28 (OMW audit): openFDA gives some records no brand and no generic name
    (NDA218328, Dec 18, 2026; BLA761495, Oct 15, 2025), and the sentence printed "the FDA approved , Seasons ...". Such a
    record is now named by its application and submission, and the sentence says openFDA gives no product name, so no
    blank and no invented name is printed. tests/test_fda_approvals_month_names.py guards it."""
    d = dt.date.fromisoformat(x["date"])
    brand, generic = str(x.get("brand") or "").strip(), str(x.get("generic") or "").strip()
    if not (brand or generic) and x.get("app") in LETTER_NAMES:
        brand, generic = LETTER_NAMES[x["app"]]
    name = brand or generic
    who = esc(name) + (f" ({esc(generic)})" if brand and generic and generic.lower() != brand.lower() else "")
    lt = f' <a href="{esc(x["letter"])}" rel="noopener">FDA letter</a>.' if x["letter"] else ""
    new = x["kind"] == "new application"
    what = "approved" if new else "approved an efficacy supplement for"
    cls = (" (" + esc(x["class"]) + ")") if x["class"] and new else ""
    if not name:
        return (f'<li><b>{d.strftime("%b")} {d.day}:</b> the FDA {what} {esc(x["app"])} {esc(x["sub"])}, '
                f'{esc(x["sponsor"])}{cls}; openFDA gives no product name for this record.{lt}</li>')
    return (f'<li><b>{d.strftime("%b")} {d.day}:</b> the FDA {what} {who}, {esc(x["sponsor"])}, '
            f'{esc(x["app"])} {esc(x["sub"])}{cls}.{lt}</li>')


def tentative_note(tentative):
    """Records openFDA lists as approved whose FDA letter is a tentative approval: shown, never counted."""
    if not tentative:
        return ""
    lis = []
    for x in tentative:
        brand, generic = str(x.get("brand") or "").strip(), str(x.get("generic") or "").strip()
        if not (brand or generic) and x.get("app") in LETTER_NAMES:
            brand, generic = LETTER_NAMES[x["app"]]
        nm = esc(brand) + (f" ({esc(generic)})" if brand and generic else esc(generic) if not brand else "")
        d = dt.date.fromisoformat(x["date"])
        lt = f' <a href="{esc(x["letter"])}" rel="noopener">FDA letter</a>.' if x.get("letter") else ""
        lis.append(f'<li>{esc(x["app"])} {esc(x["sub"])}' + (f", {nm}" if nm else "") + f', {esc(x["sponsor"])}: openFDA '
                   f'lists it as approved on {d.strftime("%b")} {d.day}, {d.year}, but the FDA\'s letter for it is a '
                   f'tentative approval' + (f' signed {esc(TA_SIGNED[x["app"]])}' if x.get("app") in TA_SIGNED else "") + f', so the drug can\'t be marketed until the FDA issues a final approval.{lt}</li>')
    return ('<h2>Tentative approvals (not counted above)</h2><ul style="line-height:1.75">' + "".join(lis) + "</ul>")


def by_day(y, m, cache, tracked):
    """The month day by day, newest first (approval_days.py owns the list): a dated heading and one sentence per FDA
    action day, for searches like "FDA approvals December 18, 2026". Empty string when nothing is dated in the month."""
    import approval_days as A
    lo, hi = f"{y}-{m:02d}-01", f"{y}-{m:02d}-31"
    ds = A.days(lo, hi, cache=cache, tracked=tracked)
    if not ds:
        return "", ""
    name = f"{MON[m - 1].capitalize()} {y}"
    body = (f'<h2>{name} FDA approvals by date</h2>'
            + "".join(f'<h3 id="d{iso}" style="font-size:15px;margin:14px 0 2px">FDA approvals on {A.long_day(iso)}</h3>'
                      f'<p style="margin:0 0 8px">{A.sentence(iso, its, lead=False)}</p>' for iso, its in ds.items())
            + A.announced_html(A.announced_only(lo, hi))
            + f'<p class="sub" style="font-size:13px">{esc(A.NOTE)}</p>')
    last = next(iter(ds))
    return body, f"The latest FDA action day listed is {A.long_day(last)}."


def page(y, m, items, fetched, prev_, next_, tpl, tentative=(), daily=("", "")):
    name = f"{MON[m - 1].capitalize()} {y}"
    url = f"{BASE}/fda-approvals/{y}/{MON[m - 1]}"
    n_new = sum(1 for x in items if x["kind"] == "new application")
    n_eff = len(items) - n_new
    first = (f"The FDA approved {n_new} new drug or biologic application{'s' if n_new != 1 else ''} and {n_eff} efficacy "
             f"supplement{'s' if n_eff != 1 else ''} (new uses for approved drugs) in {name}, per Drugs@FDA as read on "
             f"{fetched}.")
    if not items:
        # 2026-12-30 (year-end audit): a new month read on its first day said "The FDA approved 0 ... in January 2027".
        # red team (2026-12-30): name the copy that was read; Drugs@FDA itself may already list the month's first approvals
        first = (f"openFDA's copy of Drugs@FDA lists no approvals dated {name} yet, as read on {fetched}. It trails Drugs@FDA "
                 f"by about a week, so a month's first approvals appear here some days after the FDA acts.")
    elif daily[1]:
        first += " " + daily[1]
    title = f"FDA Approvals {name}: {n_new} New Applications, {n_eff} New Uses | pdufa.bio"
    desc = (f"FDA approvals in {name}, day by day: {n_new} new applications and {n_eff} efficacy supplements, each with "
            f"its FDA action day and letter. From Drugs@FDA.")[:158]
    sent = sentence
    news = [x for x in items if x["kind"] == "new application"]
    effs = [x for x in items if x["kind"] != "new application"]
    nav = " &middot; ".join(z for z in (
        f'<a href="/fda-approvals/{prev_[0]}/{MON[prev_[1] - 1]}">&larr; {MON[prev_[1] - 1].capitalize()} {prev_[0]}</a>' if prev_ else "",
        f'<a href="/fda-approvals/{next_[0]}/{MON[next_[1] - 1]}">{MON[next_[1] - 1].capitalize()} {next_[0]} &rarr;</a>' if next_ else "",
        f'<a href="/fda-approvals/{y}">all of {y} in one page</a>',
        '<a href="/fda-approvals">all months</a>', '<a href="/fda-this-month">PDUFA decisions this month</a>',
        f'<a href="/decisions/{y}">decisions we tracked in {y}</a>' if os.path.exists(os.path.join(SITE, "decisions", str(y))) else "") if z)
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "url": url, "mainEntity": [
        {"@type": "Question", "name": f"How many drugs did the FDA approve in {name}?",
         "acceptedAnswer": {"@type": "Answer", "text": first}}]}
    body = (f'<h1>FDA approvals, {name}</h1><!--APLEDE:BEGIN--><p class="sub" style="color:#cfe0f5">{esc(first)}</p><!--APLEDE:END-->'
            + daily[0] +
            f'<h2>New drug and biologic applications &middot; {n_new}</h2>'
            + (f'<ul style="line-height:1.75">{"".join(sent(x) for x in news)}</ul>' if news else '<p class="sub">None in Drugs@FDA yet.</p>')
            + f'<h2>New uses for approved drugs (efficacy supplements) &middot; {n_eff}</h2>'
            + (f'<ul style="line-height:1.75">{"".join(sent(x) for x in effs)}</ul>' if effs else '<p class="sub">None in Drugs@FDA yet.</p>')
            + tentative_note(tentative)
            + f'<p class="sub" style="font-size:13px">Source: openFDA drugsfda (the Drugs@FDA data), read {fetched}. openFDA '
              f'trails Drugs@FDA by about a week, so the latest days of a month can be missing until the next read. Generic '
              f'approvals (ANDAs), labeling-only and manufacturing supplements are not listed. {nav}</p>')
    head = tpl[:tpl.index("<h1")]
    head = re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", head, count=1, flags=re.S)
    for pat in (r'(<meta name="description" content=")[^"]*(")', r'(<meta property="og:description" content=")[^"]*(")'):
        head = re.sub(pat, lambda mm: mm.group(1) + esc(desc) + mm.group(2), head)
    for pat in (r'(<link rel="canonical" href=")[^"]*(")', r'(<meta property="og:url" content=")[^"]*(")'):
        head = re.sub(pat, lambda mm: mm.group(1) + url + mm.group(2), head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda mm: mm.group(1) + esc(title.split(" | ")[0]) + mm.group(2), head)
    # red team 2026-11-23: the methodology template's twitter title and visible breadcrumb were left in
    head = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda mm: mm.group(1) + esc(title) + mm.group(2), head)
    head = re.sub(r'<div class="bc">.*?</div>', f'<div class="bc"><a href="/">Home</a> › <a href="/fda-approvals">FDA '
                  f'approvals</a> › {esc(name)}</div>', head, count=1, flags=re.S)
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", head, flags=re.S)
    head = re.sub(r"<!--DMOD:BEGIN-->.*?<!--DMOD:END-->", "", head, flags=re.S)
    head = head.replace("</head>", f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>' + crumbs([("Home", "/"), ("FDA approvals by month", "/fda-approvals"), (name, f"/fda-approvals/{y}/{MON[m - 1]}")]) + "</head>", 1)
    foot = tpl[tpl.index("<footer"):] if "<footer" in tpl else "</div></body></html>"
    foot = re.sub(r"<!--(SITELINKS|RELATED):BEGIN-->.*?<!--\1:END-->", "", foot, flags=re.S)
    return head + body + foot, len(items), n_new, n_eff


def is_type1(x):
    """Drugs@FDA's Type 1 (new molecular entity) only: "Type 10 - New Indication..." must not count (red team 2026-12-24,
    three Type 10 records had pushed 2025 from 47 to 50)."""
    return re.match(r"Type 1\b", str(x.get("class") or "").strip()) is not None


# The FDA's own CDER list of novel drug approvals, read by hand from its page (it has no feed). Drugs@FDA's Type 1 code
# counts applications, so a drug approved under two applications counts twice there and once on the FDA's list.
FDA_NOVEL = {
    2025: {"n": 46, "read": "2026-12-22", "through": "2025-12-30",
           "url": "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2025"},
    2026: {"n": 61, "read": "2026-12-25", "through": "2026-12-18",
           "url": "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"},
}


def novel_note(yr, t1, done, pd_):
    """One sentence beside the Type 1 count: the FDA's own novel-drug count for the year, and why the two differ."""
    f = FDA_NOVEL.get(yr)
    if not f:
        return "", ""
    key = lambda x: (x.get("brand") or x.get("generic") or x.get("app") or "").strip().lower()
    by = collections.Counter(key(x) for x in t1)
    drugs = len(by)
    twice = sorted({(x.get("brand") or x.get("generic") or "").strip() for x in t1 if by[key(x)] > 1})
    thr = pd_(dt.date.fromisoformat(f["through"]))
    rd = pd_(dt.date.fromisoformat(f["read"]))
    # 2026-12-30 (year-end audit): "done" alone dropped "through" on January 1, so a list read on December 25 would
    # have read as the year's final count. A list read before the year ended keeps its "through" date.
    final = done and f["read"][:4] > str(yr)
    lead = (f"The FDA's own Novel Drug Approvals for {yr} page lists {f['n']} novel drugs" +
            ("" if final else f" through {thr}") + f", as read on {rd}")
    why = []
    if twice:
        why.append(f"Drugs@FDA counts applications, and {' and '.join(twice)} "
                   f"{'was' if len(twice) == 1 else 'were'} approved under two, so its {len(t1)} Type 1 applications are "
                   f"{drugs} drugs")
    if f["n"] > drugs:
        k = f["n"] - drugs
        why.append(f"{k} drug{'s' if k > 1 else ''} on the FDA's list {'is' if k == 1 else 'are'} not yet in the "
                   f"openFDA read of Drugs@FDA")
    elif f["n"] < drugs:
        why.append("the FDA's list and Drugs@FDA's type code are kept separately")
    txt = lead + ("; " + "; ".join(why) if why else "") + "."
    return txt, f["url"]


def year_page(yr, month_caches, td, tpl):
    """/fda-approvals/<year>: the year's count in its first sentence, by month and by application type."""
    items = [x for _, v in month_caches for x in (v.get("items") or [])]
    new = [x for x in items if x["kind"] == "new application"]
    n_new, n_eff = len(new), len(items) - len(new)
    t1 = [x for x in new if is_type1(x)]
    n_bla = sum(1 for x in new if str(x.get("app") or "").startswith("BLA"))
    last = max((x["date"] for x in items), default="")
    fetched = max((v.get("fetched") or "" for _, v in month_caches), default="")
    lastd = dt.date.fromisoformat(last) if last else None
    pd_ = lambda d: f"{MON[d.month - 1].capitalize()} {d.day}, {d.year}"
    done = yr < td.year
    # 2026-12-30 (year-end audit): openFDA trails Drugs@FDA by about a week, so a year is stated whole ("in 2026") only
    # once its months were read in the second week of the next year; until then the count keeps its "through" date.
    read_whole = done and fetched[:10] >= f"{yr + 1}-01-08"
    span = (f"in {yr}" if read_whole else
            f"in {yr} through {MON[lastd.month - 1].capitalize()} {lastd.day}, the latest action day in Drugs@FDA as read "
            f"on {pd_(dt.date.fromisoformat(fetched))}" if lastd and fetched else f"so far in {yr}")
    # red team 2026-12-24: "145 new drug applications" reads against the FDA's own novel-approvals list, which counts
    # something else. The first sentence says what the 145 are; the second gives the Type 1 count beside it.
    first = (f"Drugs@FDA lists {n_new} original NDA and BLA approvals {span}: every original application except generics, "
             f"including new formulations, dosage forms and biosimilars, so this is not a count of new drugs. "
             f"Drugs@FDA types {len(t1)} of them as Type 1 new molecular entities ({n_bla} of the {n_new} are BLAs), "
             f"and it lists {n_eff} efficacy supplements that added uses to drugs already approved.")
    novel, novel_url = novel_note(yr, t1, done, pd_)
    title = f"FDA Approvals {yr}: {n_new} Original NDAs and BLAs, {n_eff} New Uses | pdufa.bio"
    desc = (f"FDA approvals in {yr} by month from Drugs@FDA: {n_new} original NDAs and BLAs ({len(t1)} typed new molecular "
            f"entities) and {n_eff} efficacy supplements.")[:160]
    url = f"{BASE}/fda-approvals/{yr}"
    rows = []
    for m, v in month_caches:
        its = v.get("items") or []
        nn = sum(1 for x in its if x["kind"] == "new application")
        n1 = sum(1 for x in its if x["kind"] == "new application" and is_type1(x))
        rows.append(f'<tr><td><a href="/fda-approvals/{yr}/{MON[m - 1]}">{MON[m - 1].capitalize()}</a></td><td>{nn}</td>'
                    f'<td>{n1}</td><td>{len(its) - nn}</td></tr>')
    import collections as _c
    types = _c.Counter(re.sub(r"^Type (\d+) - ", r"Type \1: ", str(x.get("class") or "").strip()) or
                       ("Original BLA (no type given)" if str(x.get("app") or "").startswith("BLA") else "No type given")
                       for x in new)
    trows = "".join(f"<tr><td>{esc(k)}</td><td>{v}</td></tr>" for k, v in types.most_common())
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "url": url, "mainEntity": [
        {"@type": "Question", "name": f"How many FDA approvals were there in {yr}?",
         "acceptedAnswer": {"@type": "Answer", "text": first}},
        {"@type": "Question", "name": f"How many new molecular entities did the FDA approve in {yr}?",
         "acceptedAnswer": {"@type": "Answer", "text":
             f"Drugs@FDA types {len(t1)} of the {n_new} original applications approved {span} as Type 1 new molecular "
             f"entities. That is Drugs@FDA's own submission type; it is not the FDA's published list of novel approvals, "
             f"which is counted separately." + ((" " + novel) if novel else "")}}]}
    body = (f'<h1>FDA approvals, {yr}</h1><!--APLEDE:BEGIN--><p class="sub" style="color:#cfe0f5">{esc(first)}</p>'
            f'<!--APLEDE:END-->'
            + (f'<p class="sub">{esc(novel)} <a href="{novel_url}" rel="noopener">FDA: Novel Drug Approvals for {yr}</a></p>'
               if novel else '') +
            f'<h2>By month</h2><table><tr><th>Month</th><th>New applications</th><th>Type 1 new molecular entity</th>'
            f'<th>Efficacy supplements</th></tr>{"".join(rows)}</table>'
            f'<h2>Original applications by Drugs@FDA type</h2><table><tr><th>Type</th><th>Applications</th></tr>{trows}</table>'
            f'<p class="sub" style="font-size:13px">Source: openFDA drugsfda (the Drugs@FDA data). openFDA trails Drugs@FDA by '
            f'about a week, so the latest days can be missing until the next read. Generic approvals (ANDAs), labeling-only '
            f'and manufacturing supplements are not counted. Each month page lists every approval with its sponsor, FDA '
            f'action day and letter. <a href="/fda-approvals">All months</a> &middot; '
            f'<a href="/fda-approvals/types">original approvals by NDA type</a></p>')
    head = tpl[:tpl.index("<h1")]
    head = re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", head, count=1, flags=re.S)
    for pat in (r'(<meta name="description" content=")[^"]*(")', r'(<meta property="og:description" content=")[^"]*(")'):
        head = re.sub(pat, lambda mm: mm.group(1) + esc(desc) + mm.group(2), head)
    for pat in (r'(<link rel="canonical" href=")[^"]*(")', r'(<meta property="og:url" content=")[^"]*(")'):
        head = re.sub(pat, lambda mm: mm.group(1) + url + mm.group(2), head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda mm: mm.group(1) + esc(title.split(" | ")[0]) + mm.group(2), head)
    head = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda mm: mm.group(1) + esc(title) + mm.group(2), head)
    head = re.sub(r'<div class="bc">.*?</div>', f'<div class="bc"><a href="/">Home</a> › <a href="/fda-approvals">FDA '
                  f'approvals</a> › {yr}</div>', head, count=1, flags=re.S)
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", head, flags=re.S)
    head = re.sub(r"<!--DMOD:BEGIN-->.*?<!--DMOD:END-->", "", head, flags=re.S)
    head = head.replace("</head>", f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>'
                        + crumbs([("Home", "/"), ("FDA approvals by month", "/fda-approvals"), (str(yr), f"/fda-approvals/{yr}")])
                        + "</head>", 1)
    foot = tpl[tpl.index("<footer"):] if "<footer" in tpl else "</div></body></html>"
    foot = re.sub(r"<!--(SITELINKS|RELATED):BEGIN-->.*?<!--\1:END-->", "", foot, flags=re.S)
    return head + body + foot


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--refetch-all", action="store_true")
    ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    td = eastern_today()
    cache = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    months, y, m = [], 2025, 1
    while (y, m) <= (td.year, td.month):
        months.append((y, m)); m += 1
        if m == 13:
            y, m = y + 1, 1
    recheck = 0
    for (y, m) in months:
        k = f"{y}-{m:02d}"
        unchecked = k in cache and "complete" not in cache[k]
        # 2026-11-27: months cached before the label fields existed are re-read a few a run until all carry them.
        old_fields = k in cache and any("label" not in x for x in cache[k].get("items") or [])
        if a.refetch_all or k not in cache or (y, m) >= months[-2] or cache[k].get("complete") is False or (
                (unchecked or old_fields) and recheck < RECHECK_PER_RUN + LABEL_BACKFILL_PER_RUN):
            recheck += unchecked or old_fields
            got = fetch_month(y, m)
            if got is None:
                print(f"  {k}: openFDA unreachable; keeping cached copy ({len((cache.get(k) or {}).get('items', []))} items)")
                continue
            items, total, complete = got
            if not complete:
                print(f"::warning::{k}: openFDA returned more results ({total:,}) than were read; month marked incomplete")
            cache[k] = {"fetched": td.isoformat(), "items": items, "openfda_total": total, "complete": complete}
            time.sleep(0.3)
    for _v in cache.values():   # 2026-12-28: tentative approvals never count as approvals (see is_tentative)
        if isinstance(_v, dict):
            split_tentative(_v)
    if not a.dry_run:
        # 2026-12-20: letter and label addresses are written so they open (a space becomes %20, see fda_url.py)
        from fda_url import clean as _clean_url
        for _v in cache.values():
            for _x in (_v.get("items") or []) if isinstance(_v, dict) else []:
                for _k in ("letter", "label"):
                    if _x.get(_k):
                        _x[_k] = _clean_url(_x[_k])
        io.open(CACHE, "w", encoding="utf-8").write(json.dumps(cache, indent=0, ensure_ascii=False))
    tpl = io.open(os.path.join(SITE, "methodology", "index.html"), encoding="utf-8").read()
    from approval_days import tracked_days
    tracked = tracked_days(td)
    rows = []
    # 2026-12-30 (year-end audit): a month openFDA could not be read for on its first run has no page; its neighbours
    # linked it anyway (a dead /fda-approvals/2027/january link from December on a blind January 1 run would block the
    # rebuild). Prev / next link the nearest month that has a page.
    built = [ym for ym in months if f"{ym[0]}-{ym[1]:02d}" in cache]
    for i, (y, m) in enumerate(built):
        k = f"{y}-{m:02d}"
        doc, n, nn, ne = page(y, m, cache[k]["items"], cache[k]["fetched"], built[i - 1] if i else None,
                              built[i + 1] if i + 1 < len(built) else None, tpl, cache[k].get("tentative") or [],
                              by_day(y, m, {k: cache[k]}, tracked))
        rows.append((y, m, nn, ne))
        if not a.dry_run:
            p = os.path.join(SITE, "fda-approvals", str(y), MON[m - 1], "index.html")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            io.open(p, "w", encoding="utf-8").write(doc)
    # 2026-12-24 (SEO thread): one page per year. /fda-approvals/2026 was linked nowhere and did not exist (Search Console:
    # "unknown to Google"), and "how many FDA approvals were there in 2026" had no page that answered it in a sentence:
    # the hub's count sat beside 2025's months. Counts only, exactly what Drugs@FDA types each approval as.
    for yr in sorted({y for y, m in months}):
        ym = [(y, m) for (y, m) in months if y == yr and f"{y}-{m:02d}" in cache]
        if ym and not a.dry_run:
            doc = year_page(yr, [(m, cache[f"{yr}-{m:02d}"]) for (_, m) in ym], td, tpl)
            p = os.path.join(SITE, "fda-approvals", str(yr), "index.html")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            io.open(p, "w", encoding="utf-8").write(doc)
    # hub
    lis = "".join(f'<li><a href="/fda-approvals/{y}/{MON[m - 1]}">{MON[m - 1].capitalize()} {y}</a>: {nn} new application'
                  f'{"s" if nn != 1 else ""}, {ne} efficacy supplement{"s" if ne != 1 else ""}</li>' for y, m, nn, ne in reversed(rows))
    tot_n = sum(r[2] for r in rows if r[0] == td.year)
    # 2026-12-30 (year-end audit): from January 1 until Drugs@FDA lists the new year's first approval (openFDA trails
    # it by about a week) this read "0 new drug and biologic applications approved so far in 2027". The lede then
    # gives the year just ended, as Drugs@FDA lists it so far, and says the new year has none listed yet.
    prev_n = sum(r[2] for r in rows if r[0] == td.year - 1)
    if tot_n or not prev_n:
        hub_count = f"{tot_n} new drug and biologic applications approved so far in {td.year}"
        meta_count = f"{tot_n} new drug and biologic applications so far in {td.year}"
    else:
        hub_count = (f"{prev_n} new drug and biologic applications approved in {td.year - 1} as Drugs@FDA lists them so "
                     f"far, none listed yet for {td.year}")
        meta_count = f"{prev_n} new drug and biologic applications in {td.year - 1}"
    hub_first = (f"Every FDA drug approval by month from Drugs@FDA: {hub_count}, each month listing every approval with "
                 f"its sponsor, action day and letter.")
    y_last = max((r[0] for r in rows), default=td.year)
    hub = page.__wrapped__ if hasattr(page, "__wrapped__") else None  # noqa: F841
    head = tpl[:tpl.index("<h1")]
    ttl = f"FDA Approvals by Month 2025-{y_last}: Every New Application and New Use | pdufa.bio"
    head = re.sub(r"<title>.*?</title>", f"<title>{esc(ttl)}</title>", head, count=1, flags=re.S)
    for pat in (r'(<meta name="description" content=")[^"]*(")', r'(<meta property="og:description" content=")[^"]*(")'):
        head = re.sub(pat, lambda mm: mm.group(1) + esc(f"Every FDA drug approval by month from Drugs@FDA: {meta_count}, each with its letter.") + mm.group(2), head)
    for pat in (r'(<link rel="canonical" href=")[^"]*(")', r'(<meta property="og:url" content=")[^"]*(")'):
        head = re.sub(pat, lambda mm: mm.group(1) + f"{BASE}/fda-approvals" + mm.group(2), head)
    head = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda mm: mm.group(1) + esc(ttl) + mm.group(2), head)
    head = re.sub(r'<div class="bc">.*?</div>', '<div class="bc"><a href="/">Home</a> › FDA approvals</div>', head,
                  count=1, flags=re.S)
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", head, flags=re.S)
    head = re.sub(r"<!--DMOD:BEGIN-->.*?<!--DMOD:END-->", "", head, flags=re.S)
    head = head.replace("</head>", crumbs([("Home", "/"), ("FDA approvals by month", "/fda-approvals")]) + "</head>", 1)
    foot = tpl[tpl.index("<footer"):] if "<footer" in tpl else "</div></body></html>"
    foot = re.sub(r"<!--(SITELINKS|RELATED):BEGIN-->.*?<!--\1:END-->", "", foot, flags=re.S)
    if not a.dry_run:
        os.makedirs(os.path.join(SITE, "fda-approvals"), exist_ok=True)
        io.open(os.path.join(SITE, "fda-approvals", "index.html"), "w", encoding="utf-8").write(
            head + f'<h1>FDA approvals by month</h1><p class="sub" style="color:#cfe0f5">{esc(hub_first)}</p>'
            f'<p class="sub"><a href="/fda-approvals/companies">Every approval by company</a>, with its FDA letter &middot; '
            f'<a href="/fda-approvals/drugs">every approval by drug application</a>, with any released CRL &middot; '
            f'<a href="/fda-approvals/types">original approvals by NDA type</a>, Type 1 new molecular entity and the rest'
            f' &middot; <a href="/fda-approvals/novel">every novel drug since 2009, by year</a>'
            + "".join(f' &middot; <a href="/fda-approvals/{yy}">{yy} in one page</a>'
                      for yy in sorted({r[0] for r in rows}, reverse=True)) + '</p>'
            f'<ul style="line-height:1.9">{lis}</ul>' + foot)
    for y, m, nn, ne in rows[-3:]:
        print(f"  /fda-approvals/{y}/{MON[m - 1]:9s} new {nn}, efficacy supplements {ne}")
    print(f"fda-approvals: {len(rows)} month page(s)" + (" [dry run]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
