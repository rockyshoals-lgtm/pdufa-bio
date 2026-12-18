# -*- coding: utf-8 -*-
""""People also ask" answers on /learn/what-is-a-pdufa-date. Search plan B3, 2026-12-15.

WHY. Google's results for "what is a pdufa date" and "pdufa calendar" show four "People also ask" questions. The
explainer answered two of them only in passing and two not at all, and two of its FAQ cards were near-duplicates
with no source ("Is a PDUFA date the same as an approval date?", "How long is FDA review?", the second one wrong
for non-NME drugs, whose clock starts on receipt, not at filing). Each question now gets its own H2 with a
two-sentence answer first (plain words, fact first, as the plain-language spec says), the primary source linked
inline, and then a link to the pdufa.bio page that holds the data.

SOURCES (each read on 2026-12-15):
  - PDUFA VII commitment letter, FY2023-2027, https://www.fda.gov/media/151712/download : NME NDAs and original
    BLAs: 10 months (standard) / 6 months (priority) "of the 60-day filing date"; non-NME original NDAs: 10 / 6
    months "of receipt"; Class 1 resubmissions 2 months, Class 2 6 months "of receipt"; a major amendment "may
    extend the goal date by three months".
  - 21 CFR 314.110(a): the FDA sends a complete response letter when it "will not approve the application ... in
    its present form", and the letter "will describe all of the specific deficiencies".
  - 21 CFR 314.430(b): the FDA "will not publicly disclose the existence of an application ... before an
    approval letter is sent" unless the company has already disclosed or acknowledged it.

MARKER-BOUNDED between <!--PAA:BEGIN--> and <!--PAA:END-->, placed right after LEARN5:END (the five-section
block that build_learn_pdufa_structure.py owns) and before the FAQ heading. It leaves the lede, the five sections
and the timing FAQ card (sync_learn_timing.py owns that) untouched. The two near-duplicate FAQ cards and their
FAQPage entries are removed, and the four questions are added to the FAQPage, mirroring the visible text.

Year: the first question names the Eastern-time current year (site_dates.eastern_today), and links the next
year's calendar only if that page exists.

    python build_learn_pdufa_paa.py [--dry-run]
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
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
PAGE = os.path.join(SITE, "learn", "what-is-a-pdufa-date", "index.html")
B, E = "<!--PAA:BEGIN-->", "<!--PAA:END-->"
AFTER = "<!--LEARN5:END-->"

PDUFA7 = "https://www.fda.gov/media/151712/download"
CFR_CRL = "https://www.ecfr.gov/current/title-21/section-314.110"
CFR_DISC = "https://www.ecfr.gov/current/title-21/section-314.430"

# the two FAQ cards these questions replace (visible card and FAQPage entry)
RETIRED = ("Is a PDUFA date the same as an approval date?", "How long is FDA review?")
A = 'style="color:#9ec5ff"'


def src(href, label):
    return f'<a href="{href}" {A}>{label}</a>'


def page_exists(href):
    return os.path.isfile(os.path.join(SITE, *href.strip("/").split("/"), "index.html"))


def questions(year):
    """[(id, question, answer_html, answer_text, [(link text, href)])]. The text form feeds FAQPage JSON-LD."""
    nxt = f"/calendar/{year + 1}"
    see_cal = [(f"PDUFA calendar {year}", "/calendar")]
    if page_exists(nxt):
        see_cal.append((f"PDUFA dates {year + 1}", nxt))
    return [
        ("upcoming",
         f"What are the upcoming FDA approvals for {year}?",
         "The FDA does not publish a list of upcoming decisions: for drugs, it does not disclose that an "
         "application exists before approval unless the company already has (" + src(CFR_DISC, "21 CFR 314.430") +
         "). The upcoming dates are the PDUFA goal dates that companies announce in press releases and SEC "
         "filings, and a goal date is when the FDA aims to decide, not a promise of approval.",
         "The FDA does not publish a list of upcoming decisions: for drugs, it does not disclose that an "
         "application exists before approval unless the company already has (21 CFR 314.430). The upcoming dates "
         "are the PDUFA goal dates that companies announce in press releases and SEC filings, and a goal date is "
         "when the FDA aims to decide, not a promise of approval.",
         see_cal),
        ("how-long",
         "How long does it take to get FDA approval?",
         "Once a company applies, the FDA's goal is to act within 10 months under standard review and 6 months "
         "under priority review (" + src(PDUFA7, "PDUFA VII commitment letter") + "). For a new molecular entity "
         "or an original biologic the clock starts at the 60-day filing date, so about 12 or 8 months after "
         "submission; for other original drug applications it starts when the FDA receives the application.",
         "Once a company applies, the FDA's goal is to act within 10 months under standard review and 6 months "
         "under priority review (PDUFA VII commitment letter). For a new molecular entity or an original biologic "
         "the clock starts at the 60-day filing date, so about 12 or 8 months after submission; for other original "
         "drug applications it starts when the FDA receives the application.",
         [("Does the FDA decide on the PDUFA date?", "/research/fda-decision-timing"),
          ("Priority review vs standard review", "/learn/priority-review-vs-standard-review")]),
        ("crl",
         "What is a complete response letter?",
         "A complete response letter, or CRL, is the letter the FDA sends when it will not approve an application "
         "in its present form, and it describes the specific deficiencies the agency found (" +
         src(CFR_CRL, "21 CFR 314.110") + "). The company can fix them and resubmit: the FDA's goal is to act on "
         "a resubmission within 2 months (Class 1) or 6 months (Class 2) of receiving it (" +
         src(PDUFA7, "PDUFA VII commitment letter") + ").",
         "A complete response letter, or CRL, is the letter the FDA sends when it will not approve an application "
         "in its present form, and it describes the specific deficiencies the agency found (21 CFR 314.110). The "
         "company can fix them and resubmit: the FDA's goal is to act on a resubmission within 2 months (Class 1) "
         "or 6 months (Class 2) of receiving it (PDUFA VII commitment letter).",
         [("What is a CRL", "/learn/what-is-a-crl"), ("CRL database", "/crl")]),
        ("approval",
         "Does a PDUFA date mean approval?",
         "No. A PDUFA date is the goal date by which the FDA aims to act, and the action can be an approval or a "
         "complete response letter (" + src(CFR_CRL, "21 CFR 314.110") + "). The FDA can act before the date, "
         "and if the company sends a major amendment late in the review, the FDA can extend the goal "
         "by three months (" + src(PDUFA7, "PDUFA VII commitment letter") + ").",
         "No. A PDUFA date is the goal date by which the FDA aims to act, and the action can be an approval or a "
         "complete response letter (21 CFR 314.110). The FDA can act before the date, and if the company sends a "
         "major amendment late in the review, the FDA can extend the goal by three months (PDUFA VII "
         "commitment letter).",
         [("FDA decisions archive", "/decisions"), ("FDA approval rate", "/fda-approval-rate")]),
    ]


def block(qs):
    parts = [B]
    for qid, q, a_html, _a_text, links in qs:
        see = " &middot; ".join(f'<a href="{h}">{html.escape(t)}</a>' for t, h in links if h == "/calendar"
                                or page_exists(h))
        parts.append(f'<h2 id="{qid}">{html.escape(q)}</h2><p class="sub">{a_html}</p>'
                     + (f'<p class="sub" style="margin-top:4px">See: {see}</p>' if see else ""))
    parts.append(E)
    return "".join(parts)


def drop_cards(doc):
    for q in RETIRED:
        doc = re.sub(r'<div class="card"><b>' + re.escape(html.escape(q, quote=False)) +
                     r'</b><div class="sub"[^>]*>.*?</div></div>', "", doc, flags=re.S)
    return doc


def fix_schema(doc, qs):
    def walk(node):
        if isinstance(node, dict):
            if node.get("@type") == "FAQPage" and isinstance(node.get("mainEntity"), list):
                ours = {q for _i, q, _h, _t, _l in qs}
                keep = [e for e in node["mainEntity"]
                        if e.get("name") not in RETIRED and e.get("name") not in ours]
                node["mainEntity"] = keep + [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}}
                    for _i, q, _h, t, _l in qs]
                return True
            return any(walk(v) for v in node.values())
        if isinstance(node, list):
            return any(walk(v) for v in node)
        return False

    found = [False]

    def one(m):
        try:
            j = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if not walk(j):
            return m.group(0)
        found[0] = True
        return m.group(1) + json.dumps(j, separators=(",", ":"), ensure_ascii=False) + m.group(3)

    doc = re.sub(r'(<script type="application/ld\+json"[^>]*>)(.*?)(</script>)', one, doc, flags=re.S)
    return doc, found[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(PAGE):
        print("  page not found")
        return 1
    doc = io.open(PAGE, encoding="utf-8", errors="replace").read()
    orig = doc
    qs = questions(eastern_today().year)
    blk = block(qs)

    if B in doc and E in doc:
        doc = re.sub(re.escape(B) + r".*?" + re.escape(E), lambda _m: blk, doc, flags=re.S)
    elif AFTER in doc:
        doc = doc.replace(AFTER, AFTER + blk, 1)
    else:
        print("  ABORT: LEARN5 block not found; run build_learn_pdufa_structure.py first")
        return 1

    doc = drop_cards(doc)
    doc, ok = fix_schema(doc, qs)
    if not ok:
        print("  WARN: no FAQPage JSON-LD on the page; questions are visible only")

    for must in ("data-citable", "came before the goal date", "data-faq-timing", "<h2>FAQ</h2>"):
        if must not in doc:
            print(f"  ABORT: '{must}' disappeared; refusing to write")
            return 1

    if doc != orig and not a.dry_run:
        io.open(PAGE, "w", encoding="utf-8").write(doc)
        print(f"  PAA: written ({len(orig)} -> {len(doc)} bytes), {len(qs)} questions")
    elif a.dry_run:
        print("  PAA: --dry-run, nothing written")
    else:
        print("  PAA: already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
