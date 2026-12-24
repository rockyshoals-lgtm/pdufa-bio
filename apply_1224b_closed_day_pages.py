# -*- coding: utf-8 -*-
"""apply_1224b_closed_day_pages.py -- five decision pages move off days the US market was closed.

OMW 2026-12-24 (Eastern). tests/test_decision_pages_trading_days.py (PR 821) listed seven decision pages keyed to a
weekend: each sat on the sponsor's announcement day. A decision page's address is TICKER-YYYY-MM-DD for the first US
trading day on or after the public news (REGN-2025-04-21, GSK-2025-02-18, AXGN-2025-12-04, RHHBY-2025-10-20). Each
fact below was read at its source on 2026-12-23 (ET):

  ALVO-2025-11-02 -> ALVO-2025-11-03  AVT05 CRL. FDA letter BLA 761462 dated Oct 31, 2025 (openFDA CRL file); Alvotech
                                      release (6-K) dated Sunday, Nov 2, 2025, no time printed.
  BIIB-2025-01-26 -> BIIB-2025-01-27  LEQEMBI IV maintenance approval. Drugs@FDA: BLA 761269 S-005, Jan 24, 2025; Eisai
                                      release dated Sunday, Jan 26, 2025, no time printed.
  MRNA-2025-05-31 -> MRNA-2025-06-02  MNEXSPIKE approval. FDA letter BLA STN 125835/0, May 30, 2025; Moderna release
                                      Saturday, May 31, 2025, 12:16 AM EDT.
  PHAR-2026-02-01 -> PHAR-2026-02-02  JOENJA pediatric sNDA CRL. Pharming release Sunday, Feb 1, 2026, 15:17 ET; it does
                                      not say on what day the FDA acted, and the letter is not in openFDA's CRL file. The
                                      old page gave Feb 1 as the FDA's decision date; the new page gives none.
  SMMT-2026-11-15 -> SMMT-2026-11-16  ivonescimab CRL. FDA letter BLA 761524 dated Nov 13, 2026; Summit 8-K dated Sunday,
                                      Nov 15, 2026, no time printed.

REGN-2025-04-18 and SNY-2025-04-18 (Dupixent, announced on Good Friday) stay listed: REGN-2025-04-21 is the EYLEA HD
page, so the Regeneron page has no free next session under this convention.

    python build_decision_page.py --events decision_pages_2026_12_24_closed_days.json   (first)
    python apply_1224b_closed_day_pages.py [--dry-run]
    sh finalize_decision_page.sh

Every link to an old address is repointed to the new one, ledgers move with the page, the old address redirects
(apply_1118_retire_decisions.py machinery) and /corrections records each move. Idempotent. Facts only, not investment
advice. RULE 1: announcement times as printed (ET/EDT); the session is the first NYSE session on or after them.
"""
import glob
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

SITE = os.path.join(HERE, "pdufa_site_src")
TODAY = eastern_today().isoformat()

MOVES = [
    dict(old="ALVO-2025-11-02", new="ALVO-2025-11-03", ann="2025-11-02, a Sunday, when US markets were closed",
         src="https://www.sec.gov/Archives/edgar/data/1898416/000117184325006876/exh_991.htm",
         why="The FDA's Complete Response Letter on AVT05 (BLA 761462) is dated October 31, 2025 and Alvotech announced it "
             "on Sunday, November 2, 2025. The decision now has its page on November 3, the first day Alvotech's shares "
             "traded on the news.",
         was="A decision page for Alvotech's AVT05 Complete Response Letter dated November 2, 2025, the announcement day, "
             "a Sunday."),
    dict(old="BIIB-2025-01-26", new="BIIB-2025-01-27", ann="2025-01-26, a Sunday, when US markets were closed",
         src="https://media-us.eisai.com/2025-01-26-FDA-Approves-LEQEMBI-R-lecanemab-irmb-IV-Maintenance-Dosing-for-the-Treatment-of-Early-Alzheimers-Disease",
         why="The FDA approved LEQEMBI IV maintenance dosing (BLA 761269 S-005) on January 24, 2025 and Eisai and Biogen "
             "announced it on Sunday, January 26, 2025. The decision now has its page on January 27, the first day "
             "Biogen's shares traded on the news.",
         was="A decision page for the LEQEMBI IV maintenance dosing approval dated January 26, 2025, the announcement day, "
             "a Sunday."),
    dict(old="MRNA-2025-05-31", new="MRNA-2025-06-02", ann="2025-05-31, 12:16 AM EDT, a Saturday, when US markets were closed",
         src="https://www.accessnewswire.com/newsroom/en/healthcare-and-pharmaceutical/moderna-receives-u.s.-fda-approval-for-covid-19-vaccine-mnexspike-1034131",
         why="The FDA approved MNEXSPIKE (BLA STN 125835/0) on May 30, 2025 and Moderna announced it at 12:16 AM EDT on "
             "Saturday, May 31, 2025. The decision now has its page on June 2, the first day Moderna's shares traded on "
             "the news.",
         was="A decision page for the MNEXSPIKE approval dated May 31, 2025, the announcement day, a Saturday."),
    dict(old="PHAR-2026-02-01", new="PHAR-2026-02-02", ann="2026-02-01, 15:17 ET, a Sunday, when US markets were closed",
         src="https://www.globenewswire.com/news-release/2026/02/01/3229924/0/en/index.html",
         why="Pharming announced the FDA's Complete Response Letter on the JOENJA pediatric supplement at 15:17 ET on "
             "Sunday, February 1, 2026, without saying on what day the FDA acted, and the letter is not in the FDA's public "
             "file. The decision now has its page on February 2, the first day Pharming's shares traded on the news, and "
             "gives no FDA action day.",
         was="A decision page for Pharming's JOENJA pediatric Complete Response Letter dated February 1, 2026, the "
             "announcement day, a Sunday, which gave that day as the FDA's decision date."),
    dict(old="SMMT-2026-11-15", new="SMMT-2026-11-16", ann="2026-11-15, a Sunday, when US markets were closed",
         src="https://www.sec.gov/Archives/edgar/data/1599298/000159929826000092/ivonescimabcrlscenariopr.htm",
         why="The FDA's Complete Response Letter on ivonescimab (BLA 761524) is dated November 13, 2026 and Summit "
             "announced it on Sunday, November 15, 2026. The decision now has its page on November 16, the first day "
             "Summit's shares traded on the news.",
         was="A decision page for Summit's ivonescimab Complete Response Letter dated November 15, 2026, the announcement "
             "day, a Sunday."),
]
PHAR_REASON = ("the FDA's action day is not stated: Pharming's release does not give it and the letter is not in the "
               "FDA's public CRL file")


