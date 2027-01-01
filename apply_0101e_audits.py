#!/usr/bin/env python3
"""apply_0101e_audits.py -- OMW standing audits, round 11 (devices, conferences, earnings), Jan 1, 2027. Idempotent.

Read 2027-01-01 about 10:00-11:00 UTC (5:00-6:00 AM ET; 2:00-3:00 AM PT on this machine's Pacific clock, CLAUDE.md
rule 1). Stored-copy times are the fetch tool's, in UTC. Times are as the pages print them (JPM session times are
Pacific). Facts only; not investment advice. Round 0101a (apply_0101a_audits.py) ran about six hours earlier; this
round does not repeat its reads except where noted.

A. DEVICE APPROVALS (no data change)
   1. openFDA still at its Dec 14 load: pma.json decision_date Dec 1-31, 2026: meta.last_updated "2026-12-14", 91
      records, newest 2026-12-11. 510(k) Dec 10-31: last_updated "2026-12-14", newest 2026-12-13.
      FDA 2026 Device Approvals page: "Content current as of 12/15/2026", Galleri P260005 only (already listed).
   2. Evolus (EOLS) Evolysse Sculpt: Evolus announced FDA approval on Dec 29, 2026 (investors.evolus.com release:
      "has approved Evolysse Sculpt injectable hyaluronic acid (HA) gel product for cheek augmentation"; no PMA number
      or decision date; "Developed by Symatese"). The FDA record page for P240022 (Symatese; stored copy 2027-01-01
      06:37 UTC) lists supplements S001, S003, S004, S005, S007 and no Sculpt entry.
      InspireMD (NSPR) original CGuard: 8-K EX-99.1 dated Dec 28, 2026 ("has approved the Company's original CGuard
      Carotid Stent System for use in carotid artery stenting"); no PMA number or decision date. The FDA record page
      for P240029 available to the fetch tool is a Nov 16 stored copy.
      device_fda_records_manual.json admits a row only from the FDA's own record page, "never from a press release
      alone", so neither is added. Both stay leads until openFDA or an FDA record page carries them.
   3. device_milestones.json (13 rows): searches found no decision or new timing for ADGM vCLAS, SSII SSi Mantra,
      ELUT NXT-41x, BBNX iLet T2D, GUTS Revita, BCDA Helix, IART SurgiMend/DuraSorb, EW (four), COCH Acclaim.

B. CONFERENCES
   Dates re-read on the organisers: JPM "The 45th Annual Healthcare Conference will take place on January 11-14, 2027
   in San Francisco, California" (jpmorgan.com, stored 2027-01-01 07:59 UTC). WORLDSymposium: "January 31, 2027: The
   Patient Voice", "February 1-4, 2027: Research Meeting", Manchester Grand Hyatt, San Diego (site keeps Jan 31-Feb 4,
   as in earlier rounds). ASCO GU Feb 11-13, 2027, Moscone West (moscone.com; asco.org failed to load). ISC Feb 10-12,
   2027, George R. Brown Convention Center, Houston (heart.org). Tandem Feb 17-20, 2027, Orlando (cibmtr.org).
   AAAAI Feb 19-22, 2027, New Orleans (aaaai.org). All as listed.

   1. Writes catalysts_out/conference_presenters_VERIFIED_2027-01-01.csv, four JPM 2027 presenters:
      WAT  Waters Corporation, Tue Jan 12, 2027, 7:30 AM PT (10:30 AM ET) (PR Newswire, Dec 28, 2026, 16:05 ET)
           https://www.prnewswire.com/news-releases/waters-corporation-to-present-at-the-jp-morgan-2027-healthcare-conference-on-tuesday-january-12-2027-302975398.html
      BAX  Baxter International, Mon Jan 11, 2027, 3:00 PM PST (Baxter investor event page)
           https://investor.baxter.com/investors/events-and-news/events/event-details/2027/JP-Morgan-Healthcare-Conference-2027-SYKVuZZS4H/default.aspx
      DNLI Denali Therapeutics, Tue Jan 12, 2027, 3:00-3:40 PM PST (Denali events page)
           https://denalitherapeutics.gcs-web.com/events
      NVS  Novartis, Mon Jan 11, 2027, 8:15am PST, CEO Vas Narasimhan (Novartis event page, now consistent: "January 11
           - 14, 2027", "45th Annual J.P. Morgan Healthcare Conference"; round 1231c held it while the page read 2026)
           https://www.novartis.com/events/jp-morgan-healthcare-conference-2027
      Left out: Intuitive (ISRG): its events page lists "INTUITIVE at J.P. Morgan Healthcare Conference", "01/13/27",
      "9:00 AM PST" (two-digit year only, no month word; the presenter test needs the edition year or month in the
      quote); lead until a release. Genmab, Sanofi, Royalty Pharma: no 2027 own-source time found (Sanofi's page is the
      2026 edition; Genmab's financial calendar lists no JPM). Mettler-Toledo, AptarGroup, Fresenius Medical Care,
      McKesson, Cardinal Health: outside the drug, biotech, device and life-science-tools scope used so far.
   2. Six live JPM rows read on aggregator copies are re-pointed to the original release. Presenter, day and time match
      in all six, so only filing_url, retrieved_at and review_note change (no _corrections.json entry: no published
      fact changes):
      In conference_presenters_VERIFIED_2026-12-23.csv:
      SEPN https://www.globenewswire.com/news-release/2026/12/22/3426432/0/en/septerna-to-present-at-45th-annual-j-p-morgan-healthcare-conference.html
           (Dec 22, 2026 16:01 ET; Tue Jan 12, 2027 2:15 p.m. PT; Jeffrey Finer)
      INCY https://investor.incyte.com/news-releases/news-release-details/incyte-present-upcoming-investor-conference-36
           (Dec 22, 2026 8:00 AM EST; Mon Jan 11, 2027 1:30 p.m. PT (4:30 p.m. ET))
      SRPT https://investorrelations.sarepta.com/news-releases/news-release-details/sarepta-therapeutics-present-45th-annual-jp-morgan-healthcare
           (12/17/26 8:30 AM EST; Mon Jan 11, 2027 11:15 a.m. ET / 8:15 a.m. PT; senior management)
      RGNX https://regenxbio.gcs-web.com/news-releases/news-release-details/regenxbio-present-45th-annual-jp-morgan-healthcare-conference
           (Dec 17, 2026 7:05 AM EST; Wed Jan 13, 2027 8:15 a.m. PT)
      PTCT https://www.prnewswire.com/news-releases/ptc-therapeutics-to-present-at-the-45th-annual-jp-morgan-healthcare-conference-302970108.html
           (Dec 17, 2026 08:00 ET; Mon Jan 11, 2027 9 a.m. PST / 12 p.m. EST; CEO Matthew B. Klein)
      In conference_presenters_VERIFIED_2026-12-31d.csv:
      CBLL https://www.globenewswire.com/news-release/2026/12/28/3427860/0/en/ceribell-to-participate-in-the-45th-annual-j-p-morgan-healthcare-conference.html
           (Dec 28, 2026 16:05 ET; Wed Jan 13, 2027 7:30 am PST; Jane Chao)

C. EARNINGS (no data change)
   Werewolf -> Ambros lead closed: already done in round 1230a (status.HOWL "ended", /ticker/HOWL names Ambros
   Therapeutics, AMBX). Ambros release re-read (GlobeNewswire, Dec 28, 2026 16:05 ET): "under the new ticker symbol
   AMBX", trading "on the Nasdaq Global Select Market on December 29, 2026". Matches.
   GMAB Feb 10, 2027 re-read on Genmab's financial calendar (stored 2027-01-01 05:06 UTC): "Publication of the Annual
   Report for 2026 (after 5:00 PM CET)", call 6:00 pm CET. As listed. No newly announced Q4 2026 report day for a
   tracked company found since round 0101a (searches; Jan 1 is a US holiday). No name or ticker change found.
"""
import csv
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CO = os.path.join(HERE, "catalysts_out")
OUT = os.path.join(CO, "conference_presenters_VERIFIED_2027-01-01.csv")
F1223 = os.path.join(CO, "conference_presenters_VERIFIED_2026-12-23.csv")
F1231D = os.path.join(CO, "conference_presenters_VERIFIED_2026-12-31d.csv")
COLS = ["ticker", "cik", "company", "conference", "conf_start", "drug", "pres_type", "filing_url", "accession",
        "filed", "matched_sentence", "retrieved_at", "reviewer", "review_note"]
