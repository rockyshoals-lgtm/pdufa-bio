# -*- coding: utf-8 -*-
"""inject_site_links.py -- internal links so Google finds the pages it has not indexed (audit 2026-11-11 order 2).

Google Search Console (Nov 8): 55 pages indexed, 1,568 "Discovered - currently not indexed". Requested indexing gets a
page in within a day (three pages proved it on Nov 10-11), so the pages are indexable; Google is not being led to
them. The homepage carried 61 internal links and none to the daily pages, the CRL database, the studies or the
next decisions' event pages. This writes four marker-bounded blocks, idempotently, from the dataset and the
published pages:

  1. SITELINKS on every page, above the footer: the hubs, the daily pages, the studies and /sitemap.
  2. LINKHUB on the homepage: REMOVED 2026-11-18 (design red team, change 8). It listed the next 12 goal dates and
     the last 10 decisions a second time under the board's own two lists (and disagreed with them: it had RHHBY's
     giredestrant, the board did not), then repeated SITELINKS word for word. The board's cards now link the event
     pages, and SITELINKS links /sitemap, so every page stays within 3 clicks (tests/test_reachability.py).
  3. RELATED on every leaf page: event pages link the six nearest other upcoming goal dates, their month and their
     ticker; decision pages the six decisions nearest in time, their year and ticker; drug and ticker pages their
     six alphabetical neighbours. Every leaf therefore gets about six inbound links from its peers.
  4. /sitemap: an HTML list of every URL in sitemap.xml, grouped by section, with each page's own title.

tests/test_reachability.py asserts every sitemap URL is within 3 clicks of / in the built HTML, no orphans, and a
median of at least 5 inbound links. Facts only, not investment advice.

    python inject_site_links.py [--dry-run]
"""
import argparse
import collections
import glob
import html
import io
import json
import os
import re
import sys

# 2026-11-26: guarded. quarantine_leads.cmd_apply now imports this module (#231), and
# tests/test_quarantine_not_blockade.py captures stdout in a StringIO, which has no reconfigure; the bare
# call raised AttributeError and blocked rebuild run 45769337687 at the guards.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

MON = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
       "december"]
SKIP = {"index_redesign.html", "preview.html", "ping.html", "holding.html", "app.html"}
esc = lambda s: html.escape(str(s or ""), quote=True)
A = 'style="color:#9ec5ff;text-decoration:none"'

