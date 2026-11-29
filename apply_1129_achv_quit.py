# -*- coding: utf-8 -*-
"""apply_1129_achv_quit.py -- Achieve Life Sciences now trades as QUIT; /ticker/ACHV says so (red-teamed 2026-11-29).

Achieve's Nov 9, 2026 release (GlobeNewswire): "Achieve Life Sciences Becomes AchieveRx, The Quit Company, and Will
Trade Under the Ticker QUIT" ... "The Company's common stock is expected to begin trading on Nasdaq under the new
ticker symbol QUIT on November 10, 2026." Its Nov 10, 2026 Q3 release names the company "(Nasdaq: QUIT)". The site kept
showing only ACHV. Same treatment as Karyopharm (KPTI -> KPTIQ): the hub keeps the ACHV address, states the current
listing, /ticker/QUIT redirects permanently to /ticker/ACHV, and /corrections records the change.

Idempotent. Facts only, not investment advice.   python apply_1129_achv_quit.py
"""
import io
import json

L, V, C = "ticker_listing.json", "pdufa_site_src/vercel.json", "_corrections.json"
SRC = ("https://www.globenewswire.com/news-release/2026/11/09/3398360/0/en/achieve-life-sciences-becomes-achieverx-"
       "the-quit-company-and-will-trade-under-the-ticker-quit.html")
CTX = ("https://www.globenewswire.com/news-release/2026/11/10/3399420/0/en/achieverx-reports-third-quarter-2026-"
       "financial-results-and-provides-business-updates.html")
ENTRY = {
    "current": "QUIT", "venue": "Nasdaq", "former": "Nasdaq: ACHV", "since": "2026-11-09",
    "source": ("Achieve Life Sciences press release, Nov 9, 2026 (GlobeNewswire): its common stock is expected to begin "
               "trading on Nasdaq under the new ticker symbol QUIT on November 10, 2026"),
    "source_url": SRC,
    "context": ("The company now does business as AchieveRx, The Quit Company; its Nov 10, 2026 third-quarter release "
                "gives Nasdaq: QUIT"),
    "context_url": CTX,
}
CORR = {
    "date": "2026-11-29", "page": "/ticker/ACHV",
    "was": "Achieve Life Sciences' page showed only the ticker ACHV, its former Nasdaq symbol.",
    "now": ("The page now says the company trades on Nasdaq as QUIT (doing business as AchieveRx), as its Nov 9, 2026 "
            "release states, and /ticker/QUIT leads to it. The page keeps the ACHV address so existing links still work."),
    "source": "Achieve Life Sciences press release, Nov 9, 2026 (GlobeNewswire)",
}


def main():
    lst = json.load(io.open(L, encoding="utf-8"))
    if lst.get("ACHV") != ENTRY:
        lst["ACHV"] = ENTRY
        io.open(L, "w", encoding="utf-8").write(json.dumps(lst, indent=1, ensure_ascii=False) + "\n")
        print("listing: ACHV -> QUIT")
    cfg = json.load(io.open(V, encoding="utf-8"))
    red = cfg["redirects"]
    if any(r.get("source") == "/ticker/QUIT" for r in red):
        assert any(r.get("source") == "/ticker/QUIT" and r.get("destination") == "/ticker/ACHV" for r in red)
    else:
        red.append({"source": "/ticker/QUIT", "destination": "/ticker/ACHV", "permanent": True})
        io.open(V, "w", encoding="utf-8").write(json.dumps(cfg, indent=1, ensure_ascii=False))
        print("redirect: /ticker/QUIT -> /ticker/ACHV")
    c = json.load(io.open(C, encoding="utf-8"))
    if not any(e.get("page") == "/ticker/ACHV" and "QUIT" in str(e.get("now")) for e in c["entries"]):
        c["entries"].append(CORR)
        io.open(C, "w", encoding="utf-8").write(json.dumps(c, indent=1, ensure_ascii=False) + "\n")
        print("correction added")


if __name__ == "__main__":
    main()
