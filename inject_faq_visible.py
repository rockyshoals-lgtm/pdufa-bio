# -*- coding: utf-8 -*-
"""inject_faq_visible.py -- every question a page's FAQPage structured data asks is also shown on the page.

WHY (2026-12-25, search thread, technical audit): 2,957 sitemap pages were checked for FAQPage JSON-LD whose questions
the page never shows. About 280 questions on calendar months, readout months, condition pages, /fda-approvals pages,
/glossary and others lived only in the JSON-LD (for example "Does pdufa.bio predict whether these will be approved?" on
the month pages, written by build_seo_pages.py; later passes added visible questions beside them but never these).
Google's structured-data rules require FAQ content to be visible to readers, and an answer an AI assistant can cite has
to be on the page it reads. This pass shows each hidden question once, with its answer word for word as the JSON-LD
gives it, in a "More questions" block before the site links. It adds no claim the page did not already make.

Pages under a search test stay as they are until their recheck: the home page, /calendar, /decisions,
/learn/what-is-a-pdufa-date, the CRL month pages and the conference pages (handoff/search-plan.md). The research
studies are left to their owner too.

Idempotent (FAQV markers; the block is rebuilt from the JSON-LD each run). Runs in the rebuild after every FAQ writer
and inject_site_links.py, before the One look pass and the sitemap. Guard: tests/test_faq_visible.py.

    python inject_faq_visible.py [--dry-run]
"""
import argparse
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
B, E = "<!--FAQV:B-->", "<!--FAQV:E-->"
BLOCK = re.compile(re.escape(B) + r".*?" + re.escape(E), re.S)
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
NOINDEX = re.compile(r'name="robots"[^>]*content="[^"]*noindex', re.I)

# Pages under a search test (handoff/search-plan.md): leave them as they are until their recheck.
# The research studies are left to their owner: their figures are being re-measured, and a study's hidden answer is
# not this pass's to publish (red team 2026-12-25).
HELD = re.compile(r"^(/|/calendar|/decisions|/learn/what-is-a-pdufa-date|/crl/\d{4}/[a-z]+(/\d{1,2})?"
                  r"|/conference/.*|/conferences(/.*)?|/research(/.*)?)$")


def squash(s):
    """Letters and digits only, lower case: so a question counts as shown however the page spaces or quotes it."""
    return re.sub(r"[^a-z0-9]", "", html.unescape(s).lower())


def visible(doc):
    t = BLOCK.sub(" ", doc)
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", t, flags=re.S)
    return squash(re.sub(r"<[^>]+>", " ", t))


def plain(s):
    """The JSON-LD answer as reader text: tags dropped, entities read, spaces single."""
    s = re.sub(r"<[^>]+>", " ", str(s or ""))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def faq_entries(doc):
    out = []
    for m in LD.finditer(doc):
        try:
            j = json.loads(m.group(1))
        except Exception:
            continue
        nodes = j.get("@graph", [j]) if isinstance(j, dict) else (j if isinstance(j, list) else [])
        for n in nodes:
            if isinstance(n, dict) and n.get("@type") == "FAQPage":
                for q in n.get("mainEntity") or []:
                    if isinstance(q, dict):
                        out.append((plain(q.get("name")), plain((q.get("acceptedAnswer") or {}).get("text"))))
    return out


def hidden(doc):
    """FAQPage questions (with answers) the page does not show, in JSON-LD order, each once."""
    v = visible(doc)
    seen, out = set(), []
    for q, a in faq_entries(doc):
        k = squash(q)
        if not q or not a or k in seen:
            continue
        seen.add(k)
        # Only a question the page never shows is added. Where the page shows the question but its answer differs
        # from the JSON-LD's, the JSON-LD may be the stale side (red team 2026-12-25: five /pdufa/ pages, the
        # Datroway drug page), so adding its answer could print a second, contradicting statement; the guard lists
        # those for the page's owner instead.
        if k not in v:
            out.append((q, a))
    return out


def url_of(rel):
    u = "/" + rel[: -len("index.html")].strip("/")
    return u.rstrip("/") or "/"


def apply(doc, qa):
    doc = BLOCK.sub("", doc)
    if not qa:
        return doc
    items = "".join(f'<h3 style="font-size:15px;margin:14px 0 4px">{html.escape(q, quote=False)}</h3>'
                    f'<p style="margin:0 0 8px">{html.escape(a, quote=False)}</p>' for q, a in qa)
    sec = (f'{B}<section class="faqv" style="margin:22px 0 6px"><h2>More questions</h2>{items}</section>{E}')
    for anchor in ("<!--SITELINKS:BEGIN-->", '<div class="legal"', "<footer", "</body>"):
        i = doc.find(anchor)
        if i >= 0:
            return doc[:i] + sec + doc[i:]
    return doc + sec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    pages = questions = 0
    for root, dirs, files in os.walk(SITE):
        dirs[:] = [d for d in dirs if not d.startswith((".", "_"))]
        if "index.html" not in files:
            continue
        p = os.path.join(root, "index.html")
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        u = url_of(rel)
        try:
            doc = io.open(p, encoding="utf-8").read()
        except Exception:
            continue
        if '"FAQPage"' not in doc and B not in doc:
            continue
        if HELD.match(u) or NOINDEX.search(doc[:6000]):
            if B in doc and not a.dry_run:          # never leave a block on a page that is now held or noindex
                io.open(p, "w", encoding="utf-8").write(BLOCK.sub("", doc))
            continue
        qa = hidden(doc)
        new = apply(doc, qa)
        if qa:
            pages += 1
            questions += len(qa)
        if new != doc and not a.dry_run:
            io.open(p, "w", encoding="utf-8").write(new)
    print(f"FAQ questions shown on the page: {questions} on {pages} page(s)" + (" (dry run)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
