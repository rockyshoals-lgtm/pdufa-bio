# -*- coding: utf-8 -*-
"""build_sitemap.py -- regenerate sitemap.xml from the pages that actually exist on disk.

The problem this fixes: the sitemap was a stale static list. It carried 145 of the 448 live
/fda-decision/ pages -- 303 were missing, including every July 2026 decision (VTRS, OTLK, OTSKY, MRK).
The newest decision URL in it was from late June. Those are the freshest, most linkable pages on the
site, and they were invisible to the one file Google uses to prioritise recrawl.

The durable fix is to stop maintaining a list: walk pdufa_site_src for index.html files and emit one
URL per real page.

<lastmod> comes from git history, NOT the filesystem mtime. That distinction is the whole point:
actions/checkout writes every file fresh, so in CI every mtime is the checkout time, and the sitemap
was telling Google that all 430 pages changed today, every single day. Two costs, both real:

  * Google says explicitly that it ignores lastmod on sites where it finds the value untrustworthy.
    A sitemap where everything changed today, forever, is the canonical example. We were spending our
    credibility to say nothing.
  * ping_search_engines.py submits "recently changed" URLs to IndexNow. With every date equal to
    today, that meant re-pushing all 430 URLs nightly, which its own docstring warns is how you train
    Bing and Yandex to ignore you.

The last commit that touched a file is the honest answer to "when did this page last change", and it
survives a fresh checkout. Untracked/new files fall back to mtime, capped at today.

Excluded: anything robots.txt disallows (/today, /app), plus internal/backup artifacts.

    python build_sitemap.py [--dry-run]
"""
import argparse, hashlib, json, os, re, subprocess, sys
import datetime as dt

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
OUT = os.path.join(SITE, "sitemap.xml")
BASE = "https://www.pdufa.bio"

SKIP_DIRS = {"api", "fonts", ".well-known", "_next", "assets", "img", "images"}
NOINDEX = re.compile(r'name="robots"[^>]*content="[^"]*noindex', re.I)
SKIP_PAT = re.compile(r'(^|/)_'                       # any backup / retired path segment
                      r'|(^|/)(today|app|login|account|preview|index_redesign|ping|holding|changelog)\b'
                      r'|\.bak|\.tmp'
                      r'|_bak(/|$)', re.I)                 # 2026-11-17: /pdufa/COGT-bezuclastinib-summit/summit_bak was listed

# UTC, not local. The timestamp recorded alongside this is UTC, and CI runs UTC, so a local
# build using a local date produced pages whose ts (04:10 UTC on the 8th) sat in the "future"
# relative to their own date (the 7th, local). One clock for the whole pipeline removes a class of
# bug that only ever shows up in the evening.
# Audit 2026-09-07 C2: the first build to straddle UTC midnight (03:47Z = 23:47 ET Sept 6)
# printed "Updated September 7" from this UTC date while /calendar's lede said September 6 from
# site_dates. The site declares Eastern (CLAUDE.md rule 1), so the content-change DATE is the
# Eastern date, from site_dates like every other stamper; the paired ts is written in Eastern
# with its offset so ts[:10] == date and the consistency repair below never fires on it.
from site_dates import eastern_today as _eastern_today, _ET as _EASTERN
from thin_pages import is_thin  # 2026-12-24: earnings and single-day CRL pages (draft, see thin_pages.py)
TODAY = _eastern_today().isoformat()
_GIT_DATES = None
_STATE = None
STATE_F = os.path.join(HERE, "_sitemap_lastmod.json")


def git_dates():
    """path (relative to SITE) -> date of the last commit that touched it.

    One `git log --name-only` walk builds the whole map, rather than 430 subprocess calls. Newest
    commits come first, so the first date seen for a path is its last change.
    """
    global _GIT_DATES
    if _GIT_DATES is not None:
        return _GIT_DATES
    out = {}
    try:
        p = subprocess.run(["git", "log", "--format=@%cs", "--name-only", "--", "pdufa_site_src"],
                           cwd=HERE, capture_output=True, text=True, timeout=120)
        cur = None
        for line in p.stdout.splitlines():
            if line.startswith("@"):
                cur = line[1:].strip()
            elif line.endswith(".html") and cur and line not in out:
                out[line] = cur
    except Exception as e:
        print(f"  note: git history unavailable ({type(e).__name__}); falling back to file mtimes. "
              f"In CI that yields today's date for every page, which is not a truthful lastmod.")
    _GIT_DATES = out
    return out