SITE_LINKS = [
    ("FDA calendar 2026", "/calendar"), ("2027 PDUFA dates", "/calendar/2027"), ("FDA decisions today", "/fda-decisions-today"),
    # 2026-12-15 (search plan B2): the explainer had no site-wide link with the words searchers use. Google read Dec 14:
    # "what is a pdufa date" ranks the explainer; exact-phrase link text from every page tells crawlers what it answers
    ("What is a PDUFA date", "/learn/what-is-a-pdufa-date"),
    # 2026-12-08 (SEO thread): /calendar/2025 (208 decisions, demand "pdufa dates 2025") had no inbound link but /sitemap;
    # Google URL Inspection Dec 7: "URL is unknown to Google", referring page "None detected"
    ("2025 PDUFA calendar", "/calendar/2025"),
    # 2026-12-30 (year-end audit): build_year_archive.py writes /calendar/2026 on January 1, 2027 (the archive of a year
    # once it has ended). With no inbound link it was an orphan and tests/test_reachability.py blocked the rebuild.
    # Listed only once the page exists (page_exists), so nothing changes before then.
    ("2026 PDUFA calendar", "/calendar/2026"),
    ("This week", "/fda-approval-decisions-this-week"), ("This month", "/fda-this-month"),
    # 2026-11-21 (round 4, internal links): each of these had ONE inbound link site-wide
    ("PDUFA date changes", "/pdufa-date-changes"), ("Trial success rates", "/clinical-trial-success-rates"),
    ("Data coverage", "/coverage"),
    ("Decisions 2026", "/decisions/2026"), ("Decisions 2025", "/decisions/2025"), ("CRL database", "/crl"),
    # 2026-11-22: Google URL Inspection showed /crl/facts and /learn/what-is-a-crl "unknown to Google" and
    # /crl/companies "Discovered - currently not indexed" with no referring page; a sitewide link fixes discovery
    ("CRL facts", "/crl/facts"), ("CRLs by company", "/crl/companies"), ("What is a CRL", "/learn/what-is-a-crl"),
    ("FDA approvals by month", "/fda-approvals"),
    # 2026-11-23: new pages each had 2-3 inbound links; Google URL Inspection showed /fda-approvals/companies
    # "URL is unknown to Google" and /research/fda-approval-weekdays "Discovered - currently not indexed"
    ("FDA approvals by company", "/fda-approvals/companies"), ("FDA approvals by drug", "/fda-approvals/drugs"), ("FDA approvals by NDA type", "/fda-approvals/types"), ("Approval weekdays", "/research/fda-approval-weekdays"),
    ("CRL review clock", "/crl/review-clock"), ("Dataset changes", "/changes"),
    ("FDA approval letters", "/fda-approval-letters"), ("Decision timing study", "/research/fda-decision-timing"),
    # 2026-11-26: Google URL Inspection: /research/fda-decision-timing/since-2024 "Discovered - currently not indexed",
    # referring page "None detected"; it had 2 inbound links site-wide (the study hub and /sitemap)
    ("Early or late since 2024", "/research/fda-decision-timing/since-2024"),
    # 2027-01-01: this year's running count (build_decision_timing_year.py)
    ("Early or late in 2027", "/research/fda-decision-timing/2027"),
    ("Run-up study", "/runup-by-year"), ("FDA approval rate", "/fda-approval-rate"), ("Oncology readouts", "/readouts/oncology"),
    # 2026-11-26 (moat: earnings dates): the new /earnings hub, linked site-wide so its company pages sit 2 clicks from /
    ("Earnings dates", "/earnings"),
    # 2026-11-26 (moat: device decisions): FDA device approvals and De Novo grants since 2010, from FDA records
    ("Device approvals", "/devices/decisions"),
    ("Readouts", "/readouts"), ("Conferences", "/conferences"), ("Corrections", "/corrections"),
    # 2027-01-01 (David: "build out our ... mergers and acquisitions"): biotech deals with terms, status and sources
    ("Biotech mergers", "/acquisitions"),
    # 2027-01-02: Phase 3 primary results announced in 2025, each with its company release or SEC filing
    ("Phase 3 results 2025", "/research/phase-3-results-2025"),
    # 2027-01-02: every novel drug the FDA has approved since 2009, by year, from the FDA's own lists
    ("Novel drugs since 2009", "/fda-approvals/novel"),
    # 2026-12-06 (David's Dec 2 search audit, A9): /llms.txt, the site's guide for AI assistants, was linked only from
    # /developers; a site-wide link lets crawlers and assistants find it from any page (the homepage also sends a
    # Link header to it, pdufa_site_src/vercel.json)
    ("llms.txt for AI assistants", "/llms.txt"),
    ("All pages", "/sitemap"),
]

# 2026-11-26 (David: the "Browse pdufa.bio" row at the bottom "is not even"): the 30 links ran together as one
# dot-separated line that wrapped raggedly, and on the homepage its header-nav rules (nav{display:flex},
# nav a{padding:7px 11px}) turned every dot into a stray flex item. The links now sit in six labelled columns; the
# layout lives in inject_mobile_polish.py's stylesheet (.pd-browse). Every SITE_LINKS href belongs to one group;
# tests/test_browse_footer.py fails if one does not.
SITE_GROUPS = [
    ("Calendar", ["/calendar", "/calendar/2027", "/calendar/2026", "/calendar/2025", "/fda-decisions-today", "/fda-approval-decisions-this-week",
                  "/fda-this-month", "/earnings", "/acquisitions", "/learn/what-is-a-pdufa-date"]),
    ("Decisions", ["/decisions/2026", "/decisions/2025", "/pdufa-date-changes", "/fda-approval-letters",
                   "/fda-approval-rate"]),
    ("Approvals", ["/fda-approvals", "/fda-approvals/novel", "/fda-approvals/companies", "/fda-approvals/drugs", "/fda-approvals/types",
                   "/research/fda-approval-weekdays", "/devices/decisions"]),
    ("CRLs", ["/crl", "/crl/facts", "/crl/companies", "/crl/review-clock", "/learn/what-is-a-crl"]),
    ("Trials", ["/readouts", "/readouts/oncology", "/research/phase-3-results-2025", "/conferences", "/clinical-trial-success-rates"]),
    ("Studies and data", ["/research/fda-decision-timing", "/research/fda-decision-timing/since-2024", "/research/fda-decision-timing/2027", "/runup-by-year", "/coverage", "/changes", "/corrections",
                          "/llms.txt"]),
]
SITE_LAST = "/sitemap"   # "All pages" closes the block on a line of its own


