# -*- coding: utf-8 -*-
"""apply_1231c_sweep.py -- OMW Dec 31, 2026 accuracy sweep (idempotent).

Every source below was opened with WebFetch on 2026-12-31 between about 19:55 and 20:30 UTC (2:55 to 3:30 PM ET).
RULE 1: dates are calendar days as the sources print them; checks are stamped with the Eastern day (Dec 31), as
record_date_check.py does. Facts only; not investment advice.

1. readout_sxtp_2027-01-31-babesiosis (60 Degrees Pharmaceuticals, tafenoquine in hospitalized babesiosis): the row
   said results "in January 2027", quoting the company's 8-K exhibit 99.2 of Oct 6, 2026 (and its Dec 21, 2026
   prospectus said the same). The company's newer release of Dec 28, 2026 (GLOBE NEWSWIRE, 08:04 AM ET), read through
   its verbatim BioSpace press-release copy (the GlobeNewswire page refuses automated reads; the release is not filed
   on EDGAR as of today), headline "60 Degrees Pharmaceuticals Announces Plan to Release Hospitalized Babesiosis
   Clinical Trial Results and Request FDA Pre-sNDA Meeting in February 2027", says the company "plans to report
   primary and secondary endpoint results from its randomized clinical trial evaluating tafenoquine for the treatment
   of hospitalized babesiosis patients in February 2027". Row moved to February 2027 (key 2027-02-28, dm 2027-02),
   quote and source replaced, a date_history entry kept; one _corrections.json entry (date 2026-12-31, /ticker/SXTP).
   The row id is unchanged, as with earlier moves.
   https://www.biospace.com/press-releases/60-degrees-pharmaceuticals-announces-plan-to-release-hospitalized-babesiosis-clinical-trial-results-and-request-fda-pre-snda-meeting-in-february-2027

2. pdufa_svra_2026-11-22 (Savara MOLBREEVI, past its goal, no FDA action): Savara's Dec 30, 2026 release (BUSINESS
   WIRE, "Savara Provides U.K. Regulatory Update on the Molgramostim Marketing Authorisation Application") covers only
   the MHRA review ("a decision is now anticipated in the first quarter of 2027"; previously "by the end of the fourth
   quarter of 2026"); it does not mention the FDA, the BLA or a PDUFA date. No Savara SEC filing from Dec 29 to Dec 31,
   2026 (EDGAR full-text search). FDA's Novel Drug Approvals 2026 page (content current as of 12/21/2026) ends at
   No. 61, Lohypto (12/18/2026). Row unchanged; check recorded. The site states no MHRA timing for Savara.

Read, no change (details in r1231c/sweep.md): EDGAR full-text search for filings dated Dec 31, 2026 (8-K and 6-K):
"PDUFA" 0 hits; "FDA" 1 (Elicio deck); "clinical" 9; "topline" OR "top-line" OR "Phase 3" OR "Phase 2" 3; and name
searches for every sponsor with a year-end readout row or a PDUFA goal date to Feb 28, 2027: none filed. Filings read:
Clinuvel 6-K (two Appendix 3Y director-interest notices; no CUV105 timing), Journey Medical 8-K (Maruho license),
Elicio 8-K (January 2027 deck; its only open row is resolved). FDA press announcements end Dec 18, 2026; Genentech's
press releases end Dec 15, 2026 (no MOGAD action). No FDA decision found on an open row for Dec 29 to Dec 31.

    python apply_1231c_sweep.py
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
from record_date_check import load as dc_load, save as dc_save, record as dc_record, current_sig  # noqa: E402

DAY = "2026-12-31"
P = os.path.join("pdufa_site_src", "api", "v1", "dataset.mjs")

SXTP_ID = "readout_sxtp_2027-01-31-babesiosis"
SXTP_OLD = "https://www.sec.gov/Archives/edgar/data/0001946563/000121390026106979/ea030776101ex99-2.htm"
SXTP_NEW = ("https://www.biospace.com/press-releases/60-degrees-pharmaceuticals-announces-plan-to-release-hospitalized-"
            "babesiosis-clinical-trial-results-and-request-fda-pre-snda-meeting-in-february-2027")
SXTP_Q = ("plans to report primary and secondary endpoint results from its randomized clinical trial evaluating "
          "tafenoquine for the treatment of hospitalized babesiosis patients in February 2027")
SXTP_OLD_Q = "report its primary and secondary endpoint results in January 2027"

RT_OLD = ("2026-12-27: found by an OMW sweep (second reader's notes), then re-opened at the company's own source; quote, "
          "program, timing and date checked. The company's October 27, 2026 release (wire copy) again says it \u201cexpects "
          "to unblind\u201d the study \u201cin January 2027.\u201d No later company statement moving it was found.")
RT = RT_OLD + (" 2026-12-31: the company's December 28, 2026 release moves results to February 2027; row re-sourced to "
               "it (quote re-read verbatim).")

SVRA_ID = "pdufa_svra_2026-11-22"
SVRA_UK = ("https://www.biospace.com/press-releases/savara-provides-u-k-regulatory-update-on-the-molgramostim-marketing-"
           "authorisation-application-maa-for-autoimmune-pulmonary-alveolar-proteinosis-autoimmune-pap")

RE = "Re-read 2026-12-31 (UTC, afternoon). "
CHECKS = [
    (SXTP_ID, "FIXED", SXTP_NEW,
     RE + "60 Degrees release of Dec 28, 2026 (GLOBE NEWSWIRE, verbatim BioSpace copy): the company \"" + SXTP_Q +
     ".\" Newer than the Oct 6, 2026 8-K exhibit and the Dec 21, 2026 prospectus (January 2027). Row moved to "
     "February 2027."),
    (SVRA_ID, "CONFIRMED", SVRA_UK,
     RE + "Savara Dec 30, 2026 (BUSINESS WIRE): U.K. MHRA review only, \"a decision is now anticipated in the first "
          "quarter of 2027\"; no mention of the FDA, the BLA or a PDUFA date. Savara's Nov 20, 2026 release (no revised "
          "FDA action date) stands. No Savara SEC filing Dec 29 to Dec 31, 2026; FDA's novel approvals page (current "
          "as of 12/21/2026) does not list molgramostim."),
]

CORR = [
    {"date": DAY, "page": "/ticker/SXTP",
     "was": ("60 Degrees Pharmaceuticals' tafenoquine study in hospitalized babesiosis was listed for results in January "
             "2027, from the company's October 6, 2026 filing (\u201creport its primary and secondary endpoint results in "
             "January 2027\u201d)."),
     "now": ("The company's newer release of December 28, 2026 says it \u201cplans to report primary and secondary endpoint "
             "results\u201d from the trial \u201cin February 2027\u201d. The row now shows February 2027 and quotes it."),
     "source": SXTP_NEW},
]


def jtext(p):
    return io.open(p, encoding="utf-8").read()


def jsave_like(p, raw, d):
    out = json.dumps(d, indent=1, ensure_ascii=raw.isascii()) + ("\n" if raw.endswith("\n") else "")
    if out != raw:
        io.open(p, "w", encoding="utf-8").write(out)
        return True
    return False


def fix_sxtp(changes):
    src = jtext(P)
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    r = next(x for x in rows if x["id"] == SXTP_ID)
    d = r["_d"]
    assert r["t"] == "SXTP" and r["st"] == "Guided" and not d.get("resolution"), (r["st"], d.get("resolution"))
    if d.get("guided_window") != "2027-02":
        assert d.get("source_url") == SXTP_OLD and r["d"] == "2027-01-31", d.get("source_url")
        assert d.get("red_team") == RT_OLD, d.get("red_team")
        d.setdefault("date_history", []).append(
            {"date": "2027-02-28", "changed": DAY,
             "why": ("Re-sourced to the company's newer statement (press release 2026-12-28): \u201c" + SXTP_Q + ".\u201d "
                     "Was \u201c" + SXTP_OLD_Q + "\u201d (8-K exhibit 99.2, 2026-10-06); window was January 2027, now "
                     "February 2027.")})
    for k, v in (("guided_precision", "month"), ("guided_window", "2027-02"), ("guided_label", "in February 2027"),
                 ("guided_form", "press release"), ("guided_filed", "2026-12-28"), ("guidance_text", SXTP_Q),
                 ("date_quote", SXTP_Q), ("source_url", SXTP_NEW), ("source", "company guidance (company release)"),
                 ("red_team", RT),
                 ("guidance_checked", {"date": DAY, "note": ("Newest dated statement: 60 Degrees press release "
                                                             "2026-12-28, results in February 2027.")})):
        if d.get(k) != v:
            d[k] = v
            changes.append(f"{SXTP_ID}._d.{k}")
    for k, v in (("d", "2027-02-28"), ("dm", "2027-02"), ("url", SXTP_NEW)):
        if r.get(k) != v:
            r[k] = v
            changes.append(f"{SXTP_ID}.{k}")
    new = src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:]
    if new != src:
        io.open(P, "w", encoding="utf-8").write(new)


def main():
    changes = []
    fix_sxtp(changes)
    src = jtext(P)
    ids = {r.get("id") for r in json.loads(src[src.index("["):src.rindex("]") + 1])}
    dc = dc_load()
    nd, missing = 0, []
    for rid, verdict, url, note in CHECKS:
        if rid not in ids:
            missing.append(rid)
            continue
        cur = dc["checks"].get(rid) or {}
        if cur.get("source") == url and cur.get("verdict") == verdict and cur.get("note") == note \
                and cur.get("sig") == current_sig(rid):
            continue
        prev = dict(cur)
        e = dc_record(dc, rid, verdict, url, note)
        if prev:
            pr = prev.get("prior") if str(prev.get("by", "")).startswith("auto re-check") else prev
            if pr:
                e["prior"] = pr
        nd += 1
    if nd:
        dc_save(dc)
        changes.append(f"_date_checks.json: {nd} check(s)")
    if missing:
        changes.append("rows not in the dataset (skipped): " + ", ".join(missing))

    raw = jtext("_corrections.json")
    cor = json.loads(raw)
    added = 0
    for e in CORR:
        if not any(x.get("page") == e["page"] and x.get("was") == e["was"] for x in cor["entries"]):
            cor["entries"].append(e)
            added += 1
    if jsave_like("_corrections.json", raw, cor):
        changes.append(f"_corrections.json: {added} entr{'y' if added == 1 else 'ies'}")

    print(f"{len(changes)} change(s)")
    for c in changes:
        print("  " + c)


if __name__ == "__main__":
    main()
