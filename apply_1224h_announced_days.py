"""2026-12-24 (OMW): announcement days given as a page's slug, not the day the page says the sponsor announced.

A decision page's slug is the first US trading day on or after the news, so an after-close or market-closed release keys
to a later day; the page's own "Announced" fact keeps the release's day (announced_day.py). build_ticker_hubs.py named
the slug as the announcement in each hub's decision history. With PRs 821 and 841 moving five pages to their first trading
day, the next rebuild would also have printed "(announced Nov 3, 2025)" on /ticker/ALVO for Alvotech's Sunday Nov 2
release, and likewise on BIIB, MRNA, PHAR and REGN. The builder now reads the page's Announced fact.

Also logs two drug-page rows PR 842 re-dated (the red team's follow-up): axatilimab and Joenja/leniolisib.

This script only writes /corrections entries (idempotent); the pages come from the builders.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402  (RULE 1)

DAY = eastern_today().isoformat()
CORR = os.path.join(HERE, "_corrections.json")
BASE = "https://www.pdufa.bio/fda-decision/"

HUBS = [  # (ticker, decision page, was, now)
    ("AXGN", "AXGN-2025-12-04", "Avance Nerve Graft approval: \"Dec 3, 2025 (announced Dec 4, 2025)\".",
     "Axogen announced the approval on December 3, 2025, after the close, the same day the FDA acted. December 4 is "
     "the first trading day after the release, which keys the decision page."),
    ("GSK", "GSK-2025-02-18", "Penmenvy approval: \"Feb 14, 2025 (announced Feb 18, 2025)\".",
     "GSK's US release (Business Wire) is dated February 14, 2025, the FDA's day, so the row shows February 14 alone. "
     "February 18 is the first US trading day after it (February 17 was a market holiday)."),
    ("INCY", "INCY-2025-01-16", "Niktimvo vials approval: \"Jan 16, 2025 (announced; no public FDA record of the day)\".",
     "The approval was announced on January 15, 2025, after the close; the FDA's action day is not on a public FDA "
     "record. January 16 is the first trading day after the release."),
    ("SNDX", "SNDX-2025-01-16", "Niktimvo vials approval: \"Jan 16, 2025 (announced; no public FDA record of the day)\".",
     "The approval was announced on January 15, 2025, after the close; the FDA's action day is not on a public FDA "
     "record. January 16 is the first trading day after the release."),
    ("REGN", "REGN-2025-04-21", "EYLEA HD extended-dosing Complete Response Letter: \"Apr 17, 2025 (announced Apr 21, 2025)\".",
     "Regeneron announced the letter on April 18, 2025, Good Friday, when US markets were closed. April 21 is the first "
     "trading day after it."),
    ("RHHBY", "RHHBY-2025-10-20", "Gazyva lupus nephritis approval: \"Oct 17, 2025 (announced Oct 20, 2025)\".",
     "Roche announced the approval on Sunday, October 19, 2025. October 20 is the first trading day after it."),
    ("RYTM", "RYTM-2026-03-20", "IMCIVREE approval: \"Mar 19, 2026 (announced Mar 20, 2026)\".",
     "Rhythm announced the approval on March 19, 2026, after the close, the same day the FDA acted. March 20 is the "
     "first trading day after the release."),
]
PAGES = [  # (decision page, was, now, source): the page's own Announced fact, corrected at the source
    ("GSK-2025-02-18",
     "Said GSK announced the Penmenvy approval on Saturday, February 15, 2025, from London.",
     "GSK's US release on Business Wire is dated Friday, February 14, 2025, the FDA's day; the London release is dated "
     "February 15. February 17 was a US market holiday, so February 18 stays the first trading day measured.",
     "https://www.businesswire.com/news/home/20250214551710/en"),
    ("NVAX-2025-05-19",
     "Said Novavax announced the NUVAXOVID approval on May 16, 2025, per its 8-K.",
     "Novavax's press release is dated May 19, 2025, and its 8-K was filed that day at 7:34 AM ET; May 16, the FDA's "
     "day, is the 8-K's date of report.",
     "https://www.sec.gov/Archives/edgar/data/1000694/000110465925050226/"),
]
DRUGS = [  # (drug page, decision page, was, now)
    ("axatilimab", "INCY-2025-01-16",
     "The Niktimvo vials approval was listed as \"FDA decision · Jan 16, 2025\".",
     "January 16, 2025 is the first trading day after Incyte and Syndax announced the approval on January 15, after "
     "the close; the FDA's action day is not on a public FDA record. The row now reads \"announced Jan 15, 2025\"."),
    ("joenja", "PHAR-2026-02-02",
     "The pediatric Complete Response Letter was listed as \"FDA decision · Feb 1, 2026\", as if the FDA acted that "
     "day.",
     "February 1, 2026 is the day Pharming announced the letter; its release does not give the FDA's action day and "
     "the letter is not in the FDA's public file. The row now reads \"announced Feb 1, 2026\"."),
    ("leniolisib", "PHAR-2026-02-02",
     "The pediatric Complete Response Letter was listed as \"FDA decision · Feb 1, 2026\", as if the FDA acted that "
     "day.",
     "February 1, 2026 is the day Pharming announced the letter; its release does not give the FDA's action day and "
     "the letter is not in the FDA's public file. The row now reads \"announced Feb 1, 2026\"."),
]


def entries():
    out = [{"date": DAY, "page": f"/ticker/{t}", "was": f"The decision history listed the {w}",
            "now": n, "source": BASE + k} for t, k, w, n in HUBS]
    out += [{"date": DAY, "page": f"/fda-decision/{k}", "was": w, "now": n, "source": u} for k, w, n, u in PAGES]
    out += [{"date": DAY, "page": f"/drug/{s}", "was": w, "now": n, "source": BASE + k} for s, k, w, n in DRUGS]
    return out


SITE = os.path.join(HERE, "pdufa_site_src")
PATCH = {
    "GSK-2025-02-18": [
        ("was approved on February 14, 2025 (announced February 15, 2025)", "was approved on February 14, 2025"),
        ("&middot; Announcement February 15, 2025 &middot;", "&middot; Announcement February 14, 2025 &middot;"),
        ("GSK announced it on Saturday, February 15 from London, and Monday, February 17 was a US market holiday",
         "GSK's US release is dated Friday, February 14 and its London release Saturday, February 15; Monday, February "
         "17 was a US market holiday"),
        ("GSK's release is dated February 15, 2025 (<a",
         "GSK's US release (Business Wire) is dated February 14, 2025 and its London release February 15, 2025 (<a"),
        ("The sponsor announced it on February 15, 2025.", "The sponsor announced it the same day."),
        ("The company announced it on February 15, 2025.", "The company announced it the same day."),
        ("<b>2025-02-15, a Saturday, London; February 17 was a US market holiday</b>",
         "<b>2025-02-14, GSK&#x27;s US release (Business Wire); London release February 15; February 17 was a US "
         "market holiday</b>"),
        ("(announced 2/15/25, a Saturday, London; February 17 was a US market holiday; FDA action 2/14/25)",
         "(announced 2/14/25, GSK&#x27;s US release; London release 2/15/25; February 17 was a US market holiday; FDA "
         "action 2/14/25)"),
    ],
    "NVAX-2025-05-19": [
        ("was approved on May 16, 2025 (announced May 16, 2025)", "was approved on May 16, 2025 (announced May 19, 2025)"),
        ("Announcement May 16, 2025 (Novavax 8-K, May 2025 (approval announced May 16, 2025))",
         "Announcement May 19, 2025 (Novavax 8-K, filed May 19, 2025, 7:34 AM ET; date of report May 16)"),
        (">Novavax 8-K, May 2025 (approval announced May 16, 2025)</a>",
         ">Novavax 8-K, filed May 19, 2025 (date of report May 16, 2025)</a>"),
        ("(announced 5/16/25, per the Novavax 8-K; press release 2025-05-19; FDA action 5/16/25)",
         "(announced 5/19/25, Novavax 8-K filed 7:34 AM ET and press release; FDA action 5/16/25)"),
        ("<b>2025-05-16 per the Novavax 8-K; press release 2025-05-19</b>",
         "<b>2025-05-19, Novavax 8-K filed 7:34 AM ET and press release (the 8-K&#x27;s date of report is May 16)</b>"),
        ("The sponsor announced it the same day.", "The sponsor announced it on May 19, 2025."),
    ],
}
LEDGER = {"GSK-2025-02-18": {"announced": "2025-02-14, GSK's US release (Business Wire); London release February 15; "
                                          "February 17 was a US market holiday"},
          "NVAX-2025-05-19": {"announced": "2025-05-19, Novavax 8-K filed 7:34 AM ET and press release (the 8-K's date "
                                           "of report is May 16)",
                              "source_label": "Novavax 8-K, filed May 19, 2025 (date of report May 16, 2025)"}}


def patch_pages():
    n = 0
    for k, reps in PATCH.items():
        p = os.path.join(SITE, "fda-decision", k, "index.html")
        doc = io.open(p, encoding="utf-8").read()
        new = doc
        for a, b in reps:
            new = new.replace(a, b)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            n += 1
    vp = os.path.join(HERE, "_decision_verification.json")
    raw = io.open(vp, encoding="utf-8").read()
    v = json.loads(raw)
    ch = 0
    for k, f in LEDGER.items():
        ev = v["results"][k]["evidence"]
        for kk, vv in f.items():
            if ev.get(kk) != vv:
                ev[kk] = vv
                ch += 1
    if ch:
        io.open(vp, "w", encoding="utf-8").write(json.dumps(v, ensure_ascii=False, indent=1) + "\n")
    print(f"pages patched: {n}; ledger fields: {ch}")


def main():
    patch_pages()
    corr = json.load(io.open(CORR, encoding="utf-8"))
    have = {(e.get("page"), e.get("was")) for e in corr["entries"]}
    new = [e for e in entries() if (e["page"], e["was"]) not in have]
    corr["entries"].extend(new)
    if new:
        with io.open(CORR, "w", encoding="utf-8") as fh:
            json.dump(corr, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    print(f"done: {len(new)} correction(s)")


if __name__ == "__main__":
    sys.exit(main())
