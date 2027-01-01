# -*- coding: utf-8 -*-
"""build_month_pdufa_faq.py -- each /calendar/<year>/<month> page answers "What are the PDUFA dates in <Month Year>?"
in one plain-language paragraph, shown on the page and repeated word for word in its FAQPage JSON-LD.

WHY (2026-11-30, OMW search and AI citations): the month pages listed their rows only as ticker tiles ("VNDA ·
2026-12-12 / Imsidolimab"), and their FAQ answered only "how many". Searches like "PDUFA dates December 2026" and
"FDA calendar December 2026" want the list itself, and an AI answer lifts declarative sentences, not tiles. In Google's
AI Overview for "upcoming PDUFA dates December 2026" the cited sources were prose lists (FDA Tracker, Assyro), not us.

The paragraph is built from the page's OWN rows, so it can never disagree with the tiles above it or with the count chip
(retitle_calendar_months.py): the same rows, the same awaiting / decided / withdrawn split, the same dates. The dataset
(api/v1/dataset.mjs) only adds the company's name and the indication for the row it links. A row the dataset cannot
match is still listed, with the page's own label.

No links in the paragraph: the tiles above already link every row, and plain text keeps the visible copy and the
JSON-LD identical after the later link and badge passes.

Idempotent (MPF markers; the FAQ question is replaced, never duplicated). Runs in the rebuild after
retitle_calendar_months.py. Guard: tests/test_month_pdufa_faq.py.

    python build_month_pdufa_faq.py [--dry-run]
"""
import argparse
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_dates import eastern_today  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
B, E = "<!--MPF:BEGIN-->", "<!--MPF:END-->"
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MON3 = {m[:3]: i for i, m in enumerate(MONTHS) if m}
ROW = re.compile(r'<a class="row"([^>]*)href="([^"]+)"><div class="t">(.*?)</div><div class="d">(.*?)</div></a>', re.S)
SUFFIX = re.compile(r"(?:,?\s+(?:Inc\.?|Incorporated|Corp\.?|Corporation|(?<!&\s)Co\.?|(?<!&\s)Company|Ltd\.?|"
                    r"Limited|plc|A/S|AG|SE|S\.A\.|N\.V\.|LLC|Holding|Holdings|Group))+\.?$", re.I)
EPONYM = {"duchenne", "hodgkin", "kaposi", "fabry", "gaucher", "pompe", "wilson", "turner", "dravet", "rett",
          "angelman", "becker", "friedreich", "sjogren", "lennox-gastaut", "prader-willi", "barth", "alport", "hunter",
          "niemann-pick", "tay-sachs", "castleman", "graves", "waldenstrom", "stargardt", "leber", "netherton"}


def question(mname, year):
    return f"What are the PDUFA dates in {mname} {year}?"


def text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = s.replace("—", ", ").replace("–", " to ")
    return re.sub(r"\s+", " ", s).strip()


def long_date(d):
    return f"{MONTHS[d.month]} {d.day}, {d.year}"


def company_name(c):
    c = str(c or "").strip()
    prev = None
    while prev != c:
        prev, c = c, SUFFIX.sub("", c).strip().rstrip(",")
    # a filer's name in capitals ("ELI LILLY & Co") reads as shouting in a sentence; short all-caps words stay (GSK, UCB)
    ws = c.split(" ")
    caps = [w for w in ws if len(w) >= 3 and w.isupper() and w.isalpha()]
    long_words = [w for w in ws if len(w) >= 3 and w.isalpha()]
    if len(caps) < 2 or len(caps) != len(long_words):
        # "ADMA Biologics", "GSK": an acronym beside ordinary words stays as written; so does a one-word name in
        # capitals, which is often the company's own styling ("REGENXBIO")
        return c
    return " ".join(w.capitalize() if w in caps else w for w in ws)


def load_dataset():
    src = io.open(os.path.join(SITE, "api", "v1", "dataset.mjs"), encoding="utf-8", errors="replace").read()
    src = src.replace("\x00", "")
    rows, _ = json.JSONDecoder().raw_decode(src[src.find("["):])
    return [r for r in rows if r.get("type") == "PDUFA"]


def match(ds, href, tks, ym):
    hit = [r for r in ds if str(r.get("url") or "").rstrip("/") == href.rstrip("/")]
    if not hit and tks:
        hit = [r for r in ds if str(r.get("t") or "").upper() == tks[0] and str(r.get("d") or "")[:7] == ym]
    return hit[0] if len(hit) == 1 else None


def lower_first(s, i):
    """Lower-case the word at s[i:] when it is an ordinary word ("Hypertension"), not a name or an acronym."""
    w = s[i:].split(" ", 1)[0]
    if w[1:].islower() and "'" not in w and w.lower().strip("(,") not in EPONYM:
        return s[:i] + s[i].lower() + s[i + 1:]
    return s


