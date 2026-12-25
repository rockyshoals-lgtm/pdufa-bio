# -*- coding: utf-8 -*-
"""test_no_retracted_claims.py -- a retraction has to hold everywhere, including in the JSON-LD.

We retracted /fda-decision/SLS-2025-02-20 (an FDA Complete Response Letter for a company that has
never submitted a marketing application). Removing it took four passes, because the claim was
duplicated into surfaces the earlier fixes did not touch:

    1. the decision page itself            (removed)
    2. /decisions archive rows             (removed)
    3. /ticker/SLS visible HTML            (rewritten)
    4. /decisions/crl and /decisions/approvals listing pages   <- missed twice; live and indexable
    5. /ticker/SLS JSON-LD ItemList        <- missed three times; the version machines read

That last one is the lesson: the human-readable page can be correct while the structured data still
asserts the thing. This guard checks every surface at once.

It also enforces the general rule: no page may link a /fda-decision/ URL that has no page, in HTML
or in JSON-LD. That is what a retracted or fabricated decision looks like from the outside.

    python tests/test_no_retracted_claims.py
"""
import glob, json, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, "pdufa_site_src")

# Claims we have retracted and must never republish. Ticker -> why.
RETRACTED = {
    "SLS-2025-02-20": "SELLAS has never submitted a marketing application, so no CRL is possible",
}
# 2026-11-18: pages "verified" from an SEC filing that records no FDA action, or a second page for one FDA
# action (apply_1118_retire_decisions.py, where each reason and source is listed).
try:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from apply_1118_retire_decisions import RETIRE as _R1118
    RETRACTED.update({s: v[1] for s, v in _R1118.items()})  # v[1]: three SNY/REGN tuples carry a 4th field (2026-11-27)
except Exception:  # noqa: BLE001
    pass
# 2026-10-15 retirements (apply_1015_anktiva_and_corrections.py) that recorded no FDA action. Three /ticker hubs that
# no builder rewrites still listed one as an approval until apply_1118d_stale_hub_rows.py.
try:
    from apply_1118d_stale_hub_rows import RETIRED_1015 as _R1015
    RETRACTED.update(_R1015)
except Exception:  # noqa: BLE001
    pass
