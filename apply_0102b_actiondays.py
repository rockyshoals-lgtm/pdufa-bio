# -*- coding: utf-8 -*-
"""apply_0102b_actiondays.py -- one _corrections.json entry for /fda-decisions-today's decision dates (idempotent).

Change (code in build_today_page.py, same commit): /fda-decisions-today listed each recent decision under the row's dcd,
the page key, which is often the sponsor's announcement day, with no "announced" label, whenever the FDA's own action
day was on record (_d.fda_action_date). The tiles now show the FDA's day, with the announcement day in brackets where it
differs, and the page counts "today" and "this week" by the FDA's day. Rows dated only by the announcement keep
"announced <day>".

Examples, each read from the FDA record the row cites (fda_action_source_url), read 2027-01-01 (Eastern):
  - PRAX relutrigine (NDA 221226) CRL: tile read December 15, 2026 (Praxis's release). FDA letter
    CRL_NDA221226_20261214, signed "12/14/2026 01:34:30 PM":
    https://download.open.fda.gov/crl/CRL_NDA221226_20261214.pdf
  - TAK Entyvio (BLA 125476/S-067, BLA 761133/S-015) approval: tile read December 21, 2026 (Takeda's release). FDA
    letter signed "12/18/2026 04:01:55 PM":
    https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125476Orig1s067;761133Orig1s015ltr.pdf
  - NVS Khondaya (ianalumab-bdux) approval: tile read December 15, 2026 (Novartis Form 6-K). FDA Novel Drug Approvals
    for 2026, row "59." "Khondaya" "ianalumab-bdux" "12/14/2026":
    https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CORR = os.path.join(HERE, "_corrections.json")

ENTRIES = [{
    "date": "2027-01-01",
    "page": "/fda-decisions-today",
    "was": ("/fda-decisions-today dated each recent FDA decision by the day the company announced it, with no "
            "\"announced\" label, where the FDA's own record gives an earlier action day. It listed the Praxis "
            "relutrigine Complete Response Letter (PRAX) under December 15, 2026, the Takeda Entyvio approval (TAK) "
            "under December 21, 2026 and the Novartis Khondaya approval (NVS) under December 15, 2026."),
    "now": ("Each decision is listed under the FDA's own action day, with the company's announcement day in brackets "
            "where it differs: PRAX December 14, 2026 (announced December 15), TAK December 18, 2026 (announced "
            "December 21), NVS December 14, 2026 (announced December 15). \"Decided today\" and \"this week\" count by "
            "the FDA's day. A decision dated only by the company's announcement still reads \"announced\"."),
    "source": ("FDA Complete Response Letter for NDA 221226, signed 12/14/2026: "
               "https://download.open.fda.gov/crl/CRL_NDA221226_20261214.pdf ; FDA approval letter for BLA 125476/S-067 "
               "and BLA 761133/S-015, signed 12/18/2026: "
               "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/125476Orig1s067;761133Orig1s015ltr.pdf ; "
               "FDA Novel Drug Approvals for 2026, no. 59, Khondaya, 12/14/2026: "
               "https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-2026"),
}]


def main():
    raw = io.open(CORR, encoding="utf-8").read()
    d = json.loads(raw)
    have = {(e.get("date"), e.get("page"), e.get("was")) for e in d["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"], e["was"]) not in have]
    if add:
        d["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False)
                                                   + ("\n" if raw.endswith("\n") else ""))
    print(f"apply_0102b_actiondays: {len(add)} _corrections.json entr{'y' if len(add) == 1 else 'ies'} added")


if __name__ == "__main__":
    main()
