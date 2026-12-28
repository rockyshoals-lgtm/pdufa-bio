# -*- coding: utf-8 -*-
"""apply_1228c_row_fixes.py -- OMW Dec 28, 2026: row fixes from the red team of PRs 1006/1007 and the audits (idempotent).

Every source below was re-opened on 2026-12-28 (UTC) before anything was written. RULE 1: dates are calendar days as
the sources print them; the date checks are stamped with the Eastern day, as record_date_check.py does. Facts only;
not investment advice.

1. ACHV -> QUIT, earnings page. The ticker hub already follows the site's rename convention (apply_1129_achv_quit.py:
   ticker_listing.json says QUIT, /ticker/QUIT redirects permanently to /ticker/ACHV, the ACHV address is kept). The
   earnings page did not: /earnings/ACHV still read "Achieve Life Sciences (ACHV)". It now uses the earnings pages' own
   convention for a renamed company (_earnings_manual.json "names" and "shown_tickers", as for Galapagos -> Lakefront,
   GLPG -> LKFT): "Achieve Life Sciences (AchieveRx)", ticker shown as "QUIT, formerly ACHV". URLs unchanged.
     Achieve release, Nov 9, 2026 (GlobeNewswire): "The Company's common stock is expected to begin trading on Nasdaq
     under the new ticker symbol QUIT on November 10, 2026." It "will now be doing business as AchieveRx".
     AchieveRx Q3 release, Nov 10, 2026: "Achieve Life Sciences, Inc., doing business as AchieveRx (AchieveRx or the
     Company) (Nasdaq: QUIT)".

2. Readout rows (pdufa_site_src/api/v1/dataset.mjs; reported rows also in readout_reported_manual.json).
   IRON readout_iron_2026-12-15 (DISC-3405-102, Phase 1b, sickle cell disease). The link is right: Disc's Dec 14, 2026
     release is headed on RESTORE-PV (polycythemia vera) but also reports this trial: "Disc also presented initial
     results from a Phase 1b trial of DISC-3405 in patients with sickle cell disease at ASH." The row's review quoted
     only the PV headline; it now quotes that sentence. Link unchanged.
   DTIL readout_dtil_2026-12-31. Precision BioSciences' Q3 release (8-K EX-99.1, Nov 3, 2026): "Initial safety data
     are targeted for year-end 2026". Stored as half / 2026-H2; the site stores "year-end" guidance as year / the year
     (17 other rows, e.g. INCY, MNOV, NAMS 2026). Now year / 2026.
   CGON readout_cgon_2026-12-02 (PIVOT-006 Phase 3 topline, reported Nov 16, 2026). Its guidance was the Nov 25
     release of the Dec 2 SUO talk, dated after the Nov 16 topline release. The company's last statement of timing
     before the readout is its Q3 release (Nov 6, 2026, GlobeNewswire): "PIVOT-006 (intermediate-risk and high-grade
     Ta <= 3cm NMIBC): Phase 3 topline data November 2026" (the release prints the less-than-or-equal sign). Guidance
     is now that statement, month November 2026; the SUO talk is kept on the row as a later presentation.
   ALNY readout_alny_2027-02-28 (ALN-6400 / pexamsiran Phase 2, HHT). Alnylam's newest statement, its Dec 14, 2026
     release (Business Wire): "Topline Phase 2 results in hereditary hemorrhagic telangiectasia to be shared in Q1
     2027". The row kept the Oct 29 release's February 2027 (with the Q4 call). Now quarter Q1 2027, keyed Mar 31,
     2027. ALN-2232 (readout_alny_2027-02-28-aln2232) stays February 2027: the Dec 14 release does not mention it.
   GERN readout_gern_2026-12-13 (IMAGINE, trial-in-progress poster, ASH #3402). Geron's Dec 13, 2026 release: "This
     trial-in-progress poster described IMAGINE, a two-part, open-label, single-institution Phase 1/1b study"; no
     results. The hubs, month page and calendar feed already say "Trial-in-progress poster, study design only, no
     results" (readout_tip.py). The public API still served "Company-posted presentation 2026-12-13": _lib.mjs now
     serves the same label, and build_weekly_decisions.py no longer lists such a poster under "readouts reported this
     week" (code changes in this commit, not this script).
   XENE readout_xene_2026-12-07: left alone. The row is oral #E.08 (Monday, December 7) with its poster #1.294
     (Saturday, December 5), both printed in Xenon's Nov 24 release; "December 4 - 8, 2026" is the AES meeting's span,
     not this presentation's.

3. /verified ledger, DNTH. The CAPTIVATE checks (Part A, Part B) and the EMERGE check cited Dianthus's Dec 8 release,
   which announces only the MoMeNtum call. Re-checked against Dianthus's Dec 9, 2026 release (8-K EX-99.1), which says
   it "expects to report top-line results from the Phase 3 CAPTIVATE trial Part A in CIDP by YE’27" "and from Part B
   by YE’28" and to "report top-line results from the Phase 3 EMERGE trial in generalized Myasthenia Gravis in
   2H’28". The two DNTH212 checks cited the same Dec 8 release; the Dec 9 release does not mention DNTH212, so they are
   re-checked against the Nov 4, 2026 Q3 release that states their timing ("preliminary healthy volunteer data expected
   in Q1’27"; "preliminary Part B SLE data expected in 2H’27"). Written with record_date_check.record().

4. Decided CRL rows whose decision_source is the FDA's letter but whose decision_quote was the company's words (as
   PRAX in apply_1228a). decision_quote is now the letter's own words; the company's words move to announcement_quote.
   SMMT pdufa_smmt_2026-11-14, CRL BLA 761524 (download.open.fda.gov CRL_BLA761524_20261113.pdf, e-signed
     "11/13/2026 02:08:40 PM"): "Substantial evidence of effectiveness is not established and the benefit-risk
     profile does not support approval."
   CAPR pdufa_capr_2026-08-22, CRL BL 125842 dated November 20, 2026 (CRL_BLA125842_20261120.pdf): "Following this
     comprehensive review, we have concluded that we cannot grant final approval due to the following major
     deficiencies: (1) critical violations of proper study conduct that compromise the reliability and
     interpretability of the clinical evidence submitted in support of effectiveness, and (2) failure to provide
     substantial evidence of effectiveness for the proposed indication, independent of those conduct concerns."
     Its decision_note still said the letter's date was not known and no margin was stated; it now gives the letter's
     date, two days before the November 22 goal (the page already says so).

5. Telix: TLX250-CDx is now TLX250-Px. Telix's Dec 15, 2026 release ("Telix Files TLX250-Px (Zircaix) BLA with U.S.
   FDA"): "Telix has resubmitted its BLA to the U.S. FDA for TLX250-Px". The current-status board /crl/after
   (_crl_after.json) now names it "TLX250-Px (Zircaix)" and says it was TLX250-CDx at the 2025 CRL. The 2025 CRL's own
   records (decision page, CRL corpus, Telix's 2025 quote) keep the name the FDA and Telix used then. Slugs unchanged.

6. decision_timing_areas.json: suzetrigine (acute pain, C173) stays under Neurology and psychiatry, and the three
   myasthenia gravis decisions (C204, C213, C314) stay under Immunology and inflammation. The file's own rule says so
   ("Autoimmune neuromuscular conditions (myasthenia gravis, CIDP) count under Immunology and inflammation ... pain and
   neuromuscular disease under Neurology and psychiatry") and the page has no pain or anesthesia area. Each entry gets
   a one-line "why"; no area or count changes.

Each change to a published fact gets one /corrections entry dated 2026-12-28.

    python apply_1228c_row_fixes.py
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DAY = "2026-12-28"
P = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")


def jtext(p):
    return io.open(os.path.join(HERE, p), encoding="utf-8").read()


def jsave_like(p, raw, d):
    """Write d in the file's own style (indent 1, non-ASCII kept, trailing newline only if it had one)."""
    out = json.dumps(d, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else "")
    if out != raw:
        io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="").write(out)
        return True
    return False


