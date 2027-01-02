# -*- coding: utf-8 -*-
"""apply_0102p_expected_by_decided.py -- OMW 2027-01-02 (coordinator's call after #1113).

Three decided Roche rows took their goal day from Genentech's "The FDA is expected to make a decision on approval by
{day}": Tecentriq dMMR colon cancer (October 9, 2026), Enspryng thyroid eye disease (October 15, 2026) and giredestrant
lidERA (November 30, 2026). They stay in the early-or-late figures with that day as the goal date, but their pages now
say what the day is: the date Genentech expected a decision by. The Enspryng TED page also said the October 15 day was
the goal date "per the FDA letter"; the letter (BLA 761149 S-008) states no goal date.

giredestrant + everolimus (evERA, December 18, 2026) keeps "goal date": the FDA's own notice says "The FDA approved
this application 4 weeks ahead of the FDA goal date." That row gets _d.goal_named_by_fda with the FDA's words, so
goal_wording.expected_by_day leaves it alone.

Plain text swaps (the dataset stays ASCII and nothing else in it moves); idempotent. One /corrections entry.
"""
import io, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DS = os.path.join(SITE, "api", "v1", "dataset.mjs")


def swap(path, pairs, must=True):
    t = io.open(path, encoding="utf-8").read()
    o = t
    for a, b in pairs:
        if b in t:
            continue
        if must:
            assert a in t, (path, a[:80])
        t = t.replace(a, b)
    if t != o:
        io.open(path, "w", encoding="utf-8", newline="").write(t)
        print("changed", os.path.relpath(path, HERE))


# 1. dataset: the FDA-named goal, and the two notes that called Genentech's day the goal date
swap(DS, [
    ('"decision_note": "The FDA states it approved this application 4 weeks ahead of the FDA goal date (December 18, 2026).",',
     '"decision_note": "The FDA states it approved this application 4 weeks ahead of the FDA goal date (December 18, 2026).",\n'
     '   "goal_named_by_fda": "The FDA approved this application 4 weeks ahead of the FDA goal date.",'),
    ("thyroid eye disease, its goal date, per the FDA letter; based on SatraGO-1 and 2.",
     "thyroid eye disease (FDA letter); Genentech had expected a decision by that day."),
    ("is dated October 15, 2026 (Drugs@FDA), the goal date; Genentech announced",
     "is dated October 15, 2026 (Drugs@FDA), the day Genentech expected a decision by; Genentech announced"),
    ("The goal date, October 9, 2026, is from Genentech's release of June 10, 2026.",
     "October 9, 2026 is the day Genentech said, on June 10, 2026, the FDA was expected to decide by."),
])

# 2. decision pages
P = lambda *a: os.path.join(SITE, *a, "index.html")  # noqa: E731
swap(P("fda-decision", "RHHBY-2026-10-08"), [
    ('The goal date was October 9, 2026: Genentech said on June 10, 2026 that the FDA "is expected',
     'Genentech said on June 10, 2026 that the FDA "is expected'),
    ("Both dates come from documents that state them, so the action came one day before the goal date.",
     "Both dates come from documents that state them, so the action came one day before the date Genentech expected "
     "a decision by; pdufa.bio's early-or-late figures use that day as the goal date."),
    ("Genentech had given October 9, 2026 as the goal date, so the action came one day early.",
     "Genentech had said it expected a decision by October 9, 2026, so the action came one day before that date."),
])
swap(P("fda-decision", "RHHBY-2026-10-15"), [
    ("thyroid eye disease, its goal date, per the FDA letter; based on SatraGO-1 and 2.",
     "thyroid eye disease (FDA letter); Genentech had expected a decision by that day."),
    ("The goal date was October 15, 2026, under priority review (",
     "Genentech said the FDA was expected to decide by October 15, 2026, under priority review ("),
    ("FDA letter</a>), the goal date, so the decision came on its goal date; this page",
     "FDA letter</a>), so the decision came on the day Genentech expected it by; this page"),
    ("dated October 15, 2026, the goal date. Genentech announced it the same day",
     "dated October 15, 2026, the day Genentech expected a decision by. Genentech announced it the same day"),
])
swap(P("fda-decision", "RHHBY-2026-11-23"), [
    ("was approved on November 23, 2026, 7 days before its November 30, 2026 PDUFA goal date.",
     "was approved on November 23, 2026; Genentech had expected a decision by November 30, 2026."),
])
swap(P("fda-decision", "RHHBY-2026-11-16"), [
    ("the separate lidERA (adjuvant) application has its own November 30, 2026 goal and is still pending.",
     "the separate lidERA (adjuvant) application, which Genentech expected the FDA to decide by November 30, 2026, "
     "is still pending."),
])
# 3. event pages: the meta descriptions and hand-written lines (banner, key fact and FAQ come from
#    mark_event_pages_decided.py)
swap(P("pdufa", "RHHBY-giredestrant"), [
    ("The PDUFA goal date was November 30, 2026.", "Genentech had expected a decision by November 30, 2026."),
])
swap(P("pdufa", "RHHBY-giredestrant-evera"), [
    ("A separate NDA for giredestrant alone in early breast cancer (lidERA) has a November 30, 2026 goal date.",
     "A separate NDA for giredestrant alone in early breast cancer (lidERA) had a decision Genentech expected by "
     "November 30, 2026."),
])

# 4. /corrections
CP = os.path.join(HERE, "_corrections.json")
c = json.load(open(CP, encoding="utf-8"))
page = "/fda-decision/RHHBY-2026-10-15"
if not any(e.get("page") == page and e.get("date") == "2027-01-02" for e in c["entries"]):
    c["entries"].append({
        "date": "2027-01-02",
        "page": page,
        "was": "Three Roche decision pages called Genentech's expected decision day the goal date: Enspryng for thyroid eye disease (October 15, 2026; the page also said \"its goal date, per the FDA letter\"), Tecentriq for dMMR colon cancer (/fda-decision/RHHBY-2026-10-08, October 9, 2026) and giredestrant for early breast cancer (/fda-decision/RHHBY-2026-11-23, \"7 days before its November 30, 2026 PDUFA goal date\"). Their event pages said the same.",
        "now": "Each page names the day as the date Genentech expected a decision by, in Genentech's words (\"The FDA is expected to make a decision on approval by ...\"). The FDA's letter for Enspryng (BLA 761149 supplement 8) states no goal date. The early-or-late figures still use these days as the goal dates, and the decision-timing study's method note now says so. The approval dates are unchanged. Giredestrant with everolimus keeps \"goal date\": the FDA's own notice says it approved that application \"4 weeks ahead of the FDA goal date\".",
        "source": "Genentech press releases, June 10, 2026: https://www.gene.com/media/press-releases/15116/2026-06-10/fda-grants-priority-review-for-genentech ; June 29, 2026: https://www.gene.com/media/press-releases/15118/2026-06-29/fda-grants-priority-review-to-genentechs ; June 1, 2026: https://www.gene.com/media/press-releases/15115/2026-06-01/fda-accepts-new-drug-application-for-gen ; FDA letter, BLA 761149 S-008: https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761149Orig1s008ltr.pdf"
    })
    json.dump(c, open(CP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(CP, "a", encoding="utf-8").write("\n")
print("ok")
