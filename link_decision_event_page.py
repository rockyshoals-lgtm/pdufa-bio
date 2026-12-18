# -*- coding: utf-8 -*-
"""link_decision_event_page.py -- a decision page links back to the PDUFA date page of the same application.

THE GAP (SEO thread, 2026-12-08): once an event decides it drops off the calendar, the date lists and the ticker
hub's upcoming list, and its /pdufa/ page is left with no internal link but the HTML /sitemap. Its decided banner
(mark_event_pages_decided.py, DECBAN) links forward to /fda-decision/{T}-{date}, but nothing links back: 16 decided
event pages (GSK-bepirovirsen, RHHBY-enspryng, SRRK-apitegromab, ...) had zero inbound links on Dec 8, so Google
treats them as orphans and leaves them "Discovered - currently not indexed".

The fix reads only what the site already asserts: an event page whose DECBAN links a decision page is that
decision's PDUFA date page (the banner's match is mark_event_pages_decided.py's single-candidate-or-skip). This pass
puts one marker-based line on the decision page, right before its RELATED block, linking each such event page.
An event page that is not its own canonical, or carries noindex, is not linked. A decision page whose event pages
no longer qualify loses the line. Idempotent; nothing else on either page changes.

Runs after retarget_event_links.py (so every href is the event's own page) and before build_sitemap.py, so the
content hash, lastmod and dateModified change only when the line does. tests/test_decision_links_event_page.py.

    python link_decision_event_page.py [--dry-run]
"""
import glob
import html as _html
import io
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
BASE = "https://www.pdufa.bio"
B, E = "<!--EVLINK:BEGIN-->", "<!--EVLINK:END-->"
DECBAN = re.compile(r'<!--DECBAN:BEGIN-->.*?href="/fda-decision/([A-Z.]{1,8}-\d{4}-\d{2}-\d{2})".*?<!--DECBAN:END-->',
                    re.S)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')
NOINDEX = re.compile(r'<meta[^>]+name="robots"[^>]+content="[^"]*noindex', re.I)
OLD = re.compile(re.escape(B) + r".*?" + re.escape(E), re.S)


def event_label(doc, path):
    """'GSK Hibsago (Bepirovirsen)' from the event page's own <h1>; the slug only if the <h1> is missing."""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
    if m:
        t = _html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
        t = re.sub(r"\s+(?:FDA decision|PDUFA [Dd]ate|PDUFA):\s*", " ", t)
        t = re.sub(r"\s+", " ", t).strip()
        if 3 <= len(t) <= 120:
            return t
    slug = path.rsplit("/", 1)[-1]
    tk, _, drug = slug.partition("-")
    return f"{tk} {drug.replace('-', ' ')}".strip()


def collect():
    """{decision slug: [event path, ...]} from every qualifying event page's DECBAN."""
    out = {}
    for p in sorted(glob.glob(os.path.join(SITE, "pdufa", "*", "index.html"))):
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        m = DECBAN.search(doc)
        if not m:
            continue
        path = "/pdufa/" + os.path.basename(os.path.dirname(p))
        c = CANON.search(doc)
        if not c or c.group(1).rstrip("/") != BASE + path:
            continue
        if NOINDEX.search(doc[:20000]):
            continue
        out.setdefault(m.group(1), []).append((path, event_label(doc, path)))
    return out


def line(events):
    links = " &middot; ".join(
        f'<a href="{p}" style="color:#9ec5ff;text-decoration:none">{_html.escape(lbl)} PDUFA date page</a>'
        for p, lbl in events)
    return (f'{B}<p class="note" style="margin:16px 0 4px;font-size:13px;color:#94a9c9">'
            f'<b style="color:#cfe0f5">Before the decision:</b> {links}.</p>{E}')


def main(dry=False):
    want = collect()
    changed = linked = 0
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        new = OLD.sub("", doc)
        if slug in want:
            block = line(want[slug])
            if "<!--RELATED:BEGIN-->" in new:
                new = new.replace("<!--RELATED:BEGIN-->", block + "<!--RELATED:BEGIN-->", 1)
            elif "<!--SITELINKS:BEGIN-->" in new:
                new = new.replace("<!--SITELINKS:BEGIN-->", block + "<!--SITELINKS:BEGIN-->", 1)
            else:
                print(f"  skip {slug}: no RELATED or SITELINKS marker to place the line before")
                continue
            linked += 1
        if new != doc:
            changed += 1
            if not dry:
                io.open(p, "w", encoding="utf-8").write(new)
    missing = sorted(set(want) - {os.path.basename(os.path.dirname(p))
                                  for p in glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))})
    for s in missing:
        print(f"  note: event banner links /fda-decision/{s}, which has no page here")
    print(f"link_decision_event_page: {linked} decision pages link their PDUFA date page; "
          f"{changed} pages {'would change' if dry else 'changed'}")


if __name__ == "__main__":
    main(dry="--dry-run" in sys.argv)