# Boilerplate that appears on every page. A change confined to these is a template change, not a
# content change, and must not advance lastmod.
#
# This is the second version of this logic. The first marked any file with uncommitted changes as
# modified today, which was right until a site-wide nav rebuild touched 846 pages at once and the
# sitemap went straight back to claiming 99.8% of URLs changed today. That is the same
# credibility-burning signal the git-history fix was written to remove, arriving by a different
# route. Google's guidance is that lastmod reflects the last SIGNIFICANT change, and swapping the
# nav on every page is not one.
BOILER = [
    re.compile(r"<!--NAVC:BEGIN-->.*?<!--NAVC:END-->", re.S),
    # 2026-11-05: the mobile menu button and its stylesheet (inject_mobile_nav.py) are nav chrome too.
    re.compile(r'<button class="pd-burger".*?</button>', re.S),
    re.compile(r'<style id="navpolish">.*?</style>', re.S),
    # Template furniture added site-wide. The freshness stamp is deliberately constant markup, and
    # the company index is generated from the rows already on the page, so neither is new content
    # about the subject. Counting them would mark all 850 pages as changed on any sweep.
    re.compile(r"<!--FRESH:BEGIN-->.*?<!--FRESH:END-->", re.S),
    # 2026-11-11: inject_site_links.py's site-wide Browse row and peer links are navigation, not page content.
    re.compile(r"<!--(SITELINKS|RELATED|LINKHUB):BEGIN-->.*?<!--\1:END-->", re.S),
    re.compile(r"<!--TICKERIDX:BEGIN-->.*?<!--TICKERIDX:END-->", re.S),
    # 2026-12-20: build_follow.py's Follow strip and What's next block are navigation (the ticker's next dates and the
    # site's next goal dates), rebuilt every run; counting them would move lastmod on ~1,000 pages with no new content.
    re.compile(r"<!--FOLLOW:B-->.*?<!--FOLLOW:E-->", re.S),
    re.compile(r"<!--CHG:B-->.*?<!--CHG:E-->", re.S),   # 2026-12-24 Latest additions box (build_changes_box.py)
    # The modification date itself, in both the meta block and the JSON-LD. This one is not
    # optional: the date is DERIVED from this hash, so if it also fed back into it, every build
    # would see a new hash, advance the date, rewrite it, and the date would climb every night
    # while nothing real changed. That is the same runaway the nav sweep and the freshness stamp
    # each caused once.
    re.compile(r"<!--DMOD:BEGIN-->.*?<!--DMOD:END-->", re.S),
    # Audit 2026-10-13 order 3: the stamp key is usually the LAST key in the node, so stripping
    # `"dateModified":"..."` with only a trailing `,?` left a dangling `,}`; the stripped page then
    # hashed differently from the same page before the stamp was written, and ~1,000 unchanged pages
    # advanced their lastmod on 10-11. Strip the preceding comma too, and the og/article metas.
    re.compile(r',?\s*"date(?:Modified|Published)"\s*:\s*"[^"]*",?'),
    re.compile(r'<meta property="(?:og:updated_time|article:modified_time)"[^>]*>'),
    re.compile(r'<style id="(navcanon|navpolish|typesys|mobilepolish|navmatch)">.*?</style>', re.S),
    # 2026-11-18 (design red team, change 11): inject_site_type.py adds the site fonts and the logo mark to ~1,400
    # pages that lacked them, inside these markers; rebuild_nav.py's navmatch style sizes the dropdown buttons.
    re.compile(r'<!--TYPE:B-->.*?<!--TYPE:E-->|<!--LM:B-->.*?<!--LM:E-->', re.S),
    # 2026-11-17: inject_mobile_polish.py wraps wide tables in a scroll box on ~2,000 pages in one sweep. Layout
    # chrome, not content: strip the two marker-tagged halves so the table inside hashes exactly as before.
    re.compile(r'<!--TW:B--><div class="pd-tw">|</div><!--TW:E-->'),
    # inject_mobile_polish.py's calendar jump link and its target id move as months close; not a content change
    re.compile(r'<!--JUMP:BEGIN-->.*?<!--JUMP:END-->|<!--JUMP:B-->.*?<!--JUMP:E-->', re.S),
    re.compile(r'<!--CX:B--><div class="pd-cx" style="--cxw:\d+px">|</div><!--CX:E-->'),
    # inject_mobile_polish.py 13: the phone-sized copy of a chart is a second drawing of the same content
    re.compile(r'<!--PH:B--><div class="pd-ph">|<svg class="pd-phs".*?</svg></div><!--PH:E-->', re.S),
    re.compile(r"<nav[^>]*>.*?</nav>", re.S),
    re.compile(r'<div class="nav">.*?</div>', re.S),
    re.compile(r'<div class="legal".*?</div>', re.S),
    re.compile(r"<footer.*?</footer>", re.S),
    # Favicon / touch-icon links (2026-09-06): normalize_icons.py rewrote them on all 1,881
    # pages in one sweep and the sitemap claimed 100% of URLs changed that day -- the third
    # arrival of the same runaway by a third route. An icon link is chrome, not content.
    re.compile(r'<link rel="(?:icon|apple-touch-icon|shortcut icon)"[^>]*>'),
    # 2026-10-22: twitter:image (the site card) was added to ~1,500 pages in one sweep; it is chrome, not content, and
    # without this line every one of them would claim a content change the day it landed (the fourth route). og:image
    # is deliberately NOT stripped: ~1,000 pages already carried it, so stripping it would itself move their hash.
    re.compile(r'<meta name="twitter:image"[^>]*>'),
    # 2026-10-24: the decision pages' NewsArticle block (inject_decision_article_schema.py) restates the title,
    # description and dates already on the page; a change to how it is derived is not a change to the page.
    re.compile(r'<script type="application/ld\+json" id="ld-article">.*?</script>', re.S),
    # 2026-12-15: inject_analytics.py's Google Analytics tag and its footer link go on or off on ~3,600 pages in one
    # sweep. Site chrome, not content: without this every page would claim a change the day the tag was switched on.
    # No page carried either block when this line landed, so the hash definition is unchanged.
    re.compile(r"<!--(GA4|PRIV):BEGIN-->.*?<!--\1:END-->\n?", re.S),
    # 2026-12-20 (Bing News readiness): add_og_tags.py's default site image, marked. Chrome, not content; no page
    # carried the marker when this line landed, so the hash definition is unchanged.
    re.compile(r"<!--OGI:B-->.*?<!--OGI:E-->", re.S),
]


