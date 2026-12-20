# -*- coding: utf-8 -*-
"""apply_1218_camrf_hnsbf_crls.py -- posts two complete response letters announced Dec 18, 2026 (Eastern).

Both read at the companies' own sites on Dec 19-20, 2026 (OMW, catalyst-outcome SOP):
  - Camurus CAM2029 (octreotide subcutaneous depot, Oclaiz) NDA resubmission, acromegaly. Release "Camurus provides new
    regulatory update on CAM2029 in acromegaly in the US", submitted for publication 00:20 CET Dec 19, 2026
    = 18:20 ET Dec 18, 2026 (RULE 1: CET is ET+6). Goal date December 18, 2026 (Camurus release 2026-07-17).
  - Hansa Biopharma imlifidase BLA, desensitization of highly sensitized adult kidney transplant patients. Release
    "Hansa Biopharma receives Complete Response Letter from FDA ...", 23:40 CET Dec 18, 2026 = 17:40 ET Dec 18, 2026.
    Goal date December 19, 2026 (Hansa release 2026-03-04).
Neither release dates the letter itself, so every surface says "announced" and no early or late margin is published
(decision_date_unsourced). Built with no_prices. Facts only; not investment advice.
"""
import datetime as dt
import html
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
A = 'rel="noopener" style="color:#e3ba5e"'
DAY = "2026-12-18"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

CAM_SRC = "https://www.camurus.com/media/press-releases/2026/camurus-provides-new-regulatory-update-on-cam2029-in-acromegaly-in-the-us/"
HNS_SRC = ("https://www.hansabiopharma.com/media/press-releases/2026/hansa-biopharma-receives-complete-response-letter-from-"
           "fda-regarding-imlifidase-for-the-desensitization-of-highly-sensitized-kidney-transplant-patients/")
POSTS = [
    {
        "rid": "pdufa_camrf_2026-12-18", "ticker": "CAMRF", "goal": "2026-12-18", "company": "Camurus", "cap": "Mid",
        "goal_src": "https://www.camurus.com/media/press-releases/2026/camurus-nda-resubmission-for-cam2029-in-acromegaly-accepted-for-review-by-the-us-fda/",
        "goal_label": "Camurus release, July 17, 2026",
        "drug": "CAM2029 (Oclaiz, octreotide extended-release injection)", "short": "CAM2029", "ind": "Acromegaly", "ind_lc": "acromegaly",
        "app": "New Drug Application", "src": CAM_SRC, "label": "Camurus release, December 18, 2026 (6:20 PM ET; dated December 19 CET)",
        "quote": ("The CRL does not raise any concerns regarding the clinical efficacy, safety or quality of CAM2029."),
        "detail": ("Per Camurus, the letter relates to the application as resubmitted in June 2026 and refers to the "
                   "outstanding inspection observations at the European contract manufacturer, which according to the "
                   "FDA may not be specific to the CAM2029 application. It is the third complete response letter for "
                   "CAM2029: the FDA's published letters on NDA 218600 show earlier ones dated "
                   "October 21, 2024 and June 10, 2026. Amendments Camurus submitted on November 30 and December 2, 2026, which replaced that manufacturer with a US-based "
                   "manufacturer, were not reviewed in this cycle; Camurus said the US manufacturer was recently inspected by the FDA "
                   "with a satisfactory outcome. Camurus said it will submit an updated application "
                   "and that the FDA will assign a new PDUFA target action date once it accepts the resubmission, with "
                   "a two- or six-month review depending on its classification."),
        "faq": [["What did Camurus say the FDA cited?",
                 "Per Camurus, the complete response letter refers to outstanding inspection observations at the "
                 "European contract manufacturer named in the application as resubmitted in June 2026, and does not "
                 "raise any concerns regarding the clinical efficacy, safety or quality of CAM2029."],
                ["What happens next for CAM2029?",
                 "Camurus said it will submit an updated application. Amendments filed on November 30 and December 2, "
                 "2026 replaced the European manufacturer with a US-based manufacturer and were not reviewed in this "
                 "cycle. The FDA assigns a new PDUFA date when it accepts the resubmission; the review is two or six "
                 "months depending on its classification."]],
    },
    {
        "rid": "pdufa_hnsbf_2026-12-19", "ticker": "HNSBF", "goal": "2026-12-19", "company": "Hansa Biopharma", "cap": "Small",
        "goal_src": "https://www.hansabiopharma.com/files/Main/1219/4317024/2026-03-04-bla-fda-pdufa-dec-imlifidase-pr-eng-final.pdf",
        "goal_label": "Hansa release, March 4, 2026",
        "drug": "Imlifidase", "short": "imlifidase",
        "ind": "Desensitization of highly sensitized adult kidney transplant patients with a positive crossmatch against a deceased donor",
        "ind_lc": "desensitization of highly sensitized adult kidney transplant patients",
        "ind_full": "desensitization of highly sensitized adult kidney transplant patients with a positive crossmatch against a deceased donor",
        "app": "Biologics License Application", "src": HNS_SRC, "label": "Hansa Biopharma release, December 18, 2026 (5:40 PM ET)",
        "quote": ("The CRL does not identify any deficiencies concerning the clinical safety or efficacy data submitted in "
                  "support of the BLA and did not request any additional clinical studies."),
        "detail": ("Per Hansa, the letter identified deficiencies related to compliance with current Good Manufacturing "
                   "Practice (CGMP) requirements at a third-party manufacturing facility that must be satisfactorily resolved before "
                   "the BLA can be approved. Hansa said it intends to promptly request a Type A meeting with the FDA; it gave "
                   "no resubmission timing."),
        "faq": [["What did Hansa say the FDA cited?",
                 "Per Hansa, the complete response letter identified deficiencies related to compliance with current "
                 "Good Manufacturing Practice (CGMP) requirements at a third-party manufacturing facility, and did not "
                 "identify any deficiencies concerning the clinical safety or efficacy data or request additional "
                 "clinical studies."],
                ["What happens next for imlifidase in the US?",
                 "Hansa said it intends to promptly request a Type A meeting with the FDA to discuss the letter and agree "
                 "on the actions needed for a BLA resubmission. It gave no resubmission date."]],
    },
]


