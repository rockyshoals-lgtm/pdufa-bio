# -*- coding: utf-8 -*-
"""link_crl_letters.py -- CRL decision pages link the FDA's actual letter.

Audits 09-01 through 09-02c, item open since the corpus landed: we hold 458 FDA
Complete Response Letters (openFDA transparency program) and cited zero of them. The
letters are public, hosted by FDA at https://download.open.fda.gov/crl/{file_name}
(verified 200), and they are the PRIMARY source for the very pages that assert a CRL
happened. The 09-02c audit's timing point: the decision template was just rewritten,
so this is the cheapest moment to add the source link.

Match rule (verify-then-publish, conservative): a corpus letter attaches to a CRL
decision page only when the letter_date equals the page's decision date exactly AND the
letter's company name shares a meaningful token with the page's company name. Two
different sponsors can receive CRLs on the same day; the company check keeps their
letters apart. No match = no card; a wrong primary source is worse than none.

Injects a marker-based card (CRLSRC) after the freshness stamp: application number,
letter date, and the FDA-hosted PDF. Idempotent; re-runs replace in place. Counts,
never rates -- the card states what the letter is, not what CRLs "mean".
"""
import datetime as dt
import glob
import html as _html
import io
import json
import os
import re
import sys
from urllib.parse import quote as _urlq

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "pdufa_site_src")
sys.path.insert(0, HERE)
from capture_crl_corpus import newest_corpus  # noqa: E402
CORPUS = newest_corpus() or os.path.join(HERE, "CRL_corpus_openFDA_2026-08-29.json")
B, E = "<!--CRLSRC:BEGIN-->", "<!--CRLSRC:END-->"
STOP = {"inc", "corp", "llc", "ltd", "pharmaceuticals", "pharmaceutical", "pharma",
        "therapeutics", "biosciences", "bioscience", "sciences", "company", "holdings",
        "group", "limited", "plc",
        # 2026-11-22: generic words alone must never match two companies. With the SEC-name fallback,
        # Xeris Biopharma's page shared only "biopharma" with Accord BioPharma's letter (BLA 761424).
        "biopharma", "biopharmaceuticals", "biopharmaceutical", "biotherapeutics", "biologics", "biotech",
        "biotechnology", "holding", "corporation", "incorporated", "international", "global", "medical",
        "health", "healthcare", "technologies", "laboratories", "labs", "life", "the", "and", "usa"}


def toks(s):
    return {w for w in re.findall(r"[a-z0-9]{3,}", str(s or "").lower())
            if w not in STOP}


def _sec_names():
    try:
        j = json.load(io.open(os.path.join(HERE, "sec_ticker_cik.json"), encoding="utf-8"))
        return {str(v.get("ticker") or "").upper(): str(v.get("title") or "") for v in j.values()}
    except Exception:
        return {}


SEC_NAMES = _sec_names()
# 2026-11-22 (CRL red team): a shared word counts only when it is DISTINCTIVE -- found in at most two SEC
# registrant names. "Bio", "Thera" style words that survive STOP but name dozens of companies never match alone.
_TOKN = {}
for _n in SEC_NAMES.values():
    for _w in toks(_n):
        _TOKN[_w] = _TOKN.get(_w, 0) + 1


def distinctive(shared):
    return {w for w in shared if _TOKN.get(w, 0) <= 2}


GENERIC = {"combination", "system", "therapy", "therapies", "injection", "tablets", "tablet", "capsules", "capsule",
           "solution", "suspension", "extended", "release", "delayed", "dosage", "forms", "form", "intravenous",
           "subcutaneous", "topical", "ophthalmic", "inhalation", "powder", "vaccine", "approval", "label", "expansion",
           "pediatric", "adult", "adults", "patients", "treatment", "supplemental", "application", "resubmission",
           "complete", "response", "letter", "phase", "trial", "study", "oral", "nasal", "spray", "film", "kit", "plus"}


def drug_words(name):
    """The drug's own words: parenthesized text (trial names, codes) and generic dosage/label words dropped."""
    name = re.sub(r"\([^)]*\)", " ", str(name or ""))
    return [w for w in re.findall(r"[A-Za-z][A-Za-z-]{4,}", name)
            if w.lower() not in STOP and w.lower() not in GENERIC]


