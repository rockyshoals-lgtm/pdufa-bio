# -*- coding: utf-8 -*-
"""apply_1224zg_h1_days.py -- six decision pages' h1 give the FDA's day, not the first trading day after the news.

OMW 2026-12-24 (Eastern). tests/test_decision_dates_agree.py, which compares every decision page's title, h1, chart
and body with its own key facts, found six h1s that gave the page's address day as the decision. A page's address is
the first US trading day on or after the news, so after an after-close or weekend announcement it is neither the FDA's
day nor the announcement. The key facts, title and chart of each page already gave the right days; only the h1 was off:

  AXGN-2025-12-04   FDA Dec 3, 2025; announced Dec 3 after the close        h1 said 2025-12-04
  INCY-2025-01-16,  Niktimvo: no FDA day on public record; announced Jan 15, 2025 after the close
  SNDX-2025-01-16                                                             h1 said 2025-01-16
  RHHBY-2025-10-20  Gazyva lupus nephritis: FDA Oct 17, 2025; announced Sunday Oct 19   h1 said 2025-10-20
  RDY-2025-12-31    AVT03 CRL: FDA letter Dec 30, 2025; disclosed Dec 31      h1 said Dec 31, 2025
  TLX-2025-08-28    Zircaix CRL: FDA Aug 27, 2025; announced Aug 28           h1 said Aug 28, 2025

Idempotent. Facts only, not investment advice.
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
DAY = "2026-12-24"
LEG = r'(<h1>[A-Z][A-Z./ ]{0,12} FDA Decision <span class="g">[^<]{1,40}</span> · )%s(</h1>)'
FIX = {
    "AXGN-2025-12-04": (LEG % "2025-12-04", "2025-12-03 (first US trading day after the news: 2025-12-04)", "2025-12-04",
                        "2025-12-03, the FDA's day, and names December 4 as the first US trading day after the news"),
    "INCY-2025-01-16": (LEG % "2025-01-16", "announced 2025-01-15 (first US trading day after the news: 2025-01-16)",
                        "2025-01-16", "the January 15 announcement and names January 16 as the first US trading day "
                        "after the news; no public FDA record gives the FDA's day"),
    "RHHBY-2025-10-20": (LEG % "2025-10-20", "2025-10-17 (announced 2025-10-19; first US trading day 2025-10-20)",
                         "2025-10-20", "2025-10-17, the FDA's day, the Sunday announcement, and October 20 as the first "
                         "US trading day"),
    "RDY-2025-12-31": (r'(<h1>[^<]*<span class="g">FDA Complete Response Letter</span>: )Dec 31, 2025(</h1>)',
                       "Dec 30, 2025 (announced Dec 31)", "Dec 31, 2025",
                       "December 30, 2025, the day of the FDA's letter, and the December 31 disclosure"),
    "TLX-2025-08-28": (r'(<h1>[^<]*<span class="g">FDA Complete Response Letter</span>: )Aug 28, 2025(</h1>)',
                       "Aug 27, 2025 (announced Aug 28)", "Aug 28, 2025",
                       "August 27, 2025, the FDA's day, and the August 28 announcement"),
}
FIX["SNDX-2025-01-16"] = FIX["INCY-2025-01-16"]


def main():
    corr_p = os.path.join(HERE, "_corrections.json")
    corr = json.load(io.open(corr_p, encoding="utf-8"))
    have = {(e.get("page"), e.get("date"), e.get("was")) for e in corr["entries"]}
    np_ = nc = 0
    for slug, (rx, want, old, now) in FIX.items():
        p = os.path.join(SITE, "fda-decision", slug, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = re.sub(rx, lambda m: m.group(1) + want + m.group(2), doc)
        if new == doc:
            assert want in doc, f"{slug}: h1 not found"
        else:
            io.open(p, "w", encoding="utf-8", newline="").write(new)
            np_ += 1
        was = f"Its heading gave {old}, the first US trading day after the news, as the decision date."
        if (f"/fda-decision/{slug}", DAY, was) not in have:
            corr["entries"].append({"date": DAY, "page": f"/fda-decision/{slug}", "was": was,
                                    "now": f"The heading gives {now}, the same days as the page's key facts.",
                                    "source": "The page's own key facts (FDA decision date and Announced)."})
            nc += 1
    if nc:
        io.open(corr_p, "w", encoding="utf-8").write(json.dumps(corr, indent=1, ensure_ascii=False) + "\n")
    print(f"done: {np_} page(s), {nc} correction(s)")


if __name__ == "__main__":
    sys.exit(main())
