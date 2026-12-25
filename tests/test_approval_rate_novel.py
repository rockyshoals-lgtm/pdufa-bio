# -*- coding: utf-8 -*-
"""CI guard: /fda-approval-rate gives the FDA's novel-approval count for the current year exactly as FDA_NOVEL in
build_fda_approvals_months.py holds it, in its opening and its year row (2026-12-25; see sync_approval_rate_novel.py).

    python tests/test_approval_rate_novel.py        fix: python sync_approval_rate_novel.py
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sync_approval_rate_novel as S  # noqa: E402


def main():
    doc = io.open(S.PAGE, encoding="utf-8").read()
    yr, f, lede, row = S.texts()
    bad = []
    if S.LB + lede + S.LE not in doc:
        bad.append(f"the opening does not give FDA_NOVEL's {yr} count ({f['n']} through {f['through']}, read {f['read']})")
    if S.RB + row + S.RE_ not in doc:
        bad.append(f"the {yr} row does not read {row!r}")
    if bad:
        print("FAIL: /fda-approval-rate: " + "; ".join(bad) + ". fix: python sync_approval_rate_novel.py")
        sys.exit(1)
    print(f"OK -- /fda-approval-rate gives {row}, as FDA_NOVEL holds it (read {f['read']})")


if __name__ == "__main__":
    main()
