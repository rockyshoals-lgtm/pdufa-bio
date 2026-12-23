"""Ack the two drug-page leads in issue 811 (Dec 23, 2026), each checked at the FDA's own record."""
import json
P = "_drug_watch_ack.json"
d = json.load(open(P))
acks = d["acks"]
new = [
    {"slug": "cagrilintide", "source": "openfda:20261217",
     "reason": "Drugs@FDA NDA220573 ORIG-1 (Type 1 NME), approved 2026-12-17: GLEMWAY (semaglutide and cagrilintide), Novo Nordisk. Already published as /fda-decision/NVO-2026-12-17 from the FDA's Novel Drug Approvals 2026 list; same approval, no new event.",
     "acked": "2026-12-23"},
    {"slug": "daratumumab", "source": "openfda:20261217",
     "reason": "Drugs@FDA BLA761145 SUPPL-40 (efficacy) on marketed DARZALEX FASPRO, approved 2026-12-17. No tracked FDA catalyst for this supplement, and no FDA notice or J&J release naming the use it adds was found as of 2026-12-23 (openFDA's label still shows the Jan 2026 indications), so there is nothing sourced to post. It may be the DARZALEX FASPRO side of the TALVEY combination that J&J announced Dec 10, which pdufa.bio already lists under JNJ.",
     "acked": "2026-12-23"},
]
have = {(a.get("slug"), a.get("source")) for a in acks}
for a in new:
    if (a["slug"], a["source"]) not in have:
        acks.append(a)
json.dump(d, open(P, "w"), indent=1, ensure_ascii=False)
open(P, "a").write("\n")
print("acks:", len(acks))