# ------------------------------------------------------------------ sources
ACHV_SRC = ("https://www.globenewswire.com/news-release/2026/11/09/3398360/0/en/achieve-life-sciences-becomes-achieverx-"
            "the-quit-company-and-will-trade-under-the-ticker-quit.html")
IRON_REL = "https://ir.discmedicine.com/news-releases/news-release-details/disc-medicine-shares-update-phase-2-restore-pv-trial-disc-3405"
IRON_Q = "Disc also presented initial results from a Phase 1b trial of DISC-3405 in patients with sickle cell disease at ASH."
DTIL_SRC = "https://www.sec.gov/Archives/edgar/data/1357874/000162828026069115/q32026earningsrelease_final.htm"
CGON_Q3 = ("https://cgoncology.gcs-web.com/news-releases/news-release-details/"
           "cg-oncology-reports-third-quarter-2026-financial-results-and")
CGON_Q = "PIVOT-006 (intermediate-risk and high-grade Ta \u2264 3cm NMIBC): Phase 3 topline data November 2026"
CGON_SUO = ("https://www.globenewswire.com/news-release/2026/11/25/3410154/0/en/cg-oncology-to-present-new-data-on-"
            "cretostimogene-grenadenorepvec-at-the-society-of-urologic-oncology-27th-annual-meeting.html")