def drug_label(r, fallback):
    if not r:
        # the page's own label, "Klygefa (gefurulimab-gaks): generalized myasthenia gravis"; a lone capitalised word
        # after the colon is a therapeutic-area tag ("Oncology"), not an indication
        nm, _, rest = fallback.partition(": ")
        rest = rest.strip()
        if not rest or re.fullmatch(r"[A-Z][a-z]+(?: / [A-Z][a-z]+)?", rest):
            return nm.strip()
        return lower_first(nm.strip() + " for " + rest, len(nm.strip()) + 5)
    name = str(r.get("name") or "").strip()
    name = re.split(r"\s+-\s+", name)[0].strip()
    name = re.sub(r"\s+\((?:[A-Z][A-Z ]+|[^()]*resubmission[^()]*)\)$", "", name)   # trial tags: (SUMMIT), (EMBOLD)
    name = re.sub(r",\s*[A-Z0-9-]+$", "", name)            # "KERENDIA (finerenone), T1D-CKD"
    name = re.sub(r"\s+s?NDA$|\s+s?BLA$", "", name)
    ind = str((r.get("_d") or {}).get("indication_short") or (r.get("_d") or {}).get("indication") or "").strip()
    if not ind:
        return name or fallback
    ind = re.split(r";", ind)[0].strip()
    ind = re.sub(r"\s*\(?\bs?(?:NDA|BLA)\b\)?$", "", ind).strip()
    if len(ind) > 90:
        # Red team 2026-11-30: cutting a long indication at a comma changed its meaning ("stage I, II or III" read
        # "stage I"; "CLL or SLL" read "CLL"). A long indication is left out; the drug's own page carries it whole.
        return name or fallback
    ind = lower_first(ind, 0)
    if re.match(r"(?i)(in|with|for|as|after|plus|and|to)\b", ind):
        return f"{name} {ind}"
    if re.match(r"(?i)(reduce|prevent|treat|lower|delay|improve|maintain|increase|decrease)\b", ind):
        return f"{name} to {ind}"
    return f"{name} for {ind}"


def parse_rows(doc):
    out = []
    for attrs, href, t, d in ROW.findall(doc):
        tt = text(t)
        head = tt.split("·")
        tks = [x.strip().upper() for x in head[0].split("/") if x.strip()]
        lab = head[1].strip() if len(head) > 1 else ""
        m = re.match(r"(\d{4}-\d{2}-\d{2})", lab)
        day = dt.date.fromisoformat(m.group(1)) if m else None
        when = lab if not m else ""
        when = re.sub(r"\s*[✓✗].*$|\s*withdrawn.*$", "", when).strip()
        act = None
        am = re.search(r"FDA action (\w{3}) (\d{1,2}), (\d{4})", tt)
        if am and am.group(1) in MON3:
            act = dt.date(int(am.group(3)), MON3[am.group(1)], int(am.group(2)))
        d = re.sub(r'<span class="(?:dm|scav)">.*?</span></span>', "", d, flags=re.S)
        outcome = ""
        om = re.match(r'\s*<span[^>]*>([^<]*)</span>\s*:\s*', d)
        if om:
            outcome, d = text(om.group(1)), d[om.end():]
        dd = text(d)
        if "(FDA action date; no goal date on record)" in dd:
            dd = dd.replace("(FDA action date; no goal date on record)", "").strip()
            act = act or day
        dd = re.sub(r"\s+-\s+\(", " (", dd)
        dd = re.sub(r"\s+-\s+", ", ", dd).strip(" ,")
        out.append({"href": href, "tks": tks, "day": day, "when": when, "act": act, "outcome": outcome,
                    "label": dd, "dec": 'data-dec="1"' in attrs, "wd": 'data-wd="1"' in attrs})
    return out


def who(row, r, cos):
    tk = " / ".join(row["tks"])
    co = ""
    if len(row["tks"]) == 1:
        co = company_name((r or {}).get("company") or cos.get(row["tks"][0], ""))
    return f"{co}, {tk}" if co and co.upper() != tk else tk


