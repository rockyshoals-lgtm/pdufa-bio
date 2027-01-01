"""Guard (2026-11-27): resolve_past_readouts.py must see a sponsor's whole release history for a passed window,
and must recognise a topline headline that names the trial and the disease but not the drug.

Karyopharm announced XPORT-EC-042 topline results on Jul 30, 2026 ("Topline Results from Phase 3 XPORT-EC-042
Trial in Endometrial Cancer"), yet /readouts showed the selinexor endometrial row as "no topline". Two causes:
(1) FMP's press-release search, asked without a date range, returned only the last few months (7 releases);
(2) the headline never names selinexor. This test replays Karyopharm's real 2026 headlines (titles and dates as
FMP lists them), and a Cardiff Oncology colorectal headline against its pancreatic trial, against the matcher and checks the request carries a from-date and pages. No network."""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import resolve_past_readouts as R  # noqa: E402

PRS = [  # (title, body excerpt, published, url) newest first, as FMP returns them
    ("Karyopharm to Present Selinexor Data in Patients with Myelofibrosis and Multiple Myeloma at the 68th American "
     "Society of Hematology Annual Meeting and Exposition (ASH)", "abstracts evaluating selinexor in myelofibrosis",
     "2026-11-04", "u1"),
    ("Karyopharm Plans to Submit sNDA for Selinexor Plus Ruxolitinib in Myelofibrosis Under Accelerated Approval "
     "Pathway", "selinexor in combination with ruxolitinib", "2026-07-30", "u2"),
    ("Karyopharm Announces Topline Results from Phase 3 XPORT-EC-042 Trial in Endometrial Cancer",
     "topline results from its Phase 3 XPORT-EC-042 trial evaluating selinexor as a maintenance-only therapy "
     "compared to placebo in adult patients with TP53 wild-type advanced or recurrent endometrial cancer",
     "2026-07-30", "u3"),
    ("Karyopharm's Phase 3 SENTRY Trial in Myelofibrosis Met First Co-Primary Endpoint, Demonstrating Statistically "
     "Significant Improvement in Spleen Volume Reduction", "selinexor plus ruxolitinib in JAK inhibitor-naive "
     "myelofibrosis", "2026-03-24", "u4"),
]


def row(nct_title, name="Selinexor"):
    return {"t": "KPTI", "name": name, "type": "Readout", "st": "Estimated",
            "_d": {"nct_id": {"nct": "NCT0", "title": nct_title}}}


EC042 = row("A Phase 3, Randomized, Placebo-Controlled, Double-Blind, Multicenter Trial of Selinexor in Maintenance "
            "Therapy After Systemic Therapy for Patients With p53 Wild-Type, Advanced or Recurrent Endometrial Carcinoma")
SENTRY2 = row("A Phase 2, Randomized, Open-Label, Multicenter Study to Evaluate Safety and Efficacy of Single Agent "
              "Selinexor Versus Treatment of Physician's Choice in Patients With Previously Treated Myelofibrosis")


CRDF_PRS = [("Cardiff Oncology Announces Presentation of Positive Results from its Randomized, Controlled Phase 2 Trial "
             "of Onvansertib in First-Line RAS-Mutated mCRC at the 2026 ASCO Annual Meeting",
             "onvansertib in combination with standard of care in first-line RAS-mutated mCRC", "2026-06-02", "c1")]
CRDF_PANC = row("A Phase 1b/2 Trial of Onvansertib in Combination With NALIRIFOX for First Line Treatment of Advanced "
                "Pancreatic Cancer", name="Onvansertib")