ALNY_DEC14 = ("https://investors.alnylam.com/press-release/2026/alnylam-reports-positive-phase-1-results-for-pexamsiran-"
              "aln-6400-supporting-development-in-bleeding-disorders")
ALNY_Q = "Topline Phase 2 results in hereditary hemorrhagic telangiectasia to be shared in Q1 2027"
GERN_REL = "https://ir.geron.com/news-releases/news-release-details/geron-corporation-announces-six-presentations-ash-2026-highlight"
DNTH_DEC9 = "https://www.sec.gov/Archives/edgar/data/1690585/000169058526000051/dnth-ex99_1.htm"
DNTH_Q3 = ("https://www.globenewswire.com/news-release/2026/11/04/3395769/0/en/dianthus-therapeutics-highlights-recent-"
           "business-achievements-and-reports-q3-2026-financial-results.html")
SMMT_CRL = "https://download.open.fda.gov/crl/CRL_BLA761524_20261113.pdf"
CAPR_CRL = "https://download.open.fda.gov/crl/CRL_BLA125842_20261120.pdf"
TLX_REL = "https://www.globenewswire.com/news-release/2026/12/15/3422193/0/en/telix-files-tlx250-px-zircaix-bla-with-u-s-fda.html"

SMMT_Q = ("Substantial evidence of effectiveness is not established and the benefit-risk profile does not support "
          "approval.")
CAPR_Q = ("Following this comprehensive review, we have concluded that we cannot grant final approval due to the "
          "following major deficiencies: (1) critical violations of proper study conduct that compromise the "
          "reliability and interpretability of the clinical evidence submitted in support of effectiveness, and (2) "
          "failure to provide substantial evidence of effectiveness for the proposed indication, independent of those "
          "conduct concerns.")
CAPR_NOTE = ("The FDA's complete response letter (BL 125842) is dated November 20, 2026, 2 days before the November 22, "
             "2026 goal date; Capricor announced it on the evening of November 20, and its release does not state the "
             "letter's date. Per Capricor, the CRL states that the FDA does not consider the data sufficient to "
             "establish substantial evidence of effectiveness and cites certain other clinical deficiencies. This is "
             "the second CRL for deramiocel; the first was announced July 11, 2025.")

changes = []
CORR = []

# ------------------------------------------------------------------ 1. ACHV earnings name and shown ticker
raw = jtext("_earnings_manual.json")
man = json.loads(raw)
names, shown = man.setdefault("names", {}), man.setdefault("shown_tickers", {})
if names.get("ACHV") != "Achieve Life Sciences (AchieveRx)" or shown.get("ACHV") != "QUIT, formerly ACHV":
    names["ACHV"] = "Achieve Life Sciences (AchieveRx)"
    shown["ACHV"] = "QUIT, formerly ACHV"
if jsave_like("_earnings_manual.json", raw, man):
    changes.append("_earnings_manual.json: ACHV name and shown ticker")
CORR.append({
    "date": DAY, "page": "/earnings/ACHV",
    "was": ("The earnings page named the company Achieve Life Sciences under ticker ACHV only. Achieve's common stock "
            "began trading on Nasdaq as QUIT on November 10, 2026, and it does business as AchieveRx."),
    "now": ("The page names the company Achieve Life Sciences (AchieveRx) and shows ticker QUIT, formerly ACHV, as "
            "/ticker/ACHV already did. The page keeps its ACHV address so existing links still work."),
    "source": ACHV_SRC})

