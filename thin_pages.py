"""thin_pages.py -- per-company earnings pages and single-day CRL pages, kept out of what we ask search engines to crawl.

2026-12-24 (search thread, DRAFT for David's decision): Google has indexed 213 of the 3,599 sitemap URLs (7 of 1,012 drug
pages); 2,243 read "Discovered - currently not indexed". None of the 429 /earnings/<TICKER> pages and none of the 218
/crl/<year>/<month>/<day> pages is indexed, and neither group shows a Google or Bing query of its own. Both groups stay
built and linked (the /earnings hub links every company page; each CRL month page links its day pages); this only
changes what we volunteer to crawlers, so a young site's small crawl goes to drug and decision pages first.

MODE picks one of two versions:
  "sitemap" -- the pages leave sitemap.xml (and so the HTML /sitemap list), and stay indexable. Search engines can still
               find them by link and index them; we just stop asking. Reversible by flipping MODE back.
  "noindex" -- also adds <meta name="robots" content="noindex,follow"> to each page, which tells Google AND Bing not to
               index them at all (links on them are still followed). Bing is where most clicks and AI citations come from,
               so this is the stronger and riskier choice.
  None      -- off: everything as before.
"""
import re

MODE = "sitemap"

THIN = re.compile(r"^/earnings/[^/]+$|^/crl/\d{4}/[a-z]+/\d{1,2}$")
ROBOTS = '<meta name="robots" content="noindex,follow">'


def is_thin(path):
    """True for /earnings/<TICKER> and /crl/<year>/<month>/<day>. The /earnings hub and CRL month and year pages stay."""
    return bool(MODE) and bool(THIN.match((path or "").rstrip("/")))


def mark(doc, path):
    """Under MODE "noindex", put the robots tag right after <meta charset>. Otherwise the page is returned unchanged."""
    if MODE != "noindex" or not is_thin(path) or ROBOTS in doc:
        return doc
    i = doc.find('<meta charset="utf-8">')
    if i < 0:
        return doc.replace("<head>", "<head>" + ROBOTS, 1)
    j = i + len('<meta charset="utf-8">')
    return doc[:j] + ROBOTS + doc[j:]