def named_in(words, text):
    """First drug word named in the letter: the 'Please refer to your ... for X' clause first, then anywhere."""
    t = re.sub(r"\s+", " ", str(text or ""))
    ref = re.search(r"refer to your[^.]{0,400}", t, re.I)
    for scope in ([ref.group(0)] if ref else []) + [t]:
        for w in words:
            m = re.search(r"\b" + re.escape(w) + r"\b", scope, re.I)
            if m:
                return w, scope, m
    return None
LEDGER = os.path.join(HERE, "_decision_verification.json")


def load_findings():
    try:
        j = json.load(io.open(os.path.join(HERE, "_crl_letter_findings.json"), encoding="utf-8"))
        return {x["file_name"]: x for x in j.get("letters", [])}
    except Exception:
        return {}


def load_rows():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8",
                  errors="replace").read().replace("\x00", "")
    i, j = src.index("["), src.rindex("]") + 1
    return src, i, j, json.loads(src[i:j])


MONN = ["", "January", "February", "March", "April", "May", "June", "July",
        "August", "September", "October", "November", "December"]


def pretty(iso):
    d = dt.date.fromisoformat(iso)
    return f"{MONN[d.month]} {d.day}, {d.year}"


def main():
    raw = json.load(io.open(CORPUS, encoding="utf-8"))
    recs = raw if isinstance(raw, list) else raw.get("records") or raw.get("results")
    findings = load_findings()
    src, i0, j0, rows = load_rows()
    by_key = {(str(r.get("t") or "").upper(), str(r.get("dcd") or "")[:10]): r for r in rows
              if r.get("type") == "PDUFA" and r.get("dcd")}
    by_date = {}
    for r in recs:
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", str(r.get("letter_date") or ""))
        if not m or "COMPLETE RESPONSE" not in str(r.get("letter_type", "")).upper():
            continue
        iso = f"{m.group(3)}-{m.group(1)}-{m.group(2)}"
        by_date.setdefault(iso, []).append((iso, r))

    linked = skipped = ds_changed = ledger_changed = 0
    try:
        ledger_doc = json.load(io.open(LEDGER, encoding="utf-8"))
        ledger = ledger_doc.get("results", {})
    except Exception:
        ledger_doc, ledger = {}, {}
    for p in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        slug = os.path.basename(os.path.dirname(p))
        m = re.match(r"([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", slug)
        if not m:
            continue
        tk, dcd = m.group(1), m.group(2)
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        # 2026-11-22 (CRL red team): the old gate searched doc[:3000], which holds the stylesheet's ".crl" class, so
        # it let 332 of 483 pages through, approvals included. The page must SAY it is a CRL: its title or heading,
        # its outcome badge, its price-inferred CRL badge, or the verification ledger's claimed outcome.
        _t = re.search(r"<title>([^<]*)</title>", doc)
        _h = re.search(r"<h1[^>]*>(.*?)</h1>", doc, re.S)
        _head = (_t.group(1) if _t else "") + " " + (_h.group(1) if _h else "")
        if not (re.search(r"\bCRL\b|Complete Response", _head) or 'class="badge crl"' in doc
                or "price consistent with a CRL" in doc or (ledger.get(slug) or {}).get("claimed") == "crl"):
            continue                     # approvals and withdrawals have other sources
        # The LETTER is dated the FDA action day; our page often carries the company's
        # ANNOUNCEMENT day (ACHV: goal Fri Jun 20, announced Mon Jun 22). Accept a
        # letter dated up to 4 days BEFORE the page date, never after -- a letter dated
        # after our decision date would belong to a different action. (Exception: a
        # CORRECTED letter, which the findings ledger maps to its page by hand.)
        d0 = dt.date.fromisoformat(dcd)
        cands = []
        for back in range(0, 5):
            cands += by_date.get((d0 - dt.timedelta(days=back)).isoformat(), [])
        hand = [(x["letter_date"], r) for r in recs for x in findings.values()
                if slug in x.get("pages", []) and str(r.get("file_name") or "").strip() == x["file_name"]]
        # 2026-09-20: the company used to be parsed from the meta description, which the
        # snippet rewriter had shortened to "ACHV: ..." -- so the token set was {"achv"} and
        # no letter ever matched. The dataset row (company field) is the owner of the name.
        row = by_key.get((tk, dcd))
        page_co = toks((row or {}).get("company") or "")
        if not page_co:
            cm = re.search(r"<span>Company</span><b>([^<]+)</b>", doc)
            # 2026-11-22 (CRL moat task): a page with no dataset row and no Company row fell back to the
            # ticker itself ({"srrk"}), so no letter could ever match: Scholar Rock's apitegromab letter
            # (BLA 761463, dated 2025-09-22) sat in the release while /fda-decision/SRRK-2025-09-23 linked
            # none, and the same for Aquestive's Anaphylm letter (NDA 219870, 2026-01-30). The SEC's own
            # ticker -> registrant name file (sec_ticker_cik.json) is the next owner of the name.
            page_co = toks(_html.unescape(cm.group(1))) if cm else (toks(SEC_NAMES.get(tk)) or toks(tk))
        # 2026-11-22 (CRL red team): a same-window letter must share a DISTINCTIVE company word, and where the page
        # names its drug (title, ledger, dataset row), the letter must name it too or carry an application number
        # the page cites. A wrong primary source is worse than none.
        page_drug = drug_words(" ".join([
            re.sub(r"\s+(?:CRL|Approved)\b.*$", "", _t.group(1)) if _t and not _t.group(1).startswith(tk + " ") else "",
            str((ledger.get(slug) or {}).get("asset") or ""), str((row or {}).get("name") or "")]))

        def _fits(r_):
            if not distinctive(toks(r_.get("company_name")) & page_co):
                return False
            if not page_drug:
                return True
            if named_in(page_drug, r_.get("text")):
                return True
            return any(re.sub(r"\D", "", a.split("/")[0]) in re.sub(r"\D", " ", doc).split()
                       for a in (r_.get("application_number") or []))

        hits = hand or [(iso, r) for iso, r in cands if _fits(r)]
        if not hits:
            # 2026-11-18 (design red team, change 2): /fda-decision/CAPR-2025-07-11 linked Capricor's letter but
            # said it was "dated July 11, 2025"; the PDF says July 9. The page has no Company row and is not a
            # dataset row, so the company check above never matched and the card was never re-rendered. A letter
            # the page ALREADY links, from the same 4-day window, is the page's own earlier match: re-render it.
            own = set(re.findall(r'href="https://download\.open\.fda\.gov/crl/([^"]+?\.pdf)"', doc))
            hits = [(iso, r) for iso, r in cands if str(r.get("file_name") or "").strip() in own]
        if len(hits) > 1:
            # 2026-11-26 (CRL red team): ALVO-2025-11-26 (AVT05, BLA 761461, letter Nov 26) also matched Alvotech's
            # Nov 24 letter on BLA 761435 (AVT06) inside the 4-day window, so it got no card at all. When exactly one
            # of the matching letters carries an application number the page itself cites, that letter is the page's.
            page_nums = set(re.sub(r"\D", " ", doc).split())
            cited = [(iso, r_) for iso, r_ in hits
                     if any(re.sub(r"\D", "", a.split("/")[0]) in page_nums
                            for a in (r_.get("application_number") or []))]
            if len(cited) == 1:
                hits = cited
        if len(hits) != 1:
            if not hits and B in doc:
                print(f"  NOTE {slug}: carries a letter card that no longer matches; card left as is -- check by hand")
            if len(hits) > 1:
                print(f"  SKIP {slug}: {len(hits)} same-day letters match the company "
                      f"-- resolve by hand")
                skipped += 1
            continue
        letter_iso, r = hits[0]
        fn = str(r.get("file_name") or "").strip()
        if not fn.lower().endswith(".pdf"):
            continue
        apps = r.get("application_number")
        app = ", ".join(apps) if isinstance(apps, list) else str(apps or "")
        f = findings.get(fn) or {}
        action = f.get("fda_action_date") or letter_iso
        url = "https://download.open.fda.gov/crl/" + _urlq(fn)
        dated = (f"dated {pretty(letter_iso)}" if not f.get("letter_type_note")
                 else f"dated {pretty(letter_iso)} (a corrected letter; it states the action date remains {pretty(action)})")
        # 2026-11-22 (CRL red team): "the company announced the decision on <page date>" had no source on some pages;
        # what is known is the letter's date and the date this page is filed under.
        ann = "" if action == dcd else (f" The letter records that the FDA acted on {pretty(action)}. This page is filed under {pretty(dcd)}."
                                        if action != letter_iso else f" This page is filed under {pretty(dcd)}.")
        card = (f'{B}<div style="background:#0c1d38;border:1px solid #2a496f;'
                f'border-radius:10px;padding:11px 14px;margin:10px 0 14px;'
                f'font-size:14px"><b style="color:#e3ba5e">The FDA\'s own letter</b> '
                f'&middot; <a href="{url}" rel="noopener">Complete Response Letter, '
                f'{_html.escape(app)} (PDF)</a>, {dated}, released under FDA\'s CRL '
                f'transparency program.{_html.escape(ann)}')
        secs = None
        try:
            from extract_crl_headings import substantive_sections
            secs = substantive_sections(fn)
        except Exception:
            secs = None
        if not f.get("deficiencies") and secs:
            # audit 2026-10-03 item 4.5: the letter's own section headings, from the PDF text layer
            card += (' <div style="margin-top:8px"><b style="color:#f2f6fc">Sections the letter addresses</b> '
                     '(its own headings, read from the PDF&#x27;s text layer; labeling and administrative '
                     'sections omitted): ' + "; ".join(_html.escape(x) for x in secs) + '.</div>')
        if f.get("deficiencies"):
            card += ('<div style="margin-top:8px"><b style="color:#f2f6fc">What the letter says has to be '
                     'fixed</b> (the letter\'s own section headings; read against the PDF, not '
                     'openFDA\'s OCR text):<ul style="margin:6px 0 0 18px;padding:0">')
            for dfc in f["deficiencies"]:
                card += f'<li style="margin:4px 0"><b>{_html.escape(dfc["heading"])}.</b> {_html.escape(dfc["summary"])}</li>'
            card += "</ul>"
            for na in f.get("not_approvability") or []:
                card += (f'<div style="margin-top:6px;color:#a7bcd9"><b>{_html.escape(na["heading"])}</b> '
                         f'(the letter says this is not an approvability issue): {_html.escape(na["summary"])}</div>')
            if f.get("note"):
                card += f'<div style="margin-top:6px;color:#a7bcd9">{_html.escape(f["note"])}</div>'
            card += "</div>"
        card += f"</div>{E}"
        if B in doc:
            new = doc.split(B, 1)[0] + card + doc.split(E, 1)[1]
        else:
            anchor = "<!--FRESH:END-->" if "<!--FRESH:END-->" in doc else "</h1>"
            if anchor not in doc:
                continue
            i = doc.index(anchor) + len(anchor)
            new = doc[:i] + card + doc[i:]
        if new != doc:
            io.open(p, "w", encoding="utf-8").write(new)
            linked += 1
            print(f"  /fda-decision/{slug}: {app} letter linked (dated {letter_iso}; action {action})")
        # the dataset row learns the FDA's action date and the letter as its decision source
        if row is not None:
            d_ = row.setdefault("_d", {})
            want = {"fda_action_date": action,
                    "decision_source": f"FDA Complete Response Letter, {app}, dated {pretty(letter_iso)} (openFDA transparency/crl)",
                    "decision_source_url": url}
            if any(d_.get(k) != v for k, v in want.items()):
                # 2026-12-02 (CRL round 6): LNTH-2026-06-26's row cited Lantheus's release as its decision source;
                # the letter replaced it, and the page's "Announcement June 26" then named the FDA letter as the
                # announcer. The FDA's letter is the action's record, not the company's announcement, so a company
                # source already on the row is kept as the announcement.
                prev, prev_url = d_.get("decision_source"), d_.get("decision_source_url")
                if prev and "open.fda.gov" not in str(prev_url or "") and not d_.get("announcement"):
                    d_["announcement"], d_["announcement_url"] = prev, prev_url
                d_.setdefault("fda_action_record", f"FDA Complete Response Letter, {app}")
                d_.setdefault("fda_action_source_url", url)
                d_.update(want)
                if action != dcd:
                    d_["decision_date_note"] = (f"{dcd} is the company's announcement date; the FDA's letter "
                                                f"is dated {letter_iso}" + (f" and states the action date as {action}" if action != letter_iso else "") + ".")
                row["ua"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                ds_changed += 1
        # 2026-11-22 (CRL moat task): a page now carrying the FDA's own letter must stop saying its outcome is
        # inferred from the price. The verification ledger is what upgrade_verified_decisions.py reads, so the letter
        # goes there as the page's primary source -- but only when the drug the ledger names for this page appears in
        # the FDA's own record of the letter (openFDA text), so a same-company letter for another drug never counts.
        ve = ledger.get(slug)
        if ve and ve.get("status") == "unverified" and ve.get("claimed") == "crl":
            found = named_in(drug_words(ve.get("asset")), r.get("text"))
            if found:
                hit, scope, m_ = found
                # the quote starts and ends on whole words of the openFDA OCR text
                a_, b_ = max(0, m_.start() - 60), min(len(scope), m_.end() + 40)
                a_ = scope.rfind(" ", 0, a_) + 1 if a_ else 0
                b_ = scope.find(" ", b_) if scope.find(" ", b_) != -1 else len(scope)
                ledger[slug] = dict(ve, status="verified_crl", evidence={
                    "kind": "primary", "source_url": url,
                    "source_label": f"FDA Complete Response Letter, {app}, {pretty(letter_iso)}",
                    "quote": scope[a_:b_].strip(),
                    "quote_source": "openFDA transparency/crl record of this letter (text field)",
                    "quote_checked": dt.date.today().isoformat(),
                    "fda_action_date": action})
                ledger_changed += 1
                print(f"  /fda-decision/{slug}: verification ledger -> verified_crl ({hit!r} named in the letter)")
    if ledger_changed:
        io.open(LEDGER, "w", encoding="utf-8", newline="\n").write(
            json.dumps(dict(ledger_doc, results=ledger), indent=1))   # verify_decisions.py's own format
    if ds_changed:
        io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), "w", encoding="utf-8").write(
            src[:i0] + json.dumps(rows, indent=1, ensure_ascii=False) + src[j0:])

    # --- the UPCOMING event page for a resubmission: what the FDA said has to be answered ---
    # Moat audit 09-20b item 2: Corcept's relacorilant resubmission (PDUFA December 17, 2026) is
    # the same NDA the FDA refused on December 30, 2025, and the FDA's stated reasons are in the
    # released letter. The event page carries them, marker-bounded, from the hand-verified ledger.
    PB, PE = "<!--CRLPRIOR:BEGIN-->", "<!--CRLPRIOR:END-->"
    ev_done = 0
    for f in findings.values():
        for slug in f.get("event_pages") or []:
            p = os.path.join(SITE, "pdufa", slug, "index.html")
            if not os.path.isfile(p) or not f.get("deficiencies"):
                continue
            doc = io.open(p, encoding="utf-8", errors="replace").read()
            url = "https://download.open.fda.gov/crl/" + _urlq(f["file_name"])
            action = f.get("fda_action_date") or f["letter_date"]
            blk = (f'{PB}<div style="background:#0c1d38;border:1px solid #2a496f;border-radius:10px;'
                   f'padding:11px 14px;margin:10px 0 14px;font-size:14px">'
                   f'<b style="color:#e3ba5e">What the FDA said the last time</b> &middot; this application '
                   f'({_html.escape(f["application"])}) received a Complete Response Letter with an action date of '
                   f'{pretty(action)} (<a href="{url}" rel="noopener">the FDA\'s letter, PDF</a>, released under '
                   f'FDA\'s CRL transparency program). The letter\'s own section headings, read against the PDF:'
                   f'<ul style="margin:6px 0 0 18px;padding:0">')
            for dfc in f["deficiencies"]:
                blk += f'<li style="margin:4px 0"><b>{_html.escape(dfc["heading"])}.</b> {_html.escape(dfc["summary"])}</li>'
            blk += "</ul>"
            if f.get("note"):
                blk += f'<div style="margin-top:6px;color:#a7bcd9">{_html.escape(f["note"])}</div>'
            blk += ('<div style="margin-top:6px;color:#a7bcd9">This states what the FDA wrote; it is not a view on '
                    'the resubmission\'s outcome.</div>' f'</div>{PE}')
            if PB in doc:
                new = doc.split(PB, 1)[0] + blk + doc.split(PE, 1)[1]
            else:
                anchor = "<!--FRESH:END-->" if "<!--FRESH:END-->" in doc else "</h1>"
                if anchor not in doc:
                    continue
                i = doc.index(anchor) + len(anchor)
                new = doc[:i] + blk + doc[i:]
            if new != doc:
                io.open(p, "w", encoding="utf-8").write(new)
                ev_done += 1
                print(f"  /pdufa/{slug}: prior-CRL block from {f['file_name']}")
    if ev_done:
        print(f"prior-CRL blocks: {ev_done} event page(s)")
    print(f"CRL letters: {linked} page(s) linked, {skipped} ambiguous-skipped, {ds_changed} dataset row(s) "
          f"given the FDA action date (corpus {len(recs)} records)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