# ------------------------------------------------------------------ 2 and 4. dataset rows
src = io.open(P, encoding="utf-8").read()
i, j = src.index("["), src.rindex("]") + 1
rows = json.loads(src[i:j])
asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
by = {r["id"]: r for r in rows}


def setf(r, k, v, sub=True):
    tgt = r["_d"] if sub else r
    if tgt.get(k) != v:
        tgt[k] = v
        changes.append(f"{r['id']}.{'_d.' if sub else ''}{k}")


# IRON: the review quotes the sentence that reports this trial
r = by["readout_iron_2026-12-15"]
assert r["url"] == IRON_REL and r["_d"].get("reported_source_url") == IRON_REL and r["st"] == "Reported"
IRON_REVIEW = ("Disc Medicine, Inc. reported this readout on 2026-12-14. Its release of that day, headed on the Phase 2 "
               "RESTORE-PV trial in polycythemia vera, says: \u201c" + IRON_Q + "\u201d (company press release "
               "(GlobeNewswire)).")
setf(r, "review", IRON_REVIEW)

# DTIL: "year-end 2026" is the year 2026
r = by["readout_dtil_2026-12-31"]
assert r["_d"]["source_url"] == DTIL_SRC and r["_d"]["guided_label"] == "year-end 2026" and r["dp"] == "year"
if r["_d"].get("guided_precision") != "year":
    r["_d"].setdefault("date_history", []).append(
        {"date": r["d"], "changed": DAY,
         "why": ("Precision corrected: the company's \u201cyear-end 2026\u201d (SEC 8-K EX-99.1, 2026-11-03) is stored as "
                 "the year 2026, as other year-end guidance is. Was stored as the second half of 2026.")})
setf(r, "guided_precision", "year")
setf(r, "guided_window", "2026")

# CGON: guidance is the company's last statement before the Nov 16 topline release
r = by["readout_cgon_2026-12-02"]
assert r["st"] == "Reported" and r["d"] == "2026-11-16"
d = r["_d"]
if d.get("guided_filed") != "2026-11-06":
    assert d.get("source_url") == CGON_SUO, d.get("source_url")
    d.setdefault("date_history", []).append(
        {"date": r["d"], "changed": DAY,
         "why": ("Guidance re-sourced to the company's last statement of timing before the readout (press release "
                 "2026-11-06): \u201c" + CGON_Q + "\u201d. Was the 2026-11-25 release of the Dec 2 SUO talk, which came "
                 "after the 2026-11-16 topline release.")})
    d["later_presentation"] = {"date": "2026-12-02", "quote": "December 2, 2026, from 4:16-4:23 p.m. PT",
                               "what": "SUO 2026 late-breaking podium, Topline Results From PIVOT-006",
                               "url": CGON_SUO}
for k, v in (("guided_precision", "month"), ("guided_window", "2026-11"), ("guided_label", "November 2026"),
             ("guided_form", "press release"), ("guided_filed", "2026-11-06"), ("guidance_text", CGON_Q),
             ("date_quote", CGON_Q), ("source_url", CGON_Q3), ("source", "company guidance (company release)"),
             ("readout_described", "topline results (presented again at the SUO 2026 late-breaking podium, Dec 2)")):
    setf(r, k, v)

# ALNY ALN-6400: newest statement is Q1 2027
r = by["readout_alny_2027-02-28"]
assert r["st"] == "Guided" and r["_d"]["program"] == "ALN-6400"
d = r["_d"]
if d.get("guided_window") != "2027-Q1":
    d.setdefault("date_history", []).append(
        {"date": "2027-03-31", "changed": DAY,
         "why": ("Re-sourced to the company's newer statement (press release 2026-12-14): \u201c" + ALNY_Q + "\u201d. "
                 "Was \u201cin conjunction with its fourth quarter and full year 2026 earnings call in February 2027\u201d "
                 "(2026-10-29); window was February 2027, now the first quarter of 2027.")})