REV = "OMW thread 2027-01-01 (ET) audit agent (round 0101e)"
TAIL = (" CIK from the SEC company_tickers.json copy cached in the repo; quotes are fragments returned by the fetch "
        "tool, joined with ' ... ' where the tool split a sentence; retrieved_at is the fetch tool's stored-copy time, "
        "or the read time where the tool gave none.")
PAGE = (" Company events page, not a press release (as TAK and ROIV in VERIFIED_2026-12-31d); filed = the day read.")


def row(**k):
    base = dict(conference="JPM", conf_start="2027-01-11", drug="", pres_type="presentation", accession="",
                reviewer=REV)
    base.update(k)
    return base


ROWS = [
    row(ticker="WAT", cik="1000697", company="Waters Corporation",
        filing_url="https://www.prnewswire.com/news-releases/waters-corporation-to-present-at-the-jp-morgan-2027-"
                   "healthcare-conference-on-tuesday-january-12-2027-302975398.html",
        filed="2026-12-28",
        matched_sentence="Udit Batra, Ph.D., Waters President and Chief Executive Officer, will present ... on Tuesday, "
                         "January 12, 2027, at 7:30 AM Pacific Time (10:30 AM Eastern Time)",
        retrieved_at="2026-12-29T15:04:00Z",
        review_note="NYSE: WAT (as stated); Tue Jan 12, 2027 7:30 AM PT / 10:30 AM ET (as stated); presenter Udit "
                    "Batra, Ph.D., President and CEO; headline \"Waters Corporation to Present at the J.P. Morgan 2027 "
                    "Healthcare Conference on Tuesday, January 12, 2027\"; dateline MILFORD, Mass., Dec. 28, 2026 "
                    "/PRNewswire/, posted Dec 28, 2026, 16:05 ET; read on PR Newswire." + TAIL),
    row(ticker="BAX", cik="10456", company="Baxter International Inc.",
        filing_url="https://investor.baxter.com/investors/events-and-news/events/event-details/2027/"
                   "JP-Morgan-Healthcare-Conference-2027-SYKVuZZS4H/default.aspx",
        filed="2027-01-01",
        matched_sentence="J.P. Morgan Healthcare Conference ... January 11, 2027 ... 3:00 PM PST",
        retrieved_at="2027-01-01T10:10:00Z",
        review_note="NYSE: BAX; Mon Jan 11, 2027 3:00 PM PST (= 6:00 PM ET), as listed on Baxter's own investor event "
                    "page (the page address names the 2027 event); presenter not named; webcast link on the page."
                    + PAGE + TAIL),
    row(ticker="DNLI", cik="1714899", company="Denali Therapeutics Inc.",
        filing_url="https://denalitherapeutics.gcs-web.com/events",
        filed="2027-01-01",
        matched_sentence="J.P. Morgan 2027 Healthcare ... Jan 12, 2027 | 3:00 PM to 3:40 PM PST",
        retrieved_at="2026-12-22T05:42:00Z",
        review_note="Nasdaq: DNLI; Tue Jan 12, 2027 3:00-3:40 PM PST (= 6:00 PM ET), the one upcoming event on "
                    "Denali's own events page, with webcast registration; presenter not named." + PAGE + TAIL),
    row(ticker="NVS", cik="1114448", company="Novartis AG",
        filing_url="https://www.novartis.com/events/jp-morgan-healthcare-conference-2027",
        filed="2027-01-01",
        matched_sentence="January 11 - 14, 2027 ... 45th Annual J.P. Morgan Healthcare Conference ... Novartis CEO, Vas "
                         "Narasimhan, will present the company growth strategy at 8:15am PST on Monday, January 11.",
        retrieved_at="2026-12-31T11:47:00Z",
        review_note="NYSE: NVS (Novartis ADS); Mon Jan 11, 2027 8:15am PST (= 11:15 AM ET); presenter Vasant (Vas) "
                    "Narasimhan, CEO; Novartis's own event page for the 45th Annual conference, San Francisco (read "
                    "through its .md rendering). Round 1231c held Novartis because the page then read \"January 11, "
                    "2026\" in one place; the page now reads 2027 throughout. The page also lists two media events "
                    "(Endpoints panel, Fierce interview, Tue Jan 12) that are not company presentations." + PAGE
                    + TAIL),
]

