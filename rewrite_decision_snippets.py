# -*- coding: utf-8 -*-
"""rewrite_decision_snippets.py -- decision-page titles/descriptions must ANSWER, not name.

SEO audit 2026-09-02b: /fda-decision/RARE-2026-08-19 sat at position 3.70 with ZERO
clicks from 10 impressions -- position 3.7 should convert at 8-12%. The description read
"Ultragenyx Pharmaceutical Inc. (RARE) FDA decision Aug 19, 2026: Approved." -- it names
the page instead of answering the query. The audit's test: does the snippet answer, or
just label? And the timing lever: decision pages are entering the index NOW, so fixing
the template scales across the 455-page corpus before bad snippets calcify.

Answer format (audit's model sentence, house style, no em dashes):
  title: "GENGLYCOS Approved Aug 19, 2026, 4 Days Early | RARE FDA Decision | pdufa.bio"
  desc:  "Ultragenyx Pharmaceutical Inc. (RARE): GENGLYCOS (DTX401) was approved on
          August 19, 2026, 4 days before its August 23 goal date. Decision source
          document and the 120-trading-day run-up into the date."

Delta clause only when the dataset holds the goal date (matched by ticker + decision
date); pages without a matched row state the outcome and date without inventing a goal.
Idempotent; og:/twitter mirrors kept in sync. build_decision_page.py patched separately
so future pages are BORN in this format -- the rewrite must not be a frozen one-off.
"""
import datetime as dt
import glob
import html as _html
import io
import json
import os
import re
from announced_day import announced_iso
import title_fit
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_windows import earliness_allowed  # noqa: E402
from drug_names import clean_drug_name  # noqa: E402
from refresh_provenance_counts import page_kind  # noqa: E402

SOURCE_TAILS = (" Decision source document and the 120-trading-day run-up into the date.", " Source and run-up included.")


# 2026-12-20 (OMW red team, Niktimvo): an archive page whose own facts say the FDA's action day is not in a public FDA
# record is titled as announced, on the day the page says it was announced (announced_day.py), never "Approved" on its
# slug day, which is the first trading day after the news. /fda-decision/INCY-2025-01-16 read "Niktimvo (axatilimab-csfr)
# Approved Jan 16, 2025": Incyte and Syndax announced on Jan 15, after the close, that the FDA approved two new vial
# sizes; Niktimvo itself was approved on Aug 14, 2024 (same release).
NO_FDA_DAY = "<span>FDA decision date</span><b>not found in a public FDA record</b>"
# Pages whose drug fact names what was approved more narrowly than the drug: the title and snippet say what it was.
# TITLEDRUG (the drug-page key) keeps the drug's own name.
WHAT_APPROVED = {
    "INCY-2025-01-16": ("Niktimvo 9 mg and 22 mg vials",
                        "Incyte and Syndax announced on January 15, 2025 that the FDA approved 9 mg and 22 mg vial sizes "
                        "of Niktimvo (axatilimab-csfr), first approved August 14, 2024."),
    "SNDX-2025-01-16": ("Niktimvo 9 mg and 22 mg vials",
                        "Incyte and Syndax announced on January 15, 2025 that the FDA approved 9 mg and 22 mg vial sizes "
                        "of Niktimvo (axatilimab-csfr), first approved August 14, 2024."),
    # the approval was a presentation, schedule or formula of a drug approved earlier; each is what the page's own
    # drug fact or primary-source quote names (decision verification ledger)
    "GSK-2025-07-17": ("Shingrix prefilled syringe", None),
    "JNJ-2026-02-17": ("RYBREVANT FASPRO once-monthly dosing", None),
    "AZN-2026-04-27": ("SAPHNELO pre-filled syringe and autoinjector", None),
    "MRNA-2025-08-27": ("Spikevax and mNEXSPIKE 2025-2026 Formula", None),
}


def hedge_unsourced(desc, tk, dcd):
    """The snippet of a decision page that cites no source: no promise of a source document, and a plain note that
    none is cited yet, inside 160 characters."""
    for t in SOURCE_TAILS:
        desc = desc.replace(t, "")
    desc = desc.rstrip()
    if "no source is cited" in desc or "source not yet cited" in desc:
        return desc
    for tail in ("; no source is cited for it yet.", "; source not yet cited."):
        cand = desc.rstrip(".") + tail
        if len(cand) <= 160:
            return cand
    return f"{tk}: FDA decision on {dt.date.fromisoformat(dcd).strftime('%B %d, %Y').replace(' 0', ' ')}; no source is cited for it yet."

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August",
       "September", "October", "November", "December"]
MON3 = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
        "Nov", "Dec"]



