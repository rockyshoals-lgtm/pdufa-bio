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
import json
import os
import re

MODE = "sitemap"   # David, 2026-12-24 12:53 PM PT: "Yes, take them out" (sitemap only; pages stay live and linked)

THIN = re.compile(r"^/earnings/[^/]+$|^/crl/\d{4}/[a-z]+/\d{1,2}$")
ROBOTS = '<meta name="robots" content="noindex,follow">'


_INDEXED = None


def _indexed():
    """Paths Google reports as indexed (URL Inspection, _google_index_status.json). A thin page that Google has indexed
    is earning its place, so it stays in the sitemap. On 2026-12-24 none of the 647 was indexed."""
    global _INDEXED
    if _INDEXED is None:
        try:
            st = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_google_index_status.json"),
                                encoding="utf-8"))
        except Exception:
            st = {}
        _INDEXED = {p.rstrip("/") for p, v in st.items()
                    if isinstance(v, dict) and (v.get("verdict") == "PASS" or v.get("state") == "Submitted and indexed")}
    return _INDEXED


# Pages in either group that earn search traffic stay in the sitemap (coordinator, Dec 24: "Keep any page in those groups
# that earns traffic"). Read in Bing Webmaster Tools, David's Chrome, Dec 24 7:45 PM PT, last 30 days: these three
# single-day CRL pages were the only ones of the 647 with Bing web impressions or Copilot citations. No earnings page had
# either, and none of the 647 was indexed by Google.
EARNING = {
    "/crl/2026/december/11",   # Bing web: 88 impressions, 1 click, average position 3.5; Copilot: 7 citations
    "/crl/2026/december/15",   # Copilot: 6 citations
    "/crl/2026/october/19",    # Copilot: 12 citations
}


def is_thin(path):
    """True for /earnings/<TICKER> and /crl/<year>/<month>/<day> that Google has not indexed. The /earnings hub and the
    CRL month and year pages stay, and so does any page in either group that Google has indexed."""
    p = (path or "").rstrip("/")
    return bool(MODE) and bool(THIN.match(p)) and p not in _indexed() and p not in EARNING


def mark(doc, path):
    """Under MODE "noindex", put the robots tag right after <meta charset>. Otherwise the page is returned unchanged."""
    if MODE != "noindex" or not is_thin(path) or ROBOTS in doc:
        return doc
    i = doc.find('<meta charset="utf-8">')
    if i < 0:
        return doc.replace("<head>", "<head>" + ROBOTS, 1)
    j = i + len('<meta charset="utf-8">')
    return doc[:j] + ROBOTS + doc[j:]
