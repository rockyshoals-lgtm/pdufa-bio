# -*- coding: utf-8 -*-
"""omw_crl.py -- the CRL-library round in three commands, so a red-teamed CRL reaches the site in one step.

2026-12-02 ("sharpen the plow", David): each OMW round on the CRL library spent most of its time on the same hand
steps: listing undecided past-due PDUFAs, listing FDA-released letters that no company announcement or tracked page
covers yet (and re-chasing leads already ruled out), and merging a red-teamed record by hand (one merge re-sorted 105
unchanged lines; one commit landed on main). This does those steps the same way every time. It decides nothing about
facts: every record still has to be read at its primary source and red-teamed before `add`.

    python omw_crl.py past-due                      undecided day-precision PDUFAs on or before today (Eastern)
    python omw_crl.py leads [--since 2024-01-01]    released letters with no announcement and no tracked page
                            [--chased FILE]         ... minus letters a JSON list {"file_name", "why"} rules out
    python omw_crl.py add CANDIDATES.json           merge red-teamed records, build the CRL pages, run the 3 guards,
                                                    put the built pages back (CI builds them)
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ANN = os.path.join(HERE, "crl_company_announced.json")
SITE = os.path.join(HERE, "pdufa_site_src")
FIELDS = ["id", "announce_date", "crl_date", "company", "ticker", "drug", "application", "app_number", "indication",
          "source_url", "source_label", "headline", "quote", "company_short", "drug_short", "indication_short",
          "source_kind", "sec_filing", "letters"]
GUARDS = ["tests/test_crl_company_announced.py", "tests/test_crl_month_pages.py", "tests/test_crl_company_counts.py"]


def eastern_today():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date()
    except Exception:  # noqa: BLE001
        return (dt.datetime.utcnow() - dt.timedelta(hours=5)).date()


def dataset():
    s = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    return json.loads(re.search(r"export default (\[.*\])", s, re.S).group(1))


def past_due():
    today = eastern_today().isoformat()
    rows = [r for r in dataset() if r.get("type") == "PDUFA" and r.get("dp") == "day"
            and str(r.get("st") or "").lower() not in ("decided", "withdrawn") and str(r.get("d") or "") <= today]
    print(f"undecided PDUFAs due on or before {today} (Eastern): {len(rows)}")
    for r in sorted(rows, key=lambda r: r["d"]):
        print(f"  {r['d']}  {r.get('t')}  {r.get('name')}  {r.get('url') or ''}")


def _words(s):
    stop = {"inc", "corp", "corporation", "llc", "ltd", "limited", "pharma", "pharmaceutical", "pharmaceuticals",
            "therapeutics", "biopharma", "holdings", "company", "group", "usa", "the", "and", "plc", "gmbh", "co"}
    return {w for w in re.findall(r"[a-z0-9]{3,}", str(s).lower()) if w not in stop}


def leads(since, chased_path):
    import build_crl_months as b
    letters, upd = b.corpus()
    ann = b.announced()
    chased = {}
    if chased_path and os.path.exists(chased_path):
        chased = {x["file_name"]: x.get("why", "") for x in json.load(io.open(chased_path, encoding="utf-8"))}
    linked = set()                                   # letter files a decision page already links (its CRLSRC card)
    dec = os.path.join(SITE, "fda-decision")
    for slug in os.listdir(dec) if os.path.isdir(dec) else []:
        p = os.path.join(dec, slug, "index.html")
        if os.path.exists(p):
            linked |= set(re.findall(r"download\.open\.fda\.gov/crl/([^\"]+?\.pdf)", io.open(p, encoding="utf-8",
                                                                                            errors="replace").read()))
    fp = os.path.join(HERE, "_crl_letter_findings.json")    # letters mapped to a page by hand (linked at the next build)
    if os.path.exists(fp):
        linked |= {x["file_name"] for x in json.load(io.open(fp, encoding="utf-8")).get("letters", [])}
    out, skipped = [], 0
    for L in letters:
        fn = L["fn"]
        if not L["cr"] or L["iso"] < since or L["url"].rsplit("/", 1)[-1] in linked or fn in linked:
            continue
        if fn in chased:
            skipped += 1
            continue
        lw = _words(L["company"])
        hit = any(lw & _words(r["company"] + " " + r["company_short"])
                  and 0 <= (b._D(r["announce_date"]) - b._D(L["iso"])).days <= 30 for r in ann)
        if not hit:
            out.append(L)
    print(f"released complete-response letters since {since} (openFDA last updated {upd}) with no company announcement on file and no "
          f"tracked page linking them: {len(out)}; {skipped} more already chased")
    for L in sorted(out, key=lambda x: x["iso"], reverse=True):
        print(f"  {L['iso']}  {L['company']}  {L['app']}  {L['fn']}")


def _git(*a):
    return subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True).stdout.strip()


def add(path):
    if _git("rev-parse", "--abbrev-ref", "HEAD") == "main":
        raise SystemExit("on main: check out the work branch first (every push from main deploys the site)")
    new = json.load(io.open(path, encoding="utf-8"))
    new = new.get("records", new) if isinstance(new, dict) else new
    doc = json.load(io.open(ANN, encoding="utf-8"))
    have = {r["id"] for r in doc["records"]}
    added = []
    for r in new:
        missing = [k for k in FIELDS if k not in r]
        if missing:
            raise SystemExit(f"{r.get('id')}: missing {missing}")
        if r["id"] in have:
            print(f"  already on file: {r['id']}")
            continue
        added.append({k: r[k] for k in FIELDS})          # working fields (check_notes, flags) never reach the file
    doc["records"] += added
    # stable sort on the date alone: records that share a day keep their order, so the diff is only the new lines
    doc["records"].sort(key=lambda r: r["announce_date"], reverse=True)
    io.open(ANN, "w", encoding="utf-8").write(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"added {len(added)}; library holds {len(doc['records'])}")
    ok = subprocess.run([sys.executable, "build_crl_months.py"], cwd=HERE, capture_output=True, text=True)
    print((ok.stdout or ok.stderr).strip().splitlines()[-1] if (ok.stdout or ok.stderr) else "built")
    fails = 0
    for g in GUARDS:
        t = subprocess.run([sys.executable, g], cwd=HERE, capture_output=True, text=True)
        last = (t.stdout + t.stderr).strip().splitlines()
        print(f"  {'ok  ' if t.returncode == 0 else 'FAIL'} {g}: {last[-1] if last else ''}")
        fails += t.returncode != 0
    _git("checkout", "--", "pdufa_site_src")
    _git("clean", "-fdq", "pdufa_site_src")
    if fails:
        raise SystemExit(f"{fails} guard(s) failed; crl_company_announced.json is changed, pages put back")
    print("guards pass; built pages put back. Commit crl_company_announced.json only.")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("past-due")
    lp = sub.add_parser("leads")
    lp.add_argument("--since", default="2024-01-01")
    lp.add_argument("--chased")
    adp = sub.add_parser("add")
    adp.add_argument("path")
    a = ap.parse_args()
    if a.cmd == "past-due":
        past_due()
    elif a.cmd == "leads":
        leads(a.since, a.chased)
    else:
        add(a.path)


if __name__ == "__main__":
    main()
