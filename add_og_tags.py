# -*- coding: utf-8 -*-
"""add_og_tags.py -- every indexable page carries a complete Open Graph / Twitter card set.

SEO audit 2026-09-23: 168 indexable pages had no og:title at all (94 decision pages built before
the template carried one, 39 /patent-cliff pages, 30 /pdufa event pages, /calendar/2025, one
/learn page, /surges), and the pages that did have og:title mostly lacked og:description and
og:site_name. Bing, LinkedIn, Slack, X and the AI answer engines that unfurl a link all read
these; a page without them is shared as a bare URL.

Rules (idempotent -- each tag is added only when absent, never rewritten):
  og:type         article for /fda-decision, /pdufa, /learn, /research, /readouts, /adcomm,
                  /drug, /conferences; website otherwise
  og:site_name    pdufa.bio
  og:url          the page's canonical (skipped if the page has no canonical)
  og:title        <title>
  og:description  <meta name="description">
  twitter:card    summary

Existing og:title/og:description are left exactly as their owners wrote them (rewrite_decision_
snippets, mark_event_pages_decided, fix_meta_lengths all own those strings on their pages).
Noindex pages are skipped. Run before build_date_modified (og:updated_time is its).

    python add_og_tags.py [--dry-run] [--marked]
"""
import argparse
import glob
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
SKIP = re.compile(r"[\\/]_[a-z]+bak|[\\/]_pdufa_|[\\/]_site_attic|[\\/]_[^\\/]*\.html$")
ARTICLE = ("/fda-decision/", "/pdufa/", "/learn/", "/research/", "/readouts/", "/adcomm/",
           "/drug/", "/conferences/")


def og_type(rel):
    return "article" if any(rel.startswith(p) for p in ARTICLE) else "website"


def process(path, dry, marked=False):
    doc = io.open(path, encoding="utf-8", errors="replace").read()
    head_end = doc.find("</head>")
    if head_end < 0:
        return 0
    head = doc[:head_end]
    if re.search(r'name="robots"[^>]*noindex', head):
        return 0
    rel = "/" + os.path.relpath(path, SITE).replace("\\", "/")
    rel = re.sub(r"/index\.html$", "", rel) or "/"
    title = re.search(r"<title>([^<]*)</title>", head)
    desc = re.search(r'<meta name="description" content="([^"]*)"', head)
    canon = re.search(r'<link rel="canonical" href="([^"]*)"', head)
    if not title:
        return 0
    add = []
    have = lambda p: re.search(r'<meta (?:property|name)="' + re.escape(p) + '"', head)
    if not have("og:type"):
        add.append(f'<meta property="og:type" content="{og_type(rel)}">')
    if not have("og:site_name"):
        add.append('<meta property="og:site_name" content="pdufa.bio">')
    if canon and not have("og:url"):
        add.append(f'<meta property="og:url" content="{canon.group(1)}">')
    if not have("og:title"):
        add.append(f'<meta property="og:title" content="{title.group(1)}">')
    if desc and not have("og:description"):
        add.append(f'<meta property="og:description" content="{desc.group(1)}">')
    # 2026-10-22 (SEO/AI audit): decision, event, drug and research pages carried no og:image, so Bing's link cards,
    # LinkedIn, Slack and X unfurled them as bare text while the home page and /calendar showed the site card. The
    # site card (/og.png, the image those two pages already use) is added where a page has none of its own.
    # 2026-12-20 (Bing News readiness, PubHub retired): the late pass (--marked, run after build_crl_months.py so the
    # 255 /crl month and day pages get an image too) puts the default image and twitter:card in a marked block, which
    # build_sitemap.py strips from the content hash, so adding them never claims a content change. The first pass
    # writes exactly what it always has: a page rebuilt every run gets the same unmarked tags, so its hash is the one
    # already recorded (marking them there would move ~2,900 pages' lastmod once).
    img = []
    if not have("twitter:card"):
        img.append('<meta name="twitter:card" content="summary">')
    if not have("og:image"):
        img.append('<meta property="og:image" content="https://www.pdufa.bio/og.png">'
                   + ('<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                      if marked else ""))
    if not have("twitter:image"):
        img.append('<meta name="twitter:image" content="https://www.pdufa.bio/og.png">')
    if img and marked:
        add.append("<!--OGI:B-->" + "".join(img) + "<!--OGI:E-->")
    else:
        add += img
    if not add:
        return 0
    block = "".join(add)
    # after the description meta TAG when there is one, else after </title>. 2026-09-26: this was
    # desc.end() -- the end of the regex match, which stops at the closing QUOTE, not at the '>'.
    # The block went inside the description tag on 1,055 pages ('content="..."<meta ...>'), so
    # parsers read the first inserted tag as junk attributes of the description meta. Found by
    # the audit of 09-26's follow-up; repaired by repair_meta_nesting.py; guarded by
    # tests/test_no_nested_head_tags.py.
    anchor = (head.index(">", desc.end()) + 1) if desc else title.end()
    doc = doc[:anchor] + block + doc[anchor:]
    if not dry:
        io.open(path, "w", encoding="utf-8", newline="").write(doc)
    return len(add)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--marked", action="store_true", help="the late pass: image tags in a block the content hash ignores")
    a = ap.parse_args()
    pages = tags = 0
    for p in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
        if SKIP.search(p):
            continue
        n = process(p, a.dry_run, a.marked)
        if n:
            pages += 1
            tags += n
    print(f"open graph: {tags} tag(s) added on {pages} page(s){' (dry run)' if a.dry_run else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
