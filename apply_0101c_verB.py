# -*- coding: utf-8 -*-
"""apply_0101c_verB.py -- red-team items checked against primary sources (OMW, Jan 1, 2027 Eastern).

Pages were read on Jan 1, 2027 between about 1:30 and 2:00 AM ET (WebFetch; fetch-tool stored copies noted). Quotes
are the page's own words; where the fetch tool split a sentence, fragments are joined with " ... ", which
pdufa_evidence.quote_on_page reads as separate fragments.

1. Regeneron odronextamab, /pdufa/REGN-odronextamab-dlbcl: HELD, no change.
   Regeneron's Q3 2026 results release (Oct 30, 2026, 6:30 AM EDT), filed as 8-K exhibit 99.1 the same day
   (https://www.sec.gov/Archives/edgar/data/872589/000087258926000032/exhibit991q32026.htm) and on
   https://investor.regeneron.com/news-releases/news-release-details/regeneron-reports-third-quarter-2026-financial-and-operating
   : "The FDA accepted for review the resubmission of the BLA for Ordspono(TM) (odronextamab) in relapsed or refractory
   diffuse large B-cell lymphoma (DLBCL), which has a target action date in February 2027." Regeneron itself uses
   "Ordspono" for the US application, so the name stays. February 2027 stays a month (no day stated). EDGAR full-text
   search, Oct 1 to Dec 31, 2026: only that 8-K and the Q3 10-Q name odronextamab; nothing later changes the month.

2. Revtorpyk (gedatolisib), /drug/gedatolisib: CHANGED at the builder (build_drug_pages.py), no data change.
   Drugs@FDA NDA 219908 (https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=219908)
   lists one action: 07/14/2026, ORIG-1, Approval, Type 1 New Molecular Entity, priority review; no supplement. The page
   said "approved Dec 10, 2026" because the Dec 10, 2026 VIKTORIA-1 safety-poster readout row carries the same
   indication text and overwrote the approval day. The builder now dates an approved use only from its approved decision
   row. A rebuild of every drug page before and after the fix changed only /drug/gedatolisib. One _corrections.json entry.

3. "Filed for" lines (written by inject_event_status.py, build_pdufa_ics.py, inject_copy_markdown.py and the pills from
   _d.filed_indication, gated by _d.indication_quote): each now says what is new in the pending application, in the
   source's words. _d.verified_at -> 2027-01-01 on each changed row. One _corrections.json entry per page.
   * pdufa_gsk_2027-07-23, /pdufa/GSK-jideytro. GSK 6-K, issued Nov 30, 2026, London
     (https://www.sec.gov/Archives/edgar/data/0001131399/000165495426010189/a0741f.htm): headline "Jideytro
     (zidesamtinib) accepted for review by the US FDA to expand use to all adult patients"; "for Jideytro (zidesamtinib)
     for all adult patients with locally advanced or metastatic ROS1-positive non-small cell lung cancer (NSCLC)."; "The
     submission seeks to expand the indication of zidesamtinib from its current use in patients who have received a
     prior ROS1 tyrosine kinase inhibitor (TKI)"; "The FDA has assigned 23 July 2027 as the Prescription Drug User Fee
     Act (PDUFA) goal date for the sNDA." The application and the goal date are sourced (GSK completed its acquisition
     of Nuvalent, per the same filing): date HELD. Line now names the expansion from prior-TKI patients.
   * pdufa_mrk_2027-07-18, /pdufa/MRK-keytruda-dmmr-endometrial. Merck release, Dec 3, 2026 (merck.com): "The sBLAs seek
     approval of KEYTRUDA and KEYTRUDA QLEX, each as monotherapy, for the treatment of patients with mismatch repair
     deficient (dMMR) advanced or recurrent endometrial cancer who have not previously received systemic chemotherapy or
     who experienced recurrence after receiving prior adjuvant therapy." and "chemotherapy-free frontline treatment
     options for this patient population". Line now names the no-prior-chemotherapy (frontline) population.
   * pdufa_regn_2027-03-31_libtayo, /pdufa/REGN-libtayo-dosing. Regeneron/Sanofi release, Nov 17, 2026, 07:00 ET
     (GlobeNewswire, the row's evidence page): "Libtayo 700 mg given every six weeks," ... "following initial 12 weeks
     of treatment with Libtayo 350 mg every three weeks" ... "In the U.S., a supplemental Biologics License Application
     (sBLA) for this alternative dosing regimen is under review". Regeneron Q3 release (Oct 30, 2026): "reducing Libtayo
     dosing frequency from every three weeks to every six weeks after the first 12 weeks of treatment." Line now names
     the dose and interval; the March 2027 month is unchanged.
   * pdufa_gild_2027-02-02, /pdufa/GILD-yeztugo. Gilead release, June 15, 2026 (gilead.com): "300-mg tablet as a
     potential once-weekly (QW) oral formulation for the prevention of HIV as pre-exposure prophylaxis (PrEP)" and "the
     approval of twice-yearly Yeztugo". Line now says the approved regimen is the twice-yearly injection.
   * pdufa_insm_2027-01-28, /pdufa/INSM-arikayce. Insmed Q3 2026 results, 8-K exhibit 99.1
     (https://www.sec.gov/Archives/edgar/data/1104506/000114036126041097/ef20084500_ex99-1.htm): "for the treatment of
     Mycobacterium avium complex (MAC) lung disease as part of a combination antibacterial drug regimen", "toward
     expanding access to this therapy for eligible patients, including those that are newly diagnosed or facing recurrent
     infections", and "ARIKAYCE has only been studied in patients with refractory MAC lung disease". Line now names the
     expansion beyond refractory disease.

Facts only, not investment advice. The dataset is rewritten the way apply_1231d_quotes.py does it. Idempotent.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
CORR = os.path.join(HERE, "_corrections.json")
DAY = "2027-01-01"

GSK_URL = "https://www.sec.gov/Archives/edgar/data/0001131399/000165495426010189/a0741f.htm"
MRK_URL = ("https://www.merck.com/news/u-s-fda-accepts-mercks-sblas-for-review-for-keytruda-pembrolizumab-and-keytruda-"
           "qlex-pembrolizumab-and-berahyaluronidase-alfa-pmph-each-as-monotherapy-for-certain-patien/")
LIB_URL = ("https://www.globenewswire.com/news-release/2026/11/17/3404448/0/en/libtayo-cemiplimab-approved-in-the-"
           "european-union-eu-for-extended-dosing-and-faster-infusion-times-across-skin-lung-and-cervical-cancer-"
           "indications.html")
GILD_URL = ("https://www.gilead.com/news/news-details/2026/u-s--fda-accepts-gileads-application-for-investigational-"
            "once-weekly-oral-yeztugo-potentially-the-first-long-acting-pill-for-hiv-prevention")
INSM_URL = "https://www.sec.gov/Archives/edgar/data/1104506/000114036126041097/ef20084500_ex99-1.htm"
DAF_URL = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=219908"

CHANGES = {
    "pdufa_gsk_2027-07-23": {
        "filed_indication": ("All adults with locally advanced or metastatic ROS1-positive NSCLC, expanding from "
                             "patients who had a prior ROS1 TKI"),
        "indication_quote": ("for all adult patients with locally advanced or metastatic ROS1-positive non-small cell "
                             "lung cancer (NSCLC) ... The submission seeks to expand the indication of zidesamtinib from "
                             "its current use in patients who have received a prior ROS1 tyrosine kinase inhibitor (TKI)"),
    },
    "pdufa_mrk_2027-07-18": {
        "filed_indication": ("dMMR advanced or recurrent endometrial cancer, monotherapy, no prior systemic "
                             "chemotherapy (chemotherapy-free frontline)"),
        "indication_quote": ("for the treatment of patients with mismatch repair deficient (dMMR) advanced or recurrent "
                             "endometrial cancer who have not previously received systemic chemotherapy or who "
                             "experienced recurrence after receiving prior adjuvant therapy ... chemotherapy-free "
                             "frontline treatment options for this patient population"),
    },
    "pdufa_regn_2027-03-31_libtayo": {
        "filed_indication": "Alternative dosing: 700 mg every six weeks after the first 12 weeks at 350 mg every three weeks",
        "indication_quote": ("700 mg given every six weeks ... following initial 12 weeks of treatment with Libtayo 350 mg "
                             "every three weeks ... a supplemental Biologics License Application (sBLA) for this "
                             "alternative dosing regimen is under review"),
    },
    "pdufa_gild_2027-02-02": {
        "filed_indication": ("HIV PrEP, once-weekly oral formulation (300 mg tablet); the approved Yeztugo regimen is a "
                             "twice-yearly injection"),
        "indication_quote": ("300-mg tablet as a potential once-weekly (QW) oral formulation for the prevention of HIV "
                             "as pre-exposure prophylaxis (PrEP) ... approval of twice-yearly Yeztugo"),
    },
    "pdufa_insm_2027-01-28": {
        "filed_indication": ("MAC lung disease, combination regimen, expanding beyond refractory disease to eligible "
                             "patients incl. newly diagnosed"),
        "indication_quote": ("for the treatment of Mycobacterium avium complex (MAC) lung disease as part of a "
                             "combination antibacterial drug regimen ... expanding access to this therapy for eligible "
                             "patients, including those that are newly diagnosed ... has only been studied in patients "
                             "with refractory MAC lung disease"),
    },
}

ENTRIES = [
    {"date": DAY, "page": "/drug/gedatolisib",
     "was": ("The page said Revtorpyk (gedatolisib) was FDA-approved for HR+/HER2- advanced breast cancer on "
             "Dec 10, 2026. That was the day of a VIKTORIA-1 safety poster at SABCS, not an FDA action."),
     "now": ("It gives the approval day from Drugs@FDA: July 14, 2026, the only action listed for NDA 219908. The page "
             "builder now dates an approved use only from its FDA decision."),
     "source": DAF_URL},
    {"date": DAY, "page": "/pdufa/GSK-jideytro",
     "was": ("The application line said Jideytro (zidesamtinib) was filed for locally advanced or metastatic "
             "ROS1-positive NSCLC, \"all adults\", without saying what is new."),
     "now": ("It says the supplement seeks all adult patients, expanding the use from patients who received a prior "
             "ROS1 TKI, in GSK's words. The July 23, 2027 goal date is unchanged; GSK's filing states it."),
     "source": GSK_URL},
    {"date": DAY, "page": "/pdufa/MRK-keytruda-dmmr-endometrial",
     "was": ("The application line said the two supplements were filed for dMMR advanced or recurrent endometrial "
             "cancer as monotherapy, without the population that is new."),
     "now": ("It names it in Merck's words: patients who have not previously received systemic chemotherapy (or had a "
             "recurrence after prior adjuvant therapy), as a chemotherapy-free frontline treatment."),
     "source": MRK_URL},
    {"date": DAY, "page": "/pdufa/REGN-libtayo-dosing",
     "was": "The application line said only \"Alternative dosing regimen for Libtayo\".",
     "now": ("It names the regimen in the companies' words: 700 mg every six weeks after the first 12 weeks at 350 mg "
             "every three weeks. The March 2027 month is unchanged."),
     "source": LIB_URL},
    {"date": DAY, "page": "/pdufa/GILD-yeztugo",
     "was": ("The application line said HIV pre-exposure prophylaxis, once-weekly oral tablets, without saying how that "
             "differs from the approved Yeztugo."),
     "now": ("It says the supplement is for a once-weekly oral formulation (300 mg tablet) and that the approved Yeztugo "
             "regimen is a twice-yearly injection, in Gilead's words."),
     "source": GILD_URL},
    {"date": DAY, "page": "/pdufa/INSM-arikayce",
     "was": ("The application line said MAC lung disease as part of a combination regimen, which is also the approved "
             "use, without saying what is new."),
     "now": ("It says the supplement would expand use beyond refractory MAC lung disease to eligible patients, including "
             "newly diagnosed ones, in Insmed's words."),
     "source": INSM_URL},
]


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    a, b = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[a:b])
    by_id = {r["id"]: r for r in rows}
    n = 0
    for rid, ch in CHANGES.items():
        d = by_id[rid]["_d"]
        touched = False
        for k, v in ch.items():
            assert k != "filed_indication" or len(v) <= 120, (rid, len(v))
            if d.get(k) != v:
                d[k] = v
                touched = True
                n += 1
        if touched and d.get("verified_at") != DAY:
            d["verified_at"] = DAY
            n += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(src[:a] + json.dumps(rows, indent=1) + src[b:])
    print(f"dataset: {n} field change(s)")

    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    if add:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False)
                                                   + ("\n" if raw.endswith("\n") else ""))
    print(f"_corrections.json: {len(add)} entr{'y' if len(add) == 1 else 'ies'} added")


if __name__ == "__main__":
    main()