def _dw(n, title=False):
    """'day' for |n| == 1, else 'days' (2026-09-23: MRK's +1 shipped as "1 Days Late" in a
    <title> and "1 days after its" in the meta description; GSK/SPRO/VTRS had "1 Days Early")."""
    w = "day" if abs(int(n)) == 1 else "days"
    return w.title() if title else w

def pretty(iso, short=False):
    d = dt.date.fromisoformat(str(iso)[:10])
    return f"{(MON3 if short else MON)[d.month]} {d.day}, {d.year}"


NO_DRUG_FALLBACK = {"MIST-2025-03-28"}   # see the "Drug" fallback below


def page_facts(doc):
    """(outcome, drug) from the existing machine-written title; None if unparseable."""
    tm = re.search(r"<title[^>]*>(.*?)</title>", doc, re.S)
    if not tm:
        return None, None
    ttl = _html.unescape(re.sub(r"\s+", " ", tm.group(1))).strip()
    oc = ("Approved" if re.search(r"\bApproved\b|\bApproval Announced\b", ttl)
          else "CRL" if re.search(r"CRL|Complete Response", ttl, re.I)
          else "Withdrawn" if re.search(r"\bWithdrawn\b", ttl, re.I) else None)
    dm = (re.match(r"^[A-Z]{1,6} FDA Decision [^:]+:\s*(?:Approved|Complete Response "
                   r"Letter|CRL|Withdrawn)\s*-\s*(.+?)\s*\|", ttl)
          or re.match(r"^[A-Z]{1,6} FDA Decision \([^)]+\):\s*(.+?):\s*(?:Approved|"
                      r"Complete Response Letter|CRL|Withdrawn)\s*\|", ttl, re.I)
          # already-rewritten format: "{drug} Approved {date}... | TK FDA Decision |"
          # 2026-09-26: "Approval Announced" titles were unparseable, so a row whose action date
          # later arrived from Drugs@FDA (TLX Pixclara) kept its "announced" title forever.
          or re.match(r"^(.+?)\s+(?:FDA Approval Announced|Approved|Approval Announced|CRL|Withdrawn)\b.*\|\s*[A-Z]{1,6} FDA"
                      r"(?: Decision)?\s*(?:\||$)", ttl))   # 2026-12-07: a title fitted to 70 may end at "FDA Decision"
    km = re.search(r"<!--TITLEDRUG:(.*?)-->", doc)
    if km:
        return oc, _html.unescape(km.group(1)).strip()
    return oc, (dm.group(1).strip() if dm else "")


def company_of(doc, tk):
    m = re.search(r'name="description" content="([^("]{3,60}) \(' + tk + r'\)', doc)
    if not m:
        m = re.search(r'"name"\s*:\s*"([^"]{3,60})"\s*,\s*"tickerSymbol"', doc)
    # unescape to FIXPOINT: one earlier buggy pass left "&amp;amp;" in 13 pages, and a
    # single unescape stabilized at the double-escaped text instead of repairing it
    if not m:
        return tk
    s = m.group(1).strip()
    while _html.unescape(s) != s:
        s = _html.unescape(s)
    return s