def shown_date(r):
    """The date as its source gave it: a day, or the period for month/quarter rows ("Nov 2026", "Q4 2026")."""
    d = str(r.get("d") or "")
    dp = r.get("dp") or "day"
    if dp == "month" and len(d) >= 7:
        return f"{MON[int(d[5:7]) - 1][:3].capitalize()} {d[:4]}"
    if dp == "quarter" and len(d) >= 7:
        return f"Q{(int(d[5:7]) - 1) // 3 + 1} {d[:4]}"
    if dp == "year" and len(d) >= 4:
        return d[:4]
    return d


def page_exists(href):
    if href in ("/", "/sitemap"):   # /sitemap is written by this script
        return True
    if href.endswith(".txt"):       # a file served as itself, like /llms.txt
        return os.path.isfile(os.path.join(SITE, *href.strip("/").split("/")))
    return os.path.exists(os.path.join(SITE, *href.strip("/").split("/"), "index.html"))


def all_pages():
    for p in glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True):
        rel = os.path.relpath(p, SITE).replace(os.sep, "/")
        if rel.startswith(("_", "api/")) or "/_" in rel:
            continue
        yield p, "/" + rel[:-len("index.html")].rstrip("/")


def put(doc, b, e, block, before=("<footer", '<div class="legal"', "</body>")):
    if b in doc:
        return re.sub(re.escape(b) + ".*?" + re.escape(e), lambda _: block, doc, flags=re.S)
    for anchor in before:
        k = doc.find(anchor)
        if k >= 0:
            return doc[:k] + block + doc[k:]
    return doc


def browse_block(items, b, e):
    """The site-wide "Browse pdufa.bio" block: SITE_LINKS in their SITE_GROUPS columns, "All pages" last. A link
    in no group (one added to SITE_LINKS alone) joins the last column rather than vanish."""
    title = dict((h, t) for t, h in items)
    grouped = {h for _, hs in SITE_GROUPS for h in hs} | {SITE_LAST}
    stray = [h for _, h in items if h not in grouped]
    cols = []
    for i, (g, hs) in enumerate(SITE_GROUPS):
        hs = [h for h in hs if h in title] + (stray if i == len(SITE_GROUPS) - 1 else [])
        if hs:
            cols.append(f'<div><div class="pd-bgt">{esc(g)}</div>'
                        + "".join(f'<a href="{h}">{esc(title[h])}</a>' for h in hs) + "</div>")
    last = (f'<a class="pd-ball" href="{SITE_LAST}">{esc(title[SITE_LAST])} &rarr;</a>' if SITE_LAST in title else "")
    return (f'{b}<nav aria-label="Browse pdufa.bio" class="pd-browse"><div class="pd-bh">Browse pdufa.bio</div>'
            f'<div class="pd-bg">{"".join(cols)}</div>{last}</nav>{e}')


def browse_for(u):
    """The Browse block for page u: every SITE_LINKS page that exists, except u itself."""
    return browse_block([(t, h) for t, h in SITE_LINKS if page_exists(h) and h != u],
                        "<!--SITELINKS:BEGIN-->", "<!--SITELINKS:END-->")


def refresh_browse(doc, u):
    """A page that already carries the Browse block gets it in the current layout; any other page is unchanged.
    2026-11-26: quarantine_leads.py restores a held row's pages from the last commit, which can predate a change to
    this block (run 540 put the old dotted row back on /ticker/VRTX and /pdufa/VRTX-povetacicept and
    tests/test_browse_footer.py blocked the deploy), so it calls this on every page it restores."""
    if "<!--SITELINKS:BEGIN-->" not in doc:
        return doc
    return put(doc, "<!--SITELINKS:BEGIN-->", "<!--SITELINKS:END-->", browse_for(u))