def answer(mname, year, rows, ds, today):
    ym = f"{year}-{MONTHS.index(mname):02d}"
    pend, dec, wd = [], [], []
    cos = {}
    for x in ds:
        cos.setdefault(str(x.get("t") or "").upper(), str(x.get("company") or ""))
    for row in rows:
        r = match(ds, row["href"], row["tks"], ym)
        lab = drug_label(r, row["label"])
        item = f"{lab} ({who(row, r, cos)})"
        if row["wd"]:
            wd.append(f"{item}, withdrawn before a decision")
        elif row["dec"]:
            oc = row["outcome"] or "decided"
            verb = {"Approved": "approved", "CRL": "a Complete Response Letter",
                    "Complete Response Letter": "a Complete Response Letter",
                    "Not Approvable Letter": "a Not Approvable Letter"}.get(oc, "decided")
            dec.append(f"{item}, {verb}" + (f", FDA action on {long_date(row['act'])}" if row["act"] else ""))
        else:
            if row["day"]:
                s = f"{MONTHS[row['day'].month]} {row['day'].day}: {item}"
                if row["day"] < today:
                    s += ", past its goal date with no FDA decision on record"
            else:
                s = f"a date in {mname} {year} with no day announced: {item}"
            pend.append(s)
    n = len(rows)
    parts = [f"As of {long_date(today)}, pdufa.bio lists {n} FDA decision date{'s' if n != 1 else ''} "
             f"in {mname} {year}."]
    if pend:
        parts.append(f"{len(pend)} {'are' if len(pend) != 1 else 'is'} awaiting an FDA decision: "
                     + "; ".join(pend) + ".")
    if dec:
        parts.append(f"{len(dec)} {'have' if len(dec) != 1 else 'has'} already been decided: "
                     + "; ".join(dec) + ".")
    if wd:
        parts.append(f"{len(wd)} {'were' if len(wd) != 1 else 'was'} withdrawn: " + "; ".join(wd) + ".")
    if pend:
        parts.append("A PDUFA goal date is the FDA's target; the agency can act earlier or extend it.")
    return " ".join(parts)


def name_next(doc, rows, ds, mname, year, today):
    """2027-01-01 (search thread): ChatGPT opened the January and February month pages 1,081 times in a week and Bing
    shows them for "pdufa dates <month>", over a description that gave only counts. It now names the next dated
    decisions on the page after the count retitle_calendar_months.py writes. Names whole or not at all; a page with
    nothing still ahead keeps its counts."""
    m = re.search(r'<meta name="description" content="(\d+ FDA PDUFA dates? in [^".]*)\.[^"]*"', doc)
    if not m:
        return doc
    ym = f"{year}-{MONTHS.index(mname):02d}"
    items = []
    for row in sorted((r for r in rows if r["day"] and not r["dec"] and not r["wd"] and r["day"] >= today),
                      key=lambda r: r["day"]):
        r = match(ds, row["href"], row["tks"], ym)
        nm = re.split(r"\s+(?:for|in|to|with)\s+|[(:+,]", drug_label(r, row["label"]))[0].strip()
        if nm and len(nm) <= 40:
            items.append(f"{nm} ({'/'.join(row['tks'])}, {MONTHS[row['day'].month][:3]} {row['day'].day})")
    base = html.unescape(m.group(1)) + "."
    for k in range(len(items), 0, -1):
        d = base + " Next: " + ", ".join(items[:k]) + ". Sources linked."
        if len(d) <= 158:
            v = html.escape(d, quote=True)
            for attr, n in (("name", "description"), ("property", "og:description"), ("name", "twitter:description")):
                doc = re.sub(rf'(<meta {attr}="{n}" content=")[^"]*(")', lambda mm: mm.group(1) + v + mm.group(2), doc,
                             count=1)
            return doc
    return doc


def faq_script(doc):
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
        if '"FAQPage"' in m.group(1):
            return m
    return None


def apply(doc, q, a):
    sec = (f'{B}<section class="mpf" style="margin:18px 0"><h2>{html.escape(q, quote=False)}</h2>'
           f'<p style="color:#dce6f5;font-size:15px;line-height:1.6">{html.escape(a, quote=False)}</p></section>{E}')
    doc = re.sub(re.escape(B) + r".*?" + re.escape(E), "", doc, flags=re.S)
    anchor = doc.find('<div class="callout">')
    if anchor < 0:
        anchor = doc.find("<footer")
    if anchor < 0:
        return None
    doc = doc[:anchor] + sec + doc[anchor:]
    m = faq_script(doc)
    if not m:
        return None
    data = json.loads(m.group(1))
    nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
    faq = next((x for x in nodes if isinstance(x, dict) and x.get("@type") == "FAQPage"), None)
    if faq is None:
        return None
    ents = [e for e in faq.get("mainEntity", []) if e.get("name") != q]
    ents.insert(0, {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}})
    faq["mainEntity"] = ents
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return doc[:m.start(1)] + js + doc[m.end(1):]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    ds = load_dataset()
    today = eastern_today()
    changed = 0
    for p in sorted(glob.glob(os.path.join(SITE, "calendar", "20[0-9][0-9]", "*", "index.html"))):
        month, year = os.path.basename(os.path.dirname(p)), os.path.basename(os.path.dirname(os.path.dirname(p)))
        if month.capitalize() not in MONTHS:
            continue
        mname = month.capitalize()
        doc = io.open(p, encoding="utf-8", errors="replace").read()
        rows = parse_rows(doc)
        if not rows or len(rows) != len(re.findall(r'<a class="row"', doc)):
            continue
        q = question(mname, year)
        new = apply(doc, q, answer(mname, year, rows, ds, today))
        new = name_next(new, rows, ds, mname, year, today) if new else new
        if new and new != doc:
            changed += 1
            if not a.dry_run:
                io.open(p, "w", encoding="utf-8").write(new)
    print(f"month PDUFA FAQ: {changed} page(s) written" + (" [dry run]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