def main():
    # goal dates for the delta clause, keyed (ticker, decision date)
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    rows = json.loads(src[src.index("["):src.rindex("]") + 1])
    # Audit 09-14 P0-C: only a goal that is day-precision AND sourced may produce a delta
    # clause. "82 Days Early" shipped in the <title> of /fda-decision/BAYRY-2026-09-09 against a
    # November 30 goal the same page said was never sourced -- the second-largest early margin
    # on the site, manufactured by rounding. One owner decides (site_windows.earliness_allowed),
    # the same one build_early_decisions and mark_event_pages_decided use.
    goals = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10]): str(r.get("d"))[:10]
             for r in rows if r.get("type") == "PDUFA"
             and str(r.get("st", "")).lower() == "decided" and r.get("dcd") and r.get("d")
             and earliness_allowed(r)}
    # Audit 09-20 P0-A: a row whose decision date is the sponsor's ANNOUNCEMENT day (the
    # filing does not state when the FDA acted) must not be titled "Approved Sep 14, 2026,
    # 3 Days Late" -- the snippet is the string an answer engine lifts. Say "announced".
    # 2027-01-02 (upkeep red team of PR 1114): where the goal day is only the company's "expected to decide by"
    # day (goal_wording.expected_by_day), the snippet names it that way; the rebuild otherwise wrote "7 days
    # before its November 30, 2026 PDUFA goal date" back over the Wilserdly page that PR 1114 had reworded.
    import goal_wording as _gw
    by_day = {}
    for r in rows:
        if r.get("type") == "PDUFA" and str(r.get("st", "")).lower() == "decided" and r.get("dcd"):
            _x = _gw.expected_by_day(r)
            if _x:
                by_day[(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10])] = _x["who"]
    announced = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10])
                 for r in rows if r.get("type") == "PDUFA"
                 and (r.get("_d") or {}).get("decision_date_unsourced")}
    # Audit 2026-09-27 item 2: when the source is the FDA's OWN notice (Atebrioz: CDER, 2:46 PM ET
    # 09-25), "announced by the sponsor" understated what we know and spent the lifted sentence on
    # our method. Those rows lead with the FDA's fact; the margin caveat stays in the body.
    fda_notice = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10]): (r.get("_d") or {})
                  for r in rows if r.get("type") == "PDUFA"
                  and (r.get("_d") or {}).get("decision_date_unsourced")
                  and re.match(r"https://(www\.)?fda\.gov/", str((r.get("_d") or {}).get("decision_source_url") or ""))}
    # 2026-09-20 (moat audit item 2): where the FDA's own letter is held, its date is the action
    # date and the page's date is the announcement day. Title and answer carry the FDA date.
    fda_dates = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10]): str((r.get("_d") or {}).get("fda_action_date"))
                 for r in rows if r.get("type") == "PDUFA" and (r.get("_d") or {}).get("fda_action_date")
                 and str((r.get("_d") or {}).get("fda_action_date")) != str(r.get("dcd", ""))[:10]}

    # 2026-12-25 (OMW, upkeep red team on PR 934): a Complete Response Letter the FDA has not released but whose company
    # filing dates the letter (crl_company_announced.json, each record re-read at its source): Incyte's 8-K filed March
    # 6, 2026 says "On February 27, 2026, the U.S. Food and Drug Administration ("FDA") issued a Complete Response
    # Letter". The page's slug keeps the filing day; the rebuild titled it "CRL Mar 6, 2026" and "received a Complete
    # Response Letter on March 6, 2026", a letter day no source gives. Keyed on (ticker, announcement day).
    company_letter = {}
    _cp = os.path.join(HERE, "crl_company_announced.json")
    for _r in (json.load(io.open(_cp, encoding="utf-8")).get("records", []) if os.path.exists(_cp) else []):
        _t, _a, _c = str(_r.get("ticker") or "").upper(), str(_r.get("announce_date") or ""), str(_r.get("crl_date") or "")
        if _t and _a and _c and _c != _a and re.fullmatch(r"\d{4}-\d{2}-\d{2}", _c):
            company_letter[(_t, _a)] = (_c, str(_r.get("company_short") or _r.get("company") or "the company"),
                                        str(_r.get("source_kind") or "release"))
    # 2026-10-03: archive pages dated by Drugs@FDA (sync_archive_fda_dates.py) carry the FDA date too
    _ap = os.path.join(HERE, "_fda_action_archive.json")
    for _slug, _e in (json.load(io.open(_ap, encoding="utf-8")) if os.path.exists(_ap) else {}).items():
        _m = re.match(r"([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", _slug)
        if _m and _e.get("date") and _e["date"] != _m.group(2) and (_m.group(1), _m.group(2)) not in fda_dates:
            fda_dates[(_m.group(1), _m.group(2))] = _e["date"]
    # 2026-10-04: a hand-written indication for the <title> and a hand-written answer description, for a
    # row whose search intent is the indication ("jaypirca first-line cll"). Only rows that set them.
    seo = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10]): (r.get("_d") or {})
           for r in rows if r.get("type") == "PDUFA" and r.get("dcd")
           and ((r.get("_d") or {}).get("title_indication") or (r.get("_d") or {}).get("seo_desc"))}
    brands = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10]):
              (str((r.get("_d") or {}).get("brand")).strip(),
               re.sub(r"-[a-z]{4}$", "", str((r.get("_d") or {}).get("inn") or "").strip()))
              for r in rows if r.get("type") == "PDUFA" and r.get("dcd") and (r.get("_d") or {}).get("brand")
              and str(r.get("oc") or "") == "Approved"}
    names = {(str(r.get("t", "")).upper(), str(r.get("dcd", ""))[:10]): r.get("name")
             for r in rows if r.get("type") == "PDUFA" and r.get("dcd") and r.get("name")}
    # listing rows as a drug-name fallback for drug-less titles ("AQST FDA Decision
    # 2026-02-02: CRL") -- the /decisions row states "CRL: Anaphylm" for the same slug
    listing = io.open(os.path.join(SITE, "decisions", "index.html"), encoding="utf-8",
                      errors="replace").read()
    listing_drug = {}
    for lm in re.finditer(r'href="/fda-decision/([A-Z]{1,6}-\d{4}-\d{2}-\d{2})"'
                          r'.{0,260}?(?:Approved|CRL)</span>:\s*([^<]{2,80})', listing,
                          re.S):
        listing_drug[lm.group(1)] = _html.unescape(lm.group(2).strip())

    changed = skipped = 0
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        m = re.match(r"([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", slug)
        if not m:
            continue
        tk, dcd = m.group(1), m.group(2)
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        low = doc.lower()
        if ("price-only" in low or "outcome unverified" in low
                or "validation in progress" in low):
            # Price-inferred pages must NOT get an answer-format assertion -- the first
            # run wrote "price-only received a Complete Response Letter" on CYTK,
            # asserting an unvalidated outcome AND taking a label as a drug name.
            skipped += 1
            continue
        oc, drug = page_facts(doc)
        # Provenance labels are NOT drug names -- 24 pages briefly read "Primary-sourced
        # was approved on..." because the label sat where the drug belongs in old titles.
        JUNK = {"price-only", "source-verified", "primary-sourced", "unverified", ""}
        if (drug or "").lower() in JUNK:   # 2026-11-11: page_facts returns None for a page built today
            drug = listing_drug.get(slug, "") or ""
        if drug.lower() in JUNK:
            drug = ""
        if not oc:
            print(f"  SKIP {slug}: unparseable title, not rewriting blind")
            skipped += 1
            continue
        # 4.7 (#65): the drug name comes from the page's own "Drug / candidate" fact (or the API
        # row), cleaned by drug_names.py -- NEVER from this script's previous <title>, which it had
        # cut to fit and then re-read as the name ("Ipratropium Bromide HFA Inhala", ten pages).
        # 2026-11-25: older pages built from the FDA's released CRL files label the fact "Drug", not "Drug / candidate"
        # (CAPR-2025-07-11 "Deramiocel", ALDX, ATRA, OTLK, PHAR, REPL, UNCY). Read only the one, so seven CRL
        # titles named no drug ("CAPR FDA Decision: CRL Jul 9, 2025") and /drug/deramiocel counted one CRL of two.
        # The fallback is used only when nothing else names the drug: on the pages that already have a name, the
        # "Drug" fact is a longer form ("Troriluzole (BHV4157-206-RWE)", a study code) that would reword 190 titles.
        # Not MIST-2025-03-28: its fact, "Etripamil nasal spray", would key a second drug page (/drug/etripamil-nasal)
        # beside /drug/cardamyst, the same drug's approval page, which build_drug_pages.py's alias join does not merge.
        kvm = re.search(r"<span>Drug / candidate</span><b>(.*?)</b>", doc)
        if not kvm and not names.get((tk, dcd)) and not drug and slug not in NO_DRUG_FALLBACK:
            kvm = re.search(r"<span>Drug</span><b>(.*?)</b>", doc)
        rown = names.get((tk, dcd))
        src_name = rown or (_html.unescape(kvm.group(1)) if kvm else "")
        if src_name and src_name.lower() not in JUNK:
            drug = clean_drug_name(src_name) or drug
        # BRAND FIRST (audit 2026-10-17, 2b): "MR-141 Approval Announced ..." and "Phentolamine ophthalmic solution
        # Approval Announced ..." hid RYZUMVI, the name people search. When the row records the approved brand, the
        # title leads with it; a development code never leads once a brand exists. The INN follows in parentheses.
        _br = brands.get((tk, dcd))
        if _br and _br[0].lower() not in drug.lower():
            drug = f"{_br[0]} ({_br[1]})" if _br[1] and _br[1].lower() not in _br[0].lower() else _br[0]
        if not drug:
            drug = "the application under review"   # answers without inventing a name
        company = company_of(doc, tk)
        relabeled = (NO_FDA_DAY in doc and (tk, dcd) not in fda_dates and (tk, dcd) not in fda_notice
                     and (tk, dcd) not in announced)
        if relabeled:
            announced.add((tk, dcd))
        ann_day = announced_iso(doc, dcd)
        _what = WHAT_APPROVED.get(slug)
        _key_drug = None
        if _what:
            _key_drug, drug = drug, _what[0]

        goal = goals.get((tk, dcd))
        delta = None
        if goal:
            delta = (dt.date.fromisoformat(dcd) - dt.date.fromisoformat(goal)).days

        drug = re.sub(r"(\s+FDA)+$", "", drug)   # a title this script once wrote as "... FDA FDA Approval"
        drug = drug.rstrip(". ")          # an earlier ellipsis truncation must not
                                          # re-enter as fake sentence stops
        while drug.count("(") > drug.count(")"):   # nor an earlier mid-paren cut
            drug = drug[:drug.rindex("(")].rstrip(" ,(-/")
        # nor a name that arrived already cut (old pages read it from a truncated /decisions row):
        # "GAMMAGARD LIQUID ERC [Immune Globulin In" (2026-10-16)
        while drug.count("[") > drug.count("]"):
            drug = drug[:drug.rindex("[")].rstrip(" ,(-/")
        while re.search(r"\s(?:and|or|to|of|with|for|the|in|plus|a)$", drug, re.I):
            drug = drug.rsplit(" ", 1)[0].rstrip(" ,(-/")
        if oc == "Approved" and (tk, dcd) in fda_notice:
            word_t, verb = (f"FDA Approval Announced {pretty(dcd, short=True)}",
                            "FDA announced its approval of")
        elif oc == "Approved" and (tk, dcd) in announced:
            word_t, verb = (f"Approval Announced {pretty(ann_day, short=True)}",
                            "approval was announced by the sponsor on")
        elif oc == "Approved" and (tk, dcd) in fda_dates:
            # 2026-09-26: the FDA's own record dates the approval (Drugs@FDA / letter); the page
            # slug keeps the announcement day. MRK WINREVAIR: announced Sep 22, FDA acted Sep 21.
            fd = fda_dates[(tk, dcd)]
            fdl = (dt.date.fromisoformat(fd) - dt.date.fromisoformat(goal)).days if goal else None
            tdelta = (f", {-fdl} {_dw(-fdl, True)} Early" if fdl and fdl < 0 else
                      f", {fdl} {_dw(fdl, True)} Late" if fdl and fdl > 0 else
                      ", On Goal Date" if fdl == 0 else "")
            word_t, verb = f"Approved {pretty(fd, short=True)}{tdelta}", "was approved on"
        elif oc == "Approved":
            tdelta = (f", {-delta} {_dw(-delta, True)} Early" if delta and delta < 0 else
                      f", {delta} {_dw(delta, True)} Late" if delta and delta > 0 else "")
            word_t, verb = f"Approved {pretty(dcd, short=True)}{tdelta}", "was approved on"
        elif oc == "CRL" and (tk, dcd) in fda_dates:
            word_t, verb = (f"CRL {pretty(fda_dates[(tk, dcd)], short=True)}",
                            "received a Complete Response Letter dated")
        elif oc == "CRL" and (tk, dcd) in company_letter:
            word_t, verb = (f"CRL {pretty(company_letter[(tk, dcd)][0], short=True)}",
                            "received a Complete Response Letter dated")
        elif oc == "CRL" and (tk, dcd) in announced:
            # 2026-12-11 (VNDA Quimilza): the sponsor's release dates its announcement, not the letter. "CRL Dec 11" /
            # "received a Complete Response Letter on" asserted a letter day no source gives; say "announced".
            word_t, verb = (f"CRL Announced {pretty(ann_day, short=True)}",
                            "Complete Response Letter was announced by the sponsor on")
        elif oc == "CRL":
            word_t, verb = (f"CRL {pretty(dcd, short=True)}",
                            "received a Complete Response Letter on")
        else:
            word_t, verb = f"Withdrawn {pretty(dcd, short=True)}", "was withdrawn on"
        # title budget 100 chars (test_meta_lengths.py); the drug name gives way at a
        # word boundary, WITHOUT an ellipsis (". w" reads as a mangled sentence stop)
        # dshort stays the 100-character cut: the description's last fallback below still uses it.
        _seo = seo.get((tk, dcd)) or {}
        suffix = f" {word_t} | {tk} FDA Decision | pdufa.bio"
        # on a page relabeled "Approval/CRL Announced" (NO_FDA_DAY), the drug-page key (TITLEDRUG) is cut to the room the
        # "Approved/CRL <date>" title left, so the relabel never renames its drug page (red team, PR 753)
        room = 100 - len(f" {re.sub(r'^Approval Announced', 'Approved', re.sub(r'^CRL Announced', 'CRL', word_t))} | {tk} FDA Decision | pdufa.bio"
                         if relabeled else suffix)
        dshort = drug
        if drug != "the application under review" and len(dshort) > room:
            dshort = dshort[:room].rsplit(" ", 1)[0].rstrip(" ,(-/")
            while dshort.count("(") > dshort.count(")"):   # never "(vusolimogene"
                dshort = dshort[:dshort.rindex("(")].rstrip(" ,(-/")
            # 2026-10-16: "Degevma (denosumab-adet), biosimilar to and Approved Sep 25" -- a cut must not
            # leave a dangling connector or a trailing clause; fall back to the name before the comma.
            while dshort.count("[") > dshort.count("]"):     # nor "GAMMAGARD LIQUID ERC [Immune Globulin In"
                dshort = dshort[:dshort.rindex("[")].rstrip(" ,(-/")
            while re.search(r"\s(?:and|or|to|of|with|for|the|in|plus|a)$", dshort, re.I):
                dshort = dshort.rsplit(" ", 1)[0].rstrip(" ,(-/")
            if "," in dshort and len(dshort) < len(drug):
                dshort = dshort.split(",", 1)[0].strip()
        # 2026-12-07 (audit thread): Bing cuts a title past 70 characters, and 202 decision titles ran past it. The
        # forms below are tried richest first and the first within 70 wins. What gives way, in order: the
        # " | pdufa.bio" brand, then the early/late margin (the page states it), then the parenthetical generic name
        # (the brand stays; the generic is in the h1), then the indication. The drug name is never cut mid-word, the
        # outcome and its date always stay, and every form ends "| TK FDA Decision" or "| TK FDA", which build_drug_pages.py
        # and page_facts() read the drug name back from.
        # The name the 100-character title carried before 2026-12-07. build_drug_pages.py keys drug pages on the name
        # it reads back from this page, so a fitted title must not rename them ("ZORYVE Cream 0.3%" opened a second
        # /drug/zoryve-cream). It is kept in a comment beside the title and read before the title.
        key_name = _key_drug or dshort
        if _seo.get("title_indication") and drug != "the application under review":
            _b = re.sub(r"\s*\([^)]*\)", "", dshort).strip()
            if len(f"{dshort} {word_t} for {_seo['title_indication']} | {tk} FDA Decision | pdufa.bio") > 100 and \
                    _b and _b != dshort and len(f"{_b} {word_t} for {_seo['title_indication']} | {tk} FDA Decision | pdufa.bio") <= 100:
                key_name = _b
        word_s = re.sub(r",\s*(?:\d+ Days? (?:Early|Late)|On Goal Date)$", "", word_t)
        if drug == "the application under review":
            title = title_fit.fit([f"{tk} FDA Decision: {w}{b}" for w in dict.fromkeys((word_t, word_s))
                                   for b in (" | pdufa.bio", "")])
        else:
            def _unparen(x):
                return re.sub(r"\s*\([^)]*\)", "", x).strip().rstrip(" ,;:-\u2013\u00b1+/").strip()
            _names = [drug, dshort, _unparen(drug)]
            # the approved product before a combination partner or a label note: "Tukysa (tucatinib) + trastuzumab +
            # pertuzumab" -> "Tukysa (tucatinib)"; "Repatha (evolocumab) - cardiovascular risk" -> "Repatha (evolocumab)"
            _head = re.split(r",\s|\s+(?:-|\u2013|\+|\u00b1|plus|with|in combination with)\s+", drug, maxsplit=1)[0].strip()
            if _head and _head != drug:
                _names += [_head, _unparen(_head)]
            # a strength or "USP" is the last word of a generic's name, not part of the drug: "Sodium oxybate oral
            # solution 500 mg/mL" -> "Sodium oxybate oral solution" (the page's fact line keeps the strength)
            _names += [re.sub(r"(?:\s+(?:USP|\d[\d.,]*\s*(?:%|mg|mcg|g|mL|units?)(?:/\s*[\d.]*\s*m?L)?))+$", "", n).strip()
                       for n in list(_names)]
            _br0 = (_unparen(_br[0]).lower() if _br else "")
            _names = [n for n in dict.fromkeys(_names)
                      if n and n.count("(") == n.count(")") and (not _br0 or _br0 in n.lower())
                      and not re.search(r"\s(?:and|or|to|of|with|for|the|in|plus|a)$", n, re.I)]
            _inds = ([f" for {_seo['title_indication']}"] if _seo.get("title_indication") else []) + [""]
            # " | TK FDA" (no "Decision") is the last thing to go before the indication: "Pixclara Approved Sep 11,
            # 2026 for Glioma PET Imaging | TLX FDA" keeps the disease people search for.
            _forms = [f"{n} {w}{ind} | {tk} {tail}"
                      for ind in _inds for grp in (("FDA Decision | pdufa.bio", "FDA Decision"), ("FDA",))
                      for n in _names for w in dict.fromkeys((word_t, word_s)) for tail in grp]
            # 2026-12-20 (red team, PR 753): "Approval Announced" / "CRL Announced" is longer than "Approved", and on the
            # pages relabeled to it the fitted title dropped what was decided ("CALQUENCE with venetoclax" became
            # "CALQUENCE", "Gazyva, lupus nephritis" became "Gazyva"), reading as a first approval. On those pages the
            # full name (or the same name without its parenthesised generic) always stays: the first such form within
            # 70 characters wins, else the shortest within 100 (only /crl pages are held to 70).
            _full_forms = []
            if _what or (relabeled and word_t.startswith(("Approval Announced", "CRL Announced"))):
                _full = [n for n in dict.fromkeys([drug] if _what else [drug, _unparen(drug)])
                         if n and n.count("(") == n.count(")")]
                _full_forms = [f"{n} {w}{ind} | {tk} {tail}"
                               for ind in _inds for n in _full for w in dict.fromkeys((word_t, word_s))
                               for tail in ("FDA Decision | pdufa.bio", "FDA Decision", "FDA")]
                _full_forms = [f for f in _full_forms if len(f) <= 100]
            _forms = [f for f in _forms if len(f) <= 100]
            title = title_fit.fit(_forms) if _forms else f"{dshort}{suffix}"
            if _full_forms:
                _ok = [f for f in _full_forms if len(f) <= title_fit.TITLE_LIMIT]
                title = _ok[0] if _ok else min(_full_forms, key=len)
        if (tk, dcd) in fda_dates:
            fd = fda_dates[(tk, dcd)]
            fdelta = (dt.date.fromisoformat(fd) - dt.date.fromisoformat(goal)).days if goal else None
            # the page's Announced day, not the slug (GSK-2025-02-18 said "announced February 18"; GSK announced Feb 15)
            when = (f"{pretty(fd)} (announced {pretty(announced_iso(doc, dcd))})"
                    + (", its PDUFA goal date" if fdelta == 0 else
                       f", {-fdelta} {_dw(fdelta)} before its {pretty(goal)} PDUFA goal date" if fdelta is not None and fdelta < 0 else
                       f", {fdelta} {_dw(fdelta)} after its {pretty(goal)} PDUFA goal date" if fdelta is not None else ""))
        elif oc == "CRL" and (tk, dcd) in company_letter:
            _cl, _co, _kind = company_letter[(tk, dcd)]
            when = (f"{pretty(_cl)}, per {_co}{chr(39) if _co.endswith('s') else chr(39) + 's'} {_kind} "
                    f"(announced {pretty(announced_iso(doc, dcd))})")
        elif (tk, dcd) in announced:
            # fits fix_meta_lengths' 158-char budget with a 40-char drug name; over budget that
            # step regenerates the whole snippet in its own shape and the caveat is lost
            when = f"{pretty(announced_iso(doc, dcd))}; the FDA action day is not stated, so no goal-date margin is published"
        elif delta is None or delta == 0:
            when = f"{pretty(dcd)}" + (" (its PDUFA goal date)" if delta == 0 else "")
        elif delta < 0:
            when = f"{pretty(dcd)}, {-delta} {_dw(-delta)} before its {pretty(goal)} PDUFA goal date"
        else:
            when = f"{pretty(dcd)}, {delta} {_dw(delta)} after its {pretty(goal)} PDUFA goal date"
        if (tk, dcd) in by_day and goal:
            _who = by_day[(tk, dcd)]
            when = (when.replace(f"before its {pretty(goal)} PDUFA goal date", f"before {pretty(goal)}, when {_who} expected a decision")
                        .replace(f"after its {pretty(goal)} PDUFA goal date", f"after {pretty(goal)}, when {_who} expected a decision")
                        .replace("its PDUFA goal date", f"the day {_who} expected a decision"))
        # 160-char budget (test_meta_lengths.py): the answer sentence is non-negotiable,
        # the tail and the long-form names give way in order.
        # Older archive records lack a company name and fall back to the ticker --
        # "LLY (LLY):" shipped on ~25% of the first rewrite (audit 09-02c). When the
        # company IS the ticker, say it once.
        who = f"{company} ({tk})" if company != tk else tk
        if (tk, dcd) in fda_notice:
            fd_ = fda_notice[(tk, dcd)]
            ind = fd_.get("indication_short") or ""
            frame = fd_.get("fda_framing") or ""
            desc = None
            for cand in (f"On {pretty(dcd, short=True)}, the FDA announced its approval of {drug}"
                         f"{' for ' + ind if ind else ''}{', ' + frame if frame else ''}, per the FDA's notice.",
                         f"On {pretty(dcd, short=True)}, the FDA announced its approval of {drug}"
                         f"{' for ' + ind if ind else ''}{', ' + frame if frame else ''}.",
                         f"On {pretty(dcd)}, the FDA announced its approval of {drug}, per the FDA's notice."):
                if len(cand) <= 158:
                    desc = cand
                    break
            desc = desc or f"On {pretty(dcd, short=True)}, the FDA announced its approval of {drug.split(' (')[0]}."
            core = None
        else:
            core = f"{who}: {drug} {verb} {when}."
        # 2026-12-11: a page built with no_prices has no run-up, so its snippet promises only the source.
        _tails = ((" Decision source document linked.", "") if "closes through the decision day are not loaded yet" in doc
                  else (" Decision source document and the 120-trading-day run-up into the date.",
                        " Source and run-up included.", ""))
        for tail in _tails:
            if core is None:
                break
            desc = core + tail
            if len(desc) <= 160:
                break
        if core is not None and len(desc) > 160:
            core = f"{tk}: {drug} {verb} {when}."          # drop the long company name
            desc = core if len(core) <= 160 else \
                f"{tk}: {dshort} {verb} {when}."           # then the long drug name
        if core is not None and len(desc) > 160 and oc == "CRL" and (tk, dcd) in company_letter:
            # 2027-01-01 (OMW): a company-dated letter with a long drug name (REGN-2025-04-29, "Eylea HD (aflibercept) 8 mg
            # pre-filled syringe") ran to 186 characters; the fallback below then said "FDA action day not stated",
            # though Regeneron's release states the letter's date. Same facts, shorter words.
            _cl, _co, _kind = company_letter[(tk, dcd)]
            _dn = re.sub(r"\s*\([^)]*\)", "", drug).strip()
            desc = (f"{tk}: {_dn} CRL dated {pretty(_cl)}, per {_co}{chr(39) if _co.endswith('s') else chr(39) + 's'} "
                    f"{_kind} (announced {pretty(announced_iso(doc, dcd))}).")
        if core is not None and len(desc) > 158 and (tk, dcd) in announced and (tk, dcd) not in fda_notice \
                and not (oc == "CRL" and (tk, dcd) in company_letter and len(desc) <= 160):
            # a relabeled page keeps its qualifier ("CALQUENCE with venetoclax"); only the parenthesised generic goes
            _dn = re.sub(r"\s*\([^)]*\)", "", drug).strip() if relabeled else drug.split(' (')[0]
            desc = f"{tk}: {_dn} {verb} {when}."
            # 2026-10-17: "Phentolamine ophthalmic solution 0.75%" (38 chars) still came to 173 and CI blocked the
            # deploy. Same facts, shorter words: the caveat survives, the run-on does not.
            if len(desc) > 160:
                _w = "CRL" if oc == "CRL" else "approval"   # 2026-12-11: a CRL page said "approval announced"
                desc = (f"{tk}: {_dn} {_w} announced by the sponsor {pretty(ann_day)}; "
                        f"FDA action day not stated, so no goal-date margin.")
            if len(desc) > 160:
                desc = (f"{tk}: {'CRL' if oc == 'CRL' else 'approval'} announced by the sponsor {pretty(ann_day)}; "
                        f"FDA action day not stated, so no margin.")

        if _seo.get("seo_desc") and len(_seo["seo_desc"]) <= 158:
            desc = _seo["seo_desc"]
        if _what and _what[1] and len(_what[1]) <= 158:
            desc = _what[1]
        # 2026-11-18 (design red team, change 5): a page that cites no source must not promise a "decision source
        # document" in its snippet, and says the outcome has none yet
        if page_kind(doc) == "unsourced":
            desc = hedge_unsourced(desc, tk, dcd)
        # 2026-11-26 (CRL red team): 176 pages carried content="...date."""> since 09-02; the old patterns stopped at
        # the first quote and kept the stray ones. ("+) takes every quote, and a single one is written back.
        new = re.sub(r"<!--TITLEDRUG:.*?-->", "", doc)
        _kc = ("" if drug == "the application under review"
               else f"<!--TITLEDRUG:{_html.escape(key_name).replace('--', '&#45;&#45;')}-->")
        new = re.sub(r"<title[^>]*>.*?</title>",
                     lambda mm: f"<title>{_html.escape(title)}</title>{_kc}", new, count=1, flags=re.S)
        new = re.sub(r'(<meta name="description" content=")[^"]*("+)',
                     lambda mm: mm.group(1) + _html.escape(desc, quote=True) + "\"",
                     new, count=1)
        new = re.sub(r'(<meta property="og:title" content=")[^"]*("+)',
                     lambda mm: mm.group(1) + _html.escape(title, quote=True) + "\"",
                     new, count=1)
        new = re.sub(r'(<meta property="og:description" content=")[^"]*("+)',
                     lambda mm: mm.group(1) + _html.escape(desc, quote=True) + "\"",
                     new, count=1)
        new = re.sub(r'(<meta name="twitter:title" content=")[^"]*("+)',
                     lambda mm: mm.group(1) + _html.escape(title, quote=True) + "\"",
                     new, count=1)
        new = re.sub(r'(<meta name="twitter:description" content=")[^"]*("+)',
                     lambda mm: mm.group(1) + _html.escape(desc, quote=True) + "\"",
                     new, count=1)
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            changed += 1
    print(f"decision snippets: {changed} page(s) rewritten to answer format, "
          f"{skipped} skipped; {len(goals)} goal dates available for delta clauses")
    return 0


if __name__ == "__main__":
    sys.exit(main())