def main():
    bad = []
    hit = R.match_release(CRDF_PANC, CRDF_PRS, R.drug_tokens(CRDF_PANC), "2026-05-17", True)
    if hit:
        bad.append(f"an onvansertib colorectal results headline must not resolve its pancreatic trial: {hit}")
    # 2026-12-08: Jasper's SCID conditioning topline named briquilimab; the urticaria trial's registry title words
    # "Preliminary Clinical Activity" matched the release text, so the SCID release resolved the urticaria row.
    jspr_csu = row("A Phase 1b/2a, Dose Escalation Trial of Safety, Pharmacokinetic/Pharmacodynamic and Preliminary "
                   "Clinical Activity of Briquilimab in Adult Patients With Chronic Spontaneous Urticaria (CSU) Who "
                   "Remain Symptomatic Despite Treatment With H1 Antihistamines and/or Omalizumab, or Who Cannot "
                   "Tolerate Omalizumab", name="Briquilimab")
    jspr_prs = [("Jasper Therapeutics Announces Positive Topline Results from Study Evaluating Briquilimab as a "
                 "Transplant Conditioning Agent in Patients with Severe Combined Immunodeficiencies When Compared to "
                 "an External Control", "positive preliminary topline results from its study evaluating briquilimab "
                 "as a non-chemotherapeutic conditioning agent; Jasper is a clinical-stage company; clinical activity",
                 "2026-12-08", "j1")]
    hit = R.match_release(jspr_csu, jspr_prs, R.drug_tokens(jspr_csu), "2026-05-17", False)
    if hit:
        bad.append(f"a briquilimab SCID release must not resolve the briquilimab urticaria trial: {hit}")
    jspr_csu["_d"]["resolution_not"] = ["j1"]
    if R.match_release(jspr_csu, [(jspr_prs[0][0], "chronic spontaneous urticaria briquilimab", "2026-12-08", "j1")],
                       R.drug_tokens(jspr_csu), "2026-05-17", False):
        bad.append("a release listed in _d.resolution_not (checked by a person: another trial) must never match")
    # 2027-01-01: a company-guided row has no registry title. Incyte's prurigo nodularis Phase 3 topline (Dec 3, 2026)
    # must not resolve its povorcitinib asthma Phase 2 proof-of-concept row, and a headline naming the row's own
    # disease still must.
    incy = {"t": "INCY", "name": "povorcitinib Phase 2 proof-of-concept results", "type": "Readout", "st": "Guided",
            "_d": {"nct_id": None, "indication": "asthma", "trial": "Phase 2 proof-of-concept",
                   "program": "povorcitinib"}}
    incy_pn = [("Incyte Announces Positive Topline Results from Phase 3 Povorcitinib Trials in Prurigo Nodularis",
                "povorcitinib in patients with moderate to severe prurigo nodularis", "2026-12-03", "i1")]
    hit = R.match_passed_window(incy, incy_pn, R.drug_tokens(incy), "2026-11-16", False)
    if hit:
        bad.append(f"a povorcitinib prurigo nodularis release must not resolve the povorcitinib asthma row: {hit}")
    incy_asthma = [("Incyte Announces Topline Results from Phase 2 Trial of Povorcitinib in Asthma",
                    "povorcitinib in patients with asthma", "2026-12-20", "i2")] + incy_pn
    hit = R.match_passed_window(incy, incy_asthma, R.drug_tokens(incy), "2026-11-16", False)
    if not hit or hit[2] != "i2":
        bad.append(f"a povorcitinib asthma results headline should resolve the asthma row, got {hit}")
    hit = R.match_release(EC042, PRS, R.drug_tokens(EC042), "2026-03-17", True)
    if not hit or hit[2] != "u3":
        bad.append(f"XPORT-EC-042 row should resolve to the Jul 30 topline release, got {hit}")
    hit = R.match_release(SENTRY2, PRS, R.drug_tokens(SENTRY2), "2026-07-18", True)
    if hit:
        bad.append(f"SENTRY-2 (Phase 2, myelofibrosis) must not take another trial's release: {hit}")
    hit = R.match_release(SENTRY2, PRS, R.drug_tokens(SENTRY2), "2026-01-15", True)
    if hit:
        bad.append(f"a Phase 3 SENTRY headline must not resolve the Phase 2 SENTRY-2 row: {hit}")

    # the fetch asks for a date range and pages until a short page
    seen = []

    class Resp:
        def __init__(self, n):
            self.n = n

        def read(self):
            return json.dumps([{"title": f"t{len(seen)}-{i}", "publishedDate": "2026-05-01", "text": ""}
                               for i in range(self.n)]).encode()

    def fake_open(req, timeout=0):
        seen.append(req.full_url)
        return Resp(100 if len(seen) == 1 else 3)

    orig, R.urllib.request.urlopen = R.urllib.request.urlopen, fake_open
    orig_sleep, R.time.sleep = R.time.sleep, lambda *_: None
    try:
        out = R.fetch_prs("KPTI", "k", since="2026-01-01")
    finally:
        R.urllib.request.urlopen, R.time.sleep = orig, orig_sleep
    if not seen or "from=2026-01-01" not in seen[0]:
        bad.append(f"press-release fetch must pass from=<earliest window - 45 days>: {seen[:1]}")
    if len(seen) != 2 or "page=1" not in seen[-1] or len(out) != 103:
        bad.append(f"press-release fetch must page until a short page: {len(seen)} request(s), {len(out)} release(s)")

    # 2026-11-27: a sponsor that reports BEFORE the registry window (Humacyte V012 at a prespecified interim, Jun 10,
    # 2026; window Jun 2027) must surface as a lead, and the lead pass must never change the row itself.
    import datetime as dt
    huma = {"id": "readout_huma_x", "t": "HUMA", "name": "ATEV (human acellular vessel)", "type": "Readout",
            "st": "Estimated", "d": "2099-06-15", "dm": "2099-06", "dp": "month",
            "_d": {"nct_id": {"nct": "NCT05908084", "title": "A Phase 3 Randomized Study to Compare the Efficacy and "
                              "Safety of the Humacyte Acellular Tissue Engineered Vessel (ATEV) With That of an "
                              "Autogenous Arteriovenous Fistula (AVF) in Female Patients With End-Stage Renal Disease "
                              "Requiring Hemodialysis"}}}
    huma_prs = [("Humacyte ATEV Met Superiority Primary Endpoint Compared to Standard of Care AV Fistula in Interim "
                 "Analysis of V012 Phase 3 Study in Female Dialysis Access Patients",
                 "ATEV compared to autogenous arteriovenous fistula in female patients requiring hemodialysis",
                 "2026-06-10", "h1")]
    before = json.dumps(huma, sort_keys=True)
    orig_out, R.EARLY_LEADS = R.EARLY_LEADS, os.devnull
    orig_sleep, R.time.sleep = R.time.sleep, lambda *_: None
    try:
        leads = R.early_leads([huma], "k", {}, fetch=lambda *a, **k: huma_prs, today=dt.date(2026, 11, 27))
    finally:
        R.EARLY_LEADS, R.time.sleep = orig_out, orig_sleep
    enrol = [("Annovis Reaches Full Enrollment in Pivotal Phase 3 Trial of Buntanetap for Early Alzheimer's Disease",
              "buntanetap in early Alzheimer's disease", "2026-07-07", "a1")]
    anvs = {"id": "readout_anvs_x", "t": "ANVS", "name": "Buntanetap", "type": "Readout", "st": "Estimated",
            "d": "2099-12-15", "dm": "2099-12", "_d": {"nct_id": {"nct": "NCT0", "title": "A Phase 3 Study of "
                                                               "Buntanetap in Early Alzheimer's Disease"}}}
    orig_out, R.EARLY_LEADS = R.EARLY_LEADS, os.devnull
    try:
        if R.early_leads([anvs], "k", {}, fetch=lambda *a, **k: enrol, today=dt.date(2026, 11, 27)):
            bad.append("an enrollment headline ('Pivotal Phase 3 Trial') must not be an early-results lead")
    finally:
        R.EARLY_LEADS = orig_out
    if [x.get("url") for x in leads] != ["h1"]:
        bad.append(f"an early primary-endpoint release must be listed as a lead for its future-window row: {leads}")
    if json.dumps(huma, sort_keys=True) != before:
        bad.append("the early-lead pass must never change a row")
    # 2026-11-27: company-guided rows with an open window get the same lead pass. A release from before the company
    # guided the readout as still to come is not it, and the headline must share a word with the row's indication.
    gd = {"id": "readout_zzzz_2026-12-31", "t": "ZZZZ", "name": "Zentamab Phase 2 topline", "type": "Readout",
          "st": "Guided", "d": "2026-12-31", "dp": "quarter",
          "_d": {"program": "Zentamab", "indication": "generalized myasthenia gravis", "trial": "ZEN-201 Phase 2",
                 "guided_filed": "2026-08-05", "guided_label": "fourth quarter of 2026"}}
    gprs = [("Zentamab Reports Positive Topline Results from Phase 2 Trial in Generalized Myasthenia Gravis",
             "zentamab", "2026-10-20", "g-hit"),
            ("Zentamab Reports Positive Topline Results from Phase 1 Trial in Generalized Myasthenia Gravis",
             "zentamab", "2026-07-01", "g-before-guidance"),
            ("Zentamab Reports Positive Topline Results in Immune Thrombocytopenia",
             "zentamab", "2026-11-01", "g-other-disease")]
    orig_out, R.EARLY_LEADS = R.EARLY_LEADS, os.devnull
    try:
        gl = R.early_leads([gd], "k", {}, fetch=lambda *a, **k: gprs, today=dt.date(2026, 11, 27))
    finally:
        R.EARLY_LEADS = orig_out
    if [x.get("url") for x in gl] != ["g-hit"]:
        bad.append(f"a guided Q4 row's in-window topline release must be its one lead: {gl}")
    gl2 = None
    orig_out, R.EARLY_LEADS = R.EARLY_LEADS, os.devnull
    try:
        gl2 = R.early_leads([gd], "k", {}, fetch=lambda *a, **k: gprs[1:], today=dt.date(2026, 11, 27))
    finally:
        R.EARLY_LEADS = orig_out
    if gl2:
        bad.append(f"a release before the guidance, or in another disease, must not be a lead: {gl2}")

    # 2026-11-27, first wide run: nine guided-row leads, none real. Each real headline (title and date as listed)
    # against its row must be dropped, and the same rows' genuine early toplines must still be leads.
    def guided(tk, prog, trial, ind, filed):
        return {"id": f"readout_{tk.lower()}_g", "t": tk, "name": prog, "type": "Readout", "st": "Guided",
                "d": "2027-12-31", "dp": "year", "_d": {"program": prog, "trial": trial, "indication": ind,
                                                       "guided_filed": filed, "guided_label": "2027"}}
    false_leads = [
        (guided("VIR", "Elebsiran", "ECLIPSE 2 (Phase 3)", "chronic hepatitis delta (CHD)", "2026-11-08"),
         "Vir Biotechnology Announces Primary Endpoint Met in Pivotal Phase 3 ECLIPSE 1 Trial for Elebsiran and "
         "Tobevibart in Chronic Hepatitis Delta", "2026-11-20"),
        (guided("HELP", "HLP003", "Phase 3 EMBRACE", "Major depressive disorder", "2026-11-01"),
         "Helus Pharma Announces Positive Topline Results from Phase 3 APPROACH Study evaluating HLP003 as Adjunctive "
         "Treatment in Major Depressive Disorder", "2026-11-16"),
        (guided("KYMR", "KT-621", "BREADTH (Phase 2b)", "Asthma", "2026-10-29"),
         "Kymera Therapeutics Announces Positive Results from BROADEN2 Phase 2b Clinical Trial of KT-621, a "
         "First-in-Class, Oral STAT6 Degrader, in Patients with Moderate to Severe Atopic Dermatitis", "2026-11-23"),
        (guided("BMY", "Deucravacitinib", "Phase 3 POETYK SjS-1", "Sj\u00f6gren's disease", "2026-10-29"),
         "Bristol Myers Squibb Announces Results from Phase 3 POETYK SLE-1 and POETYK SLE-2 Trials Evaluating "
         "Sotyktu (deucravacitinib) in Systemic Lupus Erythematosus", "2026-11-25"),
        (guided("BEAM", "Risto-cel", "BEACON Phase 1/2 (pivotal)", "Sickle cell disease", "2026-11-10"),
         "Beam Therapeutics Announces Positive Topline Pivotal Data from BEACON Phase 1/2 Trial of Risto-cel in "
         "Patients with Sickle Cell Disease", "2026-11-10"),
    ]
    real_leads = [
        (guided("VIR", "Elebsiran", "ECLIPSE 2 (Phase 3)", "chronic hepatitis delta (CHD)", "2026-11-08"),
         "Vir Biotechnology Announces Primary Endpoint Met in Phase 3 ECLIPSE 2 Trial for Elebsiran in Chronic "
         "Hepatitis Delta", "2026-12-01"),
        (guided("HELP", "HLP003", "Phase 3 EMBRACE", "Major depressive disorder", "2026-11-01"),
         "Helus Pharma Announces Positive Topline Results from Phase 3 EMBRACE Study of HLP003 in MDD", "2026-12-01"),
        (guided("BMY", "Deucravacitinib", "Phase 3 POETYK SjS-1", "Sj\u00f6gren's disease", "2026-10-29"),
         "Bristol Myers Squibb Announces Topline Results from Phase 3 POETYK SjS-1 Trial of Sotyktu (deucravacitinib) "
         "in Sj\u00f6gren's Disease", "2026-12-01"),
    ]
    for want, cases in ((False, false_leads), (True, real_leads)):
        for grow, head, day in cases:
            orig_out, R.EARLY_LEADS = R.EARLY_LEADS, os.devnull
            try:
                got = R.early_leads([grow], "k", {}, fetch=lambda *a, **k: [(head, grow["name"].lower(), day, "x")],
                                    today=dt.date(2026, 11, 27))
            finally:
                R.EARLY_LEADS = orig_out
            if bool(got) != want:
                bad.append(f"{grow['t']} {grow['_d']['trial']}: {'missed' if want else 'false'} lead from '{head[:70]}'")

    if bad:
        print("FAIL -- the past-readout resolver would miss or mis-assign a sponsor's results release:")
        for b in bad:
            print("  " + b)
        sys.exit(1)
    print("OK -- resolver sees the whole release history and matches trial-and-disease topline headlines safely.")


if __name__ == "__main__":
    main()
