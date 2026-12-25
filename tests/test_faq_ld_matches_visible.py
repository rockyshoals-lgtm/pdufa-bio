# -*- coding: utf-8 -*-
"""CI guard (2026-12-25, OMW, from the search thread's audit): a FAQ question that a page shows gives the same answer
in its FAQPage structured data as on the page.

WHY: 21 shown questions carried a different answer in the JSON-LD than on the page. Search engines and AI assistants
read the structured data; readers read the page. Five were /pdufa/ "When is the PDUFA date?" answers (fix_not_announced
_pages.py restated the JSON-LD with its own closing words), one was the Datroway drug page (build_drug_pages.py stripped
"<50% ... >" as a tag, so the structured data said "PD-L1 =50%"), the rest punctuation or spacing.

The check: for every FAQPage on every page, when the question's text appears in the page's visible text, the answer's
text must appear there too. Both sides are compared after the same normalization (tags dropped, entities decoded,
whitespace collapsed; a tag is "<" then a letter, so "<50%" stays text, en/em dashes read as hyphens, curly quotes as straight, no space before closing punctuation), so
only a difference in words, numbers or punctuation fails. A question the page does not show is
tests/test_faq_visible.py's business.

PLANT=1 changes one shown answer's JSON-LD copy and must fail.

    python tests/test_faq_ld_matches_visible.py
"""
import glob
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def norm(s):
    s = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>", " ", s))
    for a, b in (("\u2013", "-"), ("\u2014", "-"), ("\u2011", "-"), ("\u2212", "-"), ("\u2018", "'"), ("\u2019", "'"),
                 ("\u201c", '"'), ("\u201d", '"'), ("\xa0", " ")):
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s+([,.;:)\]])", r"\1", s)
    s = re.sub(r"([(\[])\s+", r"\1", s)
    return s.strip()


def faqs(doc):
    for m in LD.finditer(doc):
        try:
            j = json.loads(m.group(1))
        except ValueError:
            continue
        stack = j if isinstance(j, list) else [j]
        while stack:
            it = stack.pop()
            if not isinstance(it, dict):
                continue
            stack.extend(it.get("@graph") or [])
            if it.get("@type") == "FAQPage":
                for q in it.get("mainEntity") or []:
                    yield str(q.get("name") or ""), str((q.get("acceptedAnswer") or {}).get("text") or "")


def visible(doc):
    return norm(re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", doc, flags=re.S | re.I))


def check(pages):
    bad = []
    for path, doc in sorted(pages.items()):
        if "FAQPage" not in doc:
            continue
        body = None
        for q, a in faqs(doc):
            qn, an = norm(q), norm(a)
            if not qn or not an:
                continue
            body = body if body is not None else visible(doc)
            if qn in body and an not in body:
                i = body.find(qn) + len(qn)
                bad.append(f"{path}: \"{qn}\"\n      structured data: {an[:140]}\n      page:            {body[i:i + 140].strip()}")
    return bad


def main():
    pages = {os.path.relpath(p, SITE).replace(os.sep, "/"): io.open(p, encoding="utf-8").read()
             for p in glob.glob(os.path.join(SITE, "**", "index.html"), recursive=True)}
    if os.environ.get("PLANT"):
        k = "learn/priority-review-vs-standard-review/index.html"
        pages[k] = pages[k].replace('"text":"No: it reflects', '"text":"Yes, it reflects')
    bad = check(pages)
    if bad:
        print(f"FAIL -- {len(bad)} shown FAQ answer(s) differ from their structured-data copy:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    print(f"OK -- every shown FAQ question gives the same answer on the page and in its structured data "
          f"({len(pages)} pages read).")


if __name__ == "__main__":
    main()
