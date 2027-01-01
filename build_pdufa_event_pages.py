# -*- coding: utf-8 -*-
"""build_pdufa_event_pages.py -- complete the /pdufa/{TICKER}-{drug} per-event page set.

Console read 2026-08-18c: /pdufa/REGN-garetosmab converts at 25% CTR -- the best page on the
site -- and the red team's own correction says the per-event scheme was already shipped and
working; coverage is just partial (/pdufa/CAPR-deramiocel 404s). The original generator predates
the repo (every event page traces to the initial import commit), so new events never get pages.
This builder closes that permanently: every UPCOMING PDUFA event in dataset.mjs gets its page.

Rules:
  - NEVER overwrites an existing page (hand-grown pages carry story cards and charts; a rebuild
    that flattened them would destroy the best content on the site). New slugs only.
  - Drug names pass build_drug_pages.clean_name -- the same validator that keeps junk like
    'EX-99' from becoming a URL.
  - Date claims carry the row's precision: day-precision prints the date; month/quarter prints
    the month, never an invented day (the API's own rule: claim no more than the source).
  - Facts on the page are the dataset row's facts; nothing new is asserted. Downstream passes
    (nav rebuild, breadcrumbs, freshness, date-modified, story blocks) treat these like any page.

    python build_pdufa_event_pages.py [--dry-run]
"""
import argparse, datetime as dt, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
OUTDIR = os.path.join(SITE, "pdufa")

from build_drug_pages import clean_name, slugify, esc  # same validator, same slugs
from copyright_year import COPYRIGHT_YEAR   # footer year = build's Eastern year (2027-01-01)

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

STYLE = ("*{box-sizing:border-box}body{margin:0;background:#02060d;color:#f2f6fc;"
         "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,"
         "sans-serif;-webkit-font-smoothing:antialiased;line-height:1.5}a{color:#6fb6ff;"
         "text-decoration:none}a:hover{text-decoration:underline}.wrap{max-width:820px;"
         "margin:0 auto;padding:22px 18px 60px}.top{display:flex;align-items:center;"
         "justify-content:space-between;border-bottom:1px solid #1a3358;padding-bottom:12px}"
         ".brand{font-size:19px;font-weight:800}.brand b{color:#e3ba5e}.nav a{color:#a7bcd9;"
         "font-size:13px;margin-left:14px}.bc{font-size:12px;color:#94a9c9;margin:16px 0 4px}"
         ".bc a{color:#94a9c9}h1{font-size:27px;line-height:1.18;letter-spacing:-.4px;"
         "margin:6px 0 4px}h1 .g{color:#e3ba5e}h2{font-size:18px;margin:26px 0 8px;"
         "color:#e3ba5e}.sub{color:#a7bcd9;font-size:15px;margin:6px 0 16px}.card{"
         "background:#0c1d38;border:1px solid #1a3358;border-radius:12px;padding:14px 16px;"
         "margin:14px 0}.kv{display:flex;justify-content:space-between;gap:12px;font-size:14px;"
         "padding:7px 0;border-bottom:1px solid #112b48}.kv:last-child{border:0}.kv span{"
         "color:#a7bcd9}.kv b{color:#f2f6fc;text-align:right}.cta{display:block;background:"
         "linear-gradient(135deg,#13315c,#0c1d38);border:1px solid #e3ba5e;border-radius:12px;"
         "padding:15px 16px;margin:20px 0;color:#f2f6fc}.cta b{color:#e3ba5e}.note{font-size:"
         "12px;color:#94a9c9}footer{border-top:1px solid #1a3358;margin-top:34px;padding-top:"
         "16px;font-size:11.5px;color:#94a9c9;line-height:1.6}footer b{color:#a7bcd9}")

NAV = ('<!--NAVC:BEGIN--><a href="/calendar">Calendar</a><a href="/decisions">Decisions</a>'
       '<a href="/readouts">Readouts</a><a href="/patent-cliff">Patents</a>'
       '<a href="/drug">Drug Index</a><a href="/tickers">Stocks</a>'
       '<a href="/learn/what-is-a-pdufa-date">Learn</a>'
       '<a href="/pricing" style="color:#e3ba5e">Pro</a><!--NAVC:END-->')