# 2026-11-18 (Google SEO): site-wide statistics and countdowns that are restated on hundreds of pages.
# The run-up study's size ("study of 1,885 FDA decisions", "(n=897)", "1,885-decision run-up study"), the
# market-cap cohort medians quoted beside it, and the "in 16 days" / "166 business days" countdowns change
# whenever ONE decision joins the study or a day passes. Hashed as content, they moved lastmod (and the
# visible "Page updated" stamp and dateModified, which read this state) on 497 of 1,799 pages between the
# Nov 12 and Nov 13 refreshes, when 48 pages had changed about their own subject. A sitemap where a third
# of the site "changed today" every day is the untrustworthy lastmod Google says it ignores, and
# Search Console showed 1,588 URLs discovered but never crawled. The NUMBER is masked, not the sentence:
# a reworded or added sentence still counts as a change, and so does anything about the page's subject
# (a new decision row, a moved date, a 13F filing, the stock's own measured run-up). The page itself
# still shows the current figures; only the date we claim it changed stops moving for them.
_PCT = r"-?\d+(?:\.\d+)?%"
VOLATILE = [
    (re.compile(r"(study of )\d[\d,]*( FDA decisions)"), r"\1#\2"),
    (re.compile(r"(built on )\d[\d,]*( decisions)"), r"\1#\2"),
    (re.compile(r"\d[\d,]*(-decision run-up study)"), r"#\1"),
    (re.compile(r"(across )\d[\d,]*( past decisions)"), r"\1#\2"),
    (re.compile(r"\(\d[\d,]*( (?:nano|micro|small|mid|large|mega)-cap decisions in our)"), r"(#\1"),
    (re.compile(_PCT + r" median \(n=\d[\d,]*\)"), "#% median (n=#)"),
    (re.compile(r"(median decision-day move of )" + _PCT), r"\1#%"),
    (re.compile(r"(median peak from T-120 was )" + _PCT), r"\1#%"),
    (re.compile(r"(median move to the day before the decision was )" + _PCT), r"\1#%"),
    (re.compile(r"(the median stock rose )" + _PCT), r"\1#%"),
    (re.compile(r"(but was only )" + _PCT + r"( higher the day before)"), r"\1#%\2"),
    # 2026-11-19: the row countdown also carries its goal date (data-due, for the view-time recount) and reads "today"
    # or "tomorrow" on its last two days. The date already shows beside it, so only the words are masked.
    (re.compile(r'<span class="up"(?: data-due="[^"]*")?>(?:in \d+ days?|today|tomorrow)</span>'),
     '<span class="up">in # days</span>'),
    (re.compile(r"\d+( business days to decision)"), r"#\1"),
    (re.compile(r"(<span>Business days away</span><b>)\d+(</b>)"), r"\1#\2"),
    (re.compile(r"\d+ of 120 sessions elapsed, \d+ to go"), "# of 120 sessions elapsed, # to go"),
]
# 2026-11-18 (design red team, change 12): inject_a11y.py adds a skip link and its target, a style block, names on
# role="img" charts and sparklines, a live-region role on the screener count, and puts back the marker on FAQ
# <summary> elements (list-style:none taken out of their inline style), on every public page in one sweep. That is
# how the page is read, not what it says, and without this every one of ~1,800 URLs claimed a content change the
# day it landed (tests/test_sitemap_lastmod.py: "every one of 1,796 URLs carries the same lastmod"). Hashed with
# that markup taken out, the same way on both sides, so a page hashes alike before and after the pass.
A11Y = [
    (re.compile(r'<style id="pd-a11y">.*?</style>', re.S), ""),
    (re.compile(r"<!--SKIPT?:B-->.*?<!--SKIPT?:E-->", re.S), ""),
    (re.compile(r'(<div class="meta" id="meta") role="status" aria-live="polite"'), r"\1"),
    (re.compile(r"<title>Share price[^<]*</title>"), ""),
]
_SVG_OPEN = re.compile(r"<svg\b[^>]*>")
_SUMMARY = re.compile(r"<summary\b[^>]*>")


