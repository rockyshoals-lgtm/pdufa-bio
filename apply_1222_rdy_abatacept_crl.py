# -*- coding: utf-8 -*-
"""apply_1222_rdy_abatacept_crl.py -- Dr. Reddy's abatacept biosimilar (DRL_AB) Complete Response Letter.

OMW 2026-12-21 (Eastern): checking a pasted outside audit, which dated this CRL Dec 21. The company's own disclosure
(SEBI Regulation 30, filed with the SEC as 6-K Exhibit 99.1) is dated December 19, 2026 and says the FDA issued the
CRL by letter dated December 18, 2026, to the BLA for proposed abatacept biosimilar DRL_AB (intravenous infusion).
No reason is given in the disclosure. Not a tracked PDUFA row, so it goes in the company-announced CRL record.
Read by hand and re-read. Idempotent. Facts only.

    python apply_1222_rdy_abatacept_crl.py [--dry-run]
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "crl_company_announced.json")
REC = {
    "id": "2026-12-19-dr-reddy-s-laboratories-drl-ab",
    "announce_date": "2026-12-19",
    "crl_date": "2026-12-18",
    "company": "Dr. Reddy's Laboratories",
    "ticker": "RDY",
    "drug": "DRL_AB (proposed abatacept biosimilar, intravenous infusion)",
    "application": "biosimilar BLA",
    "app_number": "",
    "indication": "",
    "source_url": "https://www.sec.gov/Archives/edgar/data/1135951/000157587226000841/rdy0972_ex99-1.htm",
    "source_label": "Dr. Reddy's Laboratories stock-exchange disclosure (SEC 6-K Exhibit 99.1), December 19, 2026",
    "headline": "Ref: Disclosure under Regulation 30 of the SEBI (Listing Obligations and Disclosure Requirements) Regulations, 2015",
    "quote": "has issued a Complete Response Letter (CRL) to our Biologics License Application (BLA)",
    "company_short": "Dr. Reddy's Laboratories",
    "drug_short": "DRL_AB (abatacept biosimilar)",
    "indication_short": "",
    "source_kind": "stock-exchange disclosure",
    "sec_filing": True,
    "letters": 1,
}
DRY = "--dry-run" in sys.argv
d = json.load(io.open(PATH, encoding="utf-8"))
recs = d["records"]
old = next((r for r in recs if r["id"] == REC["id"]), None)
if old == REC:
    print("already present"); sys.exit(0)
if old:
    recs[recs.index(old)] = REC
else:
    recs.insert(0, REC)
if not DRY:
    io.open(PATH, "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
print(f"{REC['id']}: {'updated' if old else 'added'}{' [dry run]' if DRY else ''}")
