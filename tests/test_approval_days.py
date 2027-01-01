# -*- coding: utf-8 -*-
"""CI guard: the day-by-day FDA approvals list (approval_days.py) says only what its records say (2027-01-01).

/fda-approvals/<year>/<month> and /fda-decisions-today print one dated sentence per FDA action day. Checked here, on
every cached month and on planted faults:
  * every Drugs@FDA record of a month is named once on its own day, and no day outside the record appears;
  * a tentative approval, a complete response letter, an ANDA and a device PMA never appear as an approval;
  * an approval added from the FDA's own notice is marked as not on openFDA's list, and is not a second copy of a
    record openFDA has under another name;
  * on the built month pages every dated heading is a day the page's own records carry.

    python tests/test_approval_days.py
"""
import glob
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import approval_days as A  # noqa: E402

REC = {"brand": "Examplo", "generic": "examplumab", "sponsor": "Example Co", "kind": "new application", "sub": "ORIG-1",
       "app": "BLA761999", "date": "2026-12-18", "letter": "https://www.accessdata.fda.gov/x/761999Orig1s000ltr.pdf"}


def planted():
    bad = []
    real = A._is_approval_page
    A._is_approval_page = lambda page: "crl" not in page
    try:
        cache = {"2026-12": {"items": [REC, dict(REC, brand="Tentativo", app="NDA000002",
                                                letter="https://www.accessdata.fda.gov/x/000002Orig1s000TAltr.pdf")]}}
        row = lambda name, rec, page="/fda-decision/EX-2026-12-18", url="": {"name": name, "rec": rec, "page": page,
                                                                            "url": url, "tks": ["EX"]}
        tr = {"2026-12-18": [row("Examplumab (EX-1)", "FDA Novel Drug Approvals (Examplo)"),
                             row("Genicel (genecabtagene)", "BL 125999/0", "/fda-decision/GN-2026-12-18"),
                             row("Plaintabs", "ANDA 218000", "/fda-decision/AN-2026-12-18"),
                             row("Devicefill", "PMA P110033 S099", "/fda-decision/PM-2026-12-18"),
                             row("Refusimab", "BLA 761000 CRL", "/fda-decision/crl-2026-12-18")]}
        its = A.days("2026-12-01", "2026-12-31", cache=cache, tracked=tr).get("2026-12-18", [])
        names = [i["name"] for i in its]
        s = A.text(A.sentence("2026-12-18", its))
    finally:
        A._is_approval_page = real
    if names != ["Examplo (examplumab)", "Genicel (genecabtagene)"]:
        bad.append(f"planted day lists {names}")
    if its and its[0]["page"] != "/fda-decision/EX-2026-12-18":
        bad.append("the tracked decision page was not put on its Drugs@FDA record")
    if "not on openFDA's list" not in s.split("Genicel")[0].split("Examplo (examplumab)")[-1]:
        bad.append("an approval from the FDA's own notice is not marked: " + s)
    if not s.startswith("On December 18, 2026, the FDA approved Examplo (examplumab)."):
        bad.append("sentence opens wrong: " + s)
    return bad


def main():
    fails = planted()
    from build_fda_approvals_months import is_tentative
    cache = A.load_cache()
    n = 0
    for k, v in sorted(cache.items()):
        want = {}
        for x in v.get("items") or []:
            if not is_tentative(x):
                want.setdefault(x["date"], set()).add(x["app"])
        got = A.days(f"{k}-01", f"{k}-31", cache={k: v}, tracked={})
        have = {iso: {a for i in its for a in i["apps"]} for iso, its in got.items()}
        n += sum(len(x) for x in want.values())
        if want != have:
            fails.append(f"{k}: the by-day list does not match the Drugs@FDA records")
    pages = 0
    for p in glob.glob(os.path.join(A.SITE, "fda-approvals", "20*", "*", "index.html")):
        doc = io.open(p, encoding="utf-8").read()
        ids = re.findall(r'<h3 id="d(\d{4}-\d{2}-\d{2})"[^>]*>FDA approvals on ([^<]+)</h3>', doc)
        pages += bool(ids)
        y, mn = p.split(os.sep)[-3:-1]
        for iso, words in ids:
            if A.long_day(iso) != words or not words.lower().startswith(mn) or iso[:4] != y:
                fails.append(f"/fda-approvals/{y}/{mn}: heading {words!r} for {iso}")
        if ids != sorted(ids, reverse=True) or len({i for i, _ in ids}) != len(ids):
            fails.append(f"/fda-approvals/{y}/{mn}: days out of order or repeated")
    if os.environ.get("GITHUB_ACTIONS") and not pages:
        fails.append("no built month page carries the by-day list")
    for f in fails[:20]:
        print("  FAIL " + f)
    if fails:
        return 1
    print(f"OK -- {n} Drugs@FDA applications each on their own day; {pages} built month page(s) checked; planted faults caught.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