def _unlabelled(html):
    for rx, rep in A11Y:
        html = rx.sub(rep, html)
    html = _SVG_OPEN.sub(lambda m: re.sub(r'\s(?:aria-label="[^"]*"|role="img")', "", m.group(0)), html)
    return _SUMMARY.sub(lambda m: re.sub(r'\s*;?\s*list-style(?:-type)?:\s*none\s*;?', "", m.group(0))
                        .replace(' style=""', ""), html)


# Bumped when the hash definition changes, so the first run under a new definition can tell "the
# definition changed" apart from "the page changed" (see last_changed). Never reuse a number.
# 3: 2026-11-18, the accessibility markup above is taken out.
# 4: 2026-12-31, the day we re-read a source that says what it said before (CHECKED below).
HASH_VERSION = 4

# 2026-12-31 (David: "index as much as possible"): every night 330 to 400 pages told Google they had changed because one
# date on them is the day we last re-read the same record: "From Drugs@FDA, ... read December 31, 2026" on 215 decision
# pages (some decided in early 2025), the device lists' "read", "Page updated" on the FDA application pages, "no topline
# found as of" on readout months, and "As of" on a calendar month whose goal dates are all decided. The same pages went
# to Bing each night as changed. Only that date is masked, and only in those sentences: a new label, a moved date, a new
# row or a result still counts. Live lists (home, /calendar, today, this week, a month with a date ahead) keep theirs,
# because what they say is true of that day. The pages still show the date.
_DAY = r"(?:[A-Z][a-z]{2,8} \d{1,2}, \d{4}|\d{4}-\d\d-\d\d)"
CHECKED = [
    (re.compile(r"(From Drugs@FDA, the FDA(?:&#x27;|&#39;|'|\u2019)s database of approved drugs, read )" + _DAY), r"\1#"),
    (re.compile(r"(\(content current as of " + _DAY + r", read )" + _DAY), r"\1#"),
    (re.compile(r"(Page updated )" + _DAY + r"(\. FDA records:)"), r"\1#\2"),
    (re.compile(r"(no topline found as of )" + _DAY), r"\1#"),
    (re.compile(r"As of " + _DAY + r"(, pdufa\.bio lists (\d+) FDA decision dates? in [A-Z][a-z]+ \d{4}\. \2 (?:have|has) already been decided)"),
     r"As of #\1"),
]


def _strip_boiler(html):
    for rx in BOILER:
        html = rx.sub("", html)
    return html


def _digest(html):
    return hashlib.sha1(re.sub(r"\s+", " ", html).encode("utf-8", "replace")).hexdigest()[:16]