# 2026-11-18: UCB's Kygevvi approval, recorded as an Agios one (apply_1118c_kygevvi.py).
try:
    from apply_1118c_kygevvi import RETIRE as _R1118C
    RETRACTED.update({s: v[1] for s, v in _R1118C.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-11-25: 15 pages titled and listed as a CRL whose own record said it was not one (apply_1125_currency.py).
try:
    from apply_1125_currency import RETIRE as _R1125
    RETRACTED.update({s: v[1] for s, v in _R1125.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-12-25: Calquence + venetoclax filed under Roche; the applicants are AstraZeneca and AbbVie (apply_1225i_misfiled_calquence.py).
try:
    from apply_1225i_misfiled_calquence import RETIRE as _R1225I
    RETRACTED.update({s: v[1] for s, v in _R1225I.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-11-26: six pages filed under a company that is not the applicant (apply_1126b_misfiled_decisions.py).
try:
    from apply_1126b_misfiled_decisions import RETIRE as _R1126B
    RETRACTED.update({s: v[1] for s, v in _R1126B.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-11-26: 69 held pages that were never FDA decisions, and 7 more filed under the wrong company (apply_1126c_held_pages.py).
try:
    from apply_1126c_held_pages import RETIRE as _R1126C
    RETRACTED.update({s: v[1] for s, v in _R1126C.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-12-22: second pages for the Bysanti and YUVIWEL approvals, dated to their goal days (apply_1222d_retire_duplicates.py).
try:
    from apply_1222d_retire_duplicates import RETIRE as _R1222D
    RETRACTED.update({s: v[1] for s, v in _R1222D.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-12-25: Monjuvi's June 18, 2025 approval filed under Novartis; the FDA letter's applicant is Incyte (apply_1225o_handcheck_fixes.py).
try:
    from apply_1225o_handcheck_fixes import RETIRE as _R1225O
    RETRACTED.update({s: v[1] for s, v in _R1225O.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-11-26: eight held pages that were not FDA decisions, and one re-keyed to its first US trading day (apply_1126d_held_real.py).
try:
    from apply_1126d_held_real import RETIRE as _R1126D
    RETRACTED.update({s: v[1] for s, v in _R1126D.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-11-27: the Zynyz NSCLC CRL dated April 8, 2026 with no source; Incyte's 8-K dates it February 27 (apply_1127c_zynyz_crl.py).
try:
    from apply_1127c_zynyz_crl import RETIRE as _R1127C
    RETRACTED.update({s: v[1] for s, v in _R1127C.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-12-01: Keytruda ovarian approval dated to its Feb 20 goal date; FDA approved Feb 10 (apply_1201_keytruda_ovarian.py).
try:
    from apply_1201_keytruda_ovarian import RETIRE as _R1201
    RETRACTED.update({s: v[1] for s, v in _R1201.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-12-23: the EYLEA HD extended-dosing CRL, dated to its April 20, 2025 target date; FDA letter April 17, announced
# April 18 (Good Friday), re-keyed to April 21 (apply_1223e_eylea_hd_day.py).
try:
    from apply_1223e_eylea_hd_day import RETIRE as _R1223E
    RETRACTED.update({s: v[1] for s, v in _R1223E.items()})
except Exception:  # noqa: BLE001
    pass
# 2026-12-24: the Pfizer copy of the Lisraya (brepocitinib) approval; the applicant is Priovant (apply_1224za_brepocitinib_sponsor.py).
try:
    from apply_1224za_brepocitinib_sponsor import RETIRE as _R1224ZA
    RETRACTED.update({s: v[1] for s, v in _R1224ZA.items()})
except Exception:  # noqa: BLE001
    pass
# Pages allowed to mention a retracted slug, because their job is to document the retraction.
ALLOWED = {"corrections/index.html", "changelog/index.html"}
DEC_LINK = re.compile(r"/fda-decision/([A-Z]+-\d{4}-\d{2}-\d{2})")


def main():
    on_disk = {os.path.basename(os.path.dirname(p))
               for p in glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))}
    redirected = set()
    v = os.path.join(SITE, "vercel.json")
    if os.path.exists(v):
        try:
            for r in json.load(open(v, encoding="utf-8")).get("redirects", []):
                m = DEC_LINK.search(r.get("source", ""))
                if m:
                    redirected.add(m.group(1))
        except Exception:
            pass

    bad_retracted, dangling = [], []
    pages = [p for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)
             if "_bak" not in p and "_xbak" not in p]
    for p in pages:
        rel = os.path.relpath(p, SITE).replace("\\", "/")
        if rel in ALLOWED:
            continue
        html = open(p, encoding="utf-8", errors="replace").read()
        for slug in DEC_LINK.findall(html):
            if slug in RETRACTED:
                bad_retracted.append((rel, slug))
            elif slug not in on_disk and slug not in redirected:
                dangling.append((rel, slug))

    print(f"checked {len(pages):,} pages, {len(on_disk):,} decision pages on disk")
    ok = True

    # Duplicate page files. A Windows file operation left "index (1).html" beside the real
    # index.html in five decision directories, and a rebase committed all five. Each is a stale
    # near-copy of a live page, served at its own URL, which is duplicate content pointing at
    # superseded data on exactly the pages whose job is being right. They are invisible in normal
    # review because every listing and the sitemap only ever look at index.html.
    dupes = [os.path.relpath(p, SITE).replace("\\", "/")
             for p in glob.glob(os.path.join(SITE, "**", "*(*)*"), recursive=True)
             if os.path.isfile(p) and p.lower().endswith((".html", ".htm"))]
    if dupes:
        ok = False
        print(f"\nFAIL: {len(dupes)} duplicate page file(s) that would be served as their own URL:")
        for d in dupes[:10]:
            print(f"   {d}")
        print("   Delete them. The real page is index.html in the same directory.")
    else:
        print("  PASS: no duplicate 'index (N).html' page files")
    if bad_retracted:
        ok = False
        print(f"\nFAIL: {len(bad_retracted)} reference(s) to a RETRACTED decision:")
        for rel, slug in bad_retracted[:12]:
            print(f"   {rel}  ->  {slug}")
            print(f"      retracted because: {RETRACTED[slug]}")
        print("   These must be removed from HTML *and* JSON-LD. A correct visible page with the "
              "claim still in its structured data is still publishing the claim.")
    else:
        print("  PASS: no page republishes a retracted decision")

    if dangling:
        ok = False
        print(f"\nFAIL: {len(dangling)} link(s) to a decision page that does not exist and is not "
              f"redirected:")
        for rel, slug in dangling[:12]:
            print(f"   {rel}  ->  /fda-decision/{slug}")
    else:
        print("  PASS: every published decision link resolves or redirects")

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