FOOTER = ('<footer><b>Not affiliated with or endorsed by the FDA.</b> pdufa.bio is an '
          'independent publication with no affiliation with, endorsement by, sponsorship by, or '
          'connection to the U.S. Food and Drug Administration or any other government agency. '
          '&ldquo;FDA&rdquo;, &ldquo;PDUFA&rdquo; and all company, drug and ticker names are '
          'used descriptively and remain the property of their respective owners.<br><br>'
          '<b>Informational and educational purposes only. Not investment advice.</b> Nothing '
          'on this page is investment, legal, tax or medical advice, or an offer or '
          'solicitation to buy or sell any security. pdufa.bio is not a registered investment '
          'adviser or broker-dealer and does not recommend trades or publish individual-drug '
          'approval probabilities. Verify every date and outcome against primary FDA, SEC or '
          'company filings. Data is provided as is, without warranty of any kind, and past '
          'behaviour does not predict future outcomes.<br><br>&copy; ' + COPYRIGHT_YEAR + ' pdufa.bio. '
          'All rights reserved.</footer>')


def when_text(d, dp):
    """Human date at the row's own precision."""
    y, m = int(d[:4]), int(d[5:7])
    if dp == "day":
        return f"{MONTHS[m - 1][:3]} {int(d[8:10])}, {y}", d
    return f"{MONTHS[m - 1]} {y}", d[:7]        # month/quarter: never print an invented day


_DESC_DANGLE = {"the", "a", "an", "and", "or", "of", "to", "for", "in", "on", "with", "its", "their", "by",
                "at", "from", "as", "per", "via", "including", "after", "before", "than", "into", "such"}


def _ind_clean(ind):
    t = re.sub(r"\s+", " ", str(ind or "")).strip()
    t = re.sub(r"\bincl\.", "including", t)
    t = re.sub(r"\be\.g\.,?", "such as", t)
    t = re.sub(r"\bi\.e\.,?", "that is", t)
    return t.replace(".", "").strip(" ,;:")


def _ind_ok(t):
    w = t.split()
    return (len(t) >= 6 and t.count("(") == t.count(")")
            and not (w and w[-1].lower().strip("()") in _DESC_DANGLE))


def _ind_forms(ind):
    """Whole-meaning forms of the indication, longest first: as filed; without bracketed abbreviations
    ("(EBV+ PTLD)"), which drops no qualifier."""
    full = _ind_clean(ind)
    out = [full] if full and _ind_ok(full) else []
    bare = re.sub(r"\s*\([^()]*\)", "", full).strip(" ,;:")
    if bare and bare != full and _ind_ok(bare):
        out.append(bare)
    return out


def _ind_clauses(ind, room):
    """Last resort: the longest run of whole clauses (cut only at ", " "; " " - ") that fits and keeps at
    least half the text. A word-boundary cut left noun phrases with no head word ("metastatic
    ROS1-positive", "primary immunoglobulin"); a first clause alone ("With Polivy") dropped the disease."""
    best = ""
    for src in _ind_forms(ind):
        for m in re.finditer(r",\s|;\s|\s-\s", src):
            t = src[:m.start()].strip(" ,;:-")
            if len(t) <= room and len(t) > len(best) and len(t) * 2 >= len(src) and _ind_ok(t):
                best = t
    return best