def _unshaped(html):
    """2026-11-18 (design change 7): shape_calendar.py reorders /calendar last in the build, and this script runs once
    before it and once after. Hash the page in its date order both times, so the reordering alone is not a change."""
    if "<!--CALSHAPE:" in html:
        import shape_calendar
        html = shape_calendar.unshape(html)
    return html


def content_hash_v1(html):
    """The pre-2026-11-18 definition (furniture only). Kept to migrate state written under it."""
    return _digest(_strip_boiler(_unshaped(html)))


def content_hash_v2(html):
    """The 2026-11-18 definition before the accessibility pass (furniture and site-wide statistics). Kept to migrate
    state written under it."""
    html = _strip_boiler(_unshaped(html))
    for rx, rep in VOLATILE:
        html = rx.sub(rep, html)
    return _digest(html)


def content_hash_v3(html):
    """The definition from 2026-11-18 to 2026-12-31 (furniture, site-wide statistics, accessibility markup). Kept to
    migrate state written under it."""
    return content_hash_v2(_unlabelled(html))


def content_hash(html):
    """Hash of the page with template furniture, site-wide statistics, accessibility markup and the day a source was
    last re-read removed, so lastmod tracks a change to what the page says about its own subject."""
    for rx, rep in CHECKED:
        html = rx.sub(rep, html)
    return content_hash_v3(html)


# the definition a state entry was written under, by its "hv" (no "hv": the first definition)
PREVIOUS = {2: content_hash_v2, 3: content_hash_v3}


_HEAD_BLOBS = None


def head_version(key):
    """The page as last committed (HEAD), or None. Used once per page, on the first run after the
    hash definition changes, to ask whether the page changed under the NEW definition."""
    global _HEAD_BLOBS
    if _HEAD_BLOBS is None:
        _HEAD_BLOBS = {}
    if key in _HEAD_BLOBS:
        return _HEAD_BLOBS[key]
    try:
        p = subprocess.run(["git", "show", f"HEAD:{key}"], cwd=HERE, capture_output=True, timeout=30)
        out = p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None
    except Exception:
        out = None
    _HEAD_BLOBS[key] = out
    return out


def load_state():
    global _STATE
    if _STATE is None:
        try:
            _STATE = json.load(open(STATE_F, encoding="utf-8"))
        except Exception:
            _STATE = {}
    return _STATE


def last_changed(rel, full, html):
    """Date this page's CONTENT last changed.

    Seeded from git history the first time a page is seen, then advanced only when the
    boilerplate-stripped hash actually moves. The state file is committed, so this survives a fresh
    CI checkout where every mtime is the checkout time.
    """
    key = "pdufa_site_src/" + rel
    st = load_state()
    h = content_hash(html)
    prev = st.get(key)

    ts = prev.get("ts") if prev else None
    # Repair pairs written before the pipeline moved to UTC: a ts whose own date does not match the
    # stored date is internally inconsistent, and publishing it makes the page claim a moment that
    # contradicts its own day. Drop the ts and fall back to the date, which is the value we can
    # still stand behind. Self-heals on the next real content change.
    if ts and str(ts)[:10] != str(prev.get("date") or "")[:10]:
        ts = None

    unchanged = bool(prev) and prev.get("hash") == h
    if prev and not unchanged and prev.get("hv") != HASH_VERSION:
        # State written under an older hash definition: its hash cannot be compared with h. The page is
        # unchanged if it still matches the old definition, or if the committed copy (HEAD) is the very
        # copy the state was hashed from AND agrees with this copy under the new definition -- i.e. only
        # masked statistics moved. HEAD alone is not enough: CI runs on a schedule, and a PR merged
        # since the last state write puts a real change in HEAD that this build reproduces (red team,
        # 2026-11-18: replaying #98 would have kept old dates on 8 decision pages whose facts changed).
        old_hash = PREVIOUS.get(prev.get("hv"), content_hash_v1)
        if old_hash(html) == prev.get("hash"):
            unchanged = True
        else:
            head = head_version(key)
            unchanged = (head is not None and old_hash(head) == prev.get("hash")
                         and content_hash(head) == h)

    if unchanged:
        d = prev.get("date") or git_dates().get(key) or TODAY
    elif prev:
        d = TODAY                                   # a real content change
        # The exact moment we noticed it. Recorded ONLY here, at the instant the hash moves, which
        # is what makes a precise timestamp safe: an unchanged page keeps the timestamp it already
        # had, so nothing churns and no page ever claims to be fresher than it is.
        ts = dt.datetime.now(dt.timezone.utc).astimezone(_EASTERN).replace(microsecond=0).isoformat()
    else:
        d = (git_dates().get(key)
             or dt.datetime.fromtimestamp(os.path.getmtime(full)).strftime("%Y-%m-%d"))
        # Deliberately no ts for a page seen for the first time. We know the day it last changed,
        # from git, but not the hour, and back-filling "now" for 473 pages at once would publish a
        # single false burst of freshness across the whole site. Precision accrues honestly: a page
        # gets a timestamp the first time it actually changes after this.

    d = min(d, TODAY)             # a sitemap claiming tomorrow is a reason to distrust all of it
    st[key] = {"hash": h, "date": d, "hv": HASH_VERSION}
    if ts:
        st[key]["ts"] = ts
    return d


