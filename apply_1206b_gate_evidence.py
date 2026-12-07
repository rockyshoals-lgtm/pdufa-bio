# -*- coding: utf-8 -*-
"""One-off (2026-12-06, second pass): source the last 7 open PDUFA rows the publish gate excused until Jan 5.

Same fields as apply_1206_gate_evidence.py. Every quote below was read on 2026-12-06 (Eastern) from
the page named in evidence_source_url (or the row's own source_url when none is set):

  BioMarin VOXZOGO  - BioMarin release on PR Newswire, July 13, 2026 (sNDA accepted)
  Novo CagriSema    - Novo Nordisk release, Dec 18, 2025, novonordisk.com (US NDA submitted)
  Novo Mim8         - Novo Nordisk release on PR Newswire, Sept 29, 2025 (US BLA submitted)
  Camurus CAM2029   - Camurus release, July 17, 2026, camurus.com (row's own source_url)
  Harmony Pitolisant GR - Harmony 8-K EX-99.1, Aug 4, 2026 (row's own source_url)
  Jazz cannabidiol capsule - Jazz 8-K EX-99.1, Nov 2, 2026 (row's own source_url)
  Verastem blister pack - Verastem 8-K EX-99.1 deck, Nov 5, 2026 (row's own source_url)

Harmony, Jazz and Verastem file new formulations or packs of approved drugs. None of the three
sources states the indication the NDA seeks, so each label says what the sponsor does say and that the
indication is not stated (red team, 2026-12-06). Labels avoid the word "approved", which the
calendar reads as a decided row.

    python apply_1206b_gate_evidence.py
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
VERIFIED = "2026-12-06"

BMRN_PR = ("https://www.prnewswire.com/news-releases/us-food-and-drug-administration-accepts-biomarins-supplemental-"
           "new-drug-application-for-full-approval-of-voxzogo-vosoritide-for-children-with-achondroplasia-302823072.html")
MIM8_PR = ("https://www.prnewswire.com/news-releases/novo-nordisk-submits-biologics-license-application-bla-to-fda-for-"
           "mim8-an-investigational-prophylaxis-treatment-for-people-living-with-hemophilia-a-with-or-without-inhibitors-302568838.html")
NVO_CAGRI = "https://www.novonordisk.com/news-and-media/news-and-ir-materials/news-details.html?id=916470"

E = {
 "pdufa_bmrn_2027-02-28": dict(app_type="sNDA",
    app_type_quote="supplemental New Drug Application (sNDA) for VOXZOGO ... (vosoritide) for full approval in children with achondroplasia",
    filed_indication="Achondroplasia in children, full approval",
    indication_quote="supplemental New Drug Application (sNDA) for VOXZOGO ... (vosoritide) for full approval in children with achondroplasia",
    evidence_source_url=BMRN_PR),
 "pdufa_nvo_2026-12-31": dict(app_type="NDA",
    app_type_quote="announced the submission of a New Drug Application (NDA) to the U.S. Food and Drug Administration (FDA) for once-weekly CagriSema",
    filed_indication="Weight reduction and maintenance in adults with obesity, or overweight with a weight-related comorbidity",
    indication_quote="to reduce excess body weight and maintain weight reduction long term in adults with obesity or overweight in the presence of at least one weight-related comorbid condition",
    evidence_source_url=NVO_CAGRI),
 "pdufa_nvo_mim8_2026-09-30": dict(app_type="BLA",
    app_type_quote="has been submitted for review to the US Food and Drug Administration (FDA) through a Biologics License Application (BLA)",
    filed_indication="Hemophilia A prophylaxis in adults and children, with or without inhibitors",
    indication_quote="to prevent or reduce the frequency of bleeding episodes in adult and pediatric patients with hemophilia A",
    evidence_source_url=MIM8_PR),
 "pdufa_camrf_2026-12-18": dict(app_type="NDA",
    app_type_quote="has accepted for review the resubmission of the New Drug Application (NDA) for CAM2029",
    filed_indication="Acromegaly",
    indication_quote="octreotide extended-release injection, for the treatment of patients with acromegaly"),
 "pdufa_hrmy_2027-04-01": dict(
    filed_indication="Gastro-resistant pitolisant tablet designed for patients with narcolepsy (indication sought not stated)",
    indication_quote="Designed with enteric coating meant to reduce the potential for GI side effects in patients with narcolepsy"),
 "pdufa_jazz_2027-04-16": dict(
    filed_indication="Oral cannabidiol capsule for potential use in existing Epidiolex formulations (indication not stated)",
    indication_quote="cannabidiol oral capsule formulation for potential use in existing approved Epidiolex/Epidyolex formulations"),
 "pdufa_vstm_2027-02-07": dict(
    filed_indication="New blister pack of the AVMAPKI FAKZYNJA co-pack, marketed for KRAS-mutated recurrent LGSOC; NDA indication not stated",
    indication_quote="Commercially Launched in the U.S. for KRAS - mutated Recurrent LGSOC"),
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