def event_desc(tk, human, dname, ind, limit=158):
    """Meta description for an event page (2026-12-11, rebuild 48723478638 blocked on five new pages:
    the old ind[:70] cut left "(... ages 2+,)" and "incl. pyeloneph)", and the [:158] cut left
    "... each linked to."). The indication goes in whole where it can; the closing sentence and then the
    wording around it give way first; a cut indication is the last choice before none at all."""
    long_ = f"{tk}'s FDA PDUFA target is {human} for {dname}"
    short = f"{tk} PDUFA date {human}: {dname}"
    tails = (". Date, company and indication, each linked to its source.", ". Each fact is linked to its source.", ".")
    forms = _ind_forms(ind)
    for f in forms:
        for tail in tails:
            d = f"{long_} ({f}){tail}"
            if len(d) <= limit:
                return d
    for f in forms:
        d = f"{short} ({f})."
        if len(d) <= limit:
            return d
    for base, ts in ((long_, tails), (short, (".",))):
        for tail in ts:
            c = _ind_clauses(ind, limit - len(base) - len(tail) - 3)
            if c:
                return f"{base} ({c}){tail}"
    for tail in tails:
        if len(long_) + len(tail) <= limit:
            return long_ + tail
    return long_[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:(") + "."


def page(r, slug):
    tk = str(r.get("t", "")).upper()
    drug = clean_name(r.get("name")) or str(r.get("name", "")).strip()
    comp = r.get("company") or tk
    ind = (r.get("_d") or {}).get("indication") or ""
    d, dp = str(r.get("d", "")), str(r.get("dp") or "day")
    human, iso_claim = when_text(d, dp)
    # 2026-12-26 (red team, PR 982): a window row's Event schema said "2027-06" (start and end) for a goal the
    # sponsor stated as the first half of 2027, and "2027-03" for a first-quarter goal: a month the source never
    # gave. A window is a span (site_windows.window_span); the page's label is site_windows.window_label, as on
    # every other surface. Only pages written from now on change: this builder never overwrites a page.
    ev_start = ev_end = iso_claim
    say = d if dp == "day" else human
    if dp != "day":
        from site_windows import window_label as _wl0, window_span as _ws0
        human = _wl0(r)
        say = human
        s0, e0 = _ws0(r)
        if s0:
            ev_start, ev_end = s0, e0
        half = str((r.get("_d") or {}).get("goal_date") or "")[:2].upper()
        if dp == "year" and half in ("H1", "H2"):
            say = ("the first" if half == "H1" else "the second") + f" half of {d[:4]}"
    prec_note = ("" if dp == "day"
                 else " The sponsor has guided this window, not a specific day; the date shown "
                      "is the window, at the precision the source gave.")
    url = f"https://www.pdufa.bio/pdufa/{slug}"
    title = f"{tk} PDUFA date: {drug.split('(')[0].strip()}, {human} | pdufa.bio"
    desc = event_desc(tk, human, drug.split('(')[0].strip(), ind)

    q1 = f"When is the {tk} PDUFA date?"
    a1 = (f"The FDA PDUFA target date for {tk} ({comp}) is "
          + say + f" for {drug}."
          + prec_note + " Dates are company/FDA-sourced and can slip. Verify against primary "
                        "filings.")
    q2 = f"What is {tk}'s drug {drug.split('(')[0].strip()}?"
    a2 = (f"{drug} is {comp}'s candidate under FDA review"
          + (f" for {ind}" if ind else "") + ".")
    # 2026-12-08 accuracy sweep (apply_1208c_supplement_faq.py): a supplement (sNDA/sBLA) is for a product the FDA has
    # already approved, so "candidate" was false. " is under FDA review for" is the phrase the decided/goal-passed
    # restaters already rewrite.
    app = str((r.get("_d") or {}).get("app_type") or "")
    if app.lower().startswith("s") and ind:
        ind_mid = ind[0].lower() + ind[1:] if ind[:1].isupper() and ind[1:2].islower() else ind
        a2 = (f"{comp}'s supplemental application ({app}) for {drug} is under FDA review for {ind_mid}. "
              "A supplemental application asks the FDA to change the label of a product it has already approved.")

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home",
                 "item": "https://www.pdufa.bio/"},
                {"@type": "ListItem", "position": 2, "name": "PDUFA Calendar",
                 "item": "https://www.pdufa.bio/calendar"},
                {"@type": "ListItem", "position": 3, "name": tk,
                 "item": f"https://www.pdufa.bio/pdufa/{tk}"}]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q1,
                 "acceptedAnswer": {"@type": "Answer", "text": a1}},
                {"@type": "Question", "name": q2,
                 "acceptedAnswer": {"@type": "Answer", "text": a2}}]},
            {"@type": "Event", "name": f"{drug.split('(')[0].strip()} FDA decision",
             "description": f"{drug.split('(')[0].strip()} FDA decision: FDA PDUFA target "
                            f"decision date. Facts only, not advice.",
             "eventStatus": "https://schema.org/EventScheduled",
             "eventAttendanceMode": "https://schema.org/OnlineEventAttendanceMode",
             "organizer": {"@type": "Organization",
                           "name": "U.S. Food and Drug Administration",
                           "url": "https://www.fda.gov"},
             "location": {"@type": "VirtualLocation", "url": url},
             "url": url, "startDate": ev_start, "endDate": ev_end}]},
        ensure_ascii=False)

    # 2026-11-13: one owner formats a window (site_windows.window_label; test_cross_surface_values). The page said
    # "December 2026 (window)" where every other surface says "Dec 2026".
    from site_windows import window_label as _wl
    kv = [("FDA PDUFA target date", d if dp == "day" else _wl(r)),
          ("Drug / candidate", drug), ("Company", comp)]
    if ind:
        kv.insert(2, ("Indication", ind))
    # 2026-12-06: a sponsor listed outside the US (Hansa, Camurus: Nasdaq Stockholm) carries its US OTC symbol as the
    # ticker; `_d.listing` names the primary listing so the symbol is not taken for a US exchange listing.
    listing = (r.get("_d") or {}).get("listing")
    if listing:
        kv.append(("Listing", listing))
    if r.get("cap"):
        kv.append(("Market-cap tier", r["cap"]))
    nct = (r.get("_d") or {}).get("nct_id")
    if isinstance(nct, str) and nct.startswith("NCT"):
        kv.append(("ClinicalTrials.gov", nct))
    kv_html = "".join(f'<div class="kv"><span>{esc(k)}</span><b>{esc(v)}</b></div>'
                      for k, v in kv)

    month_link = ""
    if d[:4] == "2026":
        mname = MONTHS[int(d[5:7]) - 1]
        mdir = os.path.join(SITE, "calendar", "2026", mname.lower())
        if os.path.isdir(mdir):
            month_link = (f'<a class="cta" href="/calendar/2026/{mname.lower()}">'
                          f'<b>All {mname} 2026 PDUFA dates &rarr;</b></a>')

    src_url = str(r.get("url") or "")
    src_row = ""
    if src_url.startswith("http"):
        src_row = (f'<div class="note" style="margin:8px 0">Primary source: '
                   f'<a href="{esc(src_url)}" rel="nofollow">sponsor announcement</a></div>')

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#02060d"><link rel="icon" type="image/svg+xml" href="/favicon.svg"><meta property="og:type" content="article"><meta property="og:site_name" content="pdufa.bio"><meta property="og:url" content="{url}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}"><style>{STYLE}</style><script type="application/ld+json">{jsonld}</script></head><body><div class="wrap"><div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a><div class="nav">{NAV}</div></div><div class="bc"><a href="/">Home</a> &rsaquo; <a href="/calendar">PDUFA Calendar</a> &rsaquo; {esc(tk)}</div><h1>{esc(tk)} PDUFA Date: <span class="g">{esc(drug.split('(')[0].strip())}</span></h1><div class="sub">FDA decision (PDUFA) target <b>{esc(human)}</b> &middot; {esc(comp)}{(' &middot; ' + esc(ind)) if ind else ''}</div>{src_row}<!--story-v1--><!--/story-v1--><h2>Key facts</h2><div class="card">{kv_html}</div><p class="sub" style="margin-top:14px">New to FDA decisions? Read <a href="/learn/what-is-a-pdufa-date">what a PDUFA date is</a> and <a href="/fda-approval-rate">how often the FDA approves drugs</a>.</p><a class="cta" href="/calendar"><b>See the full 2026 PDUFA calendar &rarr;</b></a>{month_link}<h2>FAQ</h2><div class="card"><b>{esc(q1)}</b><div class="sub" style="margin-top:6px">{esc(a1)}</div></div><div class="card"><b>{esc(q2)}</b><div class="sub" style="margin-top:6px">{esc(a2)}</div></div>{FOOTER}</div><script src="/cmdk.js" defer></script></body></html>"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    today = dt.date.today().isoformat()

    existing = {n.lower() for n in os.listdir(OUTDIR)} if os.path.isdir(OUTDIR) else set()
    written, skipped = 0, []
    for r in rows:
        if r.get("type") != "PDUFA" or str(r.get("st") or "").lower() in ("decided", "withdrawn"):
            continue
        d = str(r.get("d") or "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d) or d < today:
            continue
        drug = clean_name(r.get("name"))
        if not drug:
            skipped.append(str(r.get("name"))[:40])
            continue
        tk = str(r.get("t", "")).upper()
        slug = f"{tk}-{slugify(drug.split('(')[0].strip())}"
        if not slug.split("-", 1)[1:]:
            continue
        # 2026-10-10 (audit item 2): a drug with TWO pending applications got one page -- the slug
        # collision test fired before the "covered" check below, so giredestrant evERA (Dec 18) and
        # bezuclastinib SUMMIT (Dec 30) never got pages and the calendar sent readers to the sibling's
        # Nov 30 page. A hand-assigned _d.event_slug wins; otherwise, when {TK}-{drug} exists but does
        # not state THIS row's date, the slug gains the trial (or the name's parenthetical).
        import event_pages as EP
        es = (r.get("_d") or {}).get("event_slug")
        if es:
            slug = str(es)
        elif slug.lower() in existing:
            title, doc = EP.page_title(slug)
            if EP.page_carries_date(r, doc, title):
                continue
            # Disambiguate only for a TRUE sibling (another pending row of this ticker naming this
            # drug). A lone row whose page states an old date is fix_event_page_windows' job, not a
            # second page (neladalkib, day -> month on 10-10, must not spawn GSK-neladalkib-alkove-1).
            tok_ = EP.drug_token(r)
            if not any(x is not r and str(x.get("t") or "").upper() == tk and EP.drug_token(x) == tok_
                       for x in EP.pending_rows(rows, today)):
                continue
            trial = (r.get("_d") or {}).get("trial") or ""
            if not trial:
                m_ = re.search(r"\(([^()]{2,30})\)\s*$", str(r.get("name") or ""))
                trial = m_.group(1) if m_ else ""
            trial = re.sub(r"^\+\s*", "", trial)        # "(+ everolimus)" -> "everolimus"
            if not trial:
                continue
            slug = f"{slug}-{slugify(trial)}"
        if slug.lower() in existing:
            continue
        # brand/generic duplicate check: an existing page for this ticker that already NAMES this
        # drug covers the event even under a different slug (BAYRY-hyrnuo covers sevabertinib).
        # A hand-assigned or disambiguated slug is by definition NOT covered by the sibling's page.
        tok = re.sub(r"[^a-z0-9]", "", drug.split("(")[0].strip().lower())[:10]
        covered = False
        # 2026-10-24: a hand-assigned event_slug that happens to equal the default slug (RHHBY-gazyva for the SLE row) was
        # still run through the coverage test and declared covered by the sibling RHHBY-gazyva-pmn page; per the rule
        # above, a hand-assigned slug is never covered by another page.
        for name in (list(existing) if (not es and slug == f"{tk}-{slugify(drug.split('(')[0].strip())}") else []):
            if not name.startswith(tk.lower() + "-"):
                continue
            ep = os.path.join(OUTDIR, name, "index.html")
            try:
                body = open(ep, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            low = body.lower().replace("-", "")
            if not (tok and tok in low):
                continue
            # 2026-09-15: a page that merely MENTIONS the drug does not cover the event. PRAX's
            # relutrigine page names ulixacaltamide in its prose and COGT's SUMMIT page names
            # the PEAK combination, so neither second event ever got a page and the dataset sent
            # both to a page stating the other event's date. Covered means: the drug is in the
            # page's <title>, or the page states THIS row's date.
            ti = re.search(r"<title>(.*?)</title>", body, re.S)
            in_title = bool(ti and tok in ti.group(1).lower().replace("-", ""))
            states = re.search(r"PDUFA target date</span><b>(\d{4}-\d{2}-\d{2})", body) or \
                     re.search(r'"startDate":"(\d{4}-\d{2}-\d{2})', body)
            if in_title or (states and states.group(1) == d):
                covered = True
                break
        if covered:
            continue
        out = os.path.join(OUTDIR, slug)
        if a.dry_run:
            print(f"  would write /pdufa/{slug}  ({d})")
            written += 1
            continue
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page(r, slug))
        existing.add(slug.lower())
        written += 1
        print(f"  wrote /pdufa/{slug}  ({d} {r.get('dp') or 'day'})")

    if skipped:
        print(f"  rejected {len(skipped)} row(s) with non-drug names: {skipped[:4]}")
    print(f"per-event pages written: {written}; existing pages untouched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
