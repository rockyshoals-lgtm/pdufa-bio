# -*- coding: utf-8 -*-
"""apply_1231d_quotes.py -- evidence quotes the server re-read could not find word for word (issue #135, Dec 31, 2026).

pdufa_evidence.py --verify (server rebuild, Eastern day Dec 30, 2026) listed 8 stored application-type or indication
quotes as NOT found on their evidence pages. Each page was re-read on Dec 30-31, 2026 (WebFetch). No application type or
indication changed; every new quote is the page's own words. So no /corrections entry (re-quotes of the same facts).

Cause found for most: the checker's fetch turns every HTML tag into a space, so a trademark sign in a <sup> or <strong>
tag reads as "Yeztugo ® (" while the quote says "Yeztugo® (". The new quotes stop before the sign or avoid it.

  * pdufa_gild_2027-02-02 (Gilead release, June 15, 2026, gilead.com, same page):
      app_type_quote   -> "accepted its supplemental New Drug Application (sNDA)"
      indication_quote -> "300-mg tablet as a potential once-weekly (QW) oral formulation for the prevention of HIV as
                           pre-exposure prophylaxis (PrEP)"  (keeps the once-weekly tablet the row names)
      was: "... (sNDA) for Yeztugo® (lenacapavir) 300-mg tablet"; the page's ® sits in a markup tag.
  * pdufa_celc_2027-06-25 (Celcuity release, Nov 9, 2026, globenewswire, same page):
      app_type_quote -> "has accepted for review its supplemental New Drug Application (\u201csNDA\u201d)"
      was: straight quote marks; the page uses curly ones (U+201C/U+201D), which norm() does not fold.
  * pdufa_otsky_2027-04-06 (Otsuka release, otsuka-us.com, same page):
      indication_quote -> "in adults with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression"
      was: "of VOYXACT® (sibeprenlimab-szsi) in adults ..."; the ® sits in a markup tag.
  * pdufa_mrk_2027-06-28 (Merck release, merck.com, same page):
      indication_quote -> "for the adjuvant treatment of patients with completely resected stage IIB-IV melanoma in
                           combination with KEYTRUDA"
      was: "... with KEYTRUDA (pembrolizumab), Merck's anti-PD-1 therapy"; the page reads "KEYTRUDA® (pembrolizumab)".
  * pdufa_crmd_2027-03-31_rezzayo (CorMedix 8-K exhibit 99.1, sec.gov, same page):
      app_type_quote -> "has accepted for filing the supplemental New Drug Application (sNDA) seeking approval of REZZAYO"
      was: "... of REZZAYO (rezafungin for injection) for the prophylaxis of invasive fungal disease"; the page reads
      "REZZAYO® (rezafungin for injection)" (the stored quote had dropped the ®).
  * pdufa_camrf_cam2029_resub (Camurus release, Dec 23, 2026): both quotes unchanged; they are on the release, but the
      HTML page builds its body in the browser, so a plain fetch gets no release text. evidence_source_url -> the same
      release's PDF on camurus.com: https://www.camurus.com/files/Main/13456/4440449/press-release.pdf
      (headline "Camurus resubmits NDA to the FDA for CAM2029 in acromegaly in the US"; "the company on 22 December 2026
      resubmitted the new drug application (NDA) for CAM2029").
  * pdufa_aqst_2027-03-23: unchanged. "NDA 212641" is on its own cited page (_d.app_type_source_url, the FDA's Aug 30,
      2022 tentative approval letter), which the checker does not read; it reads only evidence_source_url/source_url.

Each changed row: _d.verified_at -> 2026-12-30 (the Eastern day the pages were read, Dec 30 ~11 PM ET). Idempotent. Facts only, not investment advice.
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
DAY = "2026-12-30"

CHANGES = {
    "pdufa_gild_2027-02-02": {
        "app_type_quote": "accepted its supplemental New Drug Application (sNDA)",
        "indication_quote": "300-mg tablet as a potential once-weekly (QW) oral formulation for the prevention of HIV "
                            "as pre-exposure prophylaxis (PrEP)",
    },
    "pdufa_celc_2027-06-25": {
        "app_type_quote": "has accepted for review its supplemental New Drug Application (\u201csNDA\u201d)",
    },
    "pdufa_otsky_2027-04-06": {
        "indication_quote": "in adults with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression",
    },
    "pdufa_mrk_2027-06-28": {
        "indication_quote": "for the adjuvant treatment of patients with completely resected stage IIB-IV melanoma in "
                            "combination with KEYTRUDA",
    },
    "pdufa_crmd_2027-03-31_rezzayo": {
        "app_type_quote": "has accepted for filing the supplemental New Drug Application (sNDA) seeking approval of "
                          "REZZAYO",
    },
    "pdufa_camrf_cam2029_resub": {
        "evidence_source_url": "https://www.camurus.com/files/Main/13456/4440449/press-release.pdf",
    },
}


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
            if d.get(k) != v:
                d[k] = v
                touched = True
                n += 1
        if touched and d.get("verified_at") != DAY:
            d["verified_at"] = DAY
            n += 1
    if n:
        io.open(DATASET, "w", encoding="utf-8", newline="").write(src[:a] + json.dumps(rows, indent=1) + src[b:])
    print(f"{n} field change(s)")


if __name__ == "__main__":
    main()
