# -*- coding: utf-8 -*-
"""One-off (2026-12-06): add the publish-gate evidence to every open PDUFA row.

For each open row we record, from a primary source read on 2026-12-06 (Eastern):
  _d.app_type            NDA / BLA / sNDA / sBLA, as the sponsor or the FDA states it
  _d.app_type_quote      the sponsor's own words naming the application
  _d.filed_indication    a short label for the indication the application asks for
  _d.indication_quote    the sponsor's own words stating that indication
  _d.evidence_source_url the page both quotes come from, when it is not _d.source_url
  _d.verified_at         the day the quotes were read from that page

Every quote was read verbatim from the page text fetched in CI (sec.gov, globenewswire, sponsor
sites) and is re-checked by `pdufa_evidence.py --verify`. Rows the sources do not cover yet go in
_publish_gate_ack.json with the reason; nothing is invented to fill a gap.

    python apply_1206_gate_evidence.py
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
VERIFIED = "2026-12-06"

E = {
 "pdufa_uncy_2027-03-25": dict(app_type="NDA",
    app_type_quote="has accepted the resubmission of its New Drug Application (NDA) for oxylanthanum carbonate (OLC)",
    filed_indication="Hyperphosphatemia in patients with chronic kidney disease on dialysis",
    indication_quote="for the treatment of hyperphosphatemia in patients with chronic kidney disease (CKD) on dialysis"),
 "pdufa_svra_2026-11-22": dict(app_type="BLA",
    app_type_quote="the submission of the Biologics License Application (\"BLA\") to the FDA for MOLBREEVI in autoimmune PAP",
    filed_indication="Autoimmune pulmonary alveolar proteinosis (autoimmune PAP)",
    indication_quote="the submission of the Biologics License Application (\"BLA\") to the FDA for MOLBREEVI in autoimmune PAP ... in Phase 3 development for autoimmune pulmonary alveolar proteinosis (“autoimmune PAP”)"),
 "pdufa_vrtx_2026-11-30": dict(app_type="BLA",
    app_type_quote="The biologics license application for accelerated approval of povetacicept for adults with IgAN is under priority",
    filed_indication="IgA nephropathy (IgAN) in adults, accelerated approval",
    indication_quote="The biologics license application for accelerated approval of povetacicept for adults with IgAN is under priority",
    evidence_source_url="https://www.sec.gov/Archives/edgar/data/875320/000087532026000291/vrtx-20260930.htm"),
 "pdufa_vnda_2026-12-12": dict(app_type="BLA",
    app_type_quote="The Biologics License Application (BLA) for Quimilza TM in Generalized Pustular Psoriasis (GPP) is under review by the FDA",
    filed_indication="Generalized pustular psoriasis (GPP)",
    indication_quote="The Biologics License Application (BLA) for Quimilza TM in Generalized Pustular Psoriasis (GPP) is under review by the FDA"),
 "pdufa_cort_2026-12-17": dict(app_type="NDA",
    app_type_quote="New Drug Application for relacorilant resubmitted",
    filed_indication="Cushing's syndrome",
    indication_quote="We resubmitted our New Drug Application (NDA) for relacorilant in Cushing’s syndrome in June"),
 "pdufa_mlys_2026-12-22": dict(app_type="NDA",
    app_type_quote="continues its review of the NDA for lorundrostat for the treatment of hypertension in combination with other antihypertensive drugs",
    filed_indication="Hypertension, in combination with other antihypertensive drugs",
    indication_quote="the NDA for lorundrostat for the treatment of hypertension in combination with other antihypertensive drugs"),
 "pdufa_gild_2026-12-23": dict(app_type="BLA",
    app_type_quote="The BLA for anito-cel as a fourth-line treatment for patients with relapsed or refractory multiple myeloma",
    filed_indication="Relapsed or refractory multiple myeloma, fourth line",
    indication_quote="The BLA for anito-cel as a fourth-line treatment for patients with relapsed or refractory multiple myeloma"),
 "pdufa_prax_2026-12-27": dict(app_type="NDA",
    app_type_quote="New Drug Application (“NDA”) for relutrigine for the treatment of SCN2A and SCN8A developmental and epileptic encephalopathies",
    filed_indication="SCN2A and SCN8A developmental and epileptic encephalopathies (DEEs)",
    indication_quote="for relutrigine for the treatment of SCN2A and SCN8A developmental and epileptic encephalopathies"),
 "pdufa_vtrs_2026-12-27": dict(app_type="NDA",
    app_type_quote="the FDA accepted for review the New Drug Application for MR-107A-02 (fast-acting meloxicam), a non-opioid, for the treatment of moderate-to-severe acute pain",
    filed_indication="Moderate-to-severe acute pain",
    indication_quote="a non-opioid, for the treatment of moderate-to-severe acute pain"),
 "pdufa_cogt_2026-12-30": dict(app_type="NDA",
    app_type_quote="Announced the FDA accepted its NDA for bezuclastinib in patients with NonAdvanced Systemic Mastocytosis (NonAdvSM)",
    filed_indication="Nonadvanced systemic mastocytosis (NonAdvSM)",
    indication_quote="its NDA for bezuclastinib in patients with NonAdvanced Systemic Mastocytosis (NonAdvSM)",
    evidence_source_url="https://www.sec.gov/Archives/edgar/data/1622229/000119312526205124/cogt-ex99_1.htm"),
 "pdufa_nvo_mim8_2026-09-30": dict(app_type="BLA",
    app_type_quote="In the US, the FDA review of the Biologics License Application (BLA) for denecimig remains ongoing"),
 "pdufa_rhhby_2026-12-31_sle": dict(app_type="sBLA",
    app_type_quote="has accepted the company’s supplemental Biologics License Application (sBLA) for Gazyva ® (obinutuzumab) for the treatment of systemic lupus erythematosus (SLE)",
    filed_indication="Systemic lupus erythematosus (SLE)",
    indication_quote="for the treatment of systemic lupus erythematosus (SLE)"),
 "pdufa_rhhby_2027-01-10": dict(app_type="sBLA",
    app_type_quote="supplemental Biologics License Application (sBLA) for Enspryng ® (satralizumab) for the treatment of myelin oligodendrocyte glycoprotein antibody-associated disease (MOGAD)",
    filed_indication="Myelin oligodendrocyte glycoprotein antibody-associated disease (MOGAD)",
    indication_quote="for the treatment of myelin oligodendrocyte glycoprotein antibody-associated disease (MOGAD)"),
 "pdufa_dyn_2027-01-21": dict(app_type="BLA",
    app_type_quote="Biologics License Application (BLA) for z-rostudirsen in exon 51 DMD accepted for review by FDA",
    filed_indication="Duchenne muscular dystrophy amenable to exon 51 skipping",
    indication_quote="individuals living with DMD amenable to exon 51 skipping"),
 "pdufa_insm_2027-01-28": dict(app_type="sNDA",
    app_type_quote="accepted Insmed’s Supplemental New Drug Application (sNDA) for review of ARIKAYCE for the treatment of Mycobacterium avium complex (MAC) lung disease as part of a combination antibacterial drug regimen",
    filed_indication="Mycobacterium avium complex (MAC) lung disease, as part of a combination antibacterial regimen",
    indication_quote="for the treatment of Mycobacterium avium complex (MAC) lung disease as part of a combination antibacterial drug regimen",
    evidence_source_url="https://www.sec.gov/Archives/edgar/data/1104506/000114036126041097/ef20084500_ex99-1.htm"),
 "pdufa_prax_2027-01-29": dict(app_type="NDA",
    app_type_quote="its NDAs for ulixacaltamide HCl for Essential Tremor",
    filed_indication="Essential tremor",
    indication_quote="its NDAs for ulixacaltamide HCl for Essential Tremor"),
 "pdufa_phar_2027-01-30": dict(app_type="sNDA",
    app_type_quote="has accepted its supplemental New Drug Application (sNDA) seeking approval for lower doses of Joenja® (leniolisib)",
    filed_indication="Activated PI3K-delta syndrome (APDS), lower doses for children aged 4 and older weighing 13 to 27 kg",
    indication_quote="for children aged 4 years and older who weigh between 13 kg and 27 kg with activated phosphoinositide 3-kinase delta syndrome (APDS)"),
 "pdufa_agio_2026-11-01": dict(app_type="sNDA",
    app_type_quote="the supplemental New Drug Application (sNDA) for mitapivat, an oral pyruvate kinase (PK) activator, in sickle cell disease",
    filed_indication="Sickle cell disease, accelerated approval",
    indication_quote="the supplemental New Drug Application (sNDA) for mitapivat, an oral pyruvate kinase (PK) activator, in sickle cell disease ... Mitapivat sNDA was submitted under the FDA’s accelerated approval pathway"),
 "pdufa_bbio_2027-02-04": dict(app_type="NDA",
    app_type_quote="has accepted for filing its New Drug Application (NDA) with Priority Review for oral infigratinib for the treatment of children with achondroplasia",
    filed_indication="Achondroplasia in children",
    indication_quote="for oral infigratinib for the treatment of children with achondroplasia"),
 "pdufa_vstm_2027-02-07": dict(app_type="NDA",
    app_type_quote="FDA decision on NDA for AVMAPKI FAKZYNJA CO - PACK Blister Pack by February 7, 2027"),
 "pdufa_rhhby_2027-02-09_sunmo": dict(app_type="sBLA",
    app_type_quote="has accepted the company’s supplemental Biologics License Application (sBLA) for Lunsumio VELO™ (mosunetuzumab), as a subcutaneous formulation, in combination with Polivy® (polatuzumab vedotin)",
    filed_indication="Relapsed or refractory large B-cell lymphoma (LBCL), with Polivy",
    indication_quote="in combination with Polivy® (polatuzumab vedotin) for the treatment of adult patients with relapsed or refractory large B-cell lymphoma (LBCL)"),
 "pdufa_blte_2027-02-12": dict(app_type="NDA",
    app_type_quote="the review period for the New Drug Application (NDA) for tinlarebant for the treatment of Stargardt disease type 1 (STGD1)",
    filed_indication="Stargardt disease type 1 (STGD1)",
    indication_quote="for tinlarebant for the treatment of Stargardt disease type 1 (STGD1)"),
 "pdufa_arqt_2027-02-23": dict(app_type="sNDA",
    app_type_quote="the FDA acceptance of our sNDA for ZORYVE cream 0.05% for infants with atopic dermatitis",
    filed_indication="Atopic dermatitis in infants",
    indication_quote="our sNDA for ZORYVE cream 0.05% for infants with atopic dermatitis"),
 "pdufa_cgem_2027-02-27": dict(app_type="NDA",
    app_type_quote="FDA accepted an NDA for zipalertinib for the treatment of patients with locally advanced or metastatic EGFR ex20ins NSCLC whose disease has progressed on or after platinum-based chemotherapy",
    filed_indication="Locally advanced or metastatic EGFR exon 20 insertion NSCLC after platinum-based chemotherapy",
    indication_quote="for the treatment of patients with locally advanced or metastatic EGFR ex20ins NSCLC whose disease has progressed on or after platinum-based chemotherapy"),
 "pdufa_apmd_2027-02-28": dict(app_type="NDA",
    app_type_quote="Announced the FDA accepted for review the New Drug Application (“NDA”) for AD109 (proposed proprietary name Oxnimbi)",
    filed_indication="Obstructive sleep apnea (OSA) in adults",
    indication_quote="for the treatment of adults with obstructive sleep apnea (“OSA”)"),
 "pdufa_bmrn_2027-02-28": dict(
    filed_indication="Achondroplasia in children, full approval",
    indication_quote="BioMarin’s application for full approval of VOXZOGO in children with achondroplasia is under review by the FDA"),
 "pdufa_pvla_2027-02-28": dict(app_type="NDA",
    app_type_quote="the Company’s New Drug Application (NDA) for QTORIN™ 3.9% rapamycin anhydrous gel (QTORIN™ rapamycin)",
    filed_indication="Microcystic lymphatic malformations",
    indication_quote="for the treatment of microcystic lymphatic malformations (microcystic LMs)"),
 "pdufa_exel_2026-12-03": dict(app_type="NDA",
    app_type_quote="FDA is actively reviewing Exelixis’ NDA for zanzalintinib, in combination with atezolizumab",
    filed_indication="Previously treated metastatic colorectal cancer, with atezolizumab",
    indication_quote="for the treatment of patients with metastatic CRC who have been previously treated with fluoropyrimidine-, oxaliplatin- and irinotecan-based chemotherapy"),
 "pdufa_ntla_2027-03-10": dict(app_type="BLA",
    app_type_quote="has accepted the Biologics License Application (BLA) for lonvo-z",
    filed_indication="Hereditary angioedema (HAE)",
    indication_quote="Biologics License Application with Priority Review for Lonvoguran Ziclumeran (Lonvo-z) for Hereditary Angioedema (HAE)"),
 "pdufa_bmy_2027-03-11": dict(app_type="sBLA",
    app_type_quote="accepted the supplemental Biologics License Application for Reblozyl with concomitant janus kinase inhibitor therapy",
    filed_indication="Myelofibrosis-associated anemia in adults receiving transfusions, with a JAK inhibitor",
    indication_quote="in adult patients with myelofibrosis-associated anemia receiving red blood cell transfusions"),
 "pdufa_aqst_2027-03-16": dict(app_type="NDA",
    app_type_quote="its resubmission of the New Drug Application (NDA) for Anaphylm™ (dibutepinephrine) sublingual film",
    filed_indication="Type I allergic reactions, including anaphylaxis",
    indication_quote="for the treatment of Type I allergic reactions, including anaphylaxis"),
 "pdufa_mrk_2027-03-22": dict(app_type="sBLA",
    app_type_quote="FDA accepted a supplemental BLA (sBLA) for ENFLONSIA to expand its indication",
    filed_indication="Prevention of RSV lower respiratory tract disease in children under 2 at increased risk, second RSV season",
    indication_quote="to include prevention of respiratory syncytial virus (RSV) lower respiratory tract disease (LRTD) in children under 2 years of age at increased risk for severe RSV disease through their second RSV season"),
 "pdufa_eton_2027-03-29": dict(app_type="NDA",
    app_type_quote="a Type 9 New Drug Application (NDA) is under review with the U.S. FDA to add ages 6 to 11 to the product’s label",
    filed_indication="Seizure clusters in patients with epilepsy, adding ages 6 to 11",
    indication_quote="seizure clusters, acute repetitive seizures) that are distinct from a patient’s usual seizure pattern in patients with epilepsy ... a Type 9 New Drug Application (NDA) is under review with the U.S. FDA to add ages 6 to 11 to the product’s label"),
 "pdufa_hrmy_2027-04-01": dict(app_type="NDA",
    app_type_quote="Pitolisant GR NDA Accepted in July"),
 "pdufa_inbx_2027-04-14": dict(app_type="BLA",
    app_type_quote="has accepted for filing its Biologics License Application (the “BLA”) seeking approval of ozekibart (INBRX-109)",
    filed_indication="Unresectable or metastatic conventional chondrosarcoma",
    indication_quote="for the treatment of patients with unresectable or metastatic conventional chondrosarcoma"),
 "pdufa_jazz_2027-04-16": dict(app_type="NDA",
    app_type_quote="The PDUFA target action date for our New Drug Application (NDA) for the oral cannabidiol capsule formulation is April 16, 2027"),
 "pdufa_mrk_2027-04-22": dict(app_type="sNDA",
    app_type_quote="FDA accepted a supplemental New Drug Application (sNDA) for IDVYNSO for the treatment of certain adults with HIV-1 infection who had not previously received antiretroviral treatment",
    filed_indication="HIV-1 in certain treatment-naive adults; also 96-week data label update in certain virologically suppressed adults",
    indication_quote="for the treatment of certain adults with HIV-1 infection who had not previously received antiretroviral treatment ... FDA also accepted an sNDA to include 96-week data for IDVYNSO in certain virologically suppressed adults"),
 "pdufa_phvs_2027-04-23": dict(app_type="NDA",
    app_type_quote="the outcome of our NDA and MAA for the on-demand treatment of acute attacks of HAE",
    filed_indication="On-demand treatment of acute attacks of hereditary angioedema (HAE)",
    indication_quote="the outcome of our NDA and MAA for the on-demand treatment of acute attacks of HAE"),
 "pdufa_imnm_2027-04-28": dict(app_type="NDA",
    app_type_quote="In July 2026, the U.S. FDA accepted Immunome’s NDA for varegacestat for the treatment of adults with desmoid tumors",
    filed_indication="Desmoid tumors in adults",
    indication_quote="In July 2026, the U.S. FDA accepted Immunome’s NDA for varegacestat for the treatment of adults with desmoid tumors"),
 "pdufa_axsm_2027-05-01": dict(app_type="NDA",
    app_type_quote="Axsome’s NDA for AXS-12 for the treatment of cataplexy in narcolepsy is currently under review by the FDA",
    filed_indication="Cataplexy in narcolepsy",
    indication_quote="Axsome’s NDA for AXS-12 for the treatment of cataplexy in narcolepsy is currently under review by the FDA"),
 "pdufa_qure_2027-05-01": dict(app_type="BLA",
    app_type_quote="has accepted for review the Biologics License Application (BLA) for ifezuntirgene inilparvovec",
    filed_indication="Huntington's disease, accelerated approval",
    indication_quote="an investigational gene therapy for the treatment of Huntington’s disease submitted under the Accelerated Approval pathway"),
 "pdufa_bbio_2027-05-08": dict(app_type="NDA",
    app_type_quote="the FDA has accepted for filing its New Drug Application (NDA) for encaleret",
    filed_indication="Autosomal dominant hypocalcemia type 1 (ADH1)",
    indication_quote="for encaleret for the treatment of individuals living with autosomal dominant hypocalcemia type 1 (ADH1)"),
 "pdufa_bmy_2027-05-13": dict(app_type="NDA",
    app_type_quote="The FDA accepted a New Drug Application for mezigdomide in combination with carfilzomib and dexamethasone (MeziKd)",
    filed_indication="Relapsed or refractory multiple myeloma, with carfilzomib and dexamethasone",
    indication_quote="mezigdomide in combination with carfilzomib and dexamethasone (MeziKd) in patients with relapsed or refractory multiple myeloma (RRMM)"),
 "pdufa_zbio_2027-05-27": dict(app_type="BLA",
    app_type_quote="accepted the Company’s Biologics License Application (BLA) for obexelimab",
    filed_indication="Immunoglobulin G4-related disease (IgG4-RD)",
    indication_quote="for obexelimab for the treatment of Immunoglobulin G4-Related Disease (IgG4-RD)"),
 "pdufa_bmrn_2027-05-30": dict(app_type="sNDA",
    app_type_quote="its supplemental NDA to expand the use of VOXZOGO for the treatment of HCH",
    filed_indication="Hypochondroplasia (HCH)",
    indication_quote="VOXZOGO ® for the Treatment of Hypochondroplasia (HCH)"),
 "pdufa_urgn_2027-06-14": dict(app_type="NDA",
    app_type_quote="acceptance of the UGN-103 New Drug Application (NDA) in low-grade intermediate-risk non-muscle invasive bladder cancer (LG-IR-NMIBC)",
    filed_indication="Low-grade intermediate-risk non-muscle invasive bladder cancer (LG-IR-NMIBC)",
    indication_quote="acceptance of the UGN-103 New Drug Application (NDA) in low-grade intermediate-risk non-muscle invasive bladder cancer (LG-IR-NMIBC)"),
 "pdufa_mrk_2027-06-15": dict(app_type="BLA",
    app_type_quote="FDA accepted a Biologics License Application (BLA) seeking approval of sac-TMT",
    filed_indication="Endometrial cancer after platinum chemotherapy and a PD-1/PD-L1 inhibitor",
    indication_quote="for the treatment of adult patients with endometrial cancer who have previously received platinum containing chemotherapy and a programmed death receptor 1 or programmed death ligand 1 inhibitor"),
 "pdufa_cogt_2027-06-29": dict(app_type="NDA",
    app_type_quote="acceptance of the New Drug Application (NDA) for bezuclastinib in Advanced Systemic Mastocytosis (AdvSM)",
    filed_indication="Advanced systemic mastocytosis (AdvSM)",
    indication_quote="acceptance of the New Drug Application (NDA) for bezuclastinib in Advanced Systemic Mastocytosis (AdvSM)"),
 "pdufa_kpti_2027-06-28": dict(app_type="sNDA",
    app_type_quote="its supplemental new drug application for selinexor in combination with ruxolitinib for the treatment of myelofibrosis",
    filed_indication="Myelofibrosis, with ruxolitinib",
    indication_quote="its supplemental new drug application for selinexor in combination with ruxolitinib for the treatment of myelofibrosis",
    evidence_source_url="https://www.sec.gov/Archives/edgar/data/1503802/000119312526395517/d141487d8k.htm"),
 "pdufa_gild_2027-02-02": dict(app_type="sNDA",
    app_type_quote="accepted a supplemental New Drug Application submission for Yeztugo® (lenacapavir) 300-mg tablets as a potential once-weekly oral formulation for HIV pre-exposure prophylaxis",
    filed_indication="HIV pre-exposure prophylaxis (PrEP), once-weekly oral tablets",
    indication_quote="300-mg tablets as a potential once-weekly oral formulation for HIV pre-exposure prophylaxis",
    evidence_source_url="https://www.sec.gov/Archives/edgar/data/882095/000088209526000028/exhibit991earningspressrel.htm"),
 "pdufa_hnsbf_2026-12-19": dict(app_type="BLA",
    app_type_quote="the previously accepted Biologics License Application (BLA) for imlifidase",
    filed_indication="Kidney transplantation in highly sensitized patients",
    indication_quote="for highly sensitized patients in the U.S. awaiting kidney transplantation"),
}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    head, tail = src[:src.index("[")], src[src.rindex("]") + 1:]
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    seen = set()
    for r in rows:
        ev = E.get(r.get("id"))
        if not ev:
            continue
        seen.add(r["id"])
        d = r.setdefault("_d", {})
        for k, v in ev.items():
            d[k] = v
        d["verified_at"] = VERIFIED
    missing = sorted(set(E) - seen)
    if missing:
        raise SystemExit("rows not in dataset: %s" % missing)
    io.open(DATASET, "w", encoding="utf-8", newline="\n").write(
        head + json.dumps(rows, indent=1, ensure_ascii=False) + tail)
    print("evidence added to %d rows" % len(seen))


if __name__ == "__main__":
    main()
