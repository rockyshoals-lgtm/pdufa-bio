#!/usr/bin/env python3
"""apply_1228d_earnings.py -- OMW earnings currency audit, Dec 28, 2026 (Eastern). Idempotent.

Changes to _earnings_manual.json, each with one _corrections.json entry (date 2026-12-28):

1. status.KPTI (kind "note"): the page said only that Karyopharm filed for Chapter 11 on Nov 2, 2026. Karyopharm's
   Form 8-K (date of report December 16, 2026, signed December 18, 2026),
   https://www.sec.gov/Archives/edgar/data/0001503802/000119312526502199/d832639d8k.htm , says:
   "On November 11, 2026, trading of the registrant's common stock was suspended on the Nasdaq Global Select Market"
   / "(\"Nasdaq\"), and the common stock began trading on The Pink Limited Market under the symbol \"KPTIQ.\"" /
   "On December 16, 2026, Nasdaq filed a Form 25-NSE with the Securities and Exchange Commission" / "and the delisting
   will become effective at the opening of the trading session on December 28, 2026."
   Plan confirmation is "scheduled for January 11, 2027 at 9:00 a.m. (Central Time)", with Ayrmid Ltd. named the
   successful bidder. The note now states the suspension, the KPTIQ symbol and the delisting date, sourced to the 8-K.
   It stays kind "note" (quoted over the counter, as BCAB and CASI are), so nothing else on the page changes.

2. names.NVS = "Novartis AG": the page printed "Novartis Ag" (the feed's capitalisation). Novartis's own investor
   event calendar, https://www.novartis.com/investors/event-calendar , which lists "Feb 03, 2027 Novartis 2026
   Financial Results", carries "(c) 2026 Novartis AG".

HOWL is left alone (another session handles the Werewolf / Ambros merger).
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(HERE, "_earnings_manual.json")
CORR = os.path.join(HERE, "_corrections.json")

K8 = "https://www.sec.gov/Archives/edgar/data/0001503802/000119312526502199/d832639d8k.htm"
KPTI = {
    "kind": "note",
    "date": "2026-12-28",
    "line": "Karyopharm Therapeutics said in a Form 8-K signed December 18, 2026 that trading of its common stock on "
            "Nasdaq was suspended on November 11, 2026, that the stock began trading on The Pink Limited Market under "
            "the symbol KPTIQ, and that its Nasdaq delisting becomes effective at the opening of trading on December "
            "28, 2026. The filing names Ayrmid Ltd. the successful bidder in Karyopharm's Chapter 11 case and says "
            "confirmation of the plan is scheduled for January 11, 2027.",
    "url": K8,
    "link_text": "Form 8-K",
    "read_by_hand": "2026-12-28: Karyopharm 8-K (date of report December 16, 2026, signed December 18, 2026), cover "
                    "footnote 1: \"On November 11, 2026, trading of the registrant's common stock was suspended on the "
                    "Nasdaq Global Select Market\" / \"and the common stock began trading on The Pink Limited Market "
                    "under the symbol \"KPTIQ.\"\" / \"On December 16, 2026, Nasdaq filed a Form 25-NSE with the "
                    "Securities and Exchange Commission\" / \"and the delisting will become effective at the opening of "
                    "the trading session on December 28, 2026.\" Item 8.01: Ayrmid Ltd. designated the successful "
                    "bidder; plan confirmation \"scheduled for January 11, 2027 at 9:00 a.m. (Central Time)\". "
                    "Earlier note (Nov 2, 2026 release, finviz.com copy): \"Karyopharm has filed voluntary petitions "
                    "under Chapter 11 of the U.S. Bankruptcy Code\" / \"which provides for a merger between Ayrmid Ltd. "
                    "(\"Ayrmid\") and a reorganized Karyopharm\".",
}
NVS_NAME = "Novartis AG"

ENTRIES = [
    {"date": "2026-12-28", "page": "/earnings/KPTI",
     "was": "The KPTI earnings page said only that Karyopharm Therapeutics had filed for Chapter 11 on November 2, 2026, "
            "under a planned merger with Ayrmid Ltd. It did not say that Nasdaq suspended trading in the stock on "
            "November 11, 2026.",
     "now": "The page states, from Karyopharm's Form 8-K signed December 18, 2026, that Nasdaq trading was suspended on "
            "November 11, 2026, that the stock trades on The Pink Limited Market as KPTIQ, and that the Nasdaq "
            "delisting takes effect at the open on December 28, 2026.",
     "source": K8},
    {"date": "2026-12-28", "page": "/earnings/NVS",
     "was": "The NVS earnings page named the company \"Novartis Ag\".",
     "now": "It names the company Novartis AG, as Novartis names itself.",
     "source": "https://www.novartis.com/investors/event-calendar"},
]


def main():
    raw = io.open(MANUAL, encoding="utf-8").read()
    m = json.loads(raw)
    ch = False
    if m["status"].get("KPTI") != KPTI:
        m["status"]["KPTI"] = KPTI
        ch = True
    if m["names"].get("NVS") != NVS_NAME:
        m["names"]["NVS"] = NVS_NAME
        ch = True
    if ch:
        io.open(MANUAL, "w", encoding="utf-8").write(json.dumps(m, indent=1, ensure_ascii=False) +
                                                     ("\n" if raw.endswith("\n") else ""))
        print("_earnings_manual.json: KPTI note, NVS name")
    raw = io.open(CORR, encoding="utf-8").read()
    c = json.loads(raw)
    have = {(e.get("date"), e.get("page")) for e in c["entries"]}
    add = [e for e in ENTRIES if (e["date"], e["page"]) not in have]
    if add:
        c["entries"].extend(add)
        io.open(CORR, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) +
                                                   ("\n" if raw.endswith("\n") else ""))
        print(f"_corrections.json: {len(add)} entries")
    print("apply_1228d_earnings: done")


if __name__ == "__main__":
    main()
