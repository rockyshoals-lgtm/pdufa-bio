# -*- coding: utf-8 -*-
"""apply_1212_jnj_myeloma.py -- TALVEY and TECVAYLI multiple myeloma approvals, FDA letters signed Dec 10, 2026.

Lead: an outside daily audit David pasted on Dec 12 (treated as a lead, not a source). Neither supplement had a PDUFA
row (J&J stated no goal dates), so no watcher was armed and /drug/tecvayli still said "most recent: Mar 5, 2026".

Primary sources read 2026-12-12 ~02:30 UTC (9:30 PM ET Dec 11, 6:30 PM PT; RULE 1):
  FDA letter BLA 761342/S-022 (TALVEY), "SUPPLEMENT APPROVAL", sBLA received March 30, 2026, signed electronically
    12/10/2026 12:48:38 PM: new indication for adults with relapsed or refractory multiple myeloma, in combination with
    daratumumab and hyaluronidase-fihj, with or without pomalidomide, who have received at least one prior line of
    therapy including a proteasome inhibitor and an immunomodulatory agent.
  FDA letter BLA 761291/S-019 (TECVAYLI), "SUPPLEMENT APPROVAL", sBLA received March 10, 2026, signed electronically
    12/10/2026 12:47:39 PM: new indication, as monotherapy, for adults with relapsed or refractory multiple myeloma who
    have received one prior line of therapy including an immunomodulatory agent and an anti-CD38 monoclonal antibody,
    or two or more prior lines including a proteasome inhibitor, an immunomodulatory agent and an anti-CD38 antibody.
  Drugs@FDA lists both supplements with action date 12/10/2026.
  Johnson & Johnson release dated December 10, 2026 (jnj.com press releases list) announcing both.
Not stated on the page: the audit's "traditional approval conversion" wording. The TALVEY letter cites the original
  accelerated approval (21 CFR 601 Subpart E), records postmarketing requirement 4473-1 as fulfilled and says approval of
  this supplement "fulfills your commitments made under 21 CFR 601.41", but does not use the words "traditional approval";
  the TECVAYLI letter says nothing on it. Trial names were not read at source, so none are given.
BLA 761291/S-022 (Dec 11, corrected letter) is a REMS modification, not an indication.
No goal date was disclosed, so no early or late margin. JNJ closes are not loaded (price feed over its allowance), so
the page is built with no_prices. Facts only; not investment advice. Idempotent.
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
DAY = "2026-12-10"
SLUG = f"JNJ-{DAY}"
TAL_L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761342Orig1s022ltr.pdf"
TEC_L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/761291Orig1s019ltr.pdf"
REL = ("https://www.jnj.com/media-center/press-releases/johnson-johnson-receives-fda-approval-for-talvey-talquetamab-"
       "tgvs-plus-darzalex-faspro-daratumumab-and-hyaluronidase-fihj-the-first-and-only-gprc5d-targeted-regimen-as-"
       "early-as-second-line-relapsed-or-refractory-multiple-myeloma")
PREV = "/fda-decision/JNJ-2026-03-05"

SPEC = {
    "ticker": "JNJ", "date": DAY, "fda_action_date": DAY, "outcome": "Approved", "no_prices": True,
    "drug": "TECVAYLI (teclistamab-cqyv) and TALVEY (talquetamab-tgvs)",
    "indication": ("Relapsed or refractory multiple myeloma after at least one prior line: TECVAYLI as monotherapy; "
                   "TALVEY with daratumumab and hyaluronidase-fihj, with or without pomalidomide"),
    "company": "Johnson & Johnson", "cap": "Large",
    "headline": ("The FDA approved two Johnson & Johnson multiple myeloma supplements on December 10, 2026: TALVEY with "
                 "daratumumab and hyaluronidase-fihj, with or without pomalidomide, and TECVAYLI as monotherapy, both "
                 "for relapsed or refractory disease after at least one prior line of therapy."),
    "h1": ('TECVAYLI and TALVEY <span class="g">FDA approvals for multiple myeloma</span>: Dec 10, 2026'),
    "pdufa_note": (
        f'The FDA\'s supplement approval letter for TALVEY, BLA 761342 supplement 22, signed December 10, 2026 '
        f'(<a href="{TAL_L}" {A}>FDA letter</a>), adds a new indication for adults with relapsed or refractory '
        f'multiple myeloma, in combination with daratumumab and hyaluronidase-fihj, with or without pomalidomide, who '
        f'have received at least one prior line of therapy including a proteasome inhibitor and an immunomodulatory '
        f'agent; the supplement was received on March 30, 2026. The FDA\'s supplement approval letter for TECVAYLI, '
        f'BLA 761291 supplement 19, signed the same day (<a href="{TEC_L}" {A}>FDA letter</a>), adds TECVAYLI as '
        f'monotherapy for adults with relapsed or refractory multiple myeloma who have received one prior line of '
        f'therapy including an immunomodulatory agent and an anti-CD38 monoclonal antibody, or two or more prior lines '
        f'including a proteasome inhibitor, an immunomodulatory agent and an anti-CD38 monoclonal antibody; that '
        f'supplement was received on March 10, 2026. Johnson &amp; Johnson announced both approvals on December 10, '
        f'2026 (<a href="{REL}" {A}>Johnson &amp; Johnson, December 10, 2026</a>). TECVAYLI\'s previous indication approval '
        f'was on March 5, 2026 (<a href="{PREV}">March 5, 2026 decision</a>). We hold no publicly disclosed PDUFA goal '
        f'date for either supplement, so no early or late margin is given.'),
    "source": TAL_L, "source_label": "FDA approval letters, BLA 761342 S-022 and BLA 761291 S-019",
}
FAQ = [
    ["Was TALVEY approved with DARZALEX FASPRO?",
     "Yes. The FDA's letter signed December 10, 2026 approves TALVEY (talquetamab-tgvs) with daratumumab and "
     "hyaluronidase-fihj, with or without pomalidomide, for adults with relapsed or refractory multiple myeloma who "
     "have received at least one prior line of therapy including a proteasome inhibitor and an immunomodulatory agent."],
    ["Is TECVAYLI approved as early as first relapse?",
     "Yes. The FDA's letter signed December 10, 2026 approves TECVAYLI (teclistamab-cqyv) as monotherapy for adults "
     "with relapsed or refractory multiple myeloma after one prior line of therapy that included an immunomodulatory "
     "agent and an anti-CD38 monoclonal antibody, or after two or more prior lines including a proteasome inhibitor, an "
     "immunomodulatory agent and an anti-CD38 monoclonal antibody."],
    ["Was there a PDUFA date for these approvals?",
     "Johnson & Johnson did not disclose goal dates for either supplement. Per the FDA's letters, the TALVEY supplement "
     "was received on March 30, 2026 and the TECVAYLI supplement on March 10, 2026."]]
ARCH = {"checked": "2026-12-12", "class": "EFFICACY", "date": DAY, "letter": TAL_L,
        "name": "TECVAYLI (teclistamab-cqyv) and TALVEY (talquetamab-tgvs)",
        "record": "BLA 761291 SUPPL-19; BLA 761342 SUPPL-22", "source_url": TAL_L,
        "terms": ["TALVEY", "talquetamab", "TECVAYLI", "teclistamab"]}


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


c = jload("_drug_approvals_confirmed.json")
if not any(a.get("slug") == "tecvayli" and a.get("date") == DAY for a in c["approvals"]):
    c["approvals"].append({"slug": "tecvayli", "date": DAY, "brand": "TECVAYLI", "source": TEC_L})
jsave("_drug_approvals_confirmed.json", c)

faq = jload("_decision_extra_faq.json", {})
faq[SLUG] = FAQ
jsave("_decision_extra_faq.json", faq)

fa = jload("_fda_action_archive.json", {})
if not (fa.get(SLUG) or {}).get("date"):
    fa[SLUG] = ARCH
jsave("_fda_action_archive.json", fa)

jsave("decision_pages_2026_12_12_jnj.json", [SPEC])
import build_decision_page as bdp  # noqa: E402
bdp.build(SPEC, json.load(open(os.path.join(HERE, "_chart_pxcache.json"))))