def nav_block(title, items, b, e):
    links = " &middot; ".join(f'<a href="{h}" {A}>{esc(t)}</a>' for t, h in items)
    return (f'{b}<nav aria-label="{esc(title)}" style="margin:22px 0 6px;padding-top:12px;border-top:1px solid #1a3358;'
            f'font-size:13px;line-height:1.9;color:#94a9c9"><b style="color:#cfe0f5">{esc(title)}:</b> {links}</nav>{e}')


def title_of(doc):
    m = re.search(r"<title>(.*?)</title>", doc, re.S)
    return html.unescape(re.sub(r"\s*\|\s*pdufa\.bio\s*$", "", m.group(1).strip())) if m else ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    today = eastern_today().isoformat()
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8").read()
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    pages = dict((u, p) for p, u in all_pages() if os.path.basename(os.path.dirname(p)) + "/index.html" not in SKIP)
    docs = {u: io.open(p, encoding="utf-8", errors="replace").read() for u, p in pages.items()}
    noindex = {u for u, d in docs.items() if re.search(r'<meta name="robots" content="[^"]*noindex', d)}
    live = lambda u: u in docs and u not in noindex

    # ---- upcoming event pages (by goal date) and decision pages (by date)
    # A month- or quarter-precision row carries a sentinel day (the period's last day) in "d" for sorting only; it is
    # shown as its period ("Nov 2026"), never as a day the source did not give (2026-11-17 currency audit).
    up = sorted({(r["d"], r["url"], r["t"], re.sub(r"\s+-\s+.*$", "", str(r.get("name") or ""))[:60])
                 for r in rows if r.get("type") == "PDUFA" and r.get("st") in ("Upcoming", "Awaiting")
                 and str(r.get("url") or "").startswith("/pdufa/") and str(r.get("d") or "") >= today
                 and live(r["url"])})
    shown = {r["url"]: shown_date(r) for r in rows if str(r.get("url") or "").startswith("/pdufa/")
             and r.get("st") in ("Upcoming", "Awaiting")}
    # 2026-12-22: a quarter- or year-precision goal is on no month page, so its leaf links the year hub's list of
    # period-only goals instead of the month its sort-key day falls in ("All June 2027" for a Q2 2027 goal).
    period_only = {r["url"] for r in rows if str(r.get("url") or "").startswith("/pdufa/")
                   and r.get("st") in ("Upcoming", "Awaiting") and str(r.get("dp") or "day") != "day"}
    dec_doc = docs.get("/decisions", "")
    decs = sorted({(m.group(2), m.group(1), m.group(3)) for m in re.finditer(
        r'<a class="row" href="(/fda-decision/([A-Z0-9.]+-\d{4}-\d{2}-\d{2}))"><div class="t">(?:[^<]|<span[^>]*>[^<]*</span>)*</div><div class="d">'
        r'(?:<span[^>]*>[^<]*</span>:\s*)?([^<]*)</div>', dec_doc)})
    # 2026-11-17: some archive rows carry a placeholder ("source-verified", "primary-sourced") where a drug name
    # belongs. Such a link takes the drug from the decision page's own <title> ("YUVIWEL (navepegritide) Approved
    # Feb 27, 2026 | ...") and is otherwise labelled "FDA decision". Rows the archive marks "price-only" (outcome
    # inferred from the share price, never verified) are not linked at all. A long name is cut at a word, with "...".
    # The date shown is the FDA action day where the record holds one that differs from the page's announcement day.
    from calendar_decided_rows_once import action_dates  # noqa: E402
    fad = action_dates()

    def drug_label(u, d):
        x = html.unescape(d).strip()
        if x.lower() in ("", "source-verified", "primary-sourced"):
            ttl = re.search(r"<title>([^<|]*)", docs.get(u, ""))
            m = re.match(r"(.+?) (?:Approved|CRL|Complete Response)\b", ttl.group(1).strip()) if ttl else None
            x = m.group(1) if m and not re.match(r"^[A-Z0-9./]+ FDA Decision", m.group(1)) else "FDA decision"
        if len(x) > 60:
            x = x[:60].rsplit(" ", 1)[0].rstrip(" ,;:-(") + "\u2026"
        return x

    decs = [(fad.get(u, k[-10:]), u, k.rsplit("-", 3)[0], drug_label(u, d))
            for k, u, d in decs if live(u) and "price-only" not in d.lower()]   # an inferred outcome is never linked as a decision
    decs.sort()

    out, n_rel = {}, 0
    # ---- RELATED on leaves
    up_idx = {u: i for i, (_, u, _, _) in enumerate(up)}
    dec_idx = {u: i for i, (_, u, _, _) in enumerate(decs)}
    fam = collections.defaultdict(list)
    for u in sorted(docs):
        parts = u.strip("/").split("/")
        if len(parts) == 2 and parts[0] in ("drug", "ticker", "conference", "condition") and live(u):
            fam[parts[0]].append(u)
    browse = browse_for
    for u, doc in docs.items():
        if u in noindex:
            # 2026-11-26: a noindex page gets no new links, but one that already carries the Browse block (14 retired
            # ticker and event pages) keeps it in the current layout rather than the old dotted row.
            if "<!--SITELINKS:BEGIN-->" in doc:
                out[u] = put(doc, "<!--SITELINKS:BEGIN-->", "<!--SITELINKS:END-->", browse(u))
            continue
        items = []
        if u in up_idx:
            i = up_idx[u]
            near = [x for x in up[max(0, i - 3):i + 4] if x[1] != u][:6]
            items = [(f"{t} {shown.get(h, d)}: {nm}", h) for d, h, t, nm in near]
            d0, t0 = up[i][0], up[i][2]
            per = ((f"All {d0[:4]} PDUFA dates", f"/calendar/{d0[:4]}#windows") if u in period_only else
                   (f"All {MON[int(d0[5:7]) - 1].capitalize()} {d0[:4]} PDUFA dates", f"/calendar/{d0[:4]}/{MON[int(d0[5:7]) - 1]}"))
            for t_, h_ in (per, (f"{t0} catalyst hub", f"/ticker/{t0}")):
                if page_exists(h_.split("#")[0]):
                    items.append((t_, h_))
            title = "Other upcoming FDA decisions"
        elif u in dec_idx:
            i = dec_idx[u]
            near = [x for x in decs[max(0, i - 3):i + 4] if x[1] != u][:6]
            items = [(f"{t} {d}: {nm}", h) for d, h, t, nm in near]
            d0, t0 = decs[i][0], decs[i][2]
            for t_, h_ in ((f"All FDA decisions in {d0[:4]}", f"/decisions/{d0[:4]}"), (f"{t0} catalyst hub", f"/ticker/{t0}")):
                if page_exists(h_):
                    items.append((t_, h_))
            title = "FDA decisions near this one"
        else:
            parts = u.strip("/").split("/")
            if len(parts) == 2 and parts[0] in fam:
                lst = fam[parts[0]]
                if u in lst:
                    i = lst.index(u)
                    near = [x for x in lst[max(0, i - 3):i + 4] if x != u][:6]
                    items = [(title_of(docs[x])[:60] or x, x) for x in near]
                    title = {"drug": "Other drugs", "ticker": "Other companies", "conference": "Other conferences",
                             "condition": "Other conditions"}[parts[0]]
        new = doc
        if not items and u.startswith("/pdufa/") and "<!--RELATED:BEGIN-->" in new:
            # 2026-11-17 red team: a page that has left the upcoming list kept the block written when it was on it,
            # with dates that have since moved (GSK 2026-11-30 on /pdufa/RHHBY-gazyva-pmn). A stale list is removed.
            new = re.sub(r"<!--RELATED:BEGIN-->.*?<!--RELATED:END-->", "", new, flags=re.S)
        if items:
            new = put(new, "<!--RELATED:BEGIN-->", "<!--RELATED:END-->",
                      nav_block(title, items, "<!--RELATED:BEGIN-->", "<!--RELATED:END-->"))
            n_rel += 1
        new = put(new, "<!--SITELINKS:BEGIN-->", "<!--SITELINKS:END-->", browse(u))
        out[u] = new

    # ---- LINKHUB: removed from the homepage (change 8); take out a block an older build left
    hp = out.get("/") or docs.get("/")
    if hp is not None and "<!--LINKHUB:BEGIN-->" in hp:
        out["/"] = re.sub(r"<!--LINKHUB:BEGIN-->.*?<!--LINKHUB:END-->", "", hp, flags=re.S)

    def ul(items):
        return "<ul style=\"margin:6px 0 0;padding-left:18px;line-height:1.8\">" + "".join(
            f'<li><a href="{h}" {A}>{esc(t)}</a></li>' for t, h in items) + "</ul>"

    # ---- /sitemap (HTML)
    sm = io.open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
    locs = [re.sub(r"^https://www\.pdufa\.bio", "", x).rstrip("/") or "/" for x in re.findall(r"<loc>([^<]+)</loc>", sm)]
    groups = collections.OrderedDict()
    label = {"pdufa": "FDA decision dates (event pages)", "fda-decision": "FDA decisions", "drug": "Drugs",
             "ticker": "Companies", "calendar": "Calendar months", "conference": "Conferences", "readouts": "Readouts",
             "research": "Research", "learn": "Learn", "decisions": "Decision archives", "crl": "Complete response letters",
             "condition": "Conditions"}
    for u in sorted(set(locs) | {"/sitemap"}, key=lambda x: (x.split("/")[1] if x != "/" else "", x)):
        if u not in docs or u in noindex:
            continue
        sec = u.split("/")[1] if u != "/" else ""
        groups.setdefault(label.get(sec, "Site"), []).append(u)
    body = "".join(f'<h2 style="font-size:17px;color:#e3ba5e;margin:22px 0 6px">{esc(g)} &middot; {len(us)}</h2>'
                   + ul([(title_of(docs.get(x, "")) or x, x) for x in us]) for g, us in groups.items())
    n_sm = sum(len(v) for v in groups.values())
    tpl = docs.get("/methodology") or ""
    if tpl:
        head = tpl[:tpl.index("<h1")] if "<h1" in tpl else ""
        head = re.sub(r"<title>.*?</title>", f"<title>All pages on pdufa.bio: {n_sm} pages by section | pdufa.bio</title>",
                      head, count=1, flags=re.S)
        head = re.sub(r'(<meta name="description" content=")[^"]*(")',
                      lambda m: m.group(1) + f"Every page on pdufa.bio, {n_sm} in all, grouped by section: FDA decision "
                      "dates, decisions, drugs, companies, calendar months, conferences and research." + m.group(2), head)
        for pat in (r'(<link rel="canonical" href=")[^"]*(")', r'(<meta property="og:url" content=")[^"]*(")'):
            head = re.sub(pat, lambda m: m.group(1) + "https://www.pdufa.bio/sitemap" + m.group(2), head)
        head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", head, flags=re.S)
        head = re.sub(r"<!--DMOD:BEGIN-->.*?<!--DMOD:END-->", "", head, flags=re.S)
        bc = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.pdufa.bio/"},
            {"@type": "ListItem", "position": 2, "name": "All pages", "item": "https://www.pdufa.bio/sitemap"}]})
        head = head.replace("</head>", f'<script type="application/ld+json">{bc}</script></head>', 1)
        foot = tpl[tpl.index("<footer"):] if "<footer" in tpl else "</div></body></html>"
        foot = re.sub(r"<!--SITELINKS:BEGIN-->.*?<!--SITELINKS:END-->", "", foot, flags=re.S)
        out["/sitemap"] = (head + f"<h1>All pages on pdufa.bio</h1><p class=\"sub\">Every page in the sitemap, {n_sm} "
                           f"in all, grouped by section, each under its own title. The <a href=\"/sitemap.xml\" {A}>XML "
                           f"sitemap</a> carries the same list for crawlers.</p>" + body + foot)

    if not a.dry_run:
        for u, doc in out.items():
            if u == "/sitemap":
                os.makedirs(os.path.join(SITE, "sitemap"), exist_ok=True)
                p = os.path.join(SITE, "sitemap", "index.html")
            else:
                p = pages[u]
            if doc != docs.get(u):
                io.open(p, "w", encoding="utf-8").write(doc)
    print(f"site links: SITELINKS on {len(out) - 1} page(s); RELATED on {n_rel}; /sitemap {n_sm} pages"
          + (" [dry run]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

