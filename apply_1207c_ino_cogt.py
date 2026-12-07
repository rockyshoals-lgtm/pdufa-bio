# -*- coding: utf-8 -*-
"""apply_1207c_ino_cogt.py -- /corrections entries for the INO after-the-close note and the COGT SUMMIT page's
stale GIST sentence (quote audit, 2026-12-06 ET). The page changes are in _announced_after_close.json (read by
label_announcement_only_dates / sync_decision_runup_chip / build_decision_faq) and _event_trial_facts.json.
Idempotent. Facts only; not investment advice."""
import io
import json

TODAY = "2026-12-06"   # Eastern
E = [
    ("/fda-decision/INO-2026-10-30",
     "The VOCERYQ decision page gave INO's -21.9% October 30, 2026 close-to-close move as the stock's reaction to the FDA decision, until December 6, 2026.",
     "The FDA's press announcement posted at 4:32 PM ET and INOVIO's release at 6:01 PM ET on October 30, both after the 4:00 PM close, so that day's move came before the news. The page says so and no longer calls it the reaction.",
     "INOVIO press release, PR Newswire, October 30, 2026, 18:01 ET (https://www.prnewswire.com/news-releases/inovio-announces-fda-accelerated-approval-of-voceryq-an-immunotherapy-to-reduce-the-frequency-of-surgery-in-adults-with-recurrent-respiratory-papillomatosis-rrp-302925406.html); FDA press announcement, October 30, 2026"),
    ("/pdufa/COGT-bezuclastinib-summit",
     "The bezuclastinib NonAdvSM page said the GIST (PEAK) application's PDUFA date \"is November 30, 2026\", until December 6, 2026.",
     "The FDA approved the GIST application, as Ekitna, on November 24, 2026; the page says the November 30 date was the goal and that the GIST application is approved. The NonAdvSM date stays December 30, 2026.",
     "FDA oncology approval notification, November 24, 2026 (NDA 221283); Cogent 8-K, August 10, 2026"),
]
p = "_corrections.json"
cor = json.load(io.open(p, encoding="utf-8"))
for page, was, now, src in E:
    if not any(e.get("page") == page and e.get("date") == TODAY for e in cor["entries"]):
        cor["entries"].append({"date": TODAY, "page": page, "was": was, "now": now, "source": src})
io.open(p, "w", encoding="utf-8").write(json.dumps(cor, indent=1, ensure_ascii=False) + "\n")
print("apply_1207c_ino_cogt: done")
