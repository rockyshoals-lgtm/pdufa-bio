# -*- coding: utf-8 -*-
"""approval_days.py -- what the FDA approved on each day, for the pages that answer "FDA approvals December 18, 2026".

WHY (search thread, 2027-01-01): Bing's three months to Dec 30, 2026 show 1,103 impressions and 32 clicks on 137
searches of the form "FDA approval <day>", at positions 2.5 to 5, and ChatGPT opened /fda-decisions-today 619 times and
/fda-approvals/2026/december 401 times in one week. The month page held every approval but only as "Dec 18: ..." lines
in two lists split by application type, and no page put the whole date beside that day's approvals.

ONE OWNER of the by-day list. Two sources, both already on the site:
  * the FDA's own record: _fda_approvals_months.json (openFDA's copy of Drugs@FDA), the same records the month page
    counts, tentative approvals left out;
  * approvals the FDA announced that Drugs@FDA does not hold (CBER products: vaccines, cell and gene therapies, and any
    notice newer than openFDA's copy), from build_monthly_decisions.fda_days: only rows dated by an FDA record, only
    where our decision page is titled as an approval, never an ANDA, a device PMA or a complete response letter, and
    never one whose application or product name the Drugs@FDA list already has on that day. These are marked, because
    they are not in the month page's counts.
A day's list is never called complete: openFDA trails Drugs@FDA by about a week, and the pages say so.
"""
import datetime as dt
import html
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
CACHE = os.path.join(HERE, "_fda_approvals_months.json")
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
       "December"]
esc = lambda s: html.escape(str(s or ""), quote=True)
STOP = {"injection", "tablets", "solution", "ophthalmic", "capsules", "hydrochloride", "sodium", "suspension", "cream",
        "approval", "letter", "notification", "accelerated", "novel", "approvals", "release", "disease", "announcement",
        "press", "formula", "oncology", "cancer", "supplement", "december", "november", "october", "september", "august", "human",
        "hyaluronidase", "vaccine", "chloride", "acetate", "phosphate", "adults", "children", "extended", "release"}


def long_day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{MON[d.month - 1]} {d.day}, {d.year}"


def _tokens(*xs):
    return {w for x in xs for w in re.findall(r"[a-z]{5,}", str(x or "").lower())} - STOP


def _title(page):
    p = os.path.join(SITE, *page.strip("/").split("/"), "index.html")
    try:
        m = re.search(r"<title>(.*?)</title>", io.open(p, encoding="utf-8", errors="replace").read(), re.S)
    except OSError:
        return ""
    return html.unescape(m.group(1)) if m else ""


def _is_approval_page(page):
    t = _title(page)
    return bool(re.search(r"\bapprov(?:ed|es|al)\b", t, re.I)) and not re.search(
        r"\bCRL\b|complete response|not approv", t, re.I)


def record_name(x):
    """(brand, generic) of one Drugs@FDA record, or the application number when openFDA names no product."""
    from build_fda_approvals_months import LETTER_NAMES
    b, g = str(x.get("brand") or "").strip(), str(x.get("generic") or "").strip()
    if not (b or g) and x.get("app") in LETTER_NAMES:
        b, g = LETTER_NAMES[x["app"]]
    nm = b or g
    if not nm:
        return f"{x.get('app')} (no product name in openFDA)"
    g = re.sub(r"\s*\(human recombinant\)", "", g)
    return nm + (f" ({g})" if b and g and g.lower() != b.lower() and len(g) <= 60 else "")


def load_cache():
    c = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    return {k: v for k, v in c.items() if isinstance(v, dict)}


def tracked_days(today):
    """{iso: [row]} of the approvals pdufa.bio holds with an FDA-dated record, back to January 2025."""
    from build_monthly_decisions import fda_days, load_rows
    from drug_names import display_name
    rows = load_rows()
    out = fda_days(rows, today, (today - dt.date(2025, 1, 1)).days)
    # the approved brand in front ("ZENDDMYA: Anito-cel (...)"), as the decision pages and /fda-decisions-today name it
    shown = {f"/fda-decision/{str(r.get('t')).upper()}-{r.get('dcd')}": display_name(r) for r in rows
             if r.get("type") == "PDUFA" and r.get("dcd")}
    for es in out.values():
        for e in es:
            e["name"] = shown.get(e["page"]) or e["name"]
    return out