def jload(p):
    return json.load(io.open(os.path.join(HERE, p), encoding="utf-8"))


def jsave(p, d, indent=1, nl=True):
    io.open(os.path.join(HERE, p), "w", encoding="utf-8", newline="").write(
        json.dumps(d, indent=indent, ensure_ascii=False) + ("\n" if nl else ""))


def ledgers(dry):
    ver = jload("_decision_verification.json")
    arch = jload("_fda_action_archive.json")
    n = 0
    for m in MOVES:
        o, w = m["old"], m["new"]
        e = ver["results"].get(o)
        if e and w not in ver["results"]:
            ne = json.loads(json.dumps(e))
            ne["date"] = w.split("-", 1)[1]
            if ne.get("status") == "retracted":
                ne["status"] = ne.pop("status_before_retraction", ne["status"])
                ne.pop("retracted", None)
            ver["results"][w] = ne
            n += 1
        if o in arch and w not in arch:
            arch[w] = dict(arch[o])
            n += 1
    if "PHAR-2026-02-02" not in arch:
        arch["PHAR-2026-02-02"] = {"checked": TODAY, "name": "JOENJA (leniolisib) pediatric sNDA", "reason": PHAR_REASON,
                                   "terms": ["JOENJA", "leniolisib"]}
        n += 1
    for f, ind in (("_decision_goal_dates_manual.json", 1), ("_decision_goal_dates.json", 1)):
        d = jload(f)
        for m in MOVES:
            if m["old"] in d and m["new"] not in d:
                d[m["new"]] = d[m["old"]]
                n += 1
        if not dry:
            jsave(f, d, ind)
    for f in ("_decision_published.json", "_decision_first_recorded.json"):
        raw = io.open(os.path.join(HERE, f), encoding="utf-8").read()
        d = json.loads(raw)
        for m in MOVES:
            if m["old"] in d and m["new"] not in d:
                d[m["new"]] = d[m["old"]]       # the decision entered pdufa.bio's records then; only its address moves
                n += 1
        if not dry:
            ind = 0 if f == "_decision_published.json" else 1
            jsave(f, d, ind, raw.endswith("\n"))
    ri = jload("runup_study_indications.json")
    for m in MOVES:
        if m["old"] in ri.get("rows", {}) and m["new"] not in ri["rows"]:
            ri["rows"][m["new"]] = ri["rows"][m["old"]]
            n += 1
    if not dry:
        jsave("_decision_verification.json", ver)
        jsave("_fda_action_archive.json", dict(sorted(arch.items())))
        jsave("runup_study_indications.json", ri)
    print(f"ledgers: {n} entr(ies) copied to the new addresses")


def chart_events(dry):
    n = 0
    for f in ("_chart_events.json", "_chart15_events.json", "_chart2026_events.json"):
        p = os.path.join(HERE, f)
        if not os.path.exists(p):
            continue
        raw = io.open(p, encoding="utf-8").read()
        ev = json.loads(raw)
        ch = 0
        for e in ev:
            for m in MOVES:
                tk, d = m["old"].split("-", 1)
                if e.get("ticker") == tk and e.get("date") == d:
                    e["date"] = m["new"].split("-", 1)[1]
                    ch += 1
        if ch and not dry:
            ind = 0 if "\n" in raw[:200] else None        # _chart_events/_chart15 are one line; _chart2026 indent 0
            io.open(p, "w", encoding="utf-8").write(json.dumps(ev, indent=ind, ensure_ascii=False))
        n += ch
    print(f"chart event lists: {n} entr(ies) re-dated")


