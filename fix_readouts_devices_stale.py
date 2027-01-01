# -*- coding: utf-8 -*-
"""fix_readouts_devices_stale.py -- keep /readouts and /devices from showing stale or unsourced items.

2026-12-15 (search plan, library-outreach red team): two pages that libraries would be pointed at showed things
that were not true any more.

  * /readouts carried a static "Upcoming readouts per month" bar chart, written once by build_category_calendars.py
    and never rebuilt by the cloud builders. On Dec 15 it still charted June 2026 to December 2027, so past months
    read as upcoming. Its intro line also said every date is a ClinicalTrials.gov primary-completion estimate, while
    the page leads with company-guided dates that link the filing or release where the company stated them.
    The chart and its caption are removed, and the intro line says where each kind of date comes from.
  * /devices listed 11 device milestones, none with a linked source (every row was href="#"), several with windows
    that had already passed (DRTS July 21, 2026; Q2 2026; H2 2026). A row is now listed only when it links an
    http(s) source and its window has not passed (Eastern date, RULE 1). With none left, the page says so and links
    the FDA's own device records at /devices/decisions.

Idempotent: a second run changes nothing. Nothing is fetched. Guard: tests/test_readouts_devices_not_stale.py.

    python fix_readouts_devices_stale.py [--dry-run]
"""
import argparse
import html
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
READOUTS = os.path.join(SITE, "readouts", "index.html")
DEVICES = os.path.join(SITE, "devices", "index.html")

READOUTS_SUB = ('<div class="sub">Upcoming Phase 1/2/3 data readouts: company, drug, indication and the trial. '
                'Company-guided dates link where the timing was stated: an SEC filing, a company release or '
                'presentation, or a conference abstract. '
                'ClinicalTrials.gov dates are <b>estimated primary-completion windows</b> that link the trial record; '
                'they are not announcements, and they shift.</div>')
DEVICES_SUB = ('<div class="sub">Upcoming medical-device FDA milestones: PMA, 510(k) and De Novo submissions and '
               'decisions, and pivotal device readouts. A milestone is listed only with a link to its source. '
               'Past FDA decisions: <a href="/devices/decisions">PMA approvals and De Novo grants since 2010</a>, '
               'each linked to its FDA record.</div>')
DEVICES_DESC = ("FDA medical-device milestones listed only with a linked source, and the FDA's own PMA approval "
                "and De Novo grant records since 2010. Facts, not advice.")
DB, DE = "<!--DEVROWS:BEGIN-->", "<!--DEVROWS:END-->"
ENDM = {"Q1": 3, "Q2": 6, "Q3": 9, "Q4": 12, "H1": 6, "H2": 12}
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]


def fix_readouts(s):
    # Only the "Upcoming readouts per month" chart, wrapped (inject_mobile_polish.py's CX markers) or bare.
    s = re.sub(r'<!--CX:B-->(?:(?!<!--CX:E-->).)*?aria-label="Upcoming readouts per month".*?<!--CX:E-->', "", s,
               flags=re.S)
    s = re.sub(r'<svg\b[^>]*aria-label="Upcoming readouts per month".*?</svg>', "", s, flags=re.S)
    s = re.sub(r'<div class="note"[^>]*>Upcoming readouts per month[^<]*</div>', "", s)
    # The intro line right under the H1 (the first .sub on the page); the month pages keep theirs.
    s = re.sub(r'<div class="sub">Upcoming Phase 1/2/3 data readouts.*?</div>', lambda m: READOUTS_SUB, s,
               count=1, flags=re.S)
    return s


def window_passed(label, today):
    """True when a device row's date window ends before today (Eastern). A shape not recognised below still counts
    as passed once its last four-digit year is before this year, so no row can stay up for good."""
    t = re.sub(r"\s+", " ", html.unescape(label).replace("(est.)", "")).strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return t < today.isoformat()
    m = re.fullmatch(r"(\d{4})-(\d{2})", t)
    if m and 1 <= int(m.group(2)) <= 12:
        return (int(m.group(1)), int(m.group(2))) < (today.year, today.month)
    m = re.fullmatch(r"([QH][1-4])\s+(\d{4})", t, re.I) or re.fullmatch(r"([1-4][QH])\s+(\d{4})", t, re.I)
    if m:
        k = m.group(1).upper()
        k = k if k[0] in "QH" else k[1] + k[0]
        if k in ENDM:
            return (int(m.group(2)), ENDM[k]) < (today.year, today.month)
    m = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{4})", t)
    if m:
        mo = [i for i, n in enumerate(MON, 1) if n.lower().startswith(m.group(1).lower()) and len(m.group(1)) >= 3]
        if mo:
            return (int(m.group(2)), mo[0]) < (today.year, today.month)
    years = re.findall(r"(?<!\d)(\d{4})(?!\d)", t)
    return bool(years) and int(years[-1]) < today.year


def device_rows(block):
    """[(group label, row html, href, date label)] from a block of mhead/grid groups."""
    out = []
    for g in re.finditer(r'<div class="mhead">(.*?)</div><div class="grid">(.*?</a>)</div>'
                         r'(?=<div class="mhead">|<div class="note"|<p class="note"|$)', block, re.S):
        for r in re.finditer(r'<a class="row" href="([^"]*)"[^>]*><div class="t">[^<]*?&middot;\s*([^<]*)</div>.*?</a>',
                             g.group(2), re.S):
            out.append((g.group(1), r.group(0), r.group(1), r.group(2)))
    return out


MILESTONES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "device_milestones.json")


