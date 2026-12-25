"""Guard (2026-12-25): watch_crl_letters.py matches an FDA letter to a decision dated from a company release by
applicant or application number within its window, and ignores other companies and letters outside the window."""
import datetime as dt
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    import watch_crl_letters as W
    r = {"id": "pdufa_x", "type": "PDUFA", "st": "Decided", "oc": "CRL", "d": "2026-12-12",
         "company": "Vanda Pharmaceuticals Inc.", "_d": {"decision_date_unsourced": True, "app_type_quote": "BLA 761999"}}
    day = dt.date(2026, 12, 12)
    L = [{"letter_date": "2026-12-10", "company_name_as_printed": "Vanda Pharmaceuticals Inc.", "application_numbers": "BLA 761111"},
         {"letter_date": "2026-12-11", "company_name_as_printed": "Other Bio", "application_numbers": "BLA 761999"},
         {"letter_date": "2026-12-11", "company_name_as_printed": "Other Pharmaceuticals Inc.", "application_numbers": "NDA 200000"},
         {"letter_date": "2026-10-01", "company_name_as_printed": "Vanda Pharmaceuticals Inc.", "application_numbers": "NDA 1"}]
    got = [(m[0]["letter_date"], m[1]) for m in W.matches(r, day, L)]
    want = [("2026-12-10", "applicant name"), ("2026-12-11", "application number")]
    assert len(W.watch_list([r], dt.date(2026, 12, 25), 180)) == 1
    if got != want:
        print("FAIL --", got); sys.exit(1)
    print("OK -- CRL letter watch matches by applicant or application number inside its window only.")


if __name__ == "__main__":
    main()
