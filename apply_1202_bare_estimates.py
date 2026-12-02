# -*- coding: utf-8 -*-
"""apply_1202_bare_estimates.py -- retire 17 old registry-estimate readout rows that name no trial.

2026-12-02 Eastern (OMW; David: "add a past due box ... so it stays current and accurate ... completely infallible
in our information"). The live check of Summit's hub after its HARMONi-3 PFS result (Nov 30, 2026) went up showed
an older row, readout_smmt_2026-07-15 "Ivonescimab", served as "Window passed, no topline announced" beside the
reported result. The row, and 16 like it, came from the pre-November registry import (publish_readouts.py's
ADD-ONLY mode, which no workflow runs any more): each carries only a drug name and a month, with no trial, no
NCT number and no source of its own (url points at the ticker hub). Without a trial a reader cannot check the
window, and "no topline announced" cannot be true or false of a drug that runs many trials (nivolumab,
semaglutide, pembrolizumab, ivonescimab). The site's bar for a readout row is the company's own timing or a named
registry trial; these meet neither, so they leave the dataset and their acks go with them. One /corrections entry
lists them. Company-guided rows for the same drugs are untouched. Idempotent. Facts only, not investment advice.

    python apply_1202_bare_estimates.py [--dry-run]
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from apply_1126_readout_mine import splice  # noqa: E402  (rewrites only the rows that change)

TODAY = "2026-12-02"  # Eastern day of the correction (RULE 1)
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
ACK = os.path.join(HERE, "_readout_watch_ack.json")
CORR = os.path.join(HERE, "_corrections.json")
RETIRE = ["readout_bmy_2026-06-15", "readout_celc_2026-06-15", "readout_jazz_2026-06-15", "readout_tlx_2026-06-15",
          "readout_exel_2026-07-15", "readout_jazz_2026-07-15", "readout_rare_2026-07-15", "readout_smmt_2026-07-15",
          "readout_mrk_2026-08-15", "readout_nvo_2026-08-15", "readout_arqt_2026-09-15", "readout_biib_2026-09-15",
          "readout_exel_2026-09-15", "readout_gild_2026-09-15", "readout_mrk_2026-09-15", "readout_vera_2026-09-15",
          "readout_vnda_2026-09-15"]


def bare(r):
    """Only a row with nothing to check: an Estimated readout with no trial, NCT, program or source of its own."""
    d = r.get("_d") or {}
    return (r.get("type") == "Readout" and r.get("st") == "Estimated" and not d.get("nct_id")
            and not d.get("trial") and not d.get("program") and not d.get("source_url")
            and not d.get("guidance_text") and str(r.get("url") or "").startswith("/"))  # a site page, not a source


def main():
    dry = "--dry-run" in sys.argv
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    by = {r["id"]: r for r in rows}
    gone = [x for x in RETIRE if x in by]
    for x in gone:
        if not bare(by[x]):
            raise SystemExit(f"{x} now carries a trial or source: check it by hand, it is not retired")
    names = [f"{by[x]['t']} {by[x]['name']} ({by[x].get('dm') or by[x]['d'][:7]})" for x in gone]
    print(f"retiring {len(gone)}: " + "; ".join(names))
    corr = json.load(io.open(CORR, encoding="utf-8"))
    page = "/readouts"
    have = any(e.get("date") == TODAY and e.get("page") == page and "none naming a trial" in e.get("was", "")
               for e in corr["entries"])
    if dry or not gone:
        print("dry run" if dry else "nothing to retire")
        return 0
    io.open(DATASET, "w", encoding="utf-8", newline="").write(splice(src, rows, [r["id"] for r in rows], set(gone)))
    ack = json.load(io.open(ACK, encoding="utf-8"))
    ack["acks"] = [a for a in ack.get("acks", []) if a.get("id") not in set(gone)]
    io.open(ACK, "w", encoding="utf-8").write(json.dumps(ack, indent=1, ensure_ascii=False) + "\n")
    if not have:
        corr["entries"].append({
            "date": TODAY, "page": page,
            "was": (f"{len(gone)} readout rows estimated from an early registry import, each giving only a drug and a "
                    "month (June to September 2026) and none naming a trial, an NCT number or a source, were "
                    "listed as 'No topline found' on /readouts and 'Window passed, no topline announced' on their "
                    "ticker pages: " + "; ".join(names) + "."),
            "now": ("They are removed. Without a named trial the window could not be checked, and 'no topline "
                    "announced' cannot be said of a drug with several trials running (Summit reported HARMONi-3 "
                    "results for ivonescimab on November 30, 2026). A check now keeps any estimated readout row without a "
                    "trial, NCT number, program or source off the site."),
            "source": "pdufa.bio data review, December 2, 2026: the rows' own records (no trial, NCT or source); "
                      "the readout listing standard at https://www.pdufa.bio/methodology"})
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print("written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
