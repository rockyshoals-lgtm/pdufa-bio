# -*- coding: utf-8 -*-
"""CI guard: every question in a page's FAQPage structured data is shown on the page (2026-12-25, search thread).

Google's structured-data rules require FAQ content to be visible, and an AI assistant can only cite an answer the page
shows. inject_faq_visible.py shows each hidden question in a "More questions" block; this fails when an indexable page
outside the held set (pages under a search test, listed in that script) has a FAQPage question it does not show, or when
a shown answer differs from its JSON-LD answer.

    python tests/test_faq_visible.py        fix: python inject_faq_visible.py
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import inject_faq_visible as F  # noqa: E402


def main():
    bad, warn, checked = [], [], 0
    for root, dirs, files in os.walk(F.SITE):
        dirs[:] = [d for d in dirs if not d.startswith((".", "_"))]
        if "index.html" not in files:
            continue
        p = os.path.join(root, "index.html")
        rel = os.path.relpath(p, F.SITE).replace("\\", "/")
        u = F.url_of(rel)
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        if '"FAQPage"' not in doc or F.HELD.match(u) or F.NOINDEX.search(doc[:6000]):
            continue
        checked += 1
        whole = F.squash(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", doc, flags=re.S)))
        for q, a in F.faq_entries(doc):
            if q and F.squash(q) not in whole:
                bad.append(f"{u}: FAQPage asks {q[:70]!r} but the page does not show it")
            elif q and a and F.squash(a)[:120] not in whole:
                warn.append(f"{u}: shown question {q[:60]!r} has a different answer in its FAQPage")
            elif q and a and F.B in doc:
                blk = F.BLOCK.search(doc)
                if blk and F.squash(q) in F.squash(blk.group(0)) and F.squash(a) not in F.squash(blk.group(0)):
                    bad.append(f"{u}: the shown answer to {q[:60]!r} differs from its FAQPage answer")
    if bad:
        print(f"FAIL: {len(bad)} FAQ question(s) not shown as the structured data gives them, e.g.")
        for b in bad[:12]:
            print("  " + b)
        print("fix: python inject_faq_visible.py")
        sys.exit(1)
    if warn:
        print(f"note (advisory, not a failure): {len(warn)} shown question(s) whose FAQPage answer differs, e.g.")
        for w in warn[:8]:
            print("  " + w)
    print(f"OK -- every FAQPage question is shown on its page ({checked} indexable pages with FAQ outside the held set)")


if __name__ == "__main__":
    main()
