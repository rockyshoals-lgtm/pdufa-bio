# -*- coding: utf-8 -*-
"""apply_1207_rinvoq_nsv.py -- RINVOQ was approved in nonsegmental vitiligo on November 23, 2026; our page said "under review".

2026-12-06 Eastern, evening (David, relayed: "We are getting quoted by websites now, find all the quotes you can and ensure
everything is accurate on the sitez we have to be 100pct on it"). biotechtracker.dev lists "RINVOQ, non-segmental
vitiligo, Q4 2026 est., Source: pdufa.bio". Our /pdufa/ABBV-rinvoq still said the drug was a "candidate under FDA review"
with "Date not sourced", and the calendar carried it as a "Q4 2026 (est.)" window, two weeks after the approval.

Primary sources, read 2026-12-06 Eastern (dates are Eastern; RULE 1):
  FDA approval letter, NDA 211675/S-032 (Rinvoq extended-release tablets) with NDA 218347/S-006 (Rinvoq LQ, companion
  label), and the labeling submissions S-037 / S-011; e-signed 11/23/2026 (12:44 PM and 1:39 PM). The indication
  sNDAs were "dated and received January 23, 2026" and "provide for the new indication of treatment of adult and
  pediatric patients 12 years of age and older with nonsegmental vitiligo"; approved "effective on the date of this
  letter". PREA: ages 0-<6 waived; 6-<12 deferred (study 5100-1, final report 12/2030).
    https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/211675Orig1s032,218347Orig1s006,211675Orig1s037,218347Orig1s011ltr.pdf
  AbbVie release, "NORTH CHICAGO, Ill., Nov. 23, 2026 /PRNewswire/", RINVOQ 15 mg once daily for adults and pediatric
  patients 12 years and older with NSV; Viti-Up-1 / Viti-Up-2, week 48 F-VASI 75 25% and 23% vs 6% and 7% placebo,
  T-VASI 50 19% and 21% vs 6%. The wire carried it at 3:55 PM ET (finviz "November 23, 2026, 3:55 PM"; Placera
  21:55 CET), five minutes before the close.
    https://news.abbvie.com/2026-11-23-AbbVies-RINVOQ-R-upadacitinib-Approved-as-the-First-Systemic-Therapy-in-the-U-S-to-Treat-Adult-and-Pediatric-Patients-With-Nonsegmental-Vitiligo
  ABBV closes (FMP historical-price-eod-light, read 2026-12-06 Eastern): Nov 20 286.20, Nov 23 288.45, Nov 24 300.28. The
  overlap with the price cache (Oct 12-16) matches to the cent.
AbbVie published no PDUFA goal date for this supplement, so no early or late margin is given.

What this does (the gefurulimab pattern, apply_1121_currency.py):
  1. /fda-decision/ABBV-2026-11-23 built from the FDA letter, with FAQ, FDA action archive and verification ledger.
  2. /pdufa/ABBV-rinvoq: hand link to the decision (mark_event_pages_decided.py writes the banner), and its story,
     key facts and FAQ say approved, not "under FDA review".
  3. Calendar: the Q4 (est.) row is retired; a dated decided row goes in on November 23.
  4. _calendar_unbacked_q4_rows.json: the last unbacked window row is gone; baseline 1 -> 0.
  5. /corrections entry.
Idempotent. Facts only, not investment advice.
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "pdufa_site_src")
TODAY = "2026-12-06"          # Eastern day (RULE 1); UTC was already Dec 7
A = 'rel="noopener" style="color:#e3ba5e"'
SLUG = "ABBV-2026-11-23"
LTR = ("https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
       "211675Orig1s032,218347Orig1s006,211675Orig1s037,218347Orig1s011ltr.pdf")
REL = ("https://news.abbvie.com/2026-11-23-AbbVies-RINVOQ-R-upadacitinib-Approved-as-the-First-Systemic-Therapy-in-"
       "the-U-S-to-Treat-Adult-and-Pediatric-Patients-With-Nonsegmental-Vitiligo")
LABEL = "FDA approval letter, NDA 211675/S-032, November 23, 2026"
CLOSES = {"2026-10-19": 282.68, "2026-10-20": 289.08, "2026-10-21": 284.8, "2026-10-22": 285.19, "2026-10-23": 285.64,
          "2026-10-26": 286.74, "2026-10-27": 286.39, "2026-10-28": 285.99, "2026-10-29": 290.79, "2026-10-30": 294.89,
          "2026-11-02": 288.84, "2026-11-03": 286.0, "2026-11-04": 294.83, "2026-11-05": 288.24, "2026-11-06": 291.31,
          "2026-11-09": 293.3, "2026-11-10": 293.89, "2026-11-11": 294.98, "2026-11-12": 294.45, "2026-11-13": 295.03,
          "2026-11-16": 294.55, "2026-11-17": 292.82, "2026-11-18": 286.01, "2026-11-19": 283.54, "2026-11-20": 286.2,
          "2026-11-23": 288.45, "2026-11-24": 300.28, "2026-11-25": 294.48, "2026-11-27": 291.88, "2026-11-30": 291.1,
          "2026-12-01": 284.83, "2026-12-02": 286.2, "2026-12-03": 285.6, "2026-12-04": 289.55}


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d, indent=1):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, indent=indent, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- 1. decision page
SPEC = {
    "ticker": "ABBV", "date": "2026-11-23", "outcome": "Approved",
    "drug": "RINVOQ (upadacitinib)",
    "indication": "Nonsegmental vitiligo in adults and children 12 years and older",
    "company": "AbbVie Inc.", "cap": "Large",
    "headline": ("The FDA approved RINVOQ (upadacitinib) on November 23, 2026 for adults and children 12 years and older "
                 "with nonsegmental vitiligo; AbbVie announced the approval the same day."),
    "pdufa_note": (f'The FDA\'s approval letter for NDA 211675/S-032 (Rinvoq extended-release tablets, with the companion '
                   f'label supplement NDA 218347/S-006 for Rinvoq LQ), signed November 23, 2026 (<a href="{LTR}" {A}>FDA '
                   f'letter</a>), approves the new indication of treatment of adult and pediatric patients 12 years of age '
                   f'and older with nonsegmental vitiligo. The letter states that the supplements were received on January '
                   f'23, 2026. It waives pediatric studies under age 6 and defers them for ages 6 to 11. AbbVie announced '
                   f'the approval on November 23, 2026, for RINVOQ 15 mg once daily (<a href="{REL}" {A}>AbbVie, November '
                   f'23, 2026</a>). Per AbbVie, in the two Phase 3 Viti-Up studies 25% and 23% of patients on RINVOQ '
                   f'reached F-VASI 75 (facial repigmentation) at week 48, against 6% and 7% on placebo. AbbVie\'s release '
                   f'was carried by PR Newswire at 3:55 PM ET, five minutes before the November 23 close, so that day\'s '
                   f'close includes almost no trading after the news; November 24 was the first full session after it. '
                   f'AbbVie published no PDUFA goal date for this supplement, so no early or late margin is given.'),
    "source": LTR, "source_label": LABEL,
}
jsave("decision_pages_2026_12_07_rinvoq.json", [SPEC])

PX = os.path.join(HERE, "_chart_pxcache.json")
px = json.load(open(PX))
for dd, cl in CLOSES.items():
    old = px.get("ABBV", {}).get(dd)
    assert old is None or abs(old - cl) < 0.02, (dd, old, cl)
    px.setdefault("ABBV", {}).setdefault(dd, cl)
json.dump(px, open(PX, "w"))
import build_decision_page as bdp  # noqa: E402
P = os.path.join(SITE, "fda-decision", SLUG, "index.html")
if not os.path.exists(P):
    bdp.build(SPEC, px)
doc = rd(P)
ANN = '<div class="kv"><span>Announced</span><b>2026-11-23, 3:55 PM ET, five minutes before the close</b></div>'
if "<span>Announced</span>" not in doc:
    doc = doc.replace('<div class="kv"><span>FDA decision date</span><b>2026-11-23</b></div>',
                      '<div class="kv"><span>FDA decision date</span><b>2026-11-23</b></div>' + ANN, 1)
    assert ANN in doc
    wr(P, doc)

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = [
    ["Is RINVOQ approved for vitiligo?",
     "Yes. The FDA approved RINVOQ (upadacitinib) on November 23, 2026 for adults and children 12 years and older with "
     "nonsegmental vitiligo (NDA 211675/S-032). AbbVie announced it the same day."],
    ["What dose of RINVOQ is approved for nonsegmental vitiligo?",
     "Per AbbVie, RINVOQ 15 mg taken once daily. The FDA letter waives pediatric studies under age 6 and defers studies "
     "in children 6 to 11."],
    ["Was the RINVOQ vitiligo decision early or late?",
     "AbbVie published no PDUFA goal date for this supplement, so pdufa.bio gives no margin. The FDA letter states that "
     "the supplement was received on January 23, 2026."]]
jsave("_decision_extra_faq.json", faq)

fa = jload("_fda_action_archive.json", {})
if not (fa.get(SLUG) or {}).get("date"):
    fa[SLUG] = {"checked": TODAY, "class": "SUPPL", "date": "2026-11-23", "letter": LTR,
                "name": "RINVOQ (upadacitinib)", "record": "NDA 211675/S-032", "source_url": LTR,
                "terms": ["RINVOQ", "upadacitinib", "vitiligo"]}
    jsave("_fda_action_archive.json", dict(sorted(fa.items())))

ver = jload("_decision_verification.json")
ver["results"][SLUG] = {
    "ticker": "ABBV", "date": "2026-11-23", "asset": "RINVOQ (upadacitinib), nonsegmental vitiligo",
    "claimed": "approval", "status": "verified_approved",
    "evidence": {"kind": "primary", "source_url": LTR, "source_label": LABEL,
                 "quote": "approved, effective on the date of this letter, for use as recommended in the enclosed "
                          "agreed-upon labeling",
                 "quote_checked": TODAY, "fda_action_date": "2026-11-23", "announced": "2026-11-23"}}
jsave("_decision_verification.json", ver)

# ---------------------------------------------------------------- 2. /pdufa/ABBV-rinvoq
hl = jload("_event_page_decisions.json")
if not any(x.get("slug") == "ABBV-rinvoq" for x in hl["links"]):
    hl["links"].append({
        "slug": "ABBV-rinvoq", "decision": SLUG, "fda_action_date": "2026-11-23", "brand": "RINVOQ",
        "reviewer": f"builder {TODAY}",
        "why": ("This page is RINVOQ in nonsegmental vitiligo, which has no dataset row (AbbVie never stated a goal "
                "date). The FDA approved it on November 23, 2026 (NDA 211675/S-032 letter) and AbbVie announced it the "
                "same day."),
        "source": LTR})
    jsave("_event_page_decisions.json", hl)

P = os.path.join(SITE, "pdufa", "ABBV-rinvoq", "index.html")
d0 = doc = rd(P)
APPR = (f'was approved by the FDA on November 23, 2026 for adults and children 12 years and older with nonsegmental '
        f'vitiligo (<a href="/fda-decision/{SLUG}">decision and FDA letter</a>)')
for old, new in (
    ("is under FDA review to treat Non-segmental vitiligo (NSV)", APPR),
    ("is AbbVie Inc.'s candidate under FDA review for Non-segmental vitiligo (NSV)",
     "was approved by the FDA on November 23, 2026 for adults and children 12 years and older with nonsegmental "
     "vitiligo. AbbVie announced the approval the same day"),
    ("is AbbVie Inc.&#x27;s candidate under FDA review for Non-segmental vitiligo (NSV)",
     "was approved by the FDA on November 23, 2026 for adults and children 12 years and older with nonsegmental "
     "vitiligo. AbbVie announced the approval the same day"),
    ("The FDA PDUFA target date for ABBV (AbbVie Inc.) has not been sourced. We hold no filing or release stating a "
     "date for RINVOQ (upadacitinib).",
     "The FDA approved RINVOQ in nonsegmental vitiligo on November 23, 2026. AbbVie never published a PDUFA goal "
     "date for it."),
):
    doc = doc.replace(old, new)
if doc != d0:
    wr(P, doc)
    print("  /pdufa/ABBV-rinvoq: story and FAQ say approved on 2026-11-23")
# the decided-language rewrite left "(upadacitinib) (Non-segmental vitiligo (NSV)). ... and the primary." (re-run safe)
DESC = ("The FDA approved AbbVie&#x27;s RINVOQ (upadacitinib) for nonsegmental vitiligo, ages 12 and up, on November 23, "
        "2026. Sourced to the FDA&#x27;s approval letter.")
doc = rd(P)
doc2 = re.sub(r'(<meta (?:name="description"|property="og:description"|name="twitter:description") content=")[^"]*'
              r'and the primary\.(")', lambda m: m.group(1) + DESC + m.group(2), doc)
if doc2 != doc:
    wr(P, doc2)
    print("  /pdufa/ABBV-rinvoq: description rewritten")
# red team 2026-12-06: the page linked NCT04927975, the adult Phase 2 dose-ranging study, not the Phase 3 Viti-Up trial
# (NCT06118411, ClinicalTrials.gov: "Phase 3 ... Upadacitinib in Adult and Adolescent Subjects With Non-Segmental
# Vitiligo", acronym Viti-Up) on which the approval rests; and the decided FAQ answer kept the pending-tense trailer.
doc = rd(P)
doc2 = doc.replace("NCT04927975", "NCT06118411")
doc2 = doc2.replace("AbbVie never published a PDUFA goal date for it. Dates are company/FDA-sourced and can slip. Verify "
                    "against primary filings.", "AbbVie never published a PDUFA goal date for it.")
if doc2 != doc:
    wr(P, doc2)
    print("  /pdufa/ABBV-rinvoq: Viti-Up NCT06118411 linked; FAQ trailer removed")
left = [s for s in ("under FDA review", "candidate under") if s in rd(P)]
print("  /pdufa/ABBV-rinvoq: pending phrasing left:", left or "none")

# ---------------------------------------------------------------- 3. calendar
ROW = re.compile(r'<a class="row" href="/pdufa/ABBV-rinvoq"><div class="t">ABBV · Q4 2026 \(est\.\)</div>'
                 r'<div class="d">[^<]*</div></a>')
OK = '<span style="color:#5fd07a;font-weight:700">'
DEC = (f'<a class="row" data-dec="1" href="/fda-decision/{SLUG}"><div class="t">ABBV &middot; 2026-11-23 {OK}✓</span>'
       f'</div><div class="d">{OK}Approved</span>: RINVOQ (upadacitinib): nonsegmental vitiligo</div></a>')


def insert_dated(doc, row, d):
    for m in re.finditer(r'<a class="row"[^>]*>\s*<div class="t">[A-Z./ ]+\s*(?:&middot;|·)\s*(\d{4}-\d{2}-\d{2})', doc):
        if m.group(1) > d:
            return doc[:m.start()] + row + doc[m.start():]
    return doc


for rel in ("calendar/index.html", "calendar/2026/november/index.html"):
    p = os.path.join(SITE, rel)
    d0 = d = rd(p)
    d = ROW.sub("", d)
    if f"/fda-decision/{SLUG}" not in d:
        d = insert_dated(d, DEC, "2026-11-23")
    if d != d0:
        wr(p, d)
        print(f"  {rel}: RINVOQ Q4 row retired, decided row added")

UB = os.path.join(HERE, "_calendar_unbacked_q4_rows.json")
ub = json.load(io.open(UB, encoding="utf-8"))
ub["rows"] = [x for x in ub["rows"] if x.get("page") != "/pdufa/ABBV-rinvoq"]
if len(ub["rows"]) < ub.get("baseline_count", 99):
    ub["baseline_count"] = len(ub["rows"])
    ub["baseline_note"] += (f" Lowered to {len(ub['rows'])} on {TODAY}: RINVOQ in nonsegmental vitiligo was approved "
                            "(FDA letter NDA 211675/S-032, November 23, 2026; AbbVie, November 23).")
io.open(UB, "w", encoding="utf-8").write(json.dumps(ub, indent=1, ensure_ascii=False) + "\n")

# ---------------------------------------------------------------- 4. /corrections
cor = jload("_corrections.json")
if not any(e.get("page") == "/pdufa/ABBV-rinvoq" and e.get("date") == TODAY for e in cor["entries"]):
    cor["entries"].append({
        "date": TODAY, "page": "/pdufa/ABBV-rinvoq",
        "was": ("RINVOQ (upadacitinib) in nonsegmental vitiligo was described as \"under FDA review\" with \"Date not "
                "sourced\", and the calendar listed it as \"Q4 2026 (est.)\", until December 6, 2026."),
        "now": ("The FDA approved RINVOQ for adults and children 12 years and older with nonsegmental vitiligo on "
                "November 23, 2026. The page says so and links /fda-decision/ABBV-2026-11-23; the estimated calendar "
                "row is removed."),
        "source": f"FDA approval letter, NDA 211675/S-032, November 23, 2026 ({LTR}); AbbVie release, November 23, 2026"})
    jsave("_corrections.json", cor)
print("apply_1207_rinvoq_nsv: done")
