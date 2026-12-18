# -*- coding: utf-8 -*-
"""apply_1207d_quote_fixes.py -- the rest of the quote-accuracy audit (David, relayed 2026-12-06 Eastern: "We are
getting quoted by websites now, find all the quotes you can and ensure everything is accurate on the sitez we have to
be 100pct on it"). Each fix below was read against its primary source on 2026-12-06 (Eastern):

  * VNDA imsidolimab (Dec 12, 2026): the page named no indication. Vanda's 8-K exhibit (August 5, 2026) says the BLA
    is "for GPP"; the row's own filed_indication already said so. The indication is now on the row and the page.
  * VTRS MR-107A-02 (Dec 27, 2026): the page said "Pain"; Viatris's 8-K (August 6, 2026) and the row say
    moderate-to-severe acute pain. VTRS MR-141: "was approved by the FDA (announced October 16, 2026)" -> the FDA's
    own day, October 16, 2026 (NDA 217064 S-005, as the decision page records it).
  * GILD anito-cel (Dec 23, 2026): the source was the Arcellx acquisition release, which gave an "anticipated" date;
    Gilead and Kite's November 4, 2026 release says the BLA is under review with a PDUFA target date of December 23.
  * SVRA MOLBREEVI: the indication read "... (aPAP) BLA" (the application type in the indication), and the meta
    description said the target "is" Nov 22, 2026 after the FDA said it would not act by it.
  * Trodelvy (GILD-2026-06-24, MRK-2026-06-24): both decision pages cited no source, so every list that links them
    showed "Unsourced", and the drug read "Trodelvy (sacituzumab govitecan-hziy) plus K" (cut mid-word). The FDA
    approved two supplements to BLA 761115 on June 24, 2026: S-063, Trodelvy alone, and S-064, with pembrolizumab
    (Keytruda), both first-line triple-negative breast cancer. Both pages now cite the FDA's notice and the letters.

Idempotent. Facts only, not investment advice.

    python apply_1207d_quote_fixes.py
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
TODAY = "2026-12-06"   # Eastern
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def jload(p):
    return json.load(io.open(os.path.join(HERE, p), encoding="utf-8"))


def jsave(p, d):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


# ---- 1. dataset rows ------------------------------------------------------------------------------------------
GILD_SRC = {
    "source": "Gilead and Kite release, Business Wire, November 4, 2026",
    "source_url": ("https://www.businesswire.com/news/home/20261104303376/en/Gilead-and-Kite-Advance-Leadership-With-"
                   "New-Data-Across-Pipeline-and-Portfolio-at-ASH-2026/"),
    "source_quote": "under review with a Prescription Drug User Fee Act (PDUFA) target date of December 23, 2026",
}
src = rd(DATASET)
rows = json.loads(src[src.index("["):src.rindex("]") + 1])
nd = 0
for r in rows:
    d = r.get("_d")
    if not isinstance(d, dict):
        continue
    want = {}
    if r["id"] == "pdufa_vnda_2026-12-12":
        want = {"indication": "Generalized pustular psoriasis (GPP)"}
    elif r["id"] == "pdufa_gild_2026-12-23":
        want = GILD_SRC
    elif r["id"] == "pdufa_svra_2026-11-22":
        want = {"indication": "Autoimmune pulmonary alveolar proteinosis (aPAP)"}
    if any(d.get(k) != v for k, v in want.items()):
        d.update(want)
        nd += 1
if nd:
    wr(DATASET, "export default " + json.dumps(rows, indent=1, ensure_ascii=False) + ";\n")
print(f"dataset rows changed: {nd}")


# ---- 2. event pages (hand fixes; the builders never overwrite an existing page) -------------------------------
def edit(rel, pairs):
    p = os.path.join(SITE, rel, "index.html")
    s0 = s = rd(p)
    for old, new in pairs:
        if new in s and old not in s:
            continue
        if old not in s:
            raise SystemExit(f"{rel}: text not found: {old[:80]}")
        s = s.replace(old, new)
    if s != s0:
        wr(p, s)
        print(f"edited {rel}")


edit("pdufa/VTRS-mr-107a-02", [
    ("for MR-107A-02 (Pain).", "for MR-107A-02 (moderate-to-severe acute pain)."),
    ("\u00b7 Viatris Inc. \u00b7 Pain</div>", "\u00b7 Viatris Inc. \u00b7 Moderate-to-severe acute pain</div>"),
    ("<span>Indication</span><b>Pain</b>", "<span>Indication</span><b>Moderate-to-severe acute pain (non-opioid)</b>"),
    ("candidate under FDA review for Pain.", "candidate under FDA review for moderate-to-severe acute pain."),
    # the related list linked the retired /pdufa/ANAB duplicate of the same Vanda imsidolimab decision
    ('href="/pdufa/ANAB"><span class="t">ANAB . 2026-12-12', 'href="/pdufa/VNDA-imsidolimab"><span class="t">VNDA . 2026-12-12'),
])
edit("pdufa/VTRS-mr-141", [
    ("was approved by the FDA (announced October 16, 2026)", "was approved by the FDA on October 16, 2026"),
])
edit("pdufa/VNDA-imsidolimab", [
    ("FDA decision (PDUFA) target <b>Dec 12, 2026</b> &middot; Vanda Pharmaceuticals Inc.</div>",
     "FDA decision (PDUFA) target <b>Dec 12, 2026</b> &middot; Vanda Pharmaceuticals Inc. &middot; Generalized pustular psoriasis (GPP)</div>"),
    ("PDUFA target is Dec 12, 2026 for Imsidolimab.", "PDUFA target is Dec 12, 2026 for Imsidolimab (generalized pustular psoriasis)."),
    ("candidate under FDA review.", "candidate under FDA review for generalized pustular psoriasis (GPP)."),
])
edit("pdufa/SVRA-molbreevi", [
    ("PDUFA target is Nov 22, 2026 for MOLBREEVI (Autoimmune pulmonary alveolar proteinosis (aPAP) BLA).",
     "PDUFA goal date was Nov 22, 2026 for MOLBREEVI (autoimmune pulmonary alveolar proteinosis); Savara said the FDA will not act by it."),
    ("Autoimmune pulmonary alveolar proteinosis (aPAP) BLA", "Autoimmune pulmonary alveolar proteinosis (aPAP)"),
])
# VNDA: the key-facts Indication row, after the drug row (enrich_event_pages.py writes the same row for new pages)
p = os.path.join(SITE, "pdufa", "VNDA-imsidolimab", "index.html")
s = rd(p)
if "<span>Indication</span>" not in s:
    s2 = re.sub(r'(<div class="kv"><span>Drug / candidate</span><b>[^<]*</b></div>)',
                lambda m: m.group(1) + '<div class="kv"><span>Indication</span><b>Generalized pustular psoriasis (GPP)</b></div>',
                s, count=1)
    if s2 == s:
        raise SystemExit("VNDA: no drug row to place the indication after")
    wr(p, s2)
    print("VNDA: indication row added")

# ---- 3. Trodelvy decision pages -------------------------------------------------------------------------------
FDA_PAGE = ("https://www.fda.gov/drugs/resources-information-approved-drugs/fda-approves-sacituzumab-govitecan-hziy-"
            "monotherapy-and-combination-pembrolizumab-first-line")
L = "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/"
DRUG = "Trodelvy (sacituzumab govitecan-hziy), alone or with Keytruda (pembrolizumab)"
def src_row(slug):
    """Merck's page is the combination with Keytruda (S-064); Gilead's leads with Trodelvy alone (S-063). The page's
    "Verified against" line names the first letter in the Validation row, so each page lists its own first."""
    a = ('<a href="' + L + '761115Orig1s063ltr.pdf" rel="nofollow noopener">', "S-063", "(Trodelvy alone)")
    b = ('<a href="' + L + '761115Orig1s064ltr.pdf" rel="nofollow noopener">', "S-064", "(with pembrolizumab)")
    first, second = (b, a) if slug.startswith("MRK") else (a, b)
    return ('<div class="kv"><span>Primary source</span><b><a href="' + FDA_PAGE + '" rel="nofollow noopener">FDA approval '
            'notice, June 24, 2026: sacituzumab govitecan-hziy alone and with pembrolizumab, first-line TNBC</a></b></div>'
            '<div class="kv"><span>Validation</span><b>Verified ' + TODAY + ': ' + first[0] + 'FDA approval letter, BLA '
            '761115 ' + first[1] + ', June 24, 2026</a> ' + first[2] + '; ' + second[0] + second[1] + '</a> ' + second[2] +
            '</b></div>')


ver = jload("_decision_verification.json")
arch = jload("_fda_action_archive.json")
for slug in ("GILD-2026-06-24", "MRK-2026-06-24"):
    p = os.path.join(SITE, "fda-decision", slug, "index.html")
    s0 = s = rd(p)
    s = re.sub(r'(<div class="kv"><span>Drug / candidate</span><b>)[^<]*(</b></div>)',
               lambda m: m.group(1) + DRUG + m.group(2), s, count=1)
    if FDA_PAGE in s:
        s = re.sub(r'<div class="kv"><span>Primary source</span><b><a href="' + re.escape(FDA_PAGE) + r'".*?</b></div>'
                   r'<div class="kv"><span>Validation</span><b>.*?</b></div>', lambda m: src_row(slug), s, count=1, flags=re.S)
    else:
        s = re.sub(r'(<div class="kv"><span>Company</span><b>[^<]*</b></div>)', lambda m: m.group(1) + src_row(slug), s, count=1)
    if FDA_PAGE not in s:
        raise SystemExit(f"{slug}: source row not placed")
    if s != s0:
        wr(p, s)
        print(f"{slug}: sourced")
    e = ver["results"].setdefault(slug, {"ticker": slug.split("-")[0], "date": "2026-06-24", "claimed": "approval"})
    e["asset"] = DRUG
    e["status"] = "verified_approved"
    e["evidence"] = {"kind": "primary", "source_url": FDA_PAGE,
                     "source_label": "FDA approval notice, June 24, 2026 (BLA 761115 S-063 and S-064)",
                     "quote": "On June 24, 2026, the Food and Drug Administration approved sacituzumab govitecan-hziy",
                     "quote_checked": TODAY, "fda_action_date": "2026-06-24", "announced": None}
    arch[slug] = {"checked": TODAY, "date": "2026-06-24", "record": "BLA 761115 S-063/S-064",
                  "source_url": L + "761115Orig1s064ltr.pdf", "name": DRUG, "oc": "Approved",
                  "basis": "quote audit 2026-12-06: FDA approval letters (S-063, S-064) and FDA notice read directly"}
jsave("_decision_verification.json", ver)
jsave("_fda_action_archive.json", dict(sorted(arch.items())))

# ---- 3b. pages built from those rows, until the nightly rebuild writes them the same way ---------------------
TROD_OLD = ("Trodelvy (sacituzumab govitecan-hziy): our record shows an FDA approval on June 24, 2026, source not yet cited.")
TROD_NEW = "Trodelvy (sacituzumab govitecan-hziy): FDA approved on June 24, 2026."   # build_drug_pages.py's sourced form
p = os.path.join(SITE, "drug", "trodelvy", "index.html")
s = rd(p)
if TROD_OLD in s:
    wr(p, s.replace(TROD_OLD, TROD_NEW))
    print("drug/trodelvy: description states the sourced approval")
for rel in ("drug/molbreevi/index.html", "drug/molgramostim/index.html", "search-index.json"):
    p = os.path.join(SITE, rel)
    s = rd(p)
    if "(aPAP) BLA" in s:
        wr(p, s.replace("(aPAP) BLA", "(aPAP)"))
        print(f"{rel}: indication without the application type")
p = os.path.join(SITE, "sitemap", "index.html")
s0 = s = rd(p)
for slug in ("GILD-2026-06-24", "MRK-2026-06-24"):
    s = re.sub(r'(href="/fda-decision/' + slug + r'"[^>]*>[^<]*)<!--PV:B-->.*?<!--PV:E-->', r"\1", s, flags=re.S)
if s != s0:
    wr(p, s)
    print("sitemap: Unsourced badge off the two Trodelvy decisions")

# ---- 4. /corrections ------------------------------------------------------------------------------------------
E = [
    ("/pdufa/PRAX-relutrigine",
     "The relutrigine page's source quote stopped at \"from September 27, 2026\", before the new goal date, until December 6, 2026.",
     "The quote now runs on to the date it is cited for: the PDUFA target action date moved from September 27, 2026 to December 27, 2026.",
     "Praxis 8-K, June 29, 2026 (extension); 8-K exhibit 99.1, August 6, 2026"),
    ("/pdufa/VTRS-mr-107a-02",
     "The MR-107A-02 page gave the indication as \"Pain\" and linked a duplicate imsidolimab page under AnaptysBio, until December 6, 2026.",
     "The indication is moderate-to-severe acute pain, as Viatris states it; the related link goes to Vanda's imsidolimab page.",
     "Viatris 8-K exhibit 99.1, August 6, 2026 (https://www.sec.gov/Archives/edgar/data/1792044/000179204426000037/exhibit991-2q26earningsrel.htm)"),
    ("/pdufa/VTRS-mr-141",
     "The MR-141 page said the drug \"was approved by the FDA (announced October 16, 2026)\", until December 6, 2026.",
     "October 16, 2026 is the FDA's own approval day, not only the announcement day; the page says so.",
     "FDA action day for NDA 217064 S-005, October 16, 2026, as recorded on /fda-decision/VTRS-2026-10-16"),
    ("/pdufa/VNDA-imsidolimab",
     "The imsidolimab page named no indication, until December 6, 2026.",
     "The BLA is for generalized pustular psoriasis (GPP); the page and the dataset row now say so.",
     "Vanda 8-K exhibit 99.1, August 5, 2026 (https://www.sec.gov/Archives/edgar/data/1347178/000162828026053308/vnda8-k852026exhibit991.htm)"),
    ("/pdufa/ANAB",
     "A second imsidolimab page at /pdufa/ANAB repeated Vanda's December 12, 2026 PDUFA date under AnaptysBio, until December 6, 2026.",
     "Vanda holds the BLA; /pdufa/ANAB now redirects to the Vanda imsidolimab page.",
     "Vanda 8-K exhibit 99.1, August 5, 2026"),
    ("/pdufa/GILD-anito-cel",
     "The anito-cel page cited Gilead's Arcellx acquisition release, which gave an \"anticipated\" December 23, 2026 PDUFA date, until December 6, 2026.",
     "The page cites Gilead and Kite's November 4, 2026 release, which says the BLA is under review with a PDUFA target date of December 23, 2026. The date is unchanged.",
     GILD_SRC["source"] + " (" + GILD_SRC["source_url"] + ")"),
    ("/pdufa/SVRA-molbreevi",
     "The MOLBREEVI page's search description said the PDUFA target \"is\" November 22, 2026, and its indication ended in \"BLA\", until December 6, 2026.",
     "The description says the November 22 goal date passed and that Savara said the FDA will not act by it; the indication is autoimmune pulmonary alveolar proteinosis (aPAP).",
     "Savara release, November 20, 2026"),
    ("/fda-decision/GILD-2026-06-24",
     "The June 24, 2026 Trodelvy decision page cited no source and named the drug \"Trodelvy (sacituzumab govitecan-hziy) plus K\", until December 6, 2026.",
     "The page cites the FDA's approval notice and letters (BLA 761115 S-063, Trodelvy alone; S-064, with pembrolizumab), both June 24, 2026, and names the drug in full.",
     "FDA approval letters, BLA 761115 S-063 and S-064, June 24, 2026 (" + L + "761115Orig1s064ltr.pdf)"),
    ("/fda-decision/MRK-2026-06-24",
     "The June 24, 2026 Trodelvy with Keytruda decision page cited no source and named the drug \"Trodelvy (sacituzumab govitecan-hziy) plus K\", until December 6, 2026.",
     "The page cites the FDA's approval notice and letters (BLA 761115 S-063 and S-064, June 24, 2026) and names the drug in full.",
     "FDA approval letter, BLA 761115 S-064, June 24, 2026 (" + L + "761115Orig1s064ltr.pdf)"),
    ("/developers",
     "The API's cohort fields (cohort_move_median_pct, p25, p75, cohort_n) came from a July cut of the run-up study; INOVIO's row read -0.9% (n=302) while its decision page gave the current 4.1% (n=137), until December 6, 2026.",
     "The fields are recomputed from the current study for each row's market-cap tier, every rebuild; for micro-caps the signed median is -1.27% (n=137). The page's 4.1% is the median size of the move, either direction.",
     "pdufa.bio run-up study (runup_study_stats.json, pdufa_runup_bifrost_v2.csv)"),
]
cor = jload("_corrections.json")
k = 0
for page, was, now, srcl in E:
    if not any(x.get("page") == page and x.get("date") == TODAY and x.get("was") == was for x in cor["entries"]):
        cor["entries"].append({"date": TODAY, "page": page, "was": was, "now": now, "source": srcl})
        k += 1
jsave("_corrections.json", cor)
print(f"apply_1207d_quote_fixes: {k} correction(s) added")