RE = " Re-read 2027-01-01 on the original release (aggregator copy replaced); presenter, day and time match."
FIX = {
    F1223: {
        "SEPN": dict(
            filing_url="https://www.globenewswire.com/news-release/2026/12/22/3426432/0/en/septerna-to-present-at-"
                       "45th-annual-j-p-morgan-healthcare-conference.html",
            retrieved_at="2026-12-28T14:31:00Z",
            review_note="Nasdaq: SEPN (as stated); Tue Jan 12, 2027 2:15 p.m. PT (= 5:15 p.m. ET); presenter Jeffrey "
                        "Finer, M.D., Ph.D., CEO and co-founder; dateline SOUTH SAN FRANCISCO, Calif., Dec. 22, 2026 "
                        "(GLOBE NEWSWIRE), byline December 22, 2026 16:01 ET; read on GlobeNewswire." + RE + TAIL),
        "INCY": dict(
            filing_url="https://investor.incyte.com/news-releases/news-release-details/incyte-present-upcoming-"
                       "investor-conference-36",
            retrieved_at="2027-01-01T03:31:00Z",
            review_note="Nasdaq: INCY (as stated); Mon Jan 11, 2027 1:30 p.m. PT / 4:30 p.m. ET (as stated); presenter "
                        "not named; headline \"Incyte to Present at Upcoming Investor Conference\"; dateline WILMINGTON, "
                        "Del.--(BUSINESS WIRE)--Dec. 22, 2026, released December 22, 2026 at 8:00 AM EST; read on "
                        "Incyte's own IR site." + RE + TAIL),
        "SRPT": dict(
            filing_url="https://investorrelations.sarepta.com/news-releases/news-release-details/sarepta-therapeutics-"
                       "present-45th-annual-jp-morgan-healthcare",
            retrieved_at="2027-01-01T10:15:00Z",
            review_note="NASDAQ: SRPT (as stated); Mon Jan 11, 2027 8:15 a.m. PT / 11:15 a.m. ET (as stated); senior "
                        "management presents (no one named); dateline CAMBRIDGE, Mass.--(BUSINESS WIRE)--Dec. 17, 2026, "
                        "released 12/17/26 8:30 AM EST; read on Sarepta's own IR site." + RE + TAIL),
        "RGNX": dict(
            filing_url="https://regenxbio.gcs-web.com/news-releases/news-release-details/regenxbio-present-45th-"
                       "annual-jp-morgan-healthcare-conference",
            retrieved_at="2027-01-01T10:15:00Z",
            review_note="Nasdaq: RGNX (as stated); Wed Jan 13, 2027 8:15 a.m. PT (= 11:15 a.m. ET); presenter not "
                        "named; headline \"REGENXBIO to Present at the 45th Annual J.P. Morgan Healthcare Conference\"; "
                        "dateline ROCKVILLE, Md., Dec. 17, 2026 /PRNewswire/, released Dec 17, 2026 at 7:05 AM EST; "
                        "read on REGENXBIO's own IR site." + RE + TAIL),
        "PTCT": dict(
            filing_url="https://www.prnewswire.com/news-releases/ptc-therapeutics-to-present-at-the-45th-annual-jp-"
                       "morgan-healthcare-conference-302970108.html",
            retrieved_at="2026-12-21T20:48:00Z",
            review_note="NASDAQ: PTCT (as stated); Mon Jan 11, 2027 9 a.m. PST / 12 p.m. EST (as stated); presenter "
                        "CEO Matthew B. Klein, M.D.; dateline WARREN, N.J., Dec. 17, 2026 /PRNewswire/, posted Dec 17, "
                        "2026, 08:00 ET; read on PR Newswire." + RE + TAIL),
    },
    F1231D: {
        "CBLL": dict(
            filing_url="https://www.globenewswire.com/news-release/2026/12/28/3427860/0/en/ceribell-to-participate-in-"
                       "the-45th-annual-j-p-morgan-healthcare-conference.html",
            retrieved_at="2027-01-01T08:16:00Z",
            review_note="Nasdaq: CBLL (as stated); Wed Jan 13, 2027 7:30 am PST / 10:30 am EST (as stated); presenter "
                        "Jane Chao, Ph.D., co-founder and CEO; dateline SUNNYVALE, Calif., Dec. 28, 2026 (GLOBE "
                        "NEWSWIRE), byline December 28, 2026 16:05 ET; read on GlobeNewswire." + RE + TAIL),
    },
}