def milestone_rows(today, path=MILESTONES):
    """2026-12-25 (OMW): [(group label, row html)] for device_milestones.json, the FDA device decisions companies
    themselves say they expect, each with the company's words and a link to its document. A row is drawn while its
    window_end (Eastern) is today or later; grouped by the year the stated window ends, earliest first."""
    if not os.path.exists(path):
        return []
    import json
    ms = json.load(open(path, encoding="utf-8")).get("milestones", [])
    out = []
    for m in sorted(ms, key=lambda x: (x.get("window_end") or "", x.get("t") or "", x.get("id") or "")):
        url, end = str(m.get("url") or ""), str(m.get("window_end") or "")
        if not re.match(r"https://", url) or not end or end < today.isoformat():
            continue
        # A range dash in a company's words is written as a hyphen ("2H 2027-1H 2028"), the form strip_dashes.py gives
        # it, so the rebuild's copy step leaves these rows exactly as drawn and never turns a range into a colon.
        e = lambda v, quote=True: html.escape(re.sub("(\\w) *[\u2013\u2014] *(\\w)", r"\1-\2", v), quote=quote)
        row = (f'<a class="row" href="{e(url, quote=True)}" rel="nofollow" data-ms="{e(str(m.get("id")))}"><div class="t">'
               f'{e(str(m.get("t")))} &middot; {e(str(m.get("when")))}</div><div class="d">{e(str(m.get("device")))} '
               f'({e(str(m.get("pathway")))}): {e(str(m.get("indication")))}. {e(str(m.get("company")))}: '
               f'&ldquo;{e(str(m.get("quote")))}&rdquo; ({e(str(m.get("source")))}, {e(str(m.get("source_date")))})</div></a>')
        out.append((f"Company-stated FDA decision windows ending in {end[:4]}", row))
    return out


def fix_devices(s, today):
    # 2027-01-01 (OMW audits, year turn): the page's year label ("2026 FDA Medical Device Calendar" in the title,
    # og/twitter titles, breadcrumb, its BreadcrumbList and WebPage names, and the h1) was a literal written once
    # by build_category_calendars.py, so from Jan 1, 2027 the page headed "2026" above windows ending in 2027. It is
    # the Eastern year of the build (RULE 1), as on /readouts (build_readout_results.year_label).
    s = re.sub(r'(?<![\d-])20\d\d( (?:<span class="g">)?FDA Medical Device Calendar)', lambda m: str(today.year) + m.group(1), s)
    s = re.sub(r'<div class="sub">Upcoming medical-device FDA milestones.*?</div>(?=<div class="toggle">)',
               lambda m: DEVICES_SUB, s, count=1, flags=re.S)
    for attr in ('name="description"', 'property="og:description"'):
        s = re.sub(r'(<meta %s content=")[^"]*(")' % re.escape(attr), lambda m: m.group(1) + html.escape(DEVICES_DESC) + m.group(2), s)
    if DB in s:
        i, j = s.index(DB), s.index(DE) + len(DE)
        block = s[i + len(DB):s.index(DE)]
    else:
        tog = re.search(r'<div class="toggle">.*?</div>', s, re.S)
        note = re.search(r'<div class="note" style="margin-top:18px">.*?</div>', s, re.S)
        if not tog or not note or note.start() < tog.end():
            raise SystemExit("devices page: toggle or note not found; nothing changed")
        i, j = tog.end(), note.end()
        block = s[i:note.start()]
    kept, groups = 0, {}
    order = []
    for label, row, href, when in device_rows(block):
        if 'data-ms="' in row:   # a sourced milestone from device_milestones.json: drawn again below
            continue
        if not re.match(r"https?://", href) or window_passed(when, today):
            continue
        if label not in groups:
            groups[label] = []
            order.append(label)
        groups[label].append(row)
        kept += 1
    for label, row in milestone_rows(today):
        if label not in groups:
            groups[label] = []
            order.append(label)
        groups[label].append(row)
        kept += 1
    if kept:
        body = "".join(f'<div class="mhead">{lb}</div><div class="grid">{"".join(groups[lb])}</div>' for lb in order)
        body += (f'<div class="note" style="margin-top:18px">{kept} upcoming device milestone'
                 f'{"" if kept == 1 else "s"}, each linked to its source. Many device dates are quarter or '
                 f'half-year windows. A window a company states is its own expectation, not an FDA date.</div>')
    else:
        body = ('<p class="note" style="margin:18px 0 0;font-size:14px;line-height:1.6;color:#dce6f5">No upcoming device '
                'milestone with a linked source is on file right now, so none is listed. Past FDA device decisions are '
                'listed at <a href="/devices/decisions">FDA device approvals and De Novo grants</a>, each linked to its '
                'FDA record.</p>')
    return s[:i] + DB + body + DE + s[j:], kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    today = eastern_today()
    for path, fn in ((READOUTS, lambda s: (fix_readouts(s), None)), (DEVICES, lambda s: fix_devices(s, today))):
        if not os.path.exists(path):
            print(f"skip (missing): {path}")
            continue
        s = open(path, encoding="utf-8").read()
        new, kept = fn(s)
        rel = os.path.relpath(path, HERE)
        extra = "" if kept is None else f" ({kept} device rows kept)"
        if new == s:
            print(f"unchanged: {rel}{extra}")
            continue
        if not a.dry_run:
            open(path, "w", encoding="utf-8", newline="").write(new)
        print(f"{'would fix' if a.dry_run else 'fixed'}: {rel}{extra}")


if __name__ == "__main__":
    main()