for k, v in (("guided_precision", "quarter"), ("guided_window", "2027-Q1"), ("guided_label", "Q1 2027"),
             ("guided_form", "press release"), ("guided_filed", "2026-12-14"), ("guidance_text", ALNY_Q),
             ("date_quote", ALNY_Q), ("source_url", ALNY_DEC14), ("source", "company guidance (company release)")):
    setf(r, k, v)
setf(r, "d", "2027-03-31", sub=False)
setf(r, "dp", "quarter", sub=False)
setf(r, "dm", "2027-03", sub=False)
setf(r, "url", ALNY_DEC14, sub=False)

# SMMT and CAPR: decision_quote is the CRL's own words
for rid, crl, q in (("pdufa_smmt_2026-11-14", SMMT_CRL, SMMT_Q), ("pdufa_capr_2026-08-22", CAPR_CRL, CAPR_Q)):
    r = by[rid]
    d = r["_d"]
    assert r["st"] == "Decided" and r.get("oc") == "CRL" and d.get("decision_source_url") == crl, rid
    if d.get("decision_quote") != q:
        assert not d.get("announcement_quote"), rid
        d["announcement_quote"] = d["decision_quote"]
        changes.append(f"{rid}._d.announcement_quote")
    setf(r, "decision_quote", q)
d = by["pdufa_capr_2026-08-22"]["_d"]
assert d.get("fda_action_date") == "2026-11-20"
setf(by["pdufa_capr_2026-08-22"], "decision_note", CAPR_NOTE)

new = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
if new != src:
    io.open(P, "w", encoding="utf-8").write(new)

# readout_reported_manual.json: same IRON wording, CGON window
raw = jtext("readout_reported_manual.json")
rep = json.loads(raw)
for e in rep["reported"]:
    if e["id"] == "readout_iron_2026-12-15":
        assert e["source_url"] == IRON_REL
        e["summary"] = IRON_REVIEW
    if e["id"] == "readout_cgon_2026-12-02":
        e["guided_window"] = "2026-11"
if jsave_like("readout_reported_manual.json", raw, rep):
    changes.append("readout_reported_manual.json: IRON summary, CGON window")

CORR += [
    {"date": DAY, "page": "/ticker/IRON",
     "was": ("The DISC-3405 sickle cell disease Phase 1b readout (DISC-3405-102, ASH 2026 poster) was shown as reported "
             "with only the headline of Disc's December 14, 2026 release, which names the RESTORE-PV trial in "
             "polycythemia vera, so the link read as another trial's report."),
     "now": ("The row quotes the sentence of that release that reports this trial: \u201c" + IRON_Q + "\u201d The link "
             "and the reported day are unchanged."),
     "source": IRON_REL},
    {"date": DAY, "page": "/ticker/DTIL",
     "was": ("The published dataset (api/v1) stored Precision BioSciences' \u201cyear-end 2026\u201d guidance for "
             "PBGENE-DMD initial safety data as a window covering the second half of 2026."),
     "now": ("It is stored as the year 2026 with the company's words, \u201cyear-end 2026\u201d, as the site stores other "
             "year-end guidance."),
     "source": DTIL_SRC},
    {"date": DAY, "page": "/ticker/CGON",
     "was": ("The PIVOT-006 Phase 3 topline row named as its guidance CG Oncology's November 25, 2026 release of its "
             "December 2 SUO talk, dated after the November 16, 2026 topline release it reports."),
     "now": ("Its guidance is now the company's last statement of timing before the readout, its November 6, 2026 "
             "third-quarter release: \u201cPhase 3 topline data November 2026\u201d. The reported day, November 16, is "
             "unchanged, and the SUO talk is kept as a later presentation."),
     "source": CGON_Q3},
    {"date": DAY, "page": "/ticker/ALNY",
     "was": ("ALN-6400 (pexamsiran) Phase 2 results in hereditary hemorrhagic telangiectasia were listed for February "
             "2027, from Alnylam's October 29, 2026 release."),
     "now": ("Alnylam's newer release of December 14, 2026 says topline Phase 2 results are \u201cto be shared in Q1 "
             "2027\u201d. The row now shows the first quarter of 2027 and quotes it."),
     "source": ALNY_DEC14},
    {"date": DAY, "page": "/ticker/GERN",
     "was": ("The public API (api/v1) gave Geron's IMAGINE trial-in-progress poster (ASH 2026 #3402) the status "
             "\u201cCompany-posted presentation 2026-12-13\u201d, though the poster described the study design and "
             "gave no results."),
     "now": ("The API now gives it the status \u201cTrial-in-progress poster, study design only, no results "
             "2026-12-13\u201d, as the ticker page, the December readouts page and the calendar feed already did."),
     "source": GERN_REL},
    {"date": DAY, "page": "/fda-decision/SMMT-2026-11-16",
     "was": ("The published dataset (api/v1) row for this decision named the FDA's complete response letter as the source "
             "of a quote that is Summit's wording from its November 15, 2026 release."),
     "now": ("The row's decision quote is now the letter's own words: \u201c" + SMMT_Q + "\u201d Summit's wording is kept "
             "as the announcement's quote beside its release. The page's dates and outcome are unchanged."),
     "source": SMMT_CRL},
    {"date": DAY, "page": "/fda-decision/CAPR-2026-11-20",
     "was": ("The published dataset (api/v1) row for this decision named the FDA's complete response letter as the source "
             "of a quote that is Capricor's wording from its November 20, 2026 release, and its note said the letter's "
             "own date was not known, so no early or late margin was stated."),
     "now": ("The row's decision quote is now the letter's own words, and Capricor's wording is kept as the "
             "announcement's quote. The note gives the letter's date, November 20, 2026, 2 days before the November 22 "
             "goal date, as the page already did. The page's dates and outcome are unchanged."),
     "source": CAPR_CRL},
]