def render(rows, cols, term):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator=term)
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def write_if(path, new):
    old = io.open(path, encoding="utf-8", newline="").read() if os.path.exists(path) else None
    if old != new:
        io.open(path, "w", encoding="utf-8", newline="").write(new)
        return True
    return False


def fix_file(path, fixes):
    raw = io.open(path, encoding="utf-8", newline="").read()
    term = "\r\n" if "\r\n" in raw else "\n"
    rows = list(csv.DictReader(io.StringIO(raw)))
    cols = list(rows[0].keys())
    assert render(rows, cols, term) == raw, f"{path}: csv round-trip not exact"
    done = set()
    for r in rows:
        t = r["ticker"]
        if t in fixes and r["conference"] == "JPM" and r["conf_start"] == "2027-01-11":
            r.update(fixes[t])
            done.add(t)
    missing = set(fixes) - done
    assert not missing, f"{path}: rows not found {missing}"
    return write_if(path, render(rows, cols, term))


def main():
    changed = []
    if write_if(OUT, render(ROWS, COLS, "\n")):
        changed.append(os.path.relpath(OUT, HERE))
    for path, fixes in FIX.items():
        if fix_file(path, fixes):
            changed.append(os.path.relpath(path, HERE) + " (" + ", ".join(sorted(fixes)) + " re-sourced)")
    print("changed:" if changed else "no change")
    for c in changed:
        print(" ", c)


if __name__ == "__main__":
    main()