# crawl priority / cadence by section -- decisions and the live calendar change most often
def meta(url_path):
    if url_path == "/":
        return "daily", "1.0"
    for pref, (cf, pr) in (("/sls", ("daily", "0.9")),
                           ("/calendar", ("daily", "0.9")),
                           ("/decisions", ("daily", "0.9")),
                           ("/readouts", ("daily", "0.8")),
                           ("/adcomm", ("daily", "0.8")),
                           ("/acquisitions", ("daily", "0.7")),
                           ("/fda-decision/", ("monthly", "0.7")),
                           ("/pdufa/", ("weekly", "0.7")),
                           ("/ticker/", ("weekly", "0.5")),
                           ("/research", ("weekly", "0.8")),
                           ("/conference", ("weekly", "0.6")),
                           ("/condition/", ("weekly", "0.6")),
                           ("/verified", ("daily", "0.6"))):          # 2026-12-28: re-check ledger, rebuilt daily
        if url_path.startswith(pref):
            return cf, pr
    return "monthly", "0.5"


def redirect_sources():
    """Paths that vercel.json 301s away. Advertising a URL in the sitemap that immediately
    redirects is a self-inflicted duplicate-content signal: the crawler is told a page is
    canonical and then bounced off it. Read them from the config so the two can never disagree."""
    p = os.path.join(SITE, "vercel.json")
    if not os.path.exists(p):
        return set()
    try:
        import json
        cfg = json.load(open(p, encoding="utf-8"))
        return {r.get("source", "").rstrip("/") for r in cfg.get("redirects", [])}
    except Exception:
        return set()


# 2026-11-20 (indexing round 3): the same URLs, split by kind of page, behind one sitemap index. sitemap.xml stays the
# full list every other script reads; the split exists so Search Console reports indexed vs submitted PER KIND (event
# pages vs decision pages vs drug pages ...), which is the number that says where Google's 1,612 "discovered, not
# indexed" pages are. A URL listed in two submitted sitemaps is allowed by the protocol.
SECTIONS = (("events", ("/pdufa/", "/adcomm/", "/fda-application/")),
            ("decisions", ("/fda-decision/", "/crl", "/fda-approvals")),
            ("drugs", ("/drug/",)),
            ("tickers", ("/ticker/",)),
            ("hubs", ("",)))
INDEX_OUT = os.path.join(SITE, "sitemap_index.xml")


def section_of(path):
    for name, prefixes in SECTIONS:
        if any(p and path.startswith(p) for p in prefixes):
            return name
    return "hubs"