# ------------------------------------------------------------------ 5. Telix name on /crl/after
raw = jtext("_crl_after.json")
ca = json.loads(raw)
TLX_DRUG = "TLX250-Px (Zircaix), kidney cancer PET imaging; named TLX250-CDx at the 2025 CRL"
for e in ca["rows"]:
    if e["slug"] == "TLX-2025-08-28":
        assert e["drug"] in ("TLX250-CDx (Zircaix), kidney cancer PET imaging", TLX_DRUG)
        assert any(q["url"] == TLX_REL for q in e["quotes"])
        e["drug"] = TLX_DRUG
if jsave_like("_crl_after.json", raw, ca):
    changes.append("_crl_after.json: TLX-2025-08-28 drug name")
# the committed /crl/after page and CSV carry the name too; build_crl_after.py writes them whole on the rebuild, so
# here only the name is swapped in place (a bare rebuild here would drop what the page normalisers add)
OLD_DRUG = "TLX250-CDx (Zircaix), kidney cancer PET imaging"
for rel in ("pdufa_site_src/crl/after/index.html", "pdufa_site_src/crl/data/crl-after.csv"):
    pth = os.path.join(HERE, rel)
    txt = io.open(pth, encoding="utf-8", newline="").read()
    if OLD_DRUG in txt:
        io.open(pth, "w", encoding="utf-8", newline="").write(txt.replace(OLD_DRUG, TLX_DRUG))
        changes.append(f"{rel}: TLX-2025-08-28 drug name")
CORR.append({
    "date": DAY, "page": "/crl/after",
    "was": "The Zircaix row named the product TLX250-CDx.",
    "now": ("It names it TLX250-Px (Zircaix), the name Telix uses in its December 15, 2026 resubmission release, and "
            "says it was named TLX250-CDx at the 2025 CRL. The 2025 CRL's own decision page keeps the name used then."),
    "source": TLX_REL})

# ------------------------------------------------------------------ 6. timing areas: one-line reasons
raw = jtext("decision_timing_areas.json")
ta = json.loads(raw)
WHY = {
    "C173": ("Kept under Neurology and psychiatry: this file counts pain under Neurology and psychiatry, and the page has "
             "no separate pain or anesthesia area."),
    "C204": ("Kept under Immunology and inflammation: this file counts autoimmune neuromuscular conditions (myasthenia "
             "gravis, CIDP) there."),
    "C213": ("Kept under Immunology and inflammation: this file counts autoimmune neuromuscular conditions (myasthenia "
             "gravis, CIDP) there."),
    "C314": ("Kept under Immunology and inflammation: this file counts autoimmune neuromuscular conditions (myasthenia "
             "gravis, CIDP) there."),
}
WANT = {"C173": "Neurology and psychiatry", "C204": "Immunology and inflammation",
        "C213": "Immunology and inflammation", "C314": "Immunology and inflammation"}