def patch_pages(dry):
    for m in MOVES:
        p = os.path.join(SITE, "fda-decision", m["new"], "index.html")
        doc = io.open(p, encoding="utf-8").read()
        d = m["new"].split("-", 1)[1]
        new = doc.replace(f'<div class="kv"><span>Announced</span><b>{d}</b></div>',
                          f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>'
                          f'<div class="kv"><span>First US trading day</span><b>{d}</b></div>')
        if m["new"] == "PHAR-2026-02-02" and "<span>Announced</span>" not in new:
            new = new.replace('<div class="kv"><span>FDA decision date</span><b>2026-02-02</b></div>',
                              '<div class="kv"><span>FDA decision date</span><b>not found in a public FDA record</b></div>'
                              f'<div class="kv"><span>Announced</span><b>{m["ann"]}</b></div>'
                              f'<div class="kv"><span>First US trading day</span><b>{d}</b></div>')
        if new != doc and not dry:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
        print(f"{m['new']}: key facts {'patched' if new != doc else 'already current'}")


def repoint(dry):
    """Every link to an old address now names the new one; /decisions rows also carry the new day."""
    n = 0
    olds = {m["old"]: m["new"] for m in MOVES}
    for root, _, files in os.walk(SITE):
        for fn in files:
            if not fn.endswith((".html", ".xml", ".json", ".js", ".mjs", ".txt")):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, SITE).replace("\\", "/")
            if rel == "vercel.json" or any(rel.startswith(f"fda-decision/{o}/") for o in olds):
                continue
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            if not any(o in doc for o in olds):
                continue
            new = doc
            for o, w in olds.items():
                new = re.sub(r"/fda-decision/" + re.escape(o) + r"(?![\w-])", "/fda-decision/" + w, new)
                tk, d0 = o.split("-", 1)
                new = new.replace(f'<div class="t">{tk} · {d0}', f'<div class="t">{tk} · {w.split("-", 1)[1]}')
            if new != doc:
                n += 1
                if not dry:
                    io.open(p, "w", encoding="utf-8", newline="").write(new)
    for f in glob.glob(os.path.join(HERE, "decision_pages_*.json")):
        if f.endswith("2026_12_24_closed_days.json"):
            continue
        raw = io.open(f, encoding="utf-8").read()
        new = raw
        for o, w in olds.items():
            new = re.sub(r"/fda-decision/" + re.escape(o) + r"(?![\w-])", "/fda-decision/" + w, new)
            new = new.replace(f"{o.split('-')[0]}, Nov 2, 2025 letter", f"{o.split('-')[0]}, Oct 31, 2025 letter")
        if new != raw:
            n += 1
            if not dry:
                io.open(f, "w", encoding="utf-8").write(new)
    print(f"links repointed in {n} file(s)")


def dataset_row(dry):
    """The Decided PDUFA row's dcd keys its decision page (TICKER-dcd); Summit's is the only one of the five."""
    p = os.path.join(SITE, "api", "v1", "dataset.mjs")
    src = io.open(p, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    r = next(x for x in rows if x["id"] == "pdufa_smmt_2026-11-14")
    note = ("2026-11-16 is the first US trading day after Summit's announcement of Sunday, November 15, 2026; the FDA's "
            "letter is dated 2026-11-13.")
    if r.get("dcd") == "2026-11-16" and r["_d"].get("decision_date_note") == note and r["_d"].get("announcement_date"):
        print("pdufa_smmt_2026-11-14: already current")
        return
    r["dcd"] = "2026-11-16"
    r["_d"]["decision_date_note"] = note
    r["_d"]["announcement_date"] = "2026-11-15"     # inject_verified_against names this, not dcd, as the announcement
    if not dry:
        io.open(p, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
    print("pdufa_smmt_2026-11-14: dcd -> 2026-11-16")


def main():
    dry = "--dry-run" in sys.argv
    for m in MOVES:
        if not os.path.isdir(os.path.join(SITE, "fda-decision", m["new"])):
            raise SystemExit(f"build {m['new']} first: python build_decision_page.py --events "
                             "decision_pages_2026_12_24_closed_days.json")
    ledgers(dry)
    chart_events(dry)
    patch_pages(dry)
    repoint(dry)
    dataset_row(dry)
    if dry:
        return
    import apply_1118_retire_decisions as R
    R.TODAY = TODAY
    R.RETIRE = {m["old"]: (f"/fda-decision/{m['new']}", m["why"], m["src"], m["was"]) for m in MOVES}
    sys.argv = [sys.argv[0]]
    R.main()
    for f in ("_decision_published.json", "_decision_first_recorded.json"):   # R saves indent 1; these are indent 0, sorted
        d = jload(f)
        jsave(f, dict(sorted(d.items())), 0)
    subprocess.run([sys.executable, os.path.join(HERE, "fix_decisions_order.py")], check=True)


if __name__ == "__main__":
    main()