def write_section_sitemaps(urls):
    parts = {name: {} for name, _ in SECTIONS}
    for p, d in urls.items():
        parts[section_of(p)][p] = d
    head = '<?xml version="1.0" encoding="UTF-8"?>\n'
    index = []
    for name, _ in SECTIONS:
        part = parts[name]
        if not part:
            continue
        body = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{part[p]}</lastmod></url>" for p in sorted(part))
        open(os.path.join(SITE, f"sitemap-{name}.xml"), "w", encoding="utf-8").write(
            head + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + body + "</urlset>\n")
        index.append(f"<sitemap><loc>{BASE}/sitemap-{name}.xml</loc><lastmod>{max(part.values())}</lastmod></sitemap>")
        print(f"    sitemap-{name}.xml  {len(part)} URLs")
    open(INDEX_OUT, "w", encoding="utf-8").write(
        head + '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(index) + "</sitemapindex>\n")
    print(f"wrote sitemap_index.xml ({len(index)} section sitemaps)")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    # Audit 2026-10-13 order 3: a LOCAL chain renders some blocks differently from CI (no Polygon key, for
    # one), so a local run that persists hashes re-dates those pages and CI re-dates them back the next
    # night. The local chain writes the sitemap but never the lastmod state; CI is the only writer.
    ap.add_argument("--no-state", action="store_true", help="write sitemap.xml but leave _sitemap_lastmod.json untouched")
    a = ap.parse_args()

    redirected = redirect_sources()
    urls = {}
    for root, dirs, files in os.walk(SITE):
        # Underscore-prefixed directories are backups and retired page sets (_pdufa_bak8,
        # _pdufa_xbak, _retired_*). They were being walked, so the sitemap was actively inviting
        # Google to index 203 stale duplicate pages -- near-duplicate thin content pointing at
        # superseded data, which is the worst possible thing to volunteer to a crawler.
        dirs[:] = [d for d in dirs
                   if d not in SKIP_DIRS and not d.startswith(".") and not d.startswith("_")]
        for f in files:
            if f not in ("index.html",) and not (f.endswith(".html") and root == SITE):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, SITE).replace("\\", "/")
            if f == "index.html":
                path = "/" + rel[: -len("index.html")].rstrip("/")
            else:
                path = "/" + rel[: -len(".html")]
            path = path if path else "/"
            if SKIP_PAT.search(path) or path.rstrip("/") in redirected:
                continue
            if is_thin(path):
                continue
            # A sitemap entry says "crawl this, it matters". Listing a page that then serves
            # noindex is a contradiction that burns crawl budget on pages we have decided not to
            # rank. 324 of the price-only decision pages were doing exactly that.
            try:
                doc = open(full, encoding="utf-8", errors="replace").read()
            except Exception:
                continue
            if NOINDEX.search(doc[:4000]):
                continue
            urls[path] = last_changed(rel, full, doc)

    # count by section for the report
    sec = {}
    for p in urls:
        k = ("/fda-decision" if p.startswith("/fda-decision/") else
             "/ticker" if p.startswith("/ticker/") else
             "/pdufa" if p.startswith("/pdufa/") else
             "/calendar" if p.startswith("/calendar") else
             "/research" if p.startswith("/research") else "other")
        sec[k] = sec.get(k, 0) + 1

    body = []
    for p in sorted(urls):
        cf, pr = meta(p)
        body.append(f"<url><loc>{BASE}{p}</loc><lastmod>{urls[p]}</lastmod>"
                    f"<changefreq>{cf}</changefreq><priority>{pr}</priority></url>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sepomex.gov/schemas/sitemap/0.9">'.replace(
               "http://www.sepomex.gov/schemas/sitemap/0.9",
               "http://www.sitemaps.org/schemas/sitemap/0.9")
           + "".join(body) + "</urlset>\n")

    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    old_n = old.count("<loc>")
    newest = max(urls.values()) if urls else "n/a"
    print(f"sitemap: {old_n} URLs before -> {len(urls)} after   (newest lastmod {newest})")
    # Audit 2026-10-13 order 3: say, every run, how many pages' lastmod moved to today. A night that
    # claims a thousand changed is the runaway this file has caught three times; it should be visible
    # in the CI log the night it happens, not in an audit a week later.
    n_today = sum(1 for d in urls.values() if d == TODAY)
    print(f"    lastmod == today ({TODAY}) on {n_today} of {len(urls)} URLs")
    for k, v in sorted(sec.items(), key=lambda kv: -kv[1]):
        print(f"    {k:16s} {v}")
    if a.dry_run:
        print("DRY RUN -- not written."); return
    open(OUT, "w", encoding="utf-8").write(xml)
    print(f"wrote sitemap.xml ({len(xml)} bytes)")
    write_section_sitemaps(urls)

    # Committed, so a fresh CI checkout keeps knowing when each page's content last really changed.
    st = load_state()
    if a.no_state:
        print("    --no-state: _sitemap_lastmod.json left as committed (CI is its only writer)"); return
    json.dump(st, open(STATE_F, "w", encoding="utf-8"), indent=0, sort_keys=True)
    today_n = sum(1 for v in st.values() if v.get("date") == TODAY)
    print(f"lastmod state: {len(st):,} pages tracked, {today_n:,} with a content change today")


if __name__ == "__main__":
    main()
