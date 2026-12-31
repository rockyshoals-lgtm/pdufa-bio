# -*- coding: utf-8 -*-
"""apply_1231b_attrib.py -- attribution sweep over every row whose goal date or readout window moved (Dec 31, 2026).

Swept: the 11 dataset PDUFA rows with _d.prior_pdufa_date or a date_history that moved (CORT x2, CAPR, GSK/NUVL,
VRTX, PRAX, COGT, NVO Mim8, AGIO, BLTE, EXEL), the 10 sourced 2026 extensions on /pdufa-date-changes, the 228 readout
rows with a moved date_history and the 37 FIXED entries in _date_checks.json. Pages were built with the workflow's
event-page steps and read for any sentence, description, FAQ answer, Markdown copy block or source label that credits
a new date to an older filing, names a filing by the wrong date, or states an old date as current.

Fixes (each read from its primary source on Dec 31, 2026; one /corrections entry per page):
  1. /pdufa/CORT-relacorilant and /fda-decision/CORT-2025-12-31 (CRL block, _crl_letter_findings.json note) said the
     resubmission has "a PDUFA goal date of December 17, 2026". Corcept's July 29, 2026 release (SEC EX-99.1) set
     December 17, 2026; Corcept's December 11, 2026 release says the FDA extended it by 90 days, to March 17, 2027.
       https://www.sec.gov/Archives/edgar/data/1088856/000162828026050607/cort072926ex991pressrelease.htm
       https://ir.corcept.com/news-releases/news-release-details/corcept-receives-extension-fda-review-period-its-new-drug
  2. /fda-decision/COGT-2026-11-24 (FAQ answer and body, _decision_extra_faq.json) said the nonadvanced systemic
     mastocytosis application has "goal date December 30, 2026" and remains open. Cogent's 8-K dated December 30, 2026:
     "The PDUFA target action date is now March 30, 2027."
       https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm
  3. /pdufa/COGT-bezuclastinib (the decided GIST/PEAK page) kept the trial sentence "Per Cogent's August 10, 2026 8-K,
     ... (SUMMIT) is December 30, 2026". enrich_event_pages.py writes that block only on pending pages, so PR 1029's
     corrected _event_trial_facts.json sentence never reached this page; this script writes the TRIAL block from that
     entry, rendered exactly as enrich_event_pages.py renders it. Its pending-tense description ("has an FDA goal date
     of November 30, 2026") is rewritten by fix_decided_event_meta.py, whose stale-tense pattern now includes that
     phrase (also corrects /pdufa/RHHBY-giredestrant and /pdufa/RHHBY-giredestrant-evera, entries 5 and 6).
       https://www.fda.gov/drugs/cancer-approvals/fda-approves-bezuclastinib-combination-sunitinib-advanced-gastrointestinal-stromal-tumors
  4. /adcomm/CAPR-2026-07-29 (hand-built page) said "the FDA makes the final decision by the Aug 22, 2026 PDUFA date"
     and listed "PDUFA date Aug 22, 2026". Capricor, August 24, 2026: the FDA extended the date "from August 22, 2026
     to November 22, 2026"; the FDA's Complete Response Letter is dated November 20, 2026.
       https://www.globenewswire.com/news-release/2026/08/24/3349793/0/en/capricor-therapeutics-announces-extension-of-pdufa-target-action-date-as-fda-continues-review-of-deramiocel-bla.html
       https://download.open.fda.gov/crl/CRL_BLA125842_20261120.pdf
  5./6. /pdufa/RHHBY-giredestrant and /pdufa/RHHBY-giredestrant-evera: decided pages whose descriptions still read
     "has an FDA goal date of ..." (approved November 23 and November 16, 2026 per the FDA's notices); rewritten by
     fix_decided_event_meta.py as above.
       https://www.fda.gov/drugs/cancer-approvals/fda-approves-giredestrant-adjuvant-treatment-er-positive-her2-negative-stage-i-ii-and-iii-breast
       https://www.fda.gov/drugs/cancer-approvals/fda-approves-giredestrant-combination-everolimus-er-positive-her2-negative-esr1-mutated-locally
Idempotent. Facts only, not investment advice.
"""
import html
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")

CORT_JUL = "https://www.sec.gov/Archives/edgar/data/1088856/000162828026050607/cort072926ex991pressrelease.htm"
CORT_DEC = "https://ir.corcept.com/news-releases/news-release-details/corcept-receives-extension-fda-review-period-its-new-drug"
COGT_DEC = "https://www.sec.gov/Archives/edgar/data/1622229/000119312526514026/d159866d8k.htm"
COGT_FDA = ("https://www.fda.gov/drugs/cancer-approvals/"
            "fda-approves-bezuclastinib-combination-sunitinib-advanced-gastrointestinal-stromal-tumors")