def mdy(s):
    d = dt.date.fromisoformat(s)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def jload(p, default=None):
    p = os.path.join(HERE, p)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
faq = jload("_decision_extra_faq.json", {})
specs = []
for p in POSTS:
    slug = f"{p['ticker']}-{DAY}"
    page = f"/fda-decision/{slug}"
    gap = (dt.date.fromisoformat(p["goal"]) - dt.date.fromisoformat(DAY)).days
    gtxt = f"the {mdy(p['goal'])} goal date {p['company']} disclosed"
    when = f"on {gtxt}" if gap == 0 else f"before {gtxt}"
    r = next(x for x in rows if x["id"] == p["rid"])
    assert r.get("dp") == "day" and r.get("d") == p["goal"] and r.get("st") == "Upcoming", f"{p['rid']} changed; re-verify"
    r.update({"st": "Decided", "oc": "CRL", "dcd": DAY, "url": page, "ua": NOW})
    lead = (f"{p['company']} announced on {mdy(DAY)} that the FDA issued a complete response letter for its "
            f"{p['short']} {p['app']} for {p.get('ind_full', p['ind_lc'])}")
    d = r.setdefault("_d", {})
    d.update({
        "decision_source": p["label"], "decision_source_url": p["src"], "decision_date_unsourced": True,
        "decision_quote": p["quote"],
        "decision_note": (f"{p['company']} announced the complete response letter on {mdy(DAY)}, {when}. The FDA's own "
                          f"record of the action day was not read when this row was updated, so no early or late margin "
                          f"is published yet."),
        "announcement": p["label"], "announcement_url": p["src"],
        "seo_desc": (f"{p['company']} announced Dec 18, 2026 that the FDA issued a complete response letter for "
                     f"{p['short']} ({p['ind_lc'][:60]}), citing a third-party manufacturer. Source: {p['company']}'s release."),
    })
    print(f"  {p['rid']}: Decided / CRL, announced {DAY} -> {page}")
    same = "the same day as that goal date" if gap == 0 else f"one day before that goal date"
    faq[slug] = [[f"When was the {p['short']} PDUFA date?",
                  f"{p['company']} disclosed a PDUFA target action date of {mdy(p['goal'])} ({p['goal_label']}). "
                  f"It announced the complete response letter on {mdy(DAY)}, {same}."]] + p["faq"]
    specs.append({
        "ticker": p["ticker"], "date": DAY, "outcome": "CRL", "no_prices": True,
        "drug": p["drug"], "indication": p["ind"], "company": p["company"], "cap": p["cap"],
        "headline": f"{lead}.",
        "h1": (f'{html.escape(p["drug"])} <span class="g">complete response letter for {html.escape(p["ind_lc"])}</span>: '
               f'announced Dec 18, 2026'),
        "pdufa_note": (f'{html.escape(lead)} (<a href="{p["src"]}" {A}>{html.escape(p["label"])}</a>). {p["company"]} had '
                       f'disclosed a PDUFA target action date of {mdy(p["goal"])} (<a href="{p["goal_src"]}" {A}>'
                       f'{html.escape(p["goal_label"])}</a>), so the announcement came '
                       f'{"on" if gap == 0 else "before"} that goal date. The FDA\'s own record of the action day had not '
                       f'been read when this page was published, so no early or late margin is given yet. '
                       f'{html.escape(p["detail"])}'),
        "source": p["src"], "source_label": p["label"],
    })
io.open(P, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
jsave("_decision_extra_faq.json", faq)
jsave("decision_pages_2026_12_18_crls.json", specs)
import build_decision_page as bdp  # noqa: E402
px = json.load(open(os.path.join(HERE, "_chart_pxcache.json")))
for s in specs:
    bdp.build(s, px)
    print(f"  built /fda-decision/{s['ticker']}-{DAY}")
print("Next: sh finalize_decision_page.sh, mark_event_pages_decided, red team, PR.")
