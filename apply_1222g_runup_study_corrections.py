# -*- coding: utf-8 -*-
"""apply_1222g_runup_study_corrections.py -- two run-up study corrections (coordinator relay, 2026-12-22).

1. Zealand glepaglutide. The study's 2020-2024 research row ZLDPF 2024-12-23 rested on CRL_NDA219357_20241223.pdf,
   which is Hikma's NDA 219357, not Zealand's. Zealand's glepaglutide CRL is NDA 218828, letter dated 2024-12-19
   (openFDA CRL_NDA218828_20241219.pdf), and Zealand announced it 2024-12-19 at 14:58 ET (GlobeNewswire, company
   announcement No. 51/2024; RULE 1: Eastern). The row's window (eve 2024-12-20) ran past the news, so its +7.2% to
   the eve and +51.1% peak measured the wrong window. runup_study_research_sources.json marks it out of the study
   (curate_runup_study.py drops it on the next rebuild, which recomputes runup_study_stats.json and every page that
   states the study's size). It re-enters only when measured on the 2024-12-19 action; the closes for that are not
   reachable from this session. This script adds the /corrections entry.
2. YUVIWEL. The 2026-12-22 entry for the retired ASND-2026-02-28 page did not say that the run-up study had also
   counted the approval twice (rows ASND 2026-02-27 and ASND 2026-02-28, both navepegritide) until that day's rebuild,
   when the study went from 1,162 decisions to 1,161. The entry's "now" text gains that sentence.
Idempotent.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "_corrections.json")
d = json.load(open(P, encoding="utf-8"))
E_ = d["entries"]

ZEAL = {
    "date": "2026-12-22",
    "page": "/ticker/ZLDPF",
    "was": ("The run-up study dated Zealand Pharma's glepaglutide Complete Response Letter December 23, 2024, citing an "
            "FDA letter of that date that is Hikma's NDA 219357, not Zealand's. Its figures for that decision "
            "(+7.2% from the T-120 baseline to the eve, +51.1% at the peak) used December 20, 2024 as the eve."),
    "now": ("The FDA's letter for glepaglutide, NDA 218828, is dated December 19, 2024, and Zealand announced it that "
            "day at 2:58 PM ET, so the measured window ran past the news. The row has left the run-up study, and its "
            "figures leave the ZLDPF page and the study's totals with the next rebuild. It returns only when measured "
            "on the December 19 action."),
    "source": ("FDA Complete Response Letter, NDA 218828, December 19, 2024 "
               "(https://download.open.fda.gov/crl/CRL_NDA218828_20241219.pdf); Zealand Pharma company announcement "
               "No. 51/2024, December 19, 2024"),
}
if not any(e.get("page") == ZEAL["page"] and "NDA 218828" in e.get("now", "") for e in E_):
    E_.append(ZEAL)

ADD = (" Until December 22, 2026 the run-up study also counted this approval twice, once under each date; the "
       "February 28 row was removed that day and the study went from 1,162 decisions to 1,161.")
for e in E_:
    if e.get("page") == "/fda-decision/ASND-2026-02-28" and e.get("date") == "2026-12-22":
        if "counted this approval twice" not in e["now"]:
            e["now"] += ADD
        break
else:
    raise SystemExit("ASND-2026-02-28 entry not found")

json.dump(d, open(P, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"_corrections.json: {len(E_)} entries")