def days(start_iso, end_iso, cache=None, tracked=None, today=None):
    """{iso: [item]} newest day first. item: name, new (True original application, False new use, None not in
    Drugs@FDA), sponsor, page (our decision page or ""), src (FDA link), app."""
    from build_fda_approvals_months import is_tentative
    cache = load_cache() if cache is None else cache
    tracked = tracked_days(today) if tracked is None else tracked
    out = {}
    for v in cache.values():
        for x in v.get("items") or []:
            if not (start_iso <= x["date"] <= end_iso) or is_tentative(x):
                continue
            nm = record_name(x)
            day = out.setdefault(x["date"], [])
            new = x["kind"] == "new application"
            same = next((i for i in day if i["name"] == nm and i["new"] == new and i["sponsor"] == x["sponsor"]), None)
            if same:                       # one product, two applications or two supplements on one day: one mention
                same["apps"].append(x["app"])
                continue
            day.append({"name": nm, "new": new, "sponsor": x["sponsor"], "page": "", "src": x.get("letter") or "",
                        "apps": [x["app"]], "tok": _tokens(x.get("brand"), x.get("generic"), nm)})
    for iso, es in tracked.items():
        if not (start_iso <= iso <= end_iso):
            continue
        for e in es:
            rec = str(e.get("rec") or "")
            if not _is_approval_page(e["page"]):
                continue
            apps = {a + n for a, n in re.findall(r"(NDA|BLA)\s*(\d{6})", rec)}
            tok = _tokens(e["name"], rec)
            # Red team 2027-01-01: a shared word links a page to a record only when it picks out one record that day.
            # "ustekinumab" matched four other companies' biosimilars approved on April 30, 2025 and gave each of them
            # Alvotech's decision page.
            by_word = [i for i in out.get(iso, []) if i["tok"] & tok]
            hits = [i for i in out.get(iso, []) if set(i["apps"]) & apps] or (by_word if len(by_word) == 1 else [])
            if hits:
                for i in hits:
                    i["page"] = i["page"] or e["page"]
                continue
            if re.search(r"\bANDA\b|\bPMA\b|\bCRL\b|TAltr", rec + " " + str(e.get("url") or "")):
                continue
            out.setdefault(iso, []).append({"name": e["name"], "new": None, "sponsor": "", "page": e["page"],
                                            "src": e.get("url") or "", "apps": sorted(apps), "tok": tok})
    return {k: out[k] for k in sorted(out, reverse=True)}


def _one(i, link=True):
    nm = esc(i["name"])
    if link and (i["page"] or i["src"]):
        rel = "" if i["page"] else ' rel="nofollow noopener"'
        nm = f'<a href="{esc(i["page"] or i["src"])}"{rel}>{nm}</a>'
    return nm


def _join(xs):
    if len(xs) == 1:
        return xs[0]
    if any("," in text(x) for x in xs):          # a name with a comma in it: semicolons keep the products apart
        return "; ".join(xs)
    return " and ".join(xs) if len(xs) == 2 else ", ".join(xs[:-1]) + " and " + xs[-1]


def sentence(iso, items, link=True, lead=True):
    """'On December 18, 2026, the FDA approved Sehippy (vortioxetine) and Lohypto (lorundrostat), and efficacy
    supplements for Cablivi (caplacizumab).' Nothing here says a supplement is a new use: the page's own note explains
    what the FDA files as one."""
    new = [_one(i, link) for i in items if i["new"]]
    sup = [_one(i, link) for i in items if i["new"] is False]
    oth = [_one(i, link) for i in items if i["new"] is None]
    bits = []
    if new:
        bits.append(_join(new))
    if sup:
        bits.append(("an efficacy supplement for " if len(sup) == 1 else "efficacy supplements for ") + _join(sup))
    out = ""
    if bits:
        out = "the FDA approved " + "; and ".join(bits) + "."
    if oth:
        src = "from the FDA's own notice (not on openFDA's list)"
        out += (f" Also approved, {src}: {_join(oth)}." if out else f"the FDA approved, {src}: {_join(oth)}.")
    return (f"On {long_day(iso)}, " if lead else "") + (out if lead else out[:1].upper() + out[1:])


def announced_only(start_iso, end_iso):
    """Approvals a sponsor announced in the range with no FDA-dated record read yet: [(iso, name, ticker, page)]. They
    belong to no FDA action day, so they are never in days(); the pages name them beside the list, as announcements."""
    from build_monthly_decisions import load_rows, merge_partners
    from drug_names import display_name
    out = []
    for r in merge_partners([x for x in load_rows() if x.get("type") == "PDUFA"]):
        d, iso = r.get("_d") or {}, str(r.get("dcd") or "")[:10]
        if str(r.get("oc") or "") != "Approved" or not (start_iso <= iso <= end_iso) or d.get("fda_action_date"):
            continue
        page = f"/fda-decision/{str(r.get('t')).upper()}-{iso}"
        if d.get("decision_date_unsourced") and _is_approval_page(page):
            out.append((iso, display_name(r), str(r.get("t") or "").upper(), page))
    return sorted(out, reverse=True)


def announced_html(rows):
    if not rows:
        return ""
    return ('<p class="sub">Announced by the company, with no FDA record of the action day read yet: '
            + "; ".join(f'<a href="{esc(p)}">{esc(n)}</a> ({esc(t)}), announced {long_day(iso)}' for iso, n, t, p in rows)
            + ".</p>")


NOTE = ("Each day is the FDA's own action day in openFDA's copy of Drugs@FDA, which trails Drugs@FDA by about a week, so "
        "the latest days can still gain approvals. An efficacy supplement is a change to an approved drug backed by "
        "clinical data, such as a new use or age group. Vaccines and cell and gene therapies are not in Drugs@FDA; "
        "those pdufa.bio tracks are added from the FDA's own notice. Generics are not listed.")


def text(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h))


if __name__ == "__main__":
    import sys
    for d, its in days(sys.argv[1], sys.argv[2], today=dt.date.fromisoformat(sys.argv[2])).items():
        print(text(sentence(d, its)))
        print("    pages:", [i["page"] for i in its if i["page"]], "extras:", [i["name"] for i in its if i["new"] is None])
