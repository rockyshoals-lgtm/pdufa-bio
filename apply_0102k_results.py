# -*- coding: utf-8 -*-
"""apply_0102k_results.py -- two company-reported Phase 2/3 and Phase 3 results of 2026 that pdufa.bio never listed
(OMW, Eastern day Jan 2, 2027): Veradermics Study '302' Part B (Nov 9, 2026) and Rafael Holdings TransportNPC
(Sep 30, 2026, a 2026 result outside the Oct-Dec window, added the same way).

How they were found: EDGAR full-text search of 8-K and 6-K filings over the date windows not searched before
(Oct 17-21, Oct 29-Nov 11, Nov 17-22, Dec 5-7, Dec 12-15, 2026; "topline" and "primary endpoint"), phrase passes over
Oct 1-Dec 31, 2026 ("announces positive topline", "announces topline", "did not achieve" + "primary endpoint",
"achieved its primary endpoint", "met the primary endpoint", "did not meet the primary endpoint", "failed to meet"),
the unopened filings listed in r0102j/res3.md, and the RFL lead. Each hit was checked against the dataset (rows, their
_d.resolution and readout_reported_manual.json) and PR 1097's dataset (branch claude/project-thread-7f9128) for the same
trial: neither trial is on the site or on that branch. Sources were read with WebFetch on the Eastern day Jan 2, 2027
(~10:00-13:00 UTC = 5:00-8:00 AM ET = 2:00-5:00 AM PT; the fetch tool served stored copies of the SEC pages) and
re-opened by a red-team pass that checked the headline, the quoted words, trial name, phase and NCT word for word, and
searched for an earlier release of the same result. Sentences longer than the fetch tool's 125-character quote limit
were printed in segments and are joined here with a single space.

Both companies still trade on a US exchange: Veradermics "(NYSE: MANE)" (Nov 9 release); Rafael "(NYSE: RFL)" (Dec 28,
2026 8-K exhibit 99.1, which notes a risk of not regaining NYSE continued-listing compliance; no delisting has
happened). Neither is a target or party in acquisitions.json. No other row (partner or sponsor) carries either trial.

New rows (id, ticker, release day by the Eastern calendar, source):
 1. readout_mane_2026-11-09-study302b  MANE  2026-11-09  Veradermics 8-K exhibit 99.1 ("NEW HAVEN, Conn.--(BUSINESS
    WIRE)--Nov. 09, 2026", no time printed; the conference call was at 8:00 a.m. ET). Headline: "Veradermics Achieved
    the Highest VDPHL01 Reported Hair Count in the Phase 3 Program to Date in Positive 12-Month Study ‘302’ Data in Male
    Pattern Hair Loss". Body: "today announced positive topline results from Part B of its randomized, double-blind,
    placebo-controlled, registration-directed Phase 2/3 clinical trial (Study ‘302’) evaluating VDPHL01". Study '302'
    is NCT06724614 per the release; Part B enrolled 519 men (8.5 mg once daily, 8.5 mg twice daily, or placebo, with
    placebo switching to active treatment after Month 6). The release gives no met / not-met sentence and no Month 6
    co-primary figures for Part B, so the row uses its own words, "positive topline results", marked (company's
    words). The release refers to "previously reported positive topline findings from Part A of Study ‘302’"; no
    earlier Part B announcement was found (EDGAR full text). Not the Study '304' row already on the site (Oct 19).
    https://www.sec.gov/Archives/edgar/data/1827635/000182763526000038/exhibit991datarelease11926.htm
 2. readout_rfl_2026-09-30-transportnpc  RFL  2026-09-30  Rafael Holdings 8-K exhibit 99.1 (dateline NEWARK, NJ,
    September 30, 2026, no time printed). Headline: "Rafael Holdings Announces Topline Results from the Pivotal Phase 3
    TransportNPC™ Study of Trappsol® Cyclo™ in Niemann-Pick Disease Type C (NPC)". Body: Trappsol® Cyclo™ "was well
    tolerated and demonstrated a directionally favorable treatment effect on the primary endpoint, although the result
    did not achieve statistical significance." 94 patients; primary endpoint the 4-domain NPC Clinical Severity Scale
    (4DNPCSS) at Week 96; study ID CTD-TCNPC-301 (no NCT printed). Later filings confirm the day: the Dec 14, 2026
    release ("On September 30, 2026, the Company reported top-line results") and the Dec 28, 2026 release ("The
    Company reported the following top-line results from TransportNPC™ on September 30, 2026:"), which renames the drug
    remibetadex ("Remibetadex, previously identified as intravenous hydroxypropyl-β-cyclodextrin (Trappsol® Cyclo™)").
    The site already lists the remibetadex NDA goal date (pdufa_rfl_2027-06-28); this adds the Phase 3 result itself.
    https://www.sec.gov/Archives/edgar/data/1713863/000121390026104876/ea030712501ex99-1.htm

Stored as apply_0102j_results.py stores results the site never listed (st Reported, d = release day, dp day, source
and reported_source_url = the company's SEC exhibit, outcome words in "oc", a readout_reported_manual.json entry).
No /corrections entry: no published fact was wrong (new results).

Idempotent. Facts only, not investment advice; no prices. RULE 1: release days are the Eastern calendar day of each
dateline; neither release prints a time (Veradermics' 8:00 a.m. ET is its call time).

    python apply_0102k_results.py [--dry-run]
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
DAY = "2027-01-02"            # Eastern day read (fixed so a rerun writes the same)
UA = "2027-01-02T13:00:00Z"

U_MANE = "https://www.sec.gov/Archives/edgar/data/1827635/000182763526000038/exhibit991datarelease11926.htm"
U_RFL = "https://www.sec.gov/Archives/edgar/data/1713863/000121390026104876/ea030712501ex99-1.htm"

NEW = [
    dict(id="readout_mane_2026-11-09-study302b", t="MANE", company="Veradermics, Inc", d="2026-11-09",
         name="VDPHL01 Phase 2/3 Study ‘302’ Part B topline (male pattern hair loss)", ta="Dermatology",
         program="VDPHL01 (extended-release oral minoxidil)", trial="Study ‘302’ (Phase 2/3, NCT06724614), Part B",
         indication="Male pattern hair loss", nct="NCT06724614",
         url=U_MANE, src="company release (SEC filing, 8-K exhibit 99.1)",
         head=("Veradermics Achieved the Highest VDPHL01 Reported Hair Count in the Phase 3 Program to Date in "
               "Positive 12-Month Study ‘302’ Data in Male Pattern Hair Loss"),
         quote=("today announced positive topline results from Part B of its randomized, double-blind, "
                "placebo-controlled, registration-directed Phase 2/3 clinical trial (Study ‘302’) evaluating VDPHL01"),
         lead="Per the company's release, Veradermics",
         when="Veradermics release, Business Wire, Nov. 09, 2026, no time printed; conference call 8:00 a.m. ET",
         tail=(" The release says Part B enrolled 519 men with mild-to-moderate pattern hair loss (VDPHL01 8.5 mg once "
               "or twice daily, or placebo, switched to active treatment after Month 6); it gives no met or not-met "
               "statement and no Month 6 co-primary figures for Part B."),
         oc=("Positive topline results (company's words)", "positive"), after=False),
    dict(id="readout_rfl_2026-09-30-transportnpc", t="RFL", company="Rafael Holdings, Inc.", d="2026-09-30",
         name="remibetadex (Trappsol Cyclo) pivotal Phase 3 TransportNPC topline (Niemann-Pick disease type C)",
         ta="Rare Disease",
         program="remibetadex (formerly Trappsol® Cyclo™, intravenous hydroxypropyl-β-cyclodextrin)",
         trial="TransportNPC (pivotal Phase 3, CTD-TCNPC-301)",
         indication="Niemann-Pick disease type C (NPC)", nct=None,
         url=U_RFL, src="company release (SEC filing, 8-K exhibit 99.1)",
         head=("Rafael Holdings Announces Topline Results from the Pivotal Phase 3 TransportNPC™ Study of Trappsol® "
               "Cyclo™ in Niemann-Pick Disease Type C (NPC)"),
         quote=("was well tolerated and demonstrated a directionally favorable treatment effect on the primary "
                "endpoint, although the result did not achieve statistical significance."),
         lead="Per the company, Trappsol® Cyclo™",
         when="Rafael release, dateline Newark, NJ, September 30, 2026; the release lists a time of 8:30 a.m. ET",
         tail=(" The study enrolled 94 patients; its primary endpoint is the 4-domain NPC Clinical Severity Scale "
               "(4DNPCSS) at Week 96. Rafael's December 28, 2026 release says the company reported these top-line "
               "results on September 30, 2026 and names the drug remibetadex, previously identified as intravenous "
               "hydroxypropyl-β-cyclodextrin (Trappsol® Cyclo™)."),
         oc=("Did not achieve statistical significance on primary endpoint (company's words)",
             "primary endpoint not met"), after=False),
]


def review(f):
    q = f["quote"]
    end = "" if q.endswith(".") else "."
    body = f"{f['lead']} “{q}”{end}"
    return (f"{f['company']} reported this readout on {f['d']}: “{f['head']}” ({f['when']}). {body}{f.get('tail', '')}")


RED = (f"{DAY}: found by an OMW pass over EDGAR full-text search (8-K and 6-K, 2026); source re-opened by a red-team "
       "pass: headline, quote, trial name, phase and NCT checked word for word; no earlier release of the result "
       "found; the ticker still trades on a US exchange and is not in acquisitions.json; no partner or sponsor row for "
       "the trial, and none on PR 1097's branch.")


def clean(blob, rid):
    assert "\u2014" not in blob and "\u2013" not in blob and "\x08" not in blob, rid


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8", errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    man = json.load(io.open(MANUAL, encoding="utf-8"))
    n = 0

    def put_manual(entry):
        nonlocal n
        old = next((m for m in man["reported"] if m.get("id") == entry["id"]), None)
        if old != entry:
            man["reported"] = [m for m in man["reported"] if m.get("id") != entry["id"]] + [entry]
            n += 1

    for f in NEW:
        rv = review(f)
        oc, outcome = f["oc"]
        dd = {"nct_id": None, "indication": f["indication"], "market_cap_usd": None, "program": f["program"],
              "trial": f["trial"], "source_url": f["url"], "source": f["src"],
              "readout_described": "topline / primary endpoint results", "review": rv,
              "reported_source_url": f["url"],
              "date_history": [{"date": f["d"], "note": f"created {DAY} from the company's own statement of the "
                                                        f"result announced {f['d']}"}],
              "ta_basis": f"indication named in company source: {f['indication']}", "red_team": RED}
        if f["nct"]:
            dd["nct_stated"] = f["nct"]
        want = {"id": f["id"], "t": f["t"], "company": f["company"], "d": f["d"], "dp": "day", "name": f["name"],
                "type": "Readout", "ta": f["ta"], "cap": "", "st": "Reported", "url": f["url"], "ua": UA, "_d": dd,
                "oc": oc}
        clean(json.dumps(want, ensure_ascii=False), f["id"])
        cur = by.get(f["id"])
        if cur is None:
            rows.append(want)
            by[f["id"]] = want
            n += 1
            print(f"  {f['id']}: added (Reported {f['d']}, {oc})")
        elif cur != want:
            cur.clear()
            cur.update(want)
            n += 1
            print(f"  {f['id']}: updated")
        entry = {"id": f["id"], "t": f["t"], "drug": f["program"], "reported_date": f["d"], "outcome": outcome,
                 "summary": rv, "source_url": f["url"], "guided_window": "", "trial": f["trial"],
                 "indication": f["indication"]}
        if f["after"]:
            entry["released_after_close"] = True
        entry["note"] = (f"OMW {DAY}: 2026 result the site never listed (EDGAR pass); red-teamed against the "
                         "company's own statement")
        clean(json.dumps(entry, ensure_ascii=False), f["id"])
        put_manual(entry)

    if dry:
        print(f"--dry-run: {n} change(s)")
        return 0
    if n:
        out = src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:]
        json.loads(out[out.index("["):out.rindex("]") + 1])
        io.open(DATASET, "w", encoding="utf-8", newline="").write(out)
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {n} change(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