CAPR_AUG = ("https://www.globenewswire.com/news-release/2026/08/24/3349793/0/en/capricor-therapeutics-announces-"
            "extension-of-pdufa-target-action-date-as-fda-continues-review-of-deramiocel-bla.html")
RHHBY_ADJ = ("https://www.fda.gov/drugs/cancer-approvals/"
             "fda-approves-giredestrant-adjuvant-treatment-er-positive-her2-negative-stage-i-ii-and-iii-breast")
RHHBY_EVE = ("https://www.fda.gov/drugs/cancer-approvals/"
             "fda-approves-giredestrant-combination-everolimus-er-positive-her2-negative-esr1-mutated-locally")

CORT_OLD = ("The application under review is Corcept's resubmission of this NDA, with a PDUFA goal date of "
            "December 17, 2026. The letter is the FDA's statement of what the resubmission has to answer.")
CORT_NEW = ("The application under review is Corcept's resubmission of this NDA. Corcept's July 29, 2026 release gave "
            "its PDUFA date as December 17, 2026; on December 11, 2026 Corcept said the FDA extended it by 90 days, "
            "to March 17, 2027. The letter is the FDA's statement of what the resubmission has to answer.")

COGT_FAQ_OLD = ("No. The FDA notice names only GIST with sunitinib. Cogent's applications in nonadvanced systemic "
                "mastocytosis (goal date December 30, 2026) and advanced systemic mastocytosis (goal date June 29, "
                "2027) are tracked separately and remain open.")
COGT_FAQ_NEW = ("No. The FDA notice names only GIST with sunitinib. Cogent's applications in nonadvanced systemic "
                "mastocytosis (goal date March 30, 2027, extended from December 30, 2026 per Cogent's 8-K of "
                "December 30, 2026) and advanced systemic mastocytosis (goal date June 29, 2027) are tracked "
                "separately and remain open.")

CAPR_PAGE = os.path.join(SITE, "adcomm", "CAPR-2026-07-29", "index.html")
CAPR_EDITS = [
    ("The vote is non-binding; the FDA makes the final decision by the Aug 22, 2026 PDUFA date.",
     "The vote is non-binding; the FDA makes the final decision. The PDUFA date at the time of the meeting was "
     "Aug 22, 2026; on Aug 24, 2026 Capricor said the FDA had extended it to Nov 22, 2026 "
     f'(<a href="{CAPR_AUG}" rel="noopener" style="color:var(--gold)">Capricor release</a>), and the FDA issued a '
     'Complete Response Letter dated Nov 20, 2026 (<a href="/fda-decision/CAPR-2026-11-20" '
     'style="color:var(--gold)">decision page</a>).'),
    ('<div class="kv"><span>PDUFA date</span><b>Aug 22, 2026</b></div>',
     '<div class="kv"><span>PDUFA date</span><b>Aug 22, 2026, extended to Nov 22, 2026</b></div>'),
]

PEAK_PAGE = os.path.join(SITE, "pdufa", "COGT-bezuclastinib", "index.html")
PEAK_ID = "pdufa_cogt_2026-11-30"

CORR = [
    {"date": "2026-12-31", "page": "/pdufa/CORT-relacorilant",
     "was": ("The block on the FDA's earlier Complete Response Letter said the resubmission had \"a PDUFA goal date of "
             "December 17, 2026\", after the FDA had extended that date to March 17, 2027."),
     "now": ("It credits December 17, 2026 to Corcept's July 29, 2026 release and the 90-day extension to March 17, "
             "2027 to Corcept's December 11, 2026 release."),
     "source": CORT_DEC},
    {"date": "2026-12-31", "page": "/fda-decision/CORT-2025-12-31",
     "was": ("The page said Corcept's resubmission had \"a PDUFA goal date of December 17, 2026\", after the FDA had "
             "extended that date to March 17, 2027."),
     "now": ("It credits December 17, 2026 to Corcept's July 29, 2026 release and the 90-day extension to March 17, "
             "2027 to Corcept's December 11, 2026 release."),
     "source": CORT_DEC},
    {"date": "2026-12-31", "page": "/fda-decision/COGT-2026-11-24",
     "was": ("The answer to \"Does this approval cover systemic mastocytosis?\" gave the nonadvanced systemic "
             "mastocytosis application's goal date as December 30, 2026."),
     "now": ("It gives March 30, 2027, extended from December 30, 2026 per Cogent's 8-K of December 30, 2026."),
     "source": COGT_DEC},
    {"date": "2026-12-31", "page": "/pdufa/COGT-bezuclastinib",
     "was": ("The decided GIST (PEAK) page said \"Per Cogent's August 10, 2026 8-K, ... the PDUFA date for bezuclastinib "
             "in nonadvanced systemic mastocytosis (SUMMIT) is December 30, 2026\", and its description said the GIST "
             "application \"has an FDA goal date of November 30, 2026\" after the FDA approved it on November 24, 2026."),
     "now": ("The sentence says both dates were set in the August 10, 2026 8-K and that, per Cogent's December 30, 2026 "
             "8-K, the FDA extended the SUMMIT date to March 30, 2027; the description states the November 24, 2026 "
             "approval and the November 30, 2026 goal date."),
     "source": COGT_DEC},
    {"date": "2026-12-31", "page": "/adcomm/CAPR-2026-07-29",
     "was": ("The meeting page said the FDA makes its final decision \"by the Aug 22, 2026 PDUFA date\" and listed the "
             "PDUFA date as Aug 22, 2026."),
     "now": ("It says Aug 22, 2026 was the PDUFA date at the time of the meeting, that Capricor said on Aug 24, 2026 the "
             "FDA extended it to Nov 22, 2026, and that the FDA issued a Complete Response Letter dated Nov 20, 2026."),
     "source": CAPR_AUG},
    {"date": "2026-12-31", "page": "/pdufa/RHHBY-giredestrant",
     "was": ("The description of this decided page said the adjuvant giredestrant NDA \"has an FDA goal date of November "
             "30, 2026\" after the FDA approved it on November 23, 2026."),
     "now": "It states the November 23, 2026 approval and the November 30, 2026 goal date.",
     "source": RHHBY_ADJ},
    {"date": "2026-12-31", "page": "/pdufa/RHHBY-giredestrant-evera",
     "was": ("The description of this decided page said the giredestrant plus everolimus NDA \"has an FDA goal date of "
             "December 18, 2026\" after the FDA approved it on November 16, 2026."),
     "now": "It states the November 16, 2026 approval and the December 18, 2026 goal date.",
     "source": RHHBY_EVE},
]


