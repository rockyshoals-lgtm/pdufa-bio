# -*- coding: utf-8 -*-
"""apply_1225l_fda_days_batch.py -- 24 decision pages get the FDA's own record of the action (OMW 2026-12-25).

Every page here either cited only the sponsor's announcement ("No FDA record of the action day") or was matched to an
application on Drugs@FDA whose listed action was not tied to this decision. Each FDA letter below was opened and read
on 2026-12-24/25 (ET); CBER letters print a date only, CDER letters an e-signature date and time; ANDAs with no letter
posted are cited by their Drugs@FDA entry and the approval date it lists.

On 11 pages the FDA's day is the page's own day; on 13 the page's day was the sponsor's announcement (or, for
PHAR-2026-02-02, the first trading day after a Sunday announcement) and the FDA acted earlier. _fda_action_archive.json
gets each record; the rebuild's injectors (inject_fda_action_record, inject_verified_against,
label_announcement_only_dates, fix_decision_kv_action_date, fix_decision_h1_action_date, rewrite_decision_snippets,
fix_chart_captions) then state the FDA's day beside the announcement. Pages keep their addresses (the trading day the
move is measured on). /corrections entries for the 13 whose FDA day differs. Idempotent. Facts only, not investment advice.

Left as they are (no FDA record found): INCY-2026-03-06 (Incyte's 8-K gives the CRL date; no CRL in the FDA's file),
RHHBY-2025-07-18, INCY-2025-01-16 and SNDX-2025-01-16 (Niktimvo vial sizes), PHRRF-2025-08-11 (Drugs@FDA says
Aug 7, 2025; PharmaTher says Aug 8; no letter posted).
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

ARCH = os.path.join(HERE, "_fda_action_archive.json")
CORR = os.path.join(HERE, "_corrections.json")
DAY = eastern_today().isoformat()
L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/"
D = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="
M = "https://www.fda.gov/media/"
# slug: (FDA day, record, url, name, outcome, how it was read)
REC = {
    "MRK-2026-07-10": ("2026-07-10", "BLA 125514 S-194", L + "2026/125514Orig1s194ltr.pdf", "KEYTRUDA (pembrolizumab) with enfortumab vedotin, muscle-invasive bladder cancer", "Approved", "signed 07/10/2026 9:03 AM"),
    "PFE-2026-07-10": ("2026-07-10", "BLA 761137 S-037", L + "2026/761137Orig1s037ltr.pdf", "PADCEV (enfortumab vedotin) with pembrolizumab, muscle-invasive bladder cancer (applicant Astellas)", "Approved", "signed 07/10/2026 9:01 AM"),
    "AZN-2026-05-15": ("2026-05-15", "BLA 761139 S-041 and S-043", L + "2026/761139Orig1s041,s043ltr.pdf", "ENHERTU (trastuzumab deruxtecan), neoadjuvant and adjuvant HER2-positive early breast cancer (applicant Daiichi Sankyo)", "Approved", "signed 05/15/2026 3:59 PM"),
    "ARGX-2026-05-08": ("2026-05-08", "BLA 761195 S-016 and BLA 761304 S-018", L + "2026/761195Orig1s016;%20761304Orig1s018ltr.pdf", "VYVGART and VYVGART Hytrulo, generalized myasthenia gravis including AChR antibody-negative adults", "Approved", "signed 05/08/2026 2:56 PM"),
    "REGN-2026-04-23": ("2026-04-23", "BL 125874/0", M + "192111/download", "Otarmeni (lunsotogene parvec-cwha), OTOF-related hearing loss", "Approved", "CBER letter dated April 23, 2026"),
    "BNTX-2025-08-27": ("2025-08-27", "BL 125742/656", M + "188439/download", "COMIRNATY 2025-2026 Formula", "Approved", "CBER letter dated August 27, 2025"),
    "NVAX-2025-08-27": ("2025-08-27", "BL 125817/6", M + "188446/download", "NUVAXOVID 2025-2026 Formula", "Approved", "CBER letter dated August 27, 2025"),
    "BMY-2025-04-11": ("2025-04-11", "BLA 125554 S-129", L + "2025/125554Orig1s129ltr.pdf", "OPDIVO (nivolumab) with YERVOY, first-line unresectable or metastatic hepatocellular carcinoma", "Approved", "signed 04/11/2025 7:21 AM"),
    "JNJ-2025-03-20": ("2025-03-20", "BLA 761061 S-024", L + "2025/761061Orig1s024ltr.pdf", "TREMFYA (guselkumab), moderately to severely active Crohn's disease", "Approved", "signed 03/20/2025 1:29 PM"),
    "JNJ-2025-09-19": ("2025-09-19", "BLA 761061 S-026", L + "2025/761061Orig1s026ltr.pdf", "TREMFYA (guselkumab), subcutaneous induction in ulcerative colitis", "Approved", "signed 09/19/2025 9:24 AM"),
    "LLY-2025-12-03": ("2025-12-03", "NDA 216059 S-005", L + "2025/216059Orig1s005ltr.pdf", "JAYPIRCA (pirtobrutinib), traditional approval in relapsed or refractory CLL/SLL", "Approved", "signed 12/03/2025 9:12 AM (Drugs@FDA lists 12/02/2025)"),
    # the FDA acted before the page's day
    "ADMA-2026-05-04": ("2026-04-30", "BL 125590/190", M + "192278/download", "ASCENIV, primary humoral immunodeficiency in patients aged 2 to 11", "Approved", "CBER letter dated April 30, 2026"),
    "RCKT-2026-03-27": ("2026-03-26", "BLA 125806/0", M + "191723/download", "KRESLADI (marnetegragene autotemcel), severe LAD-I", "Approved", "CBER letter dated March 26, 2026"),
    "JNJ-2026-02-17": ("2026-02-13", "BLA 761484", L + "2026/761484Orig1s000correctedltr.pdf", "RYBREVANT FASPRO (amivantamab and hyaluronidase-lpuj), every-4-week dosing", "Approved", "signed 02/13/2026 2:17 PM"),
    "PHAR-2026-02-02": ("2026-01-30", "NDA 217759 (January 30, 2026 action letter, cited in the S-006 approval letter)", L + "2026/217759Orig1s006ltr.pdf", "JOENJA (leniolisib), pediatric supplement", "CRL", "the FDA's September 11, 2026 approval letter for NDA 217759 S-006 names 'our January 30, 2026, action letter'"),
    "AMRX-2025-12-01": ("2025-11-28", "ANDA 211909", D + "211909", "Cyclosporine ophthalmic emulsion 0.05% (generic Restasis)", "Approved", "Drugs@FDA approval date 11/28/2025; no letter posted"),
    "GSK-2025-07-17": ("2025-07-16", "BL 125614/1131", M + "187677/download", "SHINGRIX, liquid formulation in prefilled syringes", "Approved", "CBER letter dated July 16, 2025"),
    "ABEO-2025-04-29": ("2025-04-28", "BL 125807/0", M + "186513/download", "ZEVASKYN (prademagene zamikeracel), recessive dystrophic epidermolysis bullosa wounds", "Approved", "CBER letter dated April 28, 2025"),
    "AMPH-2026-02-24": ("2026-02-23", "ANDA 217953", D + "217953", "Ipratropium bromide inhalation aerosol (applicant Armstrong Pharmaceuticals, an Amphastar subsidiary)", "Approved", "Drugs@FDA approval date 02/23/2026"),
    "AMPH-2025-08-11": ("2025-08-08", "ANDA 208977", D + "208977", "Iron sucrose injection (applicant International Medication Systems, an Amphastar subsidiary)", "Approved", "Drugs@FDA approval date 08/08/2025; no letter posted"),
    "AMPH-2025-12-15": ("2025-12-12", "ANDA 213641", D + "213641", "Teriparatide injection 560 mcg/2.24 mL", "Approved", "Drugs@FDA approval date 12/12/2025; no letter posted"),
    "AMRX-2025-01-23": ("2025-01-10", "ANDA 218863", D + "218863", "Everolimus tablets for oral suspension", "Approved", "Drugs@FDA approval date 01/10/2025; no letter posted"),
    "AMRX-2025-09-11": ("2025-09-10", "ANDA 203631", D + "203631", "Sodium oxybate oral solution 0.5 g/mL", "Approved", "Drugs@FDA approval date 09/10/2025; no letter posted"),
    "AMRX-2025-09-23": ("2025-09-22", "ANDA 217289", D + "217289", "Bimatoprost ophthalmic solution 0.01%", "Approved", "Drugs@FDA approval date 09/22/2025; no letter posted"),
}
MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
         "December"]


def h(iso):
    y, m, d = iso.split("-")
    return f"{MONTH[int(m) - 1]} {int(d)}, {y}"

# Four pages in the announcement-only form that fix_decision_kv_action_date / fix_decision_h1_action_date leave alone:
# their key facts said "not found in a public FDA record"; the FDA's day now goes there and in the h1.
PATCH = {
    "AMPH-2026-02-24": [("<span>FDA decision date</span><b>not found in a public FDA record</b>", "<span>FDA decision date</span><b>2026-02-23</b>")],
    "AMRX-2025-12-01": [("<span>FDA decision date</span><b>not found in a public FDA record</b>", "<span>FDA decision date</span><b>2025-11-28</b>"),
                        ('<span class="g">Approved</span> · 2025-12-01</h1>', '<span class="g">Approved</span> · 2025-11-28 (announced 2025-12-01)</h1>')],
    "JNJ-2026-02-17": [("<span>FDA decision date</span><b>not found in a public FDA record</b>", "<span>FDA decision date</span><b>2026-02-13</b>"),
                       ('<span class="g">Approved</span> · 2026-02-17</h1>', '<span class="g">Approved</span> · 2026-02-13 (announced 2026-02-17)</h1>')],
    "PHAR-2026-02-02": [("<span>FDA decision date</span><b>not found in a public FDA record</b>", "<span>FDA decision date</span><b>2026-01-30</b>"),
                        ("FDA Complete Response Letter</span>: announced Feb 1, 2026</h1>", "FDA Complete Response Letter</span>: Jan 30, 2026 (announced Feb 1, 2026)</h1>")],
}


def patch_pages():
    n = 0
    for slug, swaps in PATCH.items():
        p = os.path.join(HERE, "pdufa_site_src", "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc
        for a, b in swaps:
            new = new.replace(a, b)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            n += 1
    return n


def main():
    arch = json.load(io.open(ARCH, encoding="utf-8"))
    corr = json.load(io.open(CORR, encoding="utf-8"))
    na = nc = 0
    for slug, (fda, record, url, name, oc, how) in REC.items():
        want = {"basis": f"OMW 2026-12-25: FDA record read ({how})", "checked": DAY, "date": fda, "name": name,
                "oc": oc, "record": record, "source_url": url}
        if (arch.get(slug) or {}).get("source_url") != url or (arch.get(slug) or {}).get("date") != fda:
            arch[slug] = want
            na += 1
        day = slug.split("-", 1)[1]
        if fda == day:
            continue
        e = {"date": DAY, "page": f"/fda-decision/{slug}",
             "was": f"It gave {h(day)} as the decision's date and cited no FDA record of the action.",
             "now": (f"The FDA's record ({record}) gives {h(fda)}"
                     + (", the date of its Complete Response Letter" if oc == "CRL" else "")
                     + f"; {h(day)} is the day the news reached the market. The page now gives both days and links "
                       "the FDA's record."),
             "source": f"FDA, {record} ({url})"}
        if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in corr["entries"]):
            corr["entries"].append(e)
            nc += 1
    if na:
        io.open(ARCH, "w", encoding="utf-8").write(json.dumps(arch, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    if nc:
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {na} archive record(s), {nc} correction(s), {patch_pages()} page(s) patched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