for k, w in WHY.items():
    assert ta["areas"][k]["area"] == WANT[k], k
    ta["areas"][k]["why"] = w
if jsave_like("decision_timing_areas.json", raw, ta):
    changes.append("decision_timing_areas.json: reasons on C173, C204, C213, C314")

# ------------------------------------------------------------------ 3. date checks (after the rows are written)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

dc = dc_load()
CHECKS = [
    ("readout_dnth_2027-12-31", "CONFIRMED", DNTH_DEC9,
     "Dianthus's Dec 9, 2026 release (8-K EX-99.1): expects to report top-line results from the Phase 3 CAPTIVATE trial "
     "Part A in CIDP by YE’27. The earlier check cited the Dec 8 call notice, which does not mention CAPTIVATE."),
    ("readout_dnth_2028-12-31-clasepruba", "CONFIRMED", DNTH_DEC9,
     "Dianthus's Dec 9, 2026 release (8-K EX-99.1): CAPTIVATE Part A top-line by YE’27 \"and from Part B by YE’28\". "
     "The earlier check cited the Dec 8 call notice, which does not mention CAPTIVATE."),
    ("readout_dnth_2028-12-31", "CONFIRMED", DNTH_DEC9,
     "Dianthus's Dec 9, 2026 release (8-K EX-99.1): top-line results from the Phase 3 EMERGE trial in generalized "
     "Myasthenia Gravis in 2H’28. The earlier check cited the Dec 8 call notice, which does not mention EMERGE."),
    ("readout_dnth_2027-03-31", "CONFIRMED", DNTH_Q3,
     "Dianthus's Nov 4, 2026 Q3 release: preliminary DNTH212 healthy volunteer data expected in Q1’27. Its Dec 8 and "
     "Dec 9 releases do not mention DNTH212."),
    ("readout_dnth_2027-12-31-dnth212", "CONFIRMED", DNTH_Q3,
     "Dianthus's Nov 4, 2026 Q3 release: preliminary Part B SLE data expected in 2H’27. Its Dec 8 and Dec 9 releases do "
     "not mention DNTH212."),
    ("readout_alny_2027-02-28", "FIXED", ALNY_DEC14,
     "Alnylam's Dec 14, 2026 release: topline Phase 2 HHT results to be shared in Q1 2027. Row moved from February 2027 "
     "(Oct 29 release) to Q1 2027."),
    ("readout_dtil_2026-12-31", "FIXED", DTIL_SRC,
     "Precision BioSciences' Q3 release (Nov 3, 2026): initial safety data targeted for year-end 2026. Stored precision "
     "changed from half to year."),
]
nd = 0
for rid, verdict, url, note in CHECKS:
    cur = dc["checks"].get(rid) or {}
    if cur.get("source") == url and cur.get("verdict") == verdict and cur.get("note") == note \
            and cur.get("sig") == current_sig(rid):
        continue
    if rid not in by:
        continue
    prev = dict(cur)
    e = dc_record(dc, rid, verdict, url, note)
    # keep history as recheck_upcoming_dates.ledger_entry does: a person's earlier entry is kept whole under "prior";
    # an earlier automatic entry is replaced, its own "prior" carried forward
    if prev:
        pr = prev.get("prior") if str(prev.get("by", "")).startswith("auto re-check") else prev
        if pr:
            e["prior"] = pr
    nd += 1
if nd:
    dc_save(dc)
    changes.append(f"_date_checks.json: {nd} check(s)")

# ------------------------------------------------------------------ corrections
raw = jtext("_corrections.json")
cor = json.loads(raw)
added = 0
for e in CORR:
    if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in cor["entries"]):
        cor["entries"].append(e)
        added += 1
if jsave_like("_corrections.json", raw, cor):
    changes.append(f"_corrections.json: {added} entr{'y' if added == 1 else 'ies'}")

print(f"{len(changes)} change(s)")
for c in changes:
    print("  " + c)