def esc(s):
    return html.escape(str(s or ""), quote=True)


def load(p):
    return json.load(io.open(p, encoding="utf-8"))


def main():
    n = 0
    # 1. CORT CRL note
    p = os.path.join(HERE, "_crl_letter_findings.json")
    raw = io.open(p, encoding="utf-8").read()
    if CORT_OLD in raw:
        f = load(p)
        hits = 0

        def walk(o):
            nonlocal hits
            if isinstance(o, dict):
                if o.get("note") == CORT_OLD:
                    o["note"] = CORT_NEW; hits += 1
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(f)
        assert hits == 1, hits
        io.open(p, "w", encoding="utf-8", newline="\n").write(
            json.dumps(f, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
        n += 1
    # 2. COGT decision FAQ
    p = os.path.join(HERE, "_decision_extra_faq.json")
    raw = io.open(p, encoding="utf-8").read()
    if COGT_FAQ_OLD in raw:
        f = load(p)
        qa = f["COGT-2026-11-24"]
        k = [i for i, x in enumerate(qa) if x[1] == COGT_FAQ_OLD]
        assert len(k) == 1
        qa[k[0]][1] = COGT_FAQ_NEW
        io.open(p, "w", encoding="utf-8", newline="\n").write(
            json.dumps(f, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
        n += 1
    # 3. decided PEAK page: TRIAL block from the PR 1029 facts entry, rendered as enrich_event_pages.py renders it
    facts = load(os.path.join(HERE, "_event_trial_facts.json"))[PEAK_ID]
    srcs = [x for x in facts.get("sources") or [] if isinstance(x, dict) and x.get("url")]
    links = "; ".join(f'<a href="{esc(x["url"])}" rel="noopener">{esc(x.get("label") or "source")}</a>' for x in srcs)
    tb = ('<!--TRIAL:BEGIN--><p class="sub" style="margin:10px 0 0">' + esc(facts["sentence"].strip())
          + (f" ({links})" if links else "") + "</p><!--TRIAL:END-->")
    doc = io.open(PEAK_PAGE, encoding="utf-8").read()
    assert doc.count("<!--TRIAL:BEGIN-->") == 1
    new = re.sub(r"<!--TRIAL:BEGIN-->.*?<!--TRIAL:END-->", lambda m: tb, doc, flags=re.S)
    if new != doc:
        io.open(PEAK_PAGE, "w", encoding="utf-8", newline="\n").write(new); n += 1
    # 4. CAPR AdComm page (hand-built)
    doc = io.open(CAPR_PAGE, encoding="utf-8").read()
    new = doc
    for old, rep in CAPR_EDITS:
        if rep in new:
            continue
        assert new.count(old) == 1, old
        new = new.replace(old, rep)
    if new != doc:
        io.open(CAPR_PAGE, "w", encoding="utf-8", newline="\n").write(new); n += 1
    # corrections
    cp = os.path.join(HERE, "_corrections.json")
    c = load(cp)
    ents = c["entries"]
    for e in CORR:
        if not any(x.get("page") == e["page"] and x.get("date") == e["date"] and x.get("was") == e["was"]
                   for x in ents):
            ents.append(e); n += 1
    io.open(cp, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
    print(f"{n} change(s)")


if __name__ == "__main__":
    main()
