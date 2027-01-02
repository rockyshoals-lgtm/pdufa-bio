# -*- coding: utf-8 -*-
"""build_drug_pages.py -- a page per drug, because drug names are the only queries we convert on.

The GSC click data settles this: over three months, every non-branded click the site earned came
from a drug-name query -- "deramiocel pdufa", "monalizumab", "miplyffa" -- at 50-100% CTR on one or
two impressions, and two of those three had NO dedicated page; Google was surfacing something
adjacent. Meanwhile ~250 impressions on head "pdufa calendar/date" terms produced zero clicks at
position ~20. The demand we can win is entity demand, and this builds the surface for it.

WHAT GETS A PAGE, AND WHAT DOES NOT

The dataset's name field is not clean: alongside "Cenerimod" it holds "LEVEL-2 readout" (a trial,
not a drug), "150ug CFA (Elonva) at stimulation day (SD) 1 an" (a truncated protocol description)
and "Annamycin readout" (a drug plus a descriptor). Publishing /drug/level-2-readout would be
exactly the junk-page problem the GSC audit says is suppressing our crawl budget, so a validator
gates every candidate and the build prints what it rejected and why. Descriptors are stripped
("Annamycin readout" -> Annamycin); strings that do not look like a drug name after cleaning are
dropped, not repaired into something we would be guessing at.

Every fact on the page is already published elsewhere on the site -- catalyst rows from the
dataset, outcomes from the decisions archive -- so these pages introduce no new claims, only a new
door. Each links its sources: the ticker hub, the event page, the decision page.

Idempotent: pages are regenerated from scratch each run, and a drug that disappears from the data
loses its page (a stale drug page asserting an upcoming catalyst that no longer exists would be a
false claim with a URL).

    python build_drug_pages.py [--dry-run]
"""
import argparse, datetime as dt, glob, html, json, os, re, shutil, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
# Audit 09-05 (0800 slot) P2-7: every date a page prints is the EASTERN calendar date of
# the build, from one shared function (site_dates.py), never the runner's UTC clock.
import sys as _sys; _sys.path.insert(0, HERE)
from site_dates import eastern_today as _eastern_today
from drug_names import lower_first  # noqa: E402

SITE = os.path.join(HERE, "pdufa_site_src")
OUT = os.path.join(SITE, "drug")
DATASET = os.path.join(SITE, "api", "v1", "dataset.mjs")
BASE = "https://www.pdufa.bio"

from prior_approvals import drug_answer as prior_answer  # noqa: E402
from held_rows import held as _held, held_label as _held_label  # 2026-12-24: shared HELD rows
import goal_wording as _gw  # noqa: E402  (2027-01-02 OMW)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Trailing descriptors that name an EVENT about the drug, not the drug.
#
# NO acronym group in here. The first version had (?:[A-Z]{2,6}\s+)? to strip trial acronyms, and
# because the whole pattern ran under re.I that character class matched lowercase word ENDINGS:
# "anifrolumab readout" lost "olumab readout" and published /drug/anifr; "Clinical readout" became
# /drug/cl. Five garbage pages from one careless flag. Trial-name tails are handled by the CORE
# reduction instead, which never removes characters from inside a word.
DESCRIPTOR = re.compile(
    r"\s*(?:Phase\s+[0-9][ab]?(?:/[0-9][ab]?)?\s*)?"
    r"(?:readout|topline|data|results?|interim|update|dose\s*\d*)\s*$", re.I)

# Words that are trial names or generic study vocabulary, not drugs. LEVEL-2 and REGAL are trials;
# "VGX-3100" and "A-101" are drugs; the difference a regex can see is that trial names are built on
# ordinary English words. Kept small and explicit rather than clever.
TRIAL_WORDS = {"level", "regal", "hope", "reset", "glow", "vanquish", "luminous", "clinical",
               "combined", "interim", "topline", "open-label", "pivotal", "registrational"}

# Organisation vocabulary ANYWHERE in the name means this is a conference, not a drug. The first
# pass checked only the first word and published /drug/american-society, /drug/eur-society,
# /drug/european-society and /drug/society-for -- four conference fragments wearing drug URLs.
ORG_WORDS = {"society", "congress", "association", "academy", "college", "meeting", "symposium",
             "conference", "annual", "committee", "convergence", "sessions"}

# Conference acronyms reject a MULTI-WORD name ("ACR Convergence", "AASLD The Liver Meeting") but
# never a hyphenated code: ACR-368 is a real Acrivon drug candidate, so the check requires a space.
# Both /drug/aasld-the and /drug/acr-convergence shipped before this existed.
CONF_ACRONYMS = {"aasld", "acr", "asco", "esmo", "aacr", "ash", "aan", "eha", "sitc", "easd",
                 "ada", "acc", "ers", "sno", "ectrims", "aha", "asn", "aua", "ata", "scai"}

# Hard rejections: strings that are trial names, dosing protocols or sentence fragments.
JUNK = re.compile(
    r"\breadout\b|\btopline\b|\bstimulation\b|\bday\s*\(|\bSD\)|μg|\bmg\b|\blow dose\b"
    r"|\bhigh dose\b|\bcohort\b|\barm\b|\bweek \d|\bn=\d|\bvs\.?\b|\bplus\b.*\bplus\b", re.I)


JUNK_SLUG = re.compile(
    r"^(?:american|european|eur|world|joint|san-antonio|digestive-disease|iaslc|idsa|obesityweek|"
    r"corticosteroids?|nct\d+|once-daily|twice-daily|autologous|allogeneic|helios-\d|r-chop|"
    r"international|annual|global|national)(?:-|$)"
    r"|-(?:and|in|with|plus|or|for|vs)$"
    # 2026-11-27: a drug CLASS is not a drug. Pfizer's unnamed "amylin analog" would have published
    # /drug/amylin-analog, a page every amylin program would seem to belong to.
    r"|-(?:analog|analogue|agonist|antagonist|inhibitor|antibody|vaccine|degrader|program|candidate)$"
    # 2026-11-27: a radioligand's isotope is not the drug. "lutetium Lu 177 vipivotide tetraxetan" slugged to
    # /drug/lutetium-lu, a page Pluvicto and Lutathera would both seem to belong to.
    r"|^(?:lutetium|actinium|yttrium|iodine|radium|copper|lead|thorium|astatine|terbium)-[a-z]{1,2}(?:-\d+)?$")


CORE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9'\u2019./-]*(?:\s+[A-Za-z0-9][A-Za-z0-9'\u2019./-]*)?)"
                  r"(\s*\([^()]{2,45}\))?")



# Disease names that begin with a person's or place's name, so a lede keeps their capital mid-sentence
# (2026-11-27, from every first word in the drug ledes). Possessives ("Crohn's") are kept by the rule itself.
_EPONYMS = {"Alexander", "Angelman", "Danon", "Dravet", "Duchenne", "Fabry", "Friedreich", "Hailey", "Hodgkin",
            "Hunter", "Lyme", "Netherton", "Rett", "Sanfilippo", "Stargardt", "Wilson", "Waldenström", "Graves",
            "Cushing", "Parkinson", "Alzheimer", "Huntington", "Crohn", "Sjögren", "Gaucher", "Pompe", "Niemann",
            "Batten", "Kawasaki", "Behçet", "Castleman", "Barth", "Leigh", "Menkes", "Prader", "Usher", "Wolfram"}

def paren_rescue(raw):
    """The drug hiding inside a rejected string's parenthetical, if there is one.

    'REGAL Phase 3 (galinpepimut-S) topline, event-driven' is a trial description and is rightly
    rejected -- but galinpepimut-S is SELLAS's lead program and deserves its page. When the outer
    string fails validation, each parenthetical is tried as a candidate in its own right (once,
    no recursion), accepting only content with lowercase letters, so acronyms like (CTGTAC) or
    (HOPE-2) are not promoted into drugs.
    """
    for inner in re.findall(r"\(([^()]{3,45})\)", str(raw or "")):
        if not re.search(r"[a-z]", inner):
            continue
        # "(Innovations in Wound Healing meeting)" is a venue: judge the WHOLE parenthetical for organisation words,
        # because the core reduction keeps only "Innovations" and would publish /drug/innovations (2026-11-20).
        if {w.lower() for w in re.findall(r"[A-Za-z]+", inner)} & ORG_WORDS:
            continue
        got = clean_name(inner, rescue=False)
        if got:
            return got
    return None


# Red team 2026-12-11: known all-capitals product suffixes after a mixed-case brand ("Opdivo QVANTIG",
# "Invega HAFYERA") are separate FDA products, never trials, so they are exempt by name.
TRIAL_TAIL = re.compile(
    r"^(?!(?:FASPRO|QVANTIG|HAFYERA|TRINZA|ASIMTUFII|HYBREZA|HYTRULO|QLEX|IQLIK|AEROSPHERE|VELO|VialDx|ARIA|ZUNOVO|HYLECTA|HYCELA)$)(?![IVXL]+$)(?:"
    r"global|subcutaneous|photo"
    # 2026-12-11 second pass: study vocabulary that CORE kept as a "second word" ("suzetrigine Two Phase 3 studies",
    # "revumenib Publication of ...", "epcoritamab alone or with ...").
    r"|(?i:monotherapy|alone|combinations?|potentially|investigator-sponsored|translational|publication|two|clinical"
    r"|therapy)"
    r"|(?!COVID-)[A-Z]{4,}-(?:[A-Z]{2,}|\d{1,3})|[A-Z]{3}-\d{1,2}|[A-Z]-[A-Z]{3,}\d?|[A-Z][a-z]+-[A-Z]{3,}"
    r"|\d[A-Z]{3,}(?:-\d+)?|[A-Z]{5,}\d{0,2}|[A-Z]{4}"
    r"|(?![A-Za-z]*(?:Pen|Star|Click|Ject|Cite|Touch|Pro)$)(?=[A-Za-z]*[a-z][A-Z])[A-Za-z]{5,}|[A-Z]{3,}[a-z]{3,})$")

REGIMEN_WORDS = {"monotherapy", "combination", "combo", "adjuvant", "neoadjuvant", "maintenance",
                 "intravesical", "and", "therapy"}


def clean_name(raw, rescue=True):
    """The drug's CORE name, or None if this string does not confidently name a drug.

    Core means "Brand (generic)" or just the name -- one or two words plus an optional
    parenthetical. Everything after that is trial names, dose arms and indication acronyms:
    "Deramiocel (CAP-1002) HOPE-2" and "Deramiocel (CAP-1002) CTGTAC DMD" are the same drug, and
    the first run gave it two pages because the tails differ. Reducing to the core both dedupes
    and rescues names truncated mid-sentence at source ("Ameluz (aminolevulinic acid
    hydrochloride) topical gel in co" -> the brand form), which is better than rejecting a real
    drug because its row carried a broken tail.
    """
    s = re.sub(r"\s+", " ", str(raw or "")).strip(" -:\u2013")
    # Pronunciation guides ride along in caps parens with no digits: "MIPLYFFA (MY-PLY-FAH)
    # (arimoclomol)". Removing them BEFORE the core match lets the core keep the paren that
    # matters -- the generic name -- instead of spending its one parenthetical on the sound-out.
    s = re.sub(r"\(\s*[A-Z][A-Z' -]{2,}\s*\)", " ", s)
    # Modality descriptions ride BETWEEN the code name and the generic: "DTX401 AAV gene therapy
    # (pariglasgene brecaparvovec)". CORE's two words would take "DTX401 AAV" and never reach the
    # parenthetical, publishing /drug/dtx401-aav while /drug/dtx401 and the generic 404 (red team
    # 2026-08-10/11, Ultragenyx PDUFA T-12). The modality is a category, not a name -- remove it so
    # the core becomes "DTX401 (pariglasgene brecaparvovec)". Never matches inside a word.
    s = re.sub(r"\s+(?:AAV|rAAV\w*|lentiviral|mRNA|siRNA)?\s*\b(?:gene|cell)[ -]therapy\b", " ", s,
               flags=re.I)
    s = re.sub(r"\s+", " ", s).strip(" -:\u2013")
    # 2026-11-20 (indexing round 3): a trial-stage tail is the event, not the drug. CORE keeps two words, so
    # "Brepocitinib Phase 3 trial" published /drug/brepocitinib-phase titled "brepocitinib Phase", beside the real
    # /drug/brepocitinib: 28 such pages (-phase, -study) sat in the sitemap as near-duplicates of their drug.
    # Cut from the stage word to the end; never inside a word ("PhaseBio" keeps its name).
    # 2026-11-20 (repeated phrases): a disease stage ("paxalisib Stage IV TNBC study") and a dosing-arm word
    # ("VK2735 maintenance dosing study") are the event too; without them CORE published /drug/paxalisib-stage.
    # 2026-11-25 (readout mine): a hyphenated stage word ("zoldonrasib Earlier-phase CRC studies") is the event
    # too; without it CORE published /drug/zoldonrasib-earlier-phase and test_drug_slugs_not_events blocked the rebuild.
    cut = re.sub(r"\s+(?:Phase\s*(?:[0-9IV]|$)|[A-Za-z]+-(?:phase|stage)\b|study\b|trial\b|Stage\s+(?:[0-9]|[IV]+\b)|maintenance\b).*$", "", s,
                 flags=re.I).strip(" -:\u2013")
    # What is left of "VLU study" is an indication acronym (venous leg ulcer), not a drug: a bare capitals word
    # with no digit, left by a study or trial cut, names the study.
    if cut != s and re.fullmatch(r"[A-Z]{2,5}", cut):
        return paren_rescue(raw) if rescue else None
    s = cut
    # A duration is a protocol, never a drug: "12-week placebo-controlled study" published /drug/12-week-....
    if re.match(r"^\d+[- ](?:week|day|month)s?\b", s, re.I):
        return paren_rescue(raw) if rescue else None
    prev = None
    while s != prev:
        prev = s
        s = DESCRIPTOR.sub("", s).strip(" -:\u2013")
    m = CORE.match(s)
    if not m:
        return None
    paren = m.group(2) or ""
    # A parenthetical in ALL CAPS is an advisory-committee or trial acronym riding along with the
    # name -- "Deramiocel (CTGTAC)" is Deramiocel at a CTGTAC meeting, not a drug called that. Drop
    # it so the entry merges with the drug's other rows instead of spawning a second page.
    inner = paren.strip(" ()")
    if inner and inner.isupper() and len(inner) >= 4 and "-" not in inner:
        paren = ""
    # 2026-12-09 red team: a parenthetical made only of regimen or setting words is not a generic
    # name. "selinexor (monotherapy)" won the display-name contest (lower-case parenthetical) and
    # titled the page "selinexor (monotherapy) PDUFA Date: Jun 28, 2027" while that PDUFA is for
    # selinexor plus ruxolitinib. A fixed word list, never a free token.
    if inner and set(re.findall(r"[a-z-]+", inner.lower())) <= REGIMEN_WORDS:
        paren = ""
    # 2026-12-11 (OMW): "(Phase 3)" and "(Phase 3, global)" are the event's stage, never a generic name.
    if inner and re.search(r"\bphase\b", inner, re.I):
        paren = ""
    s = (m.group(1) + paren).strip()
    # "CALQUENCE plus venetoclax", "Keytruda and ...", "Opdivo in ...": CORE's two words end on the
    # connector, which published /drug/calquence-plus and /drug/keytruda-and (red team 2026-11-01).
    # The drug is the first word; the connector and everything after it is regimen description.
    s = re.sub(r"^(\S+)\s+(?:plus|and|with|in|or|for|vs\.?)$", r"\1", s, flags=re.I)
    # 2026-12-11 (OMW): CORE's second word is often the TRIAL, not the drug: "ABS-201 HEADLINE", "mavorixafor
    # 4WARD", "budoprutug PrisMN", "OV329 global". 97 such pages sat beside the drug's own page (/drug/abs-201-headline,
    # /drug/budoprutug-global next to /drug/budoprutug), splitting one drug's catalysts across URLs. The second word is
    # dropped when it is a study scope word or has a trial name's shape (capitals of five or more, a digit before
    # capitals, or capitals after lower case). A first word written all in capitals is an FDA brand ("DARZALEX
    # FASPRO", "LEQEMBI IQLIK", "BREZTRI AEROSPHERE"), whose second word is part of the product name, so it is kept.
    # A trailing parenthetical then describes the trial ("VELA-TEEN (adolescent HS)") and goes with it, unless it is a
    # single lower-case generic name. A second word that repeats the first as its prefix ("DISC-3405 DISC-3405-102")
    # is a study number.
    m2 = re.match(r"^(\S+)\s+(\S+)(\s*\([^()]*\))?$", s)
    if (m2 and not re.fullmatch(r"[A-Z]+", m2.group(1)) and m2.group(1).lower() not in {"oral", "novel", "topical", "inhaled"}
            and (TRIAL_TAIL.match(m2.group(2)) or m2.group(2).lower().startswith(m2.group(1).lower() + "-"))):
        keep = m2.group(3) or ""
        # Kept only when it reads as a generic name (an INN stem) or a brand ("TTFields therapy (Optune)"), never a
        # population or design word ("(adolescents)", "(registrational)").
        inner2 = keep.strip(" ()")
        if not (re.fullmatch(r"[a-z]+(?:mab|cept|nib|tide|ase|sen|gene|cel|stat|vir|lisib|gliflozin|parin|mycin)"
                             r"(?:-[a-z]{4})?", inner2) or re.fullmatch(r"[A-Z][a-z]{3,}", inner2)):
            keep = ""
        s = m2.group(1) + keep
    # The FDA's four-letter suffix is not part of the drug: "luspatercept-aamt (Reblozyl)" is luspatercept. Named
    # exactly, because a biosimilar's suffix (denosumab-bbdz, Wyost) marks a different product (red team).
    s = re.sub(r"^(luspatercept)-aamt\b", r"\1", s)
    words ={w.lower() for w in re.findall(r"[A-Za-z][A-Za-z-]*", s)}
    first = re.split(r"[\s(-]", s, maxsplit=1)[0].lower()
    if first in TRIAL_WORDS or s.lower() in TRIAL_WORDS:
        return paren_rescue(raw) if rescue else None
    if words & ORG_WORDS:
        return paren_rescue(raw) if rescue else None
    if first in CONF_ACRONYMS and " " in s:
        return paren_rescue(raw) if rescue else None
    if s.isdigit() or len(re.sub(r"[^A-Za-z0-9]", "", s)) < 3:
        return None
    if not (2 <= len(s) <= 70):
        return None
    if JUNK.search(s):
        return paren_rescue(raw) if rescue else None
    if s.count("(") != s.count(")"):
        return None
    # Articles and prepositions as the first WORD mean a sentence fragment, but the boundary must
    # be whitespace: \b after "A" also matches "A-101", which is a real drug candidate and was
    # falsely rejected on the first run.
    if re.match(r"^(?:the|a|an|in|for|with)\s", s, re.I):
        return None
    return s


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:60].rstrip("-")


FULL_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"]


def full_date(iso):
    """'2026-09-04' -> 'September 4, 2026' (the snippet reads as prose; the body's short form
    stays as is)."""
    try:
        y, m, d = (int(x) for x in str(iso)[:10].split("-"))
        return f"{FULL_MONTHS[m - 1]} {d}, {y}"
    except Exception:
        return str(iso)


def pretty(d, dp="day"):
    y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
    if dp == "day":
        return f"{MONTHS[m - 1]} {day}, {y}"
    if dp == "month":
        return f"{MONTHS[m - 1]} {y}"
    # 2026-12-24 (OMW reviewer): a year-only row is stated as the year and a half-year row as the half. Both used to
    # fall through to the quarter of their placeholder day, so "in 2027" (dated 2027-12-31) printed as "Q4 2027" on
    # 254 drug pages. See row_dp() for how a half-year row is told apart.
    if dp.startswith("text:"):   # the company's own words for a year-level window (row_dp)
        return dp[5:]
    if dp == "year":
        return str(y)
    if dp == "half":
        return f"H{1 if m <= 6 else 2} {y}"
    return f"Q{(m - 1) // 3 + 1} {y}"


_LABEL_OK = re.compile(r"^(?:CY\d{4}|[A-Za-z][A-Za-z ,/\-]*\d{4}(?:[A-Za-z ,/\-]+\d{4})?)$")
_LABEL_NO = re.compile(r"\b(?:readouts?|data|expected|studies|topline|results?|upcoming|spoken|patients?|subject|"
                       r"anticipated)\b", re.I)


def guided_words(r):
    """The company's own words for a year-level window ("mid 2027", "late 2027 or early 2028", "by the end of January
    2027"), when the row's guided label is a short, clean phrase; else ''. A leading "in" is dropped."""
    lab = re.sub(r"^\s*in\s+", "", str((r.get("_d") or {}).get("guided_label") or "").strip(), flags=re.I)
    if (len(lab) <= 32 and re.search(r"\d{4}", lab) and not re.fullmatch(r"\d{4}", lab)
            and _LABEL_OK.match(lab) and not _LABEL_NO.search(lab)):
        return lab
    return ""


def row_dp(r):
    """The precision to state a row at. The dataset stores year-only, half-year and other year-level guidance as dp
    "year" (dated to the window's last day). `_d.guided_precision` "half" reads "H1 2027"; a year or window row whose
    guided label is a short, clean phrase is stated in the company's words ("text:mid 2027", see pretty()); any other
    year row reads as its year."""
    dp = r.get("dp") or "day"
    if dp == "year":
        gp = str((r.get("_d") or {}).get("guided_precision") or "")
        if gp == "half":
            return "half"
        w = guided_words(r)
        if w:
            return "text:" + w
    return dp


def prep(dp):
    """'on' a day, '' before the company's own "by ..." words, else 'in'."""
    dp = dp or "day"
    if dp == "day":
        return "on"
    if dp.startswith("text:") and re.match(r"(?i)(by|around|as early as|at)\b", dp[5:]):
        return ""
    return "in"


def esc(s):
    return html.escape(str(s or ""), quote=True)


SHELL = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<link rel="preload" href="/fonts/SpaceGrotesk-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/IBMPlexMono-600.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--bg:#0b1017;--card:#111826;--line:#1f2a3c;--mut2:#8fa3bd;--gold:#e8b44c}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:#dfe9f7;
font:15px/1.65 "IBM Plex Mono",ui-monospace,monospace}}
.wrap{{max-width:880px;margin:0 auto;padding:18px 16px 60px}}
.top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:22px}}
.brand{{font-family:"Space Grotesk",sans-serif;font-weight:700;font-size:20px;color:#fff;
text-decoration:none}}.brand b{{color:var(--gold)}}
.nav a{{color:var(--mut2);text-decoration:none;margin-left:14px;font-size:13px}}
h1{{font-family:"Space Grotesk",sans-serif;font-size:26px;margin:0 0 6px}}
h2{{font-family:"Space Grotesk",sans-serif;font-size:17px;margin:26px 0 8px}}
.row{{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;padding:11px 0;
border-top:1px solid var(--line);color:inherit;text-decoration:none}}
.row:hover{{background:#141d2d}}
.t{{font-weight:600}}.d{{color:var(--mut2);font-size:13.5px}}
.ok{{color:#46d17f}}.bad{{color:#ff8f6b}}
a.lit{{color:#9ec5ff}}
.legal{{margin-top:40px;padding-top:14px;border-top:1px solid var(--line);color:var(--mut2);
font-size:12px;line-height:1.7}}
</style></head><body><div class="wrap">
<div class="top"><a class="brand" href="/">pdufa<b>.bio</b></a>
<div class="nav"><a href="/calendar">Calendar</a><a href="/decisions">Decisions</a>
<a href="/readouts">Readouts</a></div></div>
<h1>{h1}</h1>
{body}
<div class="legal">Facts and dates only; not investment advice. Verify against primary FDA, SEC
and company filings. pdufa.bio is not affiliated with the FDA.</div>
</div></body></html>
"""


# 2026-11-27 phone pass (/drug/bezuclastinib): the approved-use answer read "FDA-approved for in combination with
# sunitinib, adults with advanced GIST ..." and "FDA-approved for reduce the occurrence of ...", and lower-casing
# the first letter wrote "igA Nephropathy", "parkinson's disease", "sanfilippo syndrome", "thyroid Eye Disease".
# The label's own lead-in ("In combination with X, adults with ...") moves after the patients; a use that starts
# with a verb reads "to reduce ..."; a first word is lower-cased only when it is a plain word, not an acronym,
# an eponym or the start of a title-case name (drug_names.lower_first).
_IND_LEAD = re.compile(r"^(in combination with|with|as monotherapy or in combination with|as an? (?:add-on|adjunct(?:ive)?)"
                       r"(?: (?:therapy|treatment))? to) ([^,;]+), (.+)$", re.I | re.S)
_IND_SOLO = re.compile(r"^(?:as )?(?:a )?(?:single[- ]agent|monotherapy),\s*(.+)$", re.I | re.S)
_IND_VERBS = {"reduce", "prevent", "treat", "lower", "improve", "increase", "delay", "slow", "maintain", "induce",
              "decrease", "relieve", "control", "manage"}


_FL = re.compile(r"<!--FACTLEDE:BEGIN-->(.*?)<!--FACTLEDE:END-->", re.S)
_FL_USE = re.compile(r"\bwas approved by the FDA on ([A-Z][a-z]+ \d{1,2}, \d{4}) for (.+?)\.(?=\s+(?:[A-Z][a-z]|\d)|\s*$)")


def factlede_use(tk, day, dec_day):
    """The approved use from /fda-decision/{tk}-{day}'s FACTLEDE, if that sentence dates the approval dec_day."""
    pp = os.path.join(SITE, "fda-decision", f"{tk}-{day}", "index.html")
    if not os.path.exists(pp):
        return None
    m = _FL.search(open(pp, encoding="utf-8", errors="replace").read())
    if not m:
        return None
    txt = html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
    u = _FL_USE.search(re.sub(r"\s+", " ", txt))
    if not u:
        return None
    try:
        d = dt.datetime.strptime(u.group(1), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None
    use = re.sub(r",? the \d+(?:st|nd|rd|th) novel drug approval of \d{4}\b.*$", "", u.group(2)).strip()
    return use if use and d == str(dec_day or "")[:10] else None


# 2026-12-24 (SEO thread, PR 862 red team): Drugs@FDA's own approval records, Jan 2025 on (_fda_approvals_months.json,
# fetched by the rebuild: application, brand, generic, sponsor, new application or efficacy supplement, action date).
# An approval-first opening read "The FDA approved MYQORZO (aficamten) on Nov 13, 2026 for obstructive hypertrophic
# cardiomyopathy" when Nov 13, 2026 was a supplement and oHCM had been approved Dec 19, 2025. An approval matched here
# on the decision's own day says which kind it was.
_DFA_STOP = {"with", "injection", "tablets", "tablet", "sodium", "hydrochloride", "program", "vaccine", "and", "oral",
             "extended", "release", "acetate", "tartrate", "potassium", "mesylate"}


# a new brand the FDA approved as a supplement to an application that already held another brand of the molecule,
# where the Drugs@FDA cache carries only the new brand: AQVESME (mitapivat, thalassemia, Dec 23, 2025, NDA 216196
# SUPPL-3; Agios release of Dec 23, 2025) is a new brand, not an expanded AQVESME
_DFA_NEW_BRAND_SUPPL = {"NDA216196": "mitapivat"}
# approved drugs with only readouts ahead whose dated approval on the page is not an approval of the drug itself:
# Niktimvo (axatilimab) Jan 15, 2025 added vial sizes (first approved Aug 14, 2024); Jakafi XR May 1, 2026 is a new
# formulation of ruxolitinib. PR 862 red team, Dec 24.
_AP_FIRST_SKIP = {"axatilimab", "ruxolitinib"}
# a dated approval on the page that is not an approval of the drug, so its title and description state none:
# Niktimvo's Jan 15, 2025 action added 9 mg and 22 mg vials (Incyte and Syndax release); its first approval, Aug 14,
# 2024, predates the Drugs@FDA file. Omvoh (mirikizumab): our record's Oct 27, 2025 approval has no FDA action behind
# it (PR 862 red team read Drugs@FDA; its 2025 approvals on file are dated Jan 15, 2025).
_AP_DATE_NOT_THE_DRUG = {"axatilimab", "mirikizumab", "omvoh"}
# pages whose date moves to the FDA's own day (each with a /corrections entry). Other pages whose record sits a few days
# off Drugs@FDA keep their date until the decision pages move with them (OMW thread), so the two never disagree.
_DFA_DATE_ALIGN = {"ranibizumab", "vyvgart", "enhertu"}
# 2026-12-24 (PR 873 red team): pages whose supplement-day use the drug's current FDA label lists in section 1, read that
# day from the label (Drugs@FDA label PDF, DailyMed, FDALabel, or the sponsor's prescribing information). Only these keep
# that use, without the supplement's day.
# Joenja and leniolisib are left out: our row says "APDS in children", while the label limits use to patients 4 years
# and older weighing 27 kg or more.
_SUPP_USE_ON_LABEL = {
    "aficamten", "ameluz", "capivasertib", "truqap", "satralizumab", "enspryng", "foundayo", "gazyva", "hyrnuo",
    "ibtrozi", "imlunestrant", "inluriyo", "jaypirca", "jemperli", "kerendia", "mr-141",
    "pombiliti", "remibrutinib", "rhapsido", "talzenna", "tecentriq", "ultomiris", "zanidatamab", "ziihera", "zoryve",
}
# what the questions on those pages say instead of an approval on the record's date
_AP_DATE_NOTE = {
    "axatilimab": ("Niktimvo (axatilimab-csfr) was first approved on August 14, 2024. The January 15, 2025 action on "
                   "record below added 9 mg and 22 mg vials; it was not a new approval of the drug."),
    "omvoh": ("Drugs@FDA lists efficacy supplements for Omvoh (mirikizumab-mrkz) approved on January 15, 2025. The "
              "October 27, 2025 date on record below is the date of the FDA's letters for a labeling supplement "
              "approved on October 23, 2025, not a new approval of the drug."),
}
_AP_DATE_NOTE["mirikizumab"] = _AP_DATE_NOTE["omvoh"]
# pages left as they are: /drug/brepocitinib's sponsor line comes from a dataset row the OMW thread is fixing
_DFA_LEAVE = {"brepocitinib"}



def _dfa_toks(s):
    return {t for t in re.findall(r"[a-z0-9]{4,}", str(s or "").lower()) if t not in _DFA_STOP}


def _load_dfa():
    try:
        f = json.load(open(os.path.join(HERE, "_fda_approvals_months.json"), encoding="utf-8"))
        return [it for v in f.values() if isinstance(v, dict) for it in v.get("items", []) if it.get("date")]
    except Exception:
        return []


_DFA = None


def dfa_match(day, names):
    """(item, first_date, later) for the Drugs@FDA approval on `day` of a product named in `names`, or (None, None, None).
    item: the record matched on that exact day (brand or generic shares a word with the page's names, brand preferred).
    first_date: the earliest earlier approval of the same brand or application on file (None when it predates 2025).
    later: the dates of later approvals of the same application on file."""
    global _DFA
    if _DFA is None:
        _DFA = _load_dfa()
    T = set()
    for n in names:
        T |= _dfa_toks(n)
    # a match on the molecule alone counts only where the page names no brand of its own: /drug/rybelsus matched
    # Ozempic's supplement (both semaglutide, one day) and read "as Ozempic" (PR 862 red team, third pass)
    _out = {t for t in _dfa_toks(re.sub(r"\([^)]*\)", " ", str(names[0] if names else ""))) if not re.search(r"\d", t)}
    same = [it for it in _DFA if it["date"] == str(day)[:10]
            and ((_dfa_toks(it.get("brand")) & T)
                 or (_dfa_toks(it.get("generic")) & T and _out <= _dfa_toks(it.get("generic"))))]
    if not same:
        return None, None, None
    same.sort(key=lambda it: (not (_dfa_toks(it.get("brand")) & T), it.get("kind") != "efficacy supplement"))
    it = same[0]
    bt = _dfa_toks(it.get("brand"))
    # a first approval is an original application (ORIG), of this application or of the same brand under another
    # (Wilserdly's second NDA); an earlier supplement on file is not one (Afrezza, approved 2014, has 2026 supplements)
    prior = sorted(x["date"] for x in _DFA if x["date"] < it["date"] and x.get("kind") == "new application"
                   and str(x.get("sub") or "").startswith("ORIG")
                   and (x.get("app") == it.get("app")
                        or (it.get("kind") == "new application" and bt and _dfa_toks(x.get("brand")) == bt)))
    later = sorted(x["date"] for x in _DFA if x["date"] > it["date"] and x.get("app") == it.get("app"))
    return it, (prior[0] if prior else None), later


def dfa_expanded(it, first):
    """True when the matched approval added to an approved product: an efficacy supplement, or a new application of a
    brand already approved on file (Wilserdly's second NDA, Nov 23, 2026)."""
    return bool(it) and (it.get("kind") == "efficacy supplement" or bool(first))


def indication_clause(i):
    """An indication as a clause that reads after "FDA-approved for" or "tracked on pdufa.bio:"."""
    t = re.sub(r"\s+", " ", str(i or "")).strip()
    m = _IND_LEAD.match(t)
    if m:
        lead = m.group(1).lower()
        lead = "in combination with" if lead == "with" else lead
        rest = m.group(3)
        head, sep, tail = rest.partition(";")
        t = f"{head.rstrip()}, {lead} {m.group(2).strip()}" + (sep + tail if sep else "")
    m = _IND_SOLO.match(t)
    if m:  # "Single agent, adjuvant treatment of ..." reads as "adjuvant treatment of ..., as a single agent"
        head, sep, tail = m.group(1).partition(";")
        t = f"{head.rstrip()}, as a single agent" + (sep + tail if sep else "")
    t = lower_first(t)
    if t.split(" ", 1)[0] in _IND_VERBS:
        t = "to " + t
    return t


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = json.loads(re.search(r"export default (\[.*\])",
                                open(DATASET, encoding="utf-8", errors="replace").read(),
                                re.S).group(1))
    for r in rows:   # state each row at its real precision (row_dp); in memory only, the dataset is not rewritten
        if row_dp(r) != (r.get("dp") or "day"):
            r["dp"] = row_dp(r)

    # 2026-11-18 (design red team, change 5): how each decision page holds its outcome (sourced, inferred from the
    # price move, or unsourced), read the way /decisions counts it. The lede, the FAQ and the title said "The FDA
    # approved X on <day>" and "every date links its source" for outcomes the decision page itself calls inferred.
    from refresh_provenance_counts import page_kind as _page_kind
    _kinds = {}

    def kind_of(tk, day):
        k = f"{tk}-{day}"
        if k not in _kinds:
            pp = os.path.join(SITE, "fda-decision", k, "index.html")
            _kinds[k] = _page_kind(open(pp, encoding="utf-8", errors="replace").read()) if os.path.exists(pp) else None
        return _kinds[k]

    # 2026-11-19 (Livsayis red team): a decision page whose Verified line says no public FDA record states the
    # action day (label_announcement_only_dates.py) is dated by the sponsor's announcement. The lede and the FAQ
    # said "The FDA approved X on <announcement day>", asserting a day the decision page itself says we lack.
    _ann = {}
    # 2026-12-20 (Niktimvo red team): the Verified line also reads "No FDA record of the action day on this page"
    # (20 pages). /drug/axatilimab said "FDA approved on January 16, 2025" for a Jan 15 after-close announcement.
    _ANN_RX = re.compile(r"FDA action day (?:not yet posted|not found in a public FDA record)"
                         r"|No FDA record of the action day")

    def _px_tail(key):
        """2026-12-11: a decision page built with no_prices (price feed down) has no share-price reaction yet."""
        pp = os.path.join(SITE, "fda-decision", "-".join(key), "index.html")
        doc = open(pp, encoding="utf-8", errors="replace").read() if os.path.exists(pp) else ""
        return ("; its share-price chart is added once daily closes load." if "closes through the decision day are not "
                "loaded yet" in doc else " and the measured share-price reaction.")

    def ann_day(tk, day):
        pp = os.path.join(SITE, "fda-decision", f"{tk}-{day}", "index.html")
        from announced_day import announced_iso
        return announced_iso(open(pp, encoding="utf-8", errors="replace").read() if os.path.exists(pp) else "", day)

    def ann_only(tk, day):
        k = f"{tk}-{day}"
        if k not in _ann:
            pp = os.path.join(SITE, "fda-decision", k, "index.html")
            doc = open(pp, encoding="utf-8", errors="replace").read() if os.path.exists(pp) else ""
            vb = re.search(r"<!--VERIFIED:BEGIN-->(.*?)<!--VERIFIED:END-->", doc, re.S)
            _ann[k] = bool(vb and _ANN_RX.search(vb.group(1)))
        return _ann[k]

    # outcome facts from the decisions archive
    arch = {}
    darch = os.path.join(SITE, "decisions", "index.html")
    if os.path.exists(darch):
        dh = open(darch, encoding="utf-8", errors="replace").read()
        for tk, day, frag in re.findall(
                r'<a class="row" href="/fda-decision/([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})"[^>]*>(.*?)</a>',
                dh, re.S):
            txt = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", frag))).strip()
            outcome = ("Approved" if re.search(r"\bapproved\b", txt, re.I)
                       else "CRL" if re.search(r"\bcrl\b|complete response", txt, re.I) else "")
            arch.setdefault((tk, day), outcome)

    # SECOND SOURCE: the decision pages themselves. The dataset only carries live catalysts, so a
    # drug whose story is finished -- MIPLYFFA, one of exactly three queries with a documented
    # 100%-CTR click -- had no page because its only rows are in the archive. Each decision page's
    # title carries the full drug string ("MIPLYFFA (MY-PLY-FAH) (arimoclomol)") where the archive
    # row truncates it, so the titles are the source. A synthesized row points at the decision
    # page, which carries the outcome, the chart and the provenance: nothing new is claimed.
    T1 = re.compile(r"^([A-Z]{1,6}) FDA Decision ([^:]+): (Approved|Complete Response Letter)"
                    r"\s*-\s*(.+?)\s*\|", re.I)
    T2 = re.compile(r"^([A-Z]{1,6}) FDA Decision \(([^)]+)\):\s*(.+?):\s*"
                    r"(Approved|Complete Response Letter|CRL)\s*\|", re.I)
    arch_rows = []
    # 2026-11-18 red team: an archive page's FDA action day comes from _fda_action_archive.json (the FDA's own
    # record) when the page has no dataset row. /drug/linzess said "approved May 27" (AbbVie's release) after the
    # decision pages moved to the FDA's May 21 (NDA 202811 S-023), because this source never read the archive.
    try:
        _faa = json.load(open(os.path.join(HERE, "_fda_action_archive.json"), encoding="utf-8"))
        _faa = _faa if isinstance(_faa, dict) else {}
    except Exception:
        _faa = {}
    for dp_ in sorted(glob.glob(os.path.join(SITE, "fda-decision", "*", "index.html"))):
        slug_ = os.path.basename(os.path.dirname(dp_))
        md_ = re.match(r"([A-Z]{1,6})-(\d{4}-\d{2}-\d{2})$", slug_)
        if not md_:
            continue
        doc_ = open(dp_, encoding="utf-8", errors="replace").read()
        tm_ = re.search(r"<title[^>]*>(.*?)</title>", doc_, re.S)
        if not tm_:
            continue
        ttl_ = html.unescape(re.sub(r"\s+", " ", tm_.group(1))).strip()
        m1, m2 = T1.match(ttl_), T2.match(ttl_)
        drug_ = m1.group(4) if m1 else (m2.group(3) if m2 else "")
        # 2026-12-07: the decision title is fitted to 70 characters and may carry a shorter name; the name this source
        # keys drug pages on is kept beside it (rewrite_decision_snippets.py), so a fitted title renames nothing
        _kn = re.search(r"<!--TITLEDRUG:(.*?)-->", doc_)
        # 2026-12-20: "Approval Announced" titles (an archive page with no FDA record of the action day) key the same way
        if not drug_ and _kn and re.match(r"^.+?\s+(?:FDA Approval Announced|Approval Announced|Approved|CRL|Withdrawn)\b",
                                          ttl_):   # where the title form read one
            drug_ = html.unescape(_kn.group(1)).strip()
        if not drug_:
            # ANSWER-FORMAT titles (rewrite_decision_snippets.py, 2026-09-02):
            # "{drug} Approved Aug 19, 2026, 4 Days Early | RARE FDA Decision | pdufa.bio".
            # When T1/T2 stopped matching, THIS SOURCE COLLAPSED SILENTLY and the daily
            # rebuild deleted 229 brand-name drug pages (bixlenvo, zusduri, arexvy...)
            # because a drug that vanishes from the data loses its page BY DESIGN. The
            # prune was correct; the parser was blind. Never let a title-format change
            # starve this source again without test_corpus_floor.py catching it.
            # 2026-12-07: a title fitted to 70 characters may end at "| TK FDA Decision" or "| TK FDA"
            m3 = re.match(r"^(.+?)\s+(?:FDA Approval Announced|Approval Announced|Approved|CRL|Withdrawn)\b.*\|\s*[A-Z]{1,6} "
                          r"FDA(?: Decision)?\s*(?:\||$)", ttl_)
            drug_ = m3.group(1).strip() if m3 else ""
            if drug_.lower() in ("price-only", "source-verified", "primary-sourced",
                                 "the application under review"):
                drug_ = ""
        if not drug_:
            continue
        # The title may carry a shortened form ("MIPLYFFA (MY-PLY-FAH)") while the page body holds
        # the full one with the generic name ("MIPLYFFA (MY-PLY-FAH) (arimoclomol)"). The generic
        # is what people search, so if the body extends the title's drug with a lowercase
        # parenthetical, take the extended form.
        ext_ = re.search(re.escape(drug_) + r"\s*\(([a-z][a-z0-9 -]{4,40})\)",
                         html.unescape(doc_))
        if ext_:
            drug_ = f"{drug_} ({ext_.group(1)})"
        # type "FDA decision", not "PDUFA" (red team 2026-10-04): an archive page carries the
        # decision day; whether that day was also the goal date is not established by the archive.
        _ar = {"t": md_.group(1), "d": md_.group(2), "dp": "day", "type": "FDA decision",
               "st": "Decided", "name": drug_,
               "url": f"/fda-decision/{slug_}"}
        _fd = str((_faa.get(slug_) or {}).get("date") or "")
        if not _fd:
            # 2026-12-24 (OMW): with no archive entry, the decision page's own verified line names the FDA's action day
            # ("FDA action day January 30, 2026 (FDA Complete Response Letter)"); /drug/anaphylm dated Aquestive's CRL by
            # the Feb 2 announcement and /drug/ctx-1301 Cingulate's by Jun 2, though both pages cite the FDA's letter
            _vb = re.search(r"<!--VERIFIED:BEGIN-->(.*?)<!--VERIFIED:END-->", doc_, re.S)
            _vm = re.search(r"FDA action day ([A-Z][a-z]+ \d{1,2}, \d{4})",
                            html.unescape(re.sub(r"<[^>]+>", "", _vb.group(1))) if _vb else "")
            if _vm:
                try:
                    _fd = dt.datetime.strptime(_vm.group(1), "%B %d, %Y").date().isoformat()
                except ValueError:
                    _fd = ""
        if re.match(r"\d{4}-\d{2}-\d{2}$", _fd) and _fd != md_.group(2):
            _ar["_d"] = {"fda_action_date": _fd}
        arch_rows.append(_ar)
    print(f"archive source: {len(arch_rows)} decided rows with a parseable drug name")
    # 2026-12-09 red team: "No FDA decision for XPOVIO (selinexor) is in our archive yet" read as
    # "never approved" for drugs approved before the archive begins (XPOVIO 2019, Reblozyl 2019).
    # The answers now say where the archive starts and name the FDA's own record.
    _ad = sorted(str(r.get("d") or "") for r in arch_rows if re.match(r"\d{4}-\d{2}-\d{2}$", str(r.get("d") or "")))
    ARCH_START = pretty(_ad[0], "month") if _ad else ""

    # THIRD SOURCE (audit 2026-08-18c): curated under-review rows. AI grounding queries cite us
    # for drugs with a live FDA application but NO public action date ("pdufa date for
    # daraonrasib" -- 14 citations, 47 impressions, no page). No dataset row can honestly carry
    # them: a row needs a date and inventing one breaks the precision rules. These rows render
    # when_text where a date would be, and the honest answer -- "accepted on X, date not
    # public" -- IS the page. Every row carries its primary source.
    manual_rows = []
    try:
        manual_rows = json.load(open(os.path.join(HERE, "_drug_pages_manual.json"),
                                     encoding="utf-8")).get("rows", [])
        print(f"manual source: {len(manual_rows)} under-review row(s)")
    except Exception:
        pass

    # FOURTH SOURCE (2026-12-25, OMW): a second FDA decision on a company's decision day (_same_day_decisions.json;
    # DECNUPAZ on AbbVie's May 27, 2026 LINZESS page) gets its own drug page here. It is kept out of the dataset (see
    # inject_same_day_decisions.py); this row exists only inside this build and links to the page's block.
    same_day_rows = []
    try:
        for _e in json.load(open(os.path.join(HERE, "_same_day_decisions.json"), encoding="utf-8")).get("entries", []):
            _dy = _e["page"].rsplit("-", 3)
            same_day_rows.append({
                "id": _e["id"], "t": _e["t"], "company": _e.get("company"), "d": "-".join(_dy[1:]), "dp": "day",
                "dcd": "-".join(_dy[1:]), "name": _e["name"], "type": "PDUFA", "ta": _e.get("ta", ""), "cap": "",
                "st": "Decided", "oc": _e.get("oc"), "url": f"/fda-decision/{_e['page']}",
                "_d": {"indication": _e.get("indication"), "brand": _e.get("brand"), "inn": _e.get("inn"),
                       "same_day_anchor": _e["anchor"], "fda_action_date": _e.get("fda_action_date"),
                       "fda_action_source_url": _e.get("letter"), "goal_unsourced": _e.get("goal_unsourced")}})
        print(f"same-day source: {len(same_day_rows)} second decision(s) on a decision day")
    except Exception:
        pass

    # Confirmed readout outcomes: an event with a reported result must not be presented as an
    # upcoming catalyst on its drug page, and its row should link the company release.
    try:
        confirmed = {c.get("id"): c for c in json.load(
            open(os.path.join(HERE, "readout_reported_manual.json"), encoding="utf-8")
        ).get("reported", [])}
    except Exception:
        confirmed = {}

    # FDA brand names (fetch_fda_brands.py cache, keyed by slug): the approval snippet names
    # the brand a reader will search next ("Etcamah"), the same value add_drug_schema puts in
    # alternateName. Read-only here; that script owns the cache.
    try:
        brands = json.load(open(os.path.join(HERE, "_fda_brand_names.json"), encoding="utf-8"))
        brands = brands if isinstance(brands, dict) else {}
    except Exception:
        brands = {}

    FAD = {}
    for _r in rows:
        _fa = (_r.get("_d") or {}).get("fda_action_date")
        # 2026-12-24 (OMW): a CRL is dated by the FDA's letter too where the row cites it (the ivonescimab page said the
        # FDA "issued a Complete Response Letter ... on Nov 15, 2026", Summit's announcement day; the letter is dated Nov 13)
        if _fa and _r.get("dcd") and (str(_r.get("oc") or "") == "Approved"
                                      or (_r.get("_d") or {}).get("fda_action_source_url")):
            FAD[(str(_r.get("t") or "").upper(), _r["dcd"])] = _fa
    for _r in arch_rows:     # the FDA's own day for archive-only decisions (see _faa above)
        _fa = (_r.get("_d") or {}).get("fda_action_date")
        if _fa:
            FAD.setdefault((str(_r.get("t") or "").upper(), _r["d"]), _fa)
    FAD_ALL = FAD
    drugs = {}
    rejected = []
    for r in rows + arch_rows + manual_rows + same_day_rows:
        # 2026-12-11 (OMW): a conference row names a meeting, never a drug. CORE cut "Heart Rhythm Society Annual
        # Meeting" to "Heart Rhythm" before ORG_WORDS could see "Society", and ten meetings had drug pages
        # (/drug/heart-rhythm, /drug/escmid-global, /drug/j-p-morgan ...); they 301 to their conference pages.
        if str(r.get("type") or "") == "Conference":
            continue
        name = clean_name(r.get("name"))
        if not name:
            if str(r.get("name") or "").strip():
                rejected.append(str(r.get("name"))[:60])
            continue
        # Key on the brand token(s) alone, so "Deramiocel" and "Deramiocel (CAP-1002)" are one
        # page. The parenthetical stays in the DISPLAY name -- and the form whose parenthetical
        # looks like a generic (has lowercase) beats a bare name, because "Brand (generic)" is the
        # form both searchers and the FDA use.
        # 2026-12-24 (OMW): a dosing schedule in brackets names one product of the drug, not the drug.
        # /drug/lenacapavir was titled "lenacapavir (once-yearly intramuscular)", taken from a trial-readout row, while
        # the page also carries the Jun 18, 2025 Yeztugo approval (twice-yearly injection) and the once-weekly oral
        # Yeztugo application with a Feb 2, 2027 goal date (Gilead release, June 15, 2026), so it said the FDA approved
        # "lenacapavir (once-yearly intramuscular)" and that the once-yearly injection was under review. Such a name
        # is shown as the bare drug name.
        _sched = lambda s: bool(re.search(r"\((?:[^)]*\b)?(?:once|twice|three times)[- ](?:a[- ])?(?:daily|weekly|monthly|"
                                          r"yearly|annually|day|week|month|year)\b[^)]*\)", s, re.I))
        # The same for a bracket that names a way the drug is used in a trial, not the drug: /drug/revumenib was headed
        # "revumenib (pre-emptive therapy)", the use in a trial after transplant, while the FDA approved it as Revuforj
        # for relapsed or refractory acute leukemia; its next name in line was "revumenib (informs SNDX-62122)", a
        # trial note.
        _use = lambda s: bool(re.search(r"\((?:pre-?emptive|maintenance|adjuvant|neoadjuvant|salvage|consolidation|"
                                        r"first-line|second-line|frontline)(?: (?:therapy|treatment|setting|use))?\)"
                                        r"|\(informs [^)]*\)", s, re.I))
        if _sched(name) or _use(name):
            name = re.split(r"\s*\(", name)[0].strip()
        slug = slugify(re.split(r"\s*\(", name)[0])
        if not slug:
            continue
        # Red team 2026-11-01: conference names, guideline fragments and trial descriptors were still
        # reaching /drug as indexable pages (/drug/european-respiratory, /drug/obesityweek,
        # /drug/keytruda-and, /drug/r-chop ...). A slug matching JUNK_SLUG is never a drug page.
        if JUNK_SLUG.search(slug):
            rejected.append(str(r.get("name"))[:60])
            continue
        # BRAND ASSIGNED AT APPROVAL (audit 2026-10-03, Tier 2.3). When "Tavapadon (TEMPO)" became
        # "JUVMO (tavapadon)" the key moved to the brand, /drug/tavapadon was deleted and a new
        # /drug/juvmo appeared -- the indexed URL a searcher of the INN lands on vanished the same
        # day the drug was approved. A published drug URL never moves because a brand was
        # assigned: when the brand has no page yet and the generic in the parenthetical does, the
        # row stays on the generic page, which states the brand (alternateName + "marketed as").
        mg = re.search(r"\(([a-z][a-z0-9-]{4,40})\)\s*$", name)
        brand_alias = None
        if mg:
            gslug0 = slugify(re.sub(r"-[a-z]{4}$", "", mg.group(1)))
            if (gslug0 and gslug0 != slug
                    and not os.path.isfile(os.path.join(SITE, "drug", slug, "index.html"))
                    and os.path.isfile(os.path.join(SITE, "drug", gslug0, "index.html"))):
                brand_alias = re.split(r"\s*\(", name)[0].strip()
                slug = gslug0
        d = drugs.setdefault(slug, {"name": name, "rows": []})
        if brand_alias:
            d["brand_alias"] = brand_alias
            # Red team 2026-12-08: the same merge also catches a generic name or INN on rows still
            # in trials ("anitocabtagene autoleucel (anito-cel)", "naxtarubicin (annamycin)"), and
            # the page called each "the brand name ... since FDA approval". A lower-case name is
            # never called a brand; the About block also needs a decided row (see below).
            if not brand_alias[:1].islower() and not re.search(r"\d", brand_alias):
                d["alias_is_brand"] = True
        cur_has = "(" in d["name"] and re.search(r"\([^)]*[a-z]", d["name"])
        new_has = "(" in name and re.search(r"\([^)]*[a-z]", name)
        if (new_has and not cur_has) or (bool(new_has) == bool(cur_has) and len(name) > len(d["name"])):
            d["name"] = name
        d["rows"].append(r)

    # GENERIC <-> BRAND ALIAS JOIN (2026-08-29). Keying on the brand token splits
    # "Ziihera (zanidatamab-hrii)" and "Zanidatamab" into separate pages, and the generic
    # page then sees none of the brand page's events. /drug/zanidatamab -- holder of the
    # only 100%-share AI grounding query on the property -- said "no FDA decisions are on
    # record" while the FDA had approved zanidatamab twice under Ziihera. That sentence was
    # false on its face. Where a brand page's parenthetical is the generic name of another
    # page (with or without the FDA's 4-letter suffix, -hrii and the like), the generic
    # page inherits the brand page's rows and states the marketing name. Events render with
    # their own links, so nothing is claimed twice.
    # Audit 2026-09-05 (0800 slot) P1-4: "MOLBREEVI (molgramostim inhalation)" split from
    # "Molgramostim" because the parenthetical carries a dosage-form word after the
    # generic. /drug/molgramostim -- the INN a reader searches -- said "0 upcoming" while
    # the Nov 22, 2026 PDUFA sat on /drug/molbreevi. A trailing dosage-form word (from a
    # fixed list, never a free token) is stripped before the generic is compared.
    FORM_WORDS = {"inhalation", "injection", "injectable", "tablets", "tablet", "capsules",
                  "capsule", "oral", "solution", "cream", "gel", "ointment", "topical",
                  "subcutaneous", "intravenous", "nasal", "spray", "powder", "suspension"}
    for slug in list(drugs):
        # 2026-12-25 (OMW, upkeep red team of #965): a capitalised generic in the brackets ("BEQALZI (Sonrotoclax)",
        # the archive's own spelling) was never matched, so /drug/sonrotoclax said no FDA decision was on record.
        m = re.search(r"\(([A-Za-z][a-z0-9-]{4,40})((?:\s+[a-z-]+){0,2})\)\s*$", drugs[slug]["name"])
        if not m or any(w not in FORM_WORDS for w in m.group(2).split()):
            continue
        # a capitalised bracket counts only after an all-capitals brand: "acalabrutinib (Calquence)" names the brand
        # in its brackets, and the generic page must not hand its events to the brand page
        if m.group(1)[:1].isupper() and not re.fullmatch(r"[A-Z][A-Z0-9 -]+", drugs[slug]["name"][:m.start()].strip()):
            continue
        gen = slugify(re.sub(r"-[a-z]{4}$", "", m.group(1).lower()))
        if gen and gen != slug and gen in drugs:
            g = drugs[gen]
            have = {(str(r.get("t") or ""), str(r.get("d") or "")) for r in g["rows"]}
            extra = [r for r in drugs[slug]["rows"]
                     if (str(r.get("t") or ""), str(r.get("d") or "")) not in have]
            if extra:
                g["rows"].extend(extra)
                g["marketed_as"] = (drugs[slug]["name"], slug)
                print(f"  alias join: /drug/{gen} inherits {len(extra)} event(s) from "
                      f"/drug/{slug} ({drugs[slug]['name']})")

    # 2026-12-25 (OMW, from the search thread): a page named by a code name or nickname whose approved PDUFA row carries
    # the FDA brand (_d.brand) never named that brand when the brand has its own page: /drug/anito-cel (273 Bing AI
    # citations) never said ZENDDMYA, /drug/cagrisema never said Glemway, /drug/mr-107a-02 never said KLADGLO. CBER
    # products (CAR-T) are not in Drugs@FDA, so no Drugs@FDA match names the brand either. The page now states the
    # marketing name and links the brand page, as the alias join does. Only an approved FDA row's own brand counts,
    # only when /drug/<brand> exists, and never where the brand already shares a word with the page's name.
    for slug, g in drugs.items():
        if g.get("marketed_as"):
            continue
        for r in g["rows"]:
            b = str((r.get("_d") or {}).get("brand") or "").strip()
            if (not b or str(r.get("oc") or "") != "Approved"
                    or str(r.get("type") or "").upper() not in ("PDUFA", "FDA DECISION", "FDA ACTION")):
                continue
            b0 = re.split(r"\s*[(+]", b)[0].strip()
            bs = slugify(b0)
            if bs and bs != slug and bs in drugs and not (_dfa_toks(b) & _dfa_toks(g["name"])):
                g["marketed_as"] = (drugs[bs]["name"], bs)
                g["row_brand"] = b0
                print(f"  brand on file: /drug/{slug} is marketed as {b0} (/drug/{bs})")
                break

    # regenerate from scratch: a vanished drug must lose its page.
    # Windows quirk (2026-08-12): synced folders set the ReadOnly attribute on directories, and
    # os.rmdir then fails with Access Denied. The onexc handler clears the attribute and retries,
    # so a local run behaves like the Linux CI run instead of dying on the first flagged dir.
    if not a.dry_run:
        if os.path.isdir(OUT):
            def _unlock(fn, path, _exc):
                os.chmod(path, 0o777)
                fn(path)
            try:
                shutil.rmtree(OUT, onexc=_unlock)          # Python >= 3.12
            except TypeError:
                shutil.rmtree(OUT, onerror=lambda f, p, e: (_unlock(f, p, e)))
        os.makedirs(OUT, exist_ok=True)

    today = _eastern_today().isoformat()
    written = 0
    index_items = []

    for slug, d in sorted(drugs.items()):
        name = d["name"]
        rs = sorted(d["rows"], key=lambda r: r.get("d") or "")
        # 2026-12-25 (OMW): a same-day row (DECNUPAZ, on the LINZESS page ABBV-2026-05-27) shares its page key with
        # the page's own decision, so every (ticker, day) lookup below would date it by LINZESS's May 21 FDA action.
        # On its own drug page the key carries the same-day decision's FDA day instead.
        _sdr = {(str(r.get("t") or "").upper(), r.get("d")): r["_d"]["fda_action_date"]
                for r in rs if (r.get("_d") or {}).get("same_day_anchor") and (r.get("_d") or {}).get("fda_action_date")}
        FAD = {**FAD_ALL, **_sdr} if _sdr else FAD_ALL
        tks = sorted({str(r.get("t") or "").upper() for r in rs if r.get("t")})
        # 2026-12-20 (OMW): sponsor of the FDA application (the company with PDUFA rows) first, then alphabetical as before.
        # Alphabetical order put a partner ahead of the sponsor: /drug/jemperli read "For AnaptysBio" over GSK's Oct 19,
        # 2026 approval. Row counts are no tie-breaker: red team, /drug/axatilimab -- Syndax has more readout rows, but
        # FDA lists Incyte as Niktimvo's sponsor.
        _cn = {}
        for r in rs:
            c = r.get("company")
            if c:
                _cn[c] = (_cn.get(c, (0, 0))[0] + (str(r.get("type")) == "PDUFA"), _cn.get(c, (0, 0))[1] + 1)
        comps = sorted(_cn, key=lambda c: (-_cn[c][0], c))
        inds = sorted({(r.get("_d") or {}).get("indication") for r in rs
                       if (r.get("_d") or {}).get("indication")})
        # 2026-10-04 red team (/drug/jaypirca): an indication the FDA has APPROVED was listed as
        # "Indication under review" and answered "under review or in development". Split them.
        ap_inds = sorted({(r.get("_d") or {}).get("indication") for r in rs
                          if (r.get("_d") or {}).get("indication") and str(r.get("st")) == "Decided"
                          and str(r.get("oc")) == "Approved"})
        # 2026-10-04 red team #2: "Approved indication in our records: Adult patients with..." read
        # as the drug's ONLY approved use (Jaypirca has four). Name the approval day of each one
        # and lower-case the leading word so it reads as a clause.
        # 2027-01-01 (OMW red team, /drug/gedatolisib): only the approved decision row dates an approval. A later
        # readout row with the same indication text (VIKTORIA-1 safety poster, Dec 10, 2026) overwrote the day, and the
        # page said Revtorpyk was "approved Dec 10, 2026"; Drugs@FDA lists one action for NDA 219908, Jul 14, 2026.
        _ap_day = {}
        for r in rs:
            _i = (r.get("_d") or {}).get("indication")
            if _i in ap_inds and str(r.get("st")) == "Decided" and str(r.get("oc")) == "Approved":
                _ap_day[_i] = ((r.get("_d") or {}).get("fda_action_date") or r.get("dcd") or r.get("d") or "")
        def _ap_txt(i):
            t = indication_clause(i)
            dd = _ap_day.get(i, "")
            return t + (f" (approved {pretty(dd, 'day')})" if re.match(r"^\d{4}-\d{2}-\d{2}$", dd) else "")
        pend_inds = [i for i in inds if i not in ap_inds and not any(
            (r.get("_d") or {}).get("indication") == i and str(r.get("st")) in ("Decided", "Withdrawn")
            for r in rs)]
        # 2026-12-06 red team (/drug/povetacicept): "Indications under review: Generalized myasthenia
        # gravis; IgA nephropathy" -- the BLA is IgA nephropathy only; gMG came from a Phase 2 readout
        # row. Only an indication on a pending PDUFA (or AdComm / manual under-review) row is under FDA
        # review; an indication seen only on readout or conference rows is in clinical trials.
        def _rev_row(r):
            return (str(r.get("type") or "").upper() in ("PDUFA", "ADCOMM")
                    or str(r.get("st") or "").lower() == "under review")
        rev_inds = [i for i in pend_inds if any(
            (r.get("_d") or {}).get("indication") == i and _rev_row(r) for r in rs)]
        dev_inds = [i for i in pend_inds if i not in rev_inds]
        _art = lambda w: "an" if str(w)[:1].lower() in "aeiou" else "a"  # noqa: E731

        events = []
        n_dec = 0
        seen_decision = set()
        for r in rs:
            day = r.get("d") or ""
            dp = r.get("dp") or "day"
            typ = str(r.get("type") or "catalyst")
            typ = typ.upper() if typ.lower() == "pdufa" else typ
            # 2026-10-04 red team #2: a decided row with no sourced goal date is dated by the FDA
            # ACTION, not a PDUFA goal; labelling it "PDUFA" told readers the action day was a goal.
            if typ == "PDUFA" and (r.get("_d") or {}).get("goal_unsourced"):
                typ = "FDA action"
            tk = str(r.get("t") or "").upper()
            # ONE DECISION, ONE ROW (2026-10-08): a decided row whose action day differs from its goal
            # day (Atebrioz 09-25 vs 09-26, Tecentriq 10-08 vs 10-09) was listed twice, once as the
            # archive's dated decision and once as a bare "PDUFA" goal row with no outcome. The
            # archive row carries the decision; the goal date is stated on the decision page.
            _dcd = str(r.get("dcd") or "")[:10]
            _moved = (str(r.get("st") or "").lower() == "decided" and _dcd and _dcd != day
                      and (tk, _dcd) in arch)
            # 2026-10-17: skip only if the archive row really is on THIS page. RYZUMVI (IRD, announced 10-16,
            # goal 10-17) has an "Approval Announced" title the archive source does not parse, so both rows
            # were skipped, the page had no events, and the rebuild deleted /drug/phentolamine-ophthalmic.
            if _moved and any(str(x.get("type")) == "FDA decision" and str(x.get("t") or "").upper() == tk
                              and str(x.get("d") or "") == _dcd for x in rs):
                continue
            if _moved:
                day = _dcd                     # render the decision itself, dated by the decision page
                dp = "day"                     # the decision page is dated to the day (a goal month is not)
                typ = "FDA decision"
            # 2026-10-09 (audit P0): a WITHDRAWN application is dated by its withdrawal, labelled as
            # such, and links its event page; it is not a PDUFA date that is still ahead.
            if str(r.get("st") or "").lower() == "withdrawn":
                _w = str((r.get("_d") or {}).get("withdrawn_date") or "")[:10]
                _wt = pretty(_w, "day") if re.match(r"^\d{4}-\d{2}-\d{2}$", _w) else "date not sourced"
                events.append(f'<a class="row" href="{esc(str(r.get("url") or f"/pdufa/{tk}"))}">'
                              f'<span class="t">Application withdrawn &middot; {esc(_wt)} '
                              f'<span class="bad">Withdrawn before its {esc(pretty(day, dp))} goal date</span></span>'
                              f'<span class="d">{esc(tk)}</span></a>')
                continue
            # 2026-12-23 (SEO thread): only an FDA row takes the archive's outcome. Lilly's SABCS readouts on
            # Dec 11, 2026 (abemaciclib, imlunestrant, tersolisib) shared (LLY, day) with the Foundayo approval and
            # were shown as "Readout, Approved" linking /fda-decision/LLY-2026-12-11, a different drug's decision.
            _fda_row = typ.upper() in ("PDUFA", "FDA ACTION", "FDA DECISION")
            outcome = arch.get((tk, day), "") if _fda_row else ""
            if (r.get("_d") or {}).get("same_day_anchor"):
                outcome = r.get("oc") or ""   # the second decision's own outcome, not the page's
            decided = str(r.get("st") or "").lower() == "decided"
            if decided and not outcome:
                outcome = "decided"
            # n_dec is incremented AFTER the duplicate check below, not here: counting at this
            # point counted the same decision once per source feeding this page.
            when = (r.get("when_text")
                    or (pretty(day, dp) if re.match(r"^\d{4}-\d{2}-\d{2}$", day) else day))
            # 2026-11-27: "not announced" rows (David's ruling 11-10) carry a sort key, not a date
            if str((r.get("_d") or {}).get("goal_date") or "").lower() == "not announced":
                _e = str(((r.get("_d") or {}).get("expected_decision") or {}).get("when") or "")
                when = "goal date not announced" + (f"; sponsor expects a decision in {_e}" if _e else "")
            if _held(r) and str(r.get("st") or "").lower() != "reported":
                # 2026-12-24 (held_rows.py): shown with its reason and date, linking the filing, never as on track
                events.append(f'<a class="row" href="{esc(_held(r)["url"])}" rel="nofollow">'
                              f'<span class="t">{esc(typ)} &middot; {esc(when)} '
                              f'<span class="bad">{esc(_held_label(r))}</span></span>'
                              f'<span class="d">{esc(tk)}</span></a>')
                continue
            conf = confirmed.get(r.get("id"))
            if conf:
                oc = str(conf.get("outcome", "")).lower()
                ocol = "ok" if oc == "positive" else "bad"
                when = pretty(conf.get("reported_date", day))
                badge = (f' <span class="{ocol}">&#10003; data reported'
                         + (f' &middot; {"+" if (conf.get("day_move_pct") or 0) >= 0 else ""}'
                            f'{conf["day_move_pct"]:.1f}%' if conf.get("day_move_pct") is not None
                            else "") + "</span>")
                events.append(
                    f'<a class="row" href="{esc(conf.get("source_url") or "#")}" rel="nofollow">'
                    f'<span class="t">{esc(typ)} &middot; {esc(when)}{badge}</span>'
                    f'<span class="d">{esc(tk)}</span></a>')
                continue
            # 2026-11-18: a decision is dated by the FDA's own day where its record states it (title and lede
            # already were); the public day follows in brackets when it differs.
            _fd = FAD.get((tk, day))
            if outcome in ("Approved", "CRL") and _fd and _fd != day and not r.get("when_text"):
                # the page's own Announced day (an after-close or weekend announcement keys the page to the next trading
                # day: RHHBY-2025-10-20, Gazyva, announced Sunday Oct 19)
                _an = ann_day(tk, day)
                when = (f"{pretty(_fd, 'day')} (announced {pretty(_an, 'day')})" if _an != _fd
                        else pretty(_fd, 'day'))
            elif outcome in ("Approved", "CRL") and not _fd and not r.get("when_text") and ann_only(tk, day):
                # 2026-12-24 (OMW): no FDA record of the action day, so the row's day is the announcement's
                when = f"announced {pretty(ann_day(tk, day), 'day')}"
            badge = (f' <span class="ok">&#10003; Approved</span>' if outcome == "Approved"
                     else f' <span class="bad">CRL</span>' if outcome == "CRL" else "")
            href = (f"/fda-decision/{tk}-{day}" if outcome in ("Approved", "CRL")
                    else str(r.get("url") or f"/ticker/{tk}"))
            # 2026-12-25 (OMW): a second decision on a ticker-day lives in its page's "Also decided this day" block
            # (inject_same_day_decisions.py); link straight to it
            if outcome in ("Approved", "CRL") and (r.get("_d") or {}).get("same_day_anchor"):
                href += "#" + str(r["_d"]["same_day_anchor"])
            # ONE DECISION, ONE ROW (2026-09-18). This page is fed by the dataset AND by the
            # decisions archive. When a decided row's goal date equals its action date the two
            # sources produce the same (ticker, day) event, and it was rendered twice: six pages
            # listed a decision twice and then counted it twice, so /drug/zanidatamab said "4 FDA
            # decisions on record" over two links and /drug/lipfendra said 2 over one. The count
            # is the sentence an answer engine quotes, so it has to be the number of distinct
            # decisions.
            if outcome in ("Approved", "CRL"):
                if href in seen_decision:
                    continue
                seen_decision.add(href)
                n_dec += 1
            events.append(
                f'<a class="row" href="{esc(href)}"><span class="t">{esc(typ)} &middot; '
                f'{esc(when)}{badge}</span><span class="d">{esc(tk)}</span></a>')

        if not events:
            continue

        # answer-first lede, from the same rows the table shows
        up = [r for r in rs if ((r.get("d") or "") >= today or
                                str(r.get("st") or "").lower() == "under review")
              and str(r.get("st") or "").lower() not in ("decided", "withdrawn")
              and r.get("id") not in confirmed
              and not _held(r)]   # 2026-12-24 (held_rows.py): a held row is not a next catalyst
        # Audit 2026-10-03 (Tier 2.1/3.1): an approval is dated by the FDA's action date where the
        # FDA's own record states it (JUVMO: letter 2026-09-25, AbbVie release 09-28). The row is
        # keyed on the first public day; the page states the FDA's date.
        # 2026-11-19: a row decided before its goal date (Livsayis: goal 11-30, decided 11-18) is keyed in the
        # archive by its decision day, as the event table above renders it (_moved). Looking it up by the goal
        # day found nothing, so /drug/cemdisiran listed "1 FDA decision on record" and, beside it, "No FDA
        # decision for Cemdisiran (C5 RNAi) is in our archive yet."
        def _dday(r):
            _t, _g, _c = str(r.get("t") or "").upper(), str(r.get("d") or ""), str(r.get("dcd") or "")[:10]
            if str(r.get("st") or "").lower() == "decided" and _c and _c != _g and (_t, _c) in arch:
                return _c
            return _g

        def _dkey(r):
            return (str(r.get("t") or "").upper(), _dday(r))

        # 2026-12-23 (SEO thread): an FDA decision belongs to an FDA row of this drug. A readout row that shares the
        # (ticker, day) of another drug's decision (Lilly's SABCS readouts and the Foundayo approval, Dec 11, 2026)
        # titled /drug/tersolisib "FDA Approved Dec 11, 2026".
        def _isfda(r):
            return str(r.get("type") or "").upper() in ("PDUFA", "FDA DECISION", "FDA ACTION")

        # an announced-only decision is dated by the day its page says it was announced, not by its slug (the first
        # trading day after an after-close or weekend announcement)
        _dec = sorted(((FAD.get(_dkey(r)) or (ann_day(*_dkey(r)) if ann_only(*_dkey(r)) else _dday(r)),
                        arch.get(_dkey(r)), kind_of(*_dkey(r)),
                        ann_only(*_dkey(r)) and _dkey(r) not in FAD, _dkey(r))
                       for r in rs
                       if _isfda(r) and arch.get(_dkey(r)) in ("Approved", "CRL")), key=lambda x: x[0] or "")
        dec0 = _dec[-1] if _dec else None      # (date, outcome, provenance, announced-only) of the latest decision
        _dfa_it, _dfa_first, _dfa_later = (None, None, None)
        _dfa_names = [name, slug.replace("-", " "), str(d.get("brand_alias") or ""),
                      # 2026-12-25 (#970 red team): a brand set from the page's own row (row_brand) stays out of the
                      # Drugs@FDA search names, or /drug/phentolamine-ophthalmic matched RYZUMVI's supplement and lost
                      # its use line, its "used for" FAQ and its title
                      "" if d.get("row_brand") else str((d.get("marketed_as") or ("", ""))[0])]
        if dec0 is not None and dec0[1] == "Approved" and dec0[2] == "sourced" and slug not in _DFA_LEAVE:
            _dfa_it, _dfa_first, _dfa_later = dfa_match(dec0[0], _dfa_names)
            if _dfa_it is not None and dec0[3]:
                dec0 = (dec0[0], dec0[1], dec0[2], False, dec0[4])   # the announcement day is the FDA's own day
            if _dfa_it is None and slug in _DFA_DATE_ALIGN:
                # 2026-12-24 (PR 862 red team): the FDA's own day, where our record is a day off or holds only the
                # announcement. Drugs@FDA lists Susvimo on May 21, 2025 (our record: May 22); VYVGART on May 8 and
                # Enhertu on May 15, 2026, whose pages said the action day was not on a public record. A match on a
                # nearby day replaces the date: up to 3 days either side, or up to 10 days before an announcement.
                _d0 = dt.date.fromisoformat(str(dec0[0])[:10])
                for _k in ([-1, 1, -2, 2, -3, 3] + ([-4, -5, -6, -7, -8, -9, -10] if dec0[3] else [])):
                    _it = dfa_match((_d0 + dt.timedelta(days=_k)).isoformat(), _dfa_names)
                    if _it[0] is not None:
                        _dfa_it, _dfa_first, _dfa_later = _it
                        dec0 = (_dfa_it["date"], dec0[1], dec0[2], False, dec0[4])
                        break
        # the decision whose FDA day Drugs@FDA settled (VYVGART's announcement is the FDA's day; Susvimo's is a day earlier):
        # the questions below say the same day
        _fda_day = {dec0[4]: dec0[0]} if (dec0 is not None and _dfa_it is not None and slug in _DFA_DATE_ALIGN) else {}
        # 2026-12-24 (PR 868 red team, leftovers): the history row of that decision carries the FDA's day too (Susvimo's
        # row said May 22, 2025 under an opening that says May 21), with the announcement after it.
        for (_tk, _dy), _fday in _fda_day.items():
            if str(_fday)[:10] != str(_dy)[:10]:
                _h = f'href="/fda-decision/{esc(_tk)}-{esc(_dy)}"><span class="t">'
                _an = ann_day(_tk, _dy)
                _w = (f"{pretty(_fday, 'day')} (announced {pretty(_an, 'day')})" if str(_an)[:10] != str(_fday)[:10]
                      else pretty(_fday, 'day'))
                events = [re.sub(r"(&middot; )" + re.escape(esc(pretty(_dy, 'day'))) + r"(?= |<)",
                                 lambda m: m.group(1) + esc(_w), e, count=1) if _h in e else e for e in events]
        if dec0 is not None and slug in _AP_DATE_NOT_THE_DRUG:
            dec0 = None
        _exp = dfa_expanded(_dfa_it, _dfa_first)
        # the name the approval sentence uses: Drugs@FDA's brand with the page's molecule where the page's bracket is a
        # trial or use, not a name ("revumenib (pre-emptive therapy)" -> "Revuforj (revumenib)"), and the product the
        # FDA approved where it holds more molecules than the page names ("Bictegravir" -> "Bixlenvo (bictegravir and
        # lenacapavir)": bictegravir alone has been approved since 2018, in Biktarvy)
        _ap_name, _ap_combo = name, False
        if _dfa_it is not None:
            _b = str(_dfa_it.get("brand") or "")
            _b = _b[:1].upper() + _b[1:].lower() if _b.isupper() else _b
            _b = re.sub(r"\s*\([^)]*\)", "", _b).strip()
            _g = str(_dfa_it.get("generic") or "").lower()
            _m = re.match(r"^(.*?)\s*\(([^()]*)\)$", name)
            _gt = set(re.findall(r"[a-z]{4,}", _g))
            _nt = set(re.findall(r"[a-z]{4,}", re.sub(r"\([^)]*\)", " ", name.lower())))
            if "/" in _g and "," not in _g and _nt and _nt < _gt and _b:
                _ap_name = f"{_b} ({esc(' and '.join(x.strip() for x in _g.split('/')))})"
                _ap_combo = True
            elif _m and _b and not (_dfa_toks(_m.group(2)) & (_dfa_toks(_b) | _dfa_toks(_g))) \
                    and not (_dfa_toks(_m.group(1)) & _dfa_toks(_b)):
                _ap_name = f"{_b} ({_m.group(1)})"
            # 2026-12-25 (SEO thread): a page named by its molecule alone ("Ziftomenib", "teclistamab") kept that bare
            # name after approval, so its title and heading never named the brand readers search next ("Komzifti").
            # Drugs@FDA's brand is added in front when its generic shares the page's molecule and the brand is not
            # already in the name: "Komzifti (ziftomenib)". Code names ("MR-141") share no word with the generic and
            # stay as they are. Where the brand has its own page (/drug/komzifti beside /drug/ziftomenib), the molecule
            # page keeps its name: the brand page answers the brand search, and two pages titled alike read as one.
            elif not _m and _b and _nt and (_nt & _gt) and not (_dfa_toks(name) & _dfa_toks(_b)) \
                    and slugify(_b) not in drugs:
                _ap_name = f"{_b} ({name[:1].lower() + name[1:] if name[:1].isupper() and name[1:2].islower() else name})"
        # a new strength or presentation the FDA approved as a supplement to an older brand's application, with no
        # first approval of its own on file (Wegovy HD under Wegovy's NDA, FUROSCIX ReadyFlow, neffy 1 mg): the page's
        # product is new, so it is not "expanded"; say whose application it was approved under
        _supp_of = ""
        if _exp and not _dfa_first and _dfa_it is not None and _dfa_it.get("kind") == "efficacy supplement":
            _w = lambda t: set(re.findall(r"[a-z0-9]+", re.sub(r"\([^)]*\)", " ", str(t or "")).lower()))
            _bt = _w(_dfa_it.get("brand")); _nt = _w(name)
            _app = str(_dfa_it.get("app") or "")
            _appn = (re.sub(r"^(NDA|BLA)(\d+)$", r"\1 \2", _app))
            if _app in _DFA_NEW_BRAND_SUPPL:
                _supp_of = f"an existing {_DFA_NEW_BRAND_SUPPL[_app]} application ({_appn})"
                _exp = False
            elif _bt and _bt < _nt:
                _b = str(_dfa_it.get("brand") or "")
                _b = _b[:1].upper() + _b[1:].lower() if _b.isupper() else _b
                _supp_of = f"{_b}'s application ({_appn})"
                _exp = False
        _supp_kind = bool(_exp and _dfa_it is not None and _dfa_it.get("kind") == "efficacy supplement")
        # 2026-12-24 (PR 862 red team, second pass): a supplement is worded as what Drugs@FDA records, "the FDA approved a
        # supplemental application", with no use: the use on our approval row is often one the FDA had approved before
        # (EYLEA HD's DME, approved Aug 18, 2023; its Apr 2, 2026 supplement changed dosing), and Drugs@FDA's file does
        # not say what each supplement added. A second original application (Wilserdly's adjuvant NDA, Datroway's second
        # BLA) is approved for its own use, so that one keeps it.
        def _approval_sentence(nm, use_c):
            first = (f"; it was first approved on {esc(pretty(_dfa_first))}" if _dfa_first else "")
            if _supp_kind:
                return (f"The FDA approved a supplemental application for {nm} on <b>{esc(pretty(dec0[0]))}</b>{first}. "
                        + _later_s)
            if _exp:
                tail = ((f" {esc(use_c)}" if use_c.startswith("to ") else f" for {esc(use_c)}") if use_c else "")
                return (f"The FDA approved a new application for {nm} on <b>{esc(pretty(dec0[0]))}</b>{tail}{first}. "
                        + _later_s)
            tail = ((f" {esc(use_c)}" if use_c.startswith("to ") else f" for {esc(use_c)}") if use_c else "")
            supp = f", as a supplement to {esc(_supp_of)}" if _supp_of else ""
            return f"The FDA approved {nm} on <b>{esc(pretty(dec0[0]))}</b>{tail}{supp}. " + _later_s
        # Drugs@FDA lists a later approval of the same application that this page's record does not hold yet (Truqap,
        # Sep 16, 2026; Fabhalta, Jul 16, 2026): say so rather than present the older approval as the latest
        _later_s = ""
        if _dfa_later:
            _ld = [x for x in dict.fromkeys(_dfa_later)]
            _later_s = (f"Drugs@FDA also lists a later approval on {esc(pretty(_ld[-1]))}"
                        + (f" ({len(_ld)} later approvals in all)" if len(_ld) > 1 else "") + ", not yet on this page. ")
        # 2026-12-23 (SEO thread, OMW): an approval-first opening names the use the FDA approved, taken from the
        # approval row itself (its indication, dated the decision's own day). /drug/anito-cel read "The FDA approved
        # Anito-cel on Dec 21, 2026. It is a Gilead program in newly diagnosed multiple myeloma": the approval was
        # for relapsed or refractory disease after three or more prior lines; newly diagnosed is a trial. With no
        # such row the opening is unchanged.
        # 2026-12-24 (SEO thread, OMW): an approved drug whose only upcoming catalysts are readouts or conferences
        # opened on the next readout and never said it was approved (/drug/daraxonrasib, approved Aug 26, 2026 as
        # Rasonque: "a Revolution Medicines program in previously treated RAS mutant NSCLC. Its next catalyst is a
        # Readout in 2027"; Bing: "pdufa date for daraxonrasib in usa", 64 impressions, no click). Its opening and title
        # now state the approval first. A pending FDA decision still leads. Red team of the first version (PR 862):
        # only where Drugs@FDA holds an approval on the page's own decision day (no CBER product, no day the FDA's
        # record does not carry, as ranibizumab's May 22 against the FDA's May 21), worded "expanded" for a
        # supplement; Niktimvo's Jan 15, 2025 (new vial sizes) and Jakafi XR's May 1, 2026 (a new formulation) are
        # not approvals of the drug, so those two pages keep their opening.
        _upfda = any(str(r.get("type") or "").upper() == "PDUFA" or str(r.get("st") or "").lower() == "under review"
                     for r in up)
        _ap_first = (bool(up) and not _upfda and dec0 is not None and dec0[1] == "Approved" and dec0[2] == "sourced"
                     and not dec0[3] and _dfa_it is not None and slug not in _AP_FIRST_SKIP)
        _ap0 = None
        if dec0 is not None and dec0[1] == "Approved" and dec0[2] == "sourced" and (not up or _ap_first):
            _same = sorted(i for i in ap_inds if str(_ap_day.get(i) or "")[:10] == str(dec0[0] or "")[:10])
            _ap0 = _same[0] if len(_same) == 1 else None
            if _ap0 is None:
                # no approval row holds the use (an archive-only decision, /drug/saphnelo): take it from the decision
                # page's own quotable first sentence, "X was approved by the FDA on <day> for <use>.", when that
                # sentence carries the same day.
                _ap0 = factlede_use(*dec0[4], dec0[0])
        lede = f"{name} "
        if comps:
            lede += f"is {_art(comps[0])} {esc(', '.join(comps[:2]))} program"
            if inds and not (_ap0 or _ap_first):
                # 2026-11-27 (OMW round 2): name the indication of the catalyst the next sentence dates. Taking the
                # alphabetically first pending one, /drug/bezuclastinib said "a program in advanced systemic
                # mastocytosis. Its PDUFA date is Dec 30, 2026": Dec 30 is the NonAdvSM (SUMMIT) goal; AdvSM is 2027.
                _nx = (up[0].get("_d") or {}).get("indication") if up else None
                _i0 = _nx if _nx and _nx in (pend_inds or inds) else (pend_inds or ap_inds or inds)[0]
                # lower-case a plain first word only: "IgA nephropathy", "Graves' disease", "Crohn's disease" and
                # "Duchenne muscular dystrophy" read "igA", "graves'", "crohn's" and "duchenne" under the old
                # first-letter rule. Possessives and names (_EPONYMS) keep their capital.
                if (re.match(r"[A-Z][a-z]+(?![^\W\d_]|['\u2019])", _i0)
                        and re.match(r"[^\s/(-]+", _i0).group(0) not in _EPONYMS):
                    _i0 = _i0[:1].lower() + _i0[1:]
                # 2026-11-20: Tecentriq's indication begins "In combination with ...", and the template's own
                # " in " made "program in in combination". Don't write the preposition twice.
                # 2026-12-24 (SEO thread): an indication written as a goal ("Reduce proteinuria in adults ...") read
                # "a Vera Therapeutics Inc. program in reduce proteinuria" on /drug/atacicept: it takes "to".
                _w0 = _i0.split(" ", 1)[0].lower()
                lede += (f" {esc(_i0)}" if _i0.lower().startswith("in ")
                         else f" to {esc(_i0[:1].lower() + _i0[1:])}" if _w0 in _IND_VERBS
                         else f" in {esc(_i0)}")
            lede += ". "
        elif inds:
            lede += f"is in development for {esc(inds[0])}. "
        # THE ANSWER SENTENCE (2026-08-29 console read). Nine of sixteen AI grounding queries
        # are literally "{drug} pdufa date", and the pages answering them never contained
        # that phrase -- the lede said "its next catalyst is a PDUFA on ...", which a reader
        # parses and an extractor may not. The one page at 100% citation share resolves the
        # query in one clause. So: when the fact is a PDUFA date, say "PDUFA date", with the
        # date in the same sentence. Same fact, extractable phrasing.
        if up:
            n = up[0]
            if str(n.get("st") or "").lower() == "under review":
                lede += ("It is under FDA review; the agency's action date has not been "
                         "publicly disclosed. ")
            elif _gw.expected_by(n):
                _x = _gw.expected_by(n)
                lede += (f"{esc(_x['who'])} says the FDA is expected to decide by "
                         f"<b>{esc(pretty(n['d'], n.get('dp') or 'day'))}</b>; it has not called that day a PDUFA goal date. ")
            elif str(n.get("type") or "").upper() == "PDUFA":
                lede += (f"Its PDUFA date is "
                         f"<b>{esc(pretty(n['d'], n.get('dp') or 'day'))}</b>, the FDA's "
                         f"goal date to complete review of the application. ")
            else:
                lede += (f"Its next catalyst is a {esc(str(n.get('type') or 'catalyst'))} "
                         f"{(prep(n.get('dp')) + ' ') if prep(n.get('dp')) else ''}"
                         f"{esc(pretty(n['d'], n.get('dp') or 'day'))}. ")
            if _ap_first:
                # the readout's own indication rides in its own sentence ("..., in newly diagnosed AML"), never in the
                # program clause right after the approval, where it would read as the approved use (/drug/anito-cel)
                _ni = str((n.get("_d") or {}).get("indication") or "").strip()
                if _ni and lede.endswith(". "):
                    _ni = _ni[:1].lower() + _ni[1:] if re.match(r"[A-Z][a-z]+\b(?!['\u2019])", _ni) and \
                        re.match(r"[^\s/(-]+", _ni).group(0) not in _EPONYMS else _ni
                    lede = lede[:-2] + (f", {esc(indication_clause(_ni))}" if indication_clause(_ni).startswith("to ")
                                        else f", in {esc(_ni)}") + ". "
                _c = indication_clause(_ap0) if _ap0 else ""
                # a use written in title case ("Neovascular Age-related Macular Degeneration", "Psoriatic Arthritis")
                # reads in lower case mid-sentence; acronyms and names keep their capitals
                _cw = _c.split()
                if _cw and all(re.fullmatch(r"[A-Z][a-z]+(?:-[a-z]+)?", w) and w not in _EPONYMS for w in _cw):
                    _c = _c.lower()
                _nm = re.sub(r"\s*\(\+[^()]*\)$", "", _ap_name) if "as a single agent" in _c else _ap_name
                _rest = (lede[len(name) + 1:] if lede.startswith(f"{name} Its ") else
                         lede.replace(f"{name} ", "It ", 1) if lede.startswith(f"{name} ") else lede)
                lede = _approval_sentence(_nm, _c) + _rest
        elif dec0 is not None and dec0[2] in ("inferred", "unsourced"):
            # an outcome the decision page does not source is stated as our record, with what it rests on
            what = "an approval" if dec0[1] == "Approved" else "a Complete Response Letter"
            lede = (f"Our record shows {what} for {name} on <b>{esc(pretty(dec0[0]))}</b>, "
                    + ("inferred from the stock's price move, not read from an FDA record or a filing. "
                       if dec0[2] == "inferred" else "but its decision page does not yet cite a source. ")
                    + (lede.replace(f"{name} ", "It ", 1) if lede != f"{name} " else ""))
        elif dec0 is not None and dec0[3]:
            # the FDA's action day is not on a public FDA record: state the announcement as an announcement
            _c = indication_clause(_ap0) if _ap0 else ""
            _nm = re.sub(r"\s*\(\+[^()]*\)$", "", name) if "as a single agent" in _c else name
            what = (f"The FDA's approval of {_nm}"
                    + ((f" {esc(_c)}" if _c.startswith("to ") else f" for {esc(_c)}") if _c else "")
                    if dec0[1] == "Approved" else f"A Complete Response Letter for {name}")
            lede = (what + f" was announced on <b>{esc(pretty(dec0[0]))}</b>; the FDA's action day is not yet "
                    f"on a public FDA record. " + (lede.replace(f"{name} ", "It ", 1) if lede != f"{name} " else ""))
        elif dec0 is not None:
            # No upcoming event: the decision IS the first sentence (audit 2026-11-09 §5 item 7: camizestrant and
            # rusfertide pages still earned 168 Bing AI citations for "{drug} pdufa date" months after the FDA
            # acted, and opened on the program description). Outcome and FDA day first, then the program.
            _c = indication_clause(_ap0) if _ap0 else ""
            _for = (f" {esc(_c)}" if _c.startswith("to ") else f" for {esc(_c)}") if _c else ""
            _nm = re.sub(r"\s*\(\+[^()]*\)$", "", _ap_name) if "as a single agent" in _c else _ap_name
            _first_s = (_approval_sentence(_nm, _c) if dec0[1] == "Approved" else
                        f"The FDA issued a Complete Response Letter for {name} on <b>{esc(pretty(dec0[0]))}</b>. ")
            lede = _first_s + (lede.replace(f"{name} ", "It ", 1) if lede != f"{name} " else "")
        if lede == f"{name} ":
            # nothing to say ahead of the record (no program line, no approval we can state: /drug/omvoh)
            lede = f"{name} has "
            lede += (f"{n_dec} FDA decision{'s' if n_dec != 1 else ''} on record below. " if n_dec else
                     "no FDA decision on record yet. ")
        elif n_dec:
            lede += f"{n_dec} FDA decision{'s' if n_dec != 1 else ''} on record below. "
        lede = lede.rstrip()

        hubs = " &middot; ".join(
            f'<a class="lit" href="/ticker/{esc(t)}">{esc(t)} catalyst hub</a>' for t in tks
            if os.path.isdir(os.path.join(SITE, "ticker", t)))

        # ABOUT: only fields we actually hold. The audit's ask was 400-600 words; the ceiling on
        # honest length is the data, so every sentence below is a held fact and none is filler.
        about = []
        _alias_decided = any(str(x.get("st") or "") == "Decided" for x in d.get("rows", []))
        if os.environ.get("ALIAS_DEBUG") and d.get("brand_alias"):
            print("ALIAS", slug, "|", d["brand_alias"], "|", d.get("alias_is_brand"), _alias_decided)
        if d.get("brand_alias") and not d.get("marketed_as") and not d.get("alias_is_brand"):
            about.append(f"{esc(d['brand_alias'])} is another name for {esc(slug)}; "
                         f"this page tracks both names.")
        elif d.get("brand_alias") and not d.get("marketed_as") and not _alias_decided:
            about.append(f"{esc(d['brand_alias'])} is the brand name of {esc(slug)}; "
                         f"this page tracks both names.")
        elif d.get("brand_alias") and not d.get("marketed_as"):
            about.append(f"{esc(d['brand_alias'])} is the brand name of {esc(slug)} "
                         f"(the name it carries since FDA approval); this page tracks both names.")
        if d.get("marketed_as") and d.get("row_brand"):
            # 2026-12-25 (OMW): the brand comes from this page's own approved row, not an alias join; no events moved
            bn, bslug = d["marketed_as"]
            about.append(f'{name} is marketed as <a class="lit" href="/drug/{esc(bslug)}">{esc(d["row_brand"])}</a>, '
                         f"the brand name of the FDA approval tracked below.")
        elif d.get("marketed_as"):
            bn, bslug = d["marketed_as"]
            about.append(f'{name} is marketed as <a class="lit" href="/drug/{esc(bslug)}">'
                         f"{esc(bn)}</a>; the events below include those tracked under the "
                         f"brand name.")
        # 2026-12-24 (PR 868 red team, leftovers): where Drugs@FDA lists the page's approval as a supplement, the opening
        # states it with no use (PR 862), and the About line no longer states that day's use either: /drug/anktiva said
        # "FDA approval tracked on pdufa.bio: adults with BCG-unresponsive ... now includes high-grade papillary-only
        # tumors (approved Oct 14, 2026)" under an opening that says a supplemental application was approved that day.
        # Where the drug's current FDA label lists that use (read Dec 24, 2026: _SUPP_USE_ON_LABEL), the use stays, with no
        # "(approved <day>)": the use is the label's, the day is the supplement's, and Drugs@FDA does not say which use
        # each supplement added. Elsewhere it is left out (Anktiva, Igalmi's "at-home", Tryngolza's broader wording,
        # Winrevair's "recently diagnosed": section 1 of their labels does not say what our row says).
        _supp_day = str(dec0[0])[:10] if (_supp_kind and dec0 is not None) else ""
        _is_sd = lambda i: bool(_supp_day and str(_ap_day.get(i) or "")[:10] == _supp_day)
        _ap_shown = [i for i in ap_inds if not _is_sd(i) or slug in _SUPP_USE_ON_LABEL]
        _ap_txt0 = _ap_txt
        # A kept use loses the notes in brackets that tie it to that supplement ("MAPLE-HCM sNDA, aficamten vs
        # metoprolol", "sNDA; RYZUMVI was already approved ...", "label expansion; first approved in 2023 for adults",
        # "new indication"): Myqorzo's oHCM was first approved Dec 19, 2025, not with the Nov 13, 2026 supplement.
        _sn = re.compile(r"\s*\((?=[^()]*(?:\bsNDA\b|\bsBLA\b|supplement|resubmission|label (?:expansion|update)|"
                         r"new indication|\bvs\.?\b|first approved|already approved))[^()]*\)", re.I)
        _ap_txt = lambda i: indication_clause(_sn.sub("", i)) if _is_sd(i) else _ap_txt0(i)
        if ap_inds:
            about.append(("FDA approval" + ("s" if len(_ap_shown) > 1 else "") + " tracked on pdufa.bio: "
                          + "; ".join(esc(_ap_txt(i)) for i in _ap_shown[:3]) + ". " if _ap_shown else "")
                         + (f"The FDA approved a supplemental application on {esc(pretty(_supp_day))}. "
                            if _supp_day and any(_is_sd(i) for i in ap_inds) else "")
                         + "Earlier approvals may not be listed here; the FDA label is the full record.")
        if rev_inds:
            about.append(f"Indication{'s' if len(rev_inds) > 1 else ''} under FDA review: "
                         + "; ".join(esc(i) for i in rev_inds[:3]) + ".")
        if dev_inds:
            about.append(("Also in clinical trials for: " if rev_inds or ap_inds else "In clinical trials for: ")
                         + "; ".join(esc(i) for i in dev_inds[:3]) + ".")
        if comps:
            about.append(f"Sponsor: {esc(', '.join(comps[:2]))}"
                         + (f" ({esc(', '.join(tks))})" if tks else "") + ".")
        revs = [(str((r.get("_d") or {}).get("review") or ""), r) for r in rs
                if (r.get("_d") or {}).get("review")]
        if revs:
            _rv, _rr = revs[-1]
            # 2026-12-24 (red team, /drug/intismeran-autogene): a reported readout row also carries _d.review (its
            # company-release summary), and was labelled "Review status" under the melanoma application's review.
            # A readout row is named as one; the FDA labels stay for FDA rows.
            _lab = ("Latest readout" if str(_rr.get("type")) == "Readout"
                    else "Approval record" if str(_rr.get("st")) == "Decided" and str(_rr.get("oc")) == "Approved"
                    else "Decision record" if str(_rr.get("st")) == "Decided" else "Review status")
            about.append(f"{_lab}: {esc(_rv)}" + ("" if _rv.rstrip().endswith((".", "!", "?")) else "."))
        # COMMON MISSPELLING (2026-08-24). "daraonrasib" -- the x dropped -- drives 47 Bing
        # impressions at position 7.26 with zero clicks and 14 AI citations at 8.43% share, and
        # the string appeared NOWHERE on the page that should own it, so neither an engine nor a
        # reader could confirm they had landed in the right place. Stated as a variant spelling of
        # one molecule, which is what it is; a separate page under the misspelling would be a thin
        # duplicate.
        alt = next((str((r.get("_d") or {}).get("also_searched") or "") for r in rs
                    if (r.get("_d") or {}).get("also_searched")), "")
        if alt:
            note = next((str((r.get("_d") or {}).get("also_searched_note") or "") for r in rs
                         if (r.get("_d") or {}).get("also_searched_note")), "")
            about.append(f"Also searched as <b>{esc(alt)}</b>. {esc(note)}")
        caps = sorted({str(r.get("cap") or "") for r in rs if r.get("cap")})
        if caps:
            about.append(f"Market-cap tier at the time we tracked it: {esc(caps[0])}.")
        n_up = len(up)
        about.append(
            f"We track {len(events)} catalyst event{'s' if len(events) != 1 else ''} for this "
            f"program: {n_up} upcoming and {len(events) - n_up} in the record. A PDUFA date is "
            f"the FDA's target date to complete review of a marketing application; a readout is "
            f"the sponsor's expected date for clinical trial results. "
            f'<a class="lit" href="/learn/what-is-a-pdufa-date">What a PDUFA date is</a> &middot; '
            f'<a class="lit" href="/learn/why-cross-trial-comparisons-mislead">why we do not '
            f"compare trial results across drugs</a>.")

        # FAQ: two questions, answered from the same rows the table shows, emitted as FAQPage
        # schema because drug-name queries are exactly where the AI-citation baseline (8) grows.
        # 2026-12-24 (PR 868 red team, leftovers): the questions name the drug as the title and description do,
        # "Revuforj (revumenib)", never the tracked program's "revumenib (pre-emptive therapy)". The page name is put
        # back after the FAQ.
        # Not where the page has an application under FDA review: /drug/lenacapavir carries the once-weekly oral Yeztugo
        # application for PrEP (goal date Feb 2, 2027; Gilead release, June 15, 2026), and "Yeztugo (lenacapavir) is
        # under FDA review for HIV PrEP" read as if Yeztugo were not approved; the FDA approved it for PrEP on Jun 18,
        # 2025 (the twice-yearly injection).
        _page_name = name
        name = name if (_ap_combo or rev_inds) else _ap_name
        q1 = f"When is {name}'s next FDA decision or readout?"
        if up:
            n0 = up[0]
            if str(n0.get("st") or "").lower() == "under review":
                a1 = (f"{name} is under FDA review, but no action date has been publicly "
                      f"disclosed"
                      + (f" ({n0['when_text']})" if n0.get("when_text") else "")
                      + ". The review status row below links the sponsor's own announcement; "
                        "this page updates when a date becomes public.")
            elif _gw.expected_by(n0):
                a1 = (f"{_gw.expected_by(n0)['who']} says the FDA is expected to decide on {name} by "
                      f"{pretty(n0['d'], n0.get('dp') or 'day')}. It has not called that day a PDUFA goal date; "
                      f"the agency can act before or after it.")
            elif str(n0.get("type") or "").upper() == "PDUFA":
                a1 = (f"{name}'s PDUFA date is {pretty(n0['d'], n0.get('dp') or 'day')}. "
                      f"That is the FDA's goal date to complete review of the application; "
                      f"the agency can act earlier or extend it.")
            else:
                a1 = (f"The next tracked catalyst for {name} is a {n0.get('type', 'catalyst')} "
                      f"{(prep(n0.get('dp')) + ' ') if prep(n0.get('dp')) else ''}"
                      f"{pretty(n0['d'], n0.get('dp') or 'day')}.")
                # 2026-12-09 (Bing AI citations: "anitocel fda approval" 17.6% share): when a
                # readout comes first, the question still asks about the FDA decision, so name the
                # PDUFA date too. Only a dated PDUFA row qualifies; an undated "under review" row
                # has no date to state.
                pd_up = next((r for r in up[1:]
                              if str(r.get("type") or "").upper() == "PDUFA" and r.get("d")
                              and str(r.get("st") or "").lower() != "under review"), None)
                if pd_up and _gw.expected_by(pd_up):
                    a1 += (f" {_gw.expected_by(pd_up)['who']} says the FDA is expected to decide by "
                           f"{pretty(pd_up['d'], 'day')}; it has not called that day a PDUFA goal date.")
                elif pd_up:
                    a1 += (f" Its PDUFA date, the FDA's goal date to decide on the application, "
                           f"{'is' if (pd_up.get('dp') or 'day') == 'day' else 'falls in'} "
                           f"{pretty(pd_up['d'], pd_up.get('dp') or 'day')}; the agency can act "
                           f"earlier or extend it.")
        else:
            just = [confirmed[r["id"]] for r in rs if r.get("id") in confirmed]
            if just:
                j = max(just, key=lambda c: c.get("reported_date") or "")
                a1 = (f"{name}'s most recent tracked catalyst has already reported: "
                      f"{j.get('outcome', 'results')} data on {pretty(j['reported_date'])}, "
                      f"per the company's own release (linked in the history below). No further "
                      f"catalyst is on our calendar yet.")
            else:
                a1 = (f"No upcoming catalyst is on our calendar for {name}; "
                      f"{n_dec if n_dec else 'no'} FDA decision"
                      f"{'s are' if n_dec != 1 else ' is'} on record below.")
        dec_rows = [r for r in rs if _isfda(r) and arch.get(_dkey(r)) in ("Approved", "CRL")]
        q2 = f"What happened at {name}'s most recent FDA decision?"
        if dec_rows and slug in _AP_DATE_NOTE:
            a2 = _AP_DATE_NOTE[slug]
        elif dec_rows:
            last = max(dec_rows, key=_dday)
            oc = arch.get(_dkey(last))
            if _dkey(last) in _fda_day:
                a2 = (f"On {pretty(_fda_day[_dkey(last)])} the FDA "
                      + ("approved the application" if oc == "Approved" else "issued a Complete Response Letter")
                      + f", per Drugs@FDA. The decision page carries the source document" + _px_tail(_dkey(last)))
            elif ann_only(*_dkey(last)) and _dkey(last) not in FAD:
                a2 = (("The FDA's approval of the application" if oc == "Approved"
                       else "A Complete Response Letter") +
                      f" was announced on {pretty(ann_day(*_dkey(last)))}; the FDA's action day is not yet on a public "
                      f"FDA record. The decision page carries the announcement" + _px_tail(_dkey(last)))
            else:
                a2 = (f"On {pretty(FAD.get(_dkey(last), _dday(last)))} the FDA "
                      + ("approved the application" if oc == "Approved"
                         else "issued a Complete Response Letter") +
                      f". The decision page carries the source document" + _px_tail(_dkey(last)))
        else:
            a2 = (f"No FDA decision for {name} is in pdufa.bio's decision archive, which begins in "
                  f"{ARCH_START}. Earlier approvals are not listed here; the FDA's Drugs@FDA database "
                  f"is the full record." if ARCH_START else
                  f"No FDA decision for {name} is in our archive yet.")
        # 2026-08-12 audit: 2 Q&A per page = ~620 answerable queries across the index; 5-6 makes
        # it 1,800+ with zero new pages. Each extra question exists ONLY when we hold the fact --
        # a skipped question is honest, an empty answer is not.
        qa = [(q1, a1), (q2, a2)]
        if ap_inds or pend_inds:
            _parts = []
            # 2026-12-24 (PR 873 red team): an approved drug with a pending application read as not yet approved:
            # "Yeztugo (lenacapavir) is under FDA review for HIV pre-exposure prophylaxis (PrEP)", though the FDA
            # approved Yeztugo for PrEP on Jun 18, 2025 (the pending sNDA is a new dosing form). Where this page holds
            # an approval, the pending use reads "has an application under FDA review for", and, where no approved
            # use is listed, the answer first says the drug is approved and on what day.
            _apd = sorted(str(_fda_day.get(_dkey(r)) or _dday(r))[:10] for r in dec_rows
                          if arch.get(_dkey(r)) == "Approved")
            if _ap_shown:
                _ap0 = "; ".join(_ap_txt(i) for i in _ap_shown[:2])
                _parts.append("is FDA-approved " + ("" if _ap0.startswith("to ") else "for ") + _ap0)
            elif (_apd and rev_inds and not d.get("marketed_as") and re.match(r"^\d{4}-\d{2}-\d{2}$", _apd[-1])):
                # not on a program page whose approval is its brand's (/drug/lenacapavir, where the once-weekly oral
                # form of Yeztugo is under review)
                _parts.append(f"is FDA-approved (most recently on {pretty(_apd[-1])}; the decision page names the use)")
            if rev_inds:
                _parts.append(("has an application under FDA review for " if _apd else "is under FDA review for ")
                              + "; ".join(rev_inds[:2]))
            if dev_inds:
                _parts.append("is in clinical trials for " + "; ".join(dev_inds[:2]))
            # a supplement's use is not stated (above); with nothing else held the question is skipped
            if _parts:
                qa.append((f"What is {name} used for?",
                       # 2026-12-24 (OMW): on a page whose approval holds more molecules than the page names, the
                       # approved use belongs to that product ("In our records Bictegravir is FDA-approved for HIV
                       # (approved Aug 27, 2026)" read as bictegravir's first approval; it is Bixlenvo's)
                       f"In our records {_ap_name if (_ap_combo and _ap_shown) else name} "
                       + ", and ".join(_parts) + "."
                       + (" Other approved uses may not be tracked here; the FDA label is the full record."
                          if _ap_shown else
                          f" FDA approvals before {ARCH_START} are not tracked here; Drugs@FDA is the full "
                          f"record." if ARCH_START else "")))
        if comps:
            qa.append((f"Who makes {name}?",
                       f"{', '.join(comps[:2])}"
                       + (f" ({', '.join(tks)})" if tks else "") + "."))
        if dec_rows:
            appr = [r for r in dec_rows if arch.get(_dkey(r)) == "Approved"]
            if appr and slug in _AP_DATE_NOTE:
                a5 = "Yes. " + _AP_DATE_NOTE[slug]
            elif appr:
                ad = max(appr, key=_dday)
                kd = kind_of(*_dkey(ad))
                _ad = pretty(_fda_day.get(_dkey(ad)) or FAD.get(_dkey(ad))
                             or (ann_day(*_dkey(ad)) if ann_only(*_dkey(ad)) else _dday(ad)))
                a5 = ((f"Yes. The FDA's approval of an application for {name} was announced on {_ad}; the "
                       f"decision page linked above carries the announcement. The FDA's action day is not yet "
                       f"on a public FDA record."
                       if ann_only(*_dkey(ad)) and _dkey(ad) not in FAD and _dkey(ad) not in _fda_day else
                       (f"Yes. The FDA approved {_ap_name} on {_ad}; the decision page linked above carries the "
                        f"source. Other approved products that contain {name} are not tracked here; Drugs@FDA is the "
                        f"full record." if _ap_combo else
                        f"Yes. The FDA approved an application for {name} on "
                        f"{_ad}; the decision page linked above carries the source."))
                      if kd == "sourced" else
                      f"Our record shows an approval on {_ad}, inferred from the stock's price move; "
                      f"no FDA record or filing confirming it is linked yet." if kd == "inferred" else
                      f"Our record shows an approval on {_ad}, but its decision page does not yet "
                      f"cite a source.")
            else:
                cd = max(dec_rows, key=_dday)
                # 2026-12-11 red team (/drug/phenylephrine-hydrochloride): "Not in our records" read as a
                # statement about the molecule, which other sponsors' applications have approved. Scope the
                # answer to the application tracked here and point to Drugs@FDA for the rest.
                # 2026-12-24 (OMW): with no FDA record of the action day the answer gives the announcement as one
                # (/drug/columvi said the FDA "issued a Complete Response Letter on Jul 18, 2025", Genentech's day)
                _cann = ann_only(*_dkey(cd)) and _dkey(cd) not in FAD
                a5 = ((f"The application tracked here was not approved: a Complete Response Letter was announced on "
                       f"{pretty(ann_day(*_dkey(cd)))}, and the FDA's action day is not yet on a public FDA record"
                       if _cann else
                       f"The application tracked here was not approved: the FDA issued a Complete Response "
                       f"Letter on {pretty(FAD.get(_dkey(cd), _dday(cd)))}")
                      + (f"; the next tracked catalyst is "
                         f"{pretty(up[0]['d'], up[0].get('dp') or 'day')}." if up else ".")
                      + " Approvals of other applications for this ingredient, by this sponsor or others"
                      + (f", including approvals before {ARCH_START}," if ARCH_START else ",")
                      + " are not tracked here; Drugs@FDA is the full record.")
            qa.append((f"Has {name} been approved by the FDA?", a5))
        else:
            # 2027-01-01 (Bing AI: this site is cited for 94% of "asundexian pdufa date" and 15% of "asundexian fda
            # approval"): a drug with a goal date ahead and no decision held got no answer to the approval question.
            # It speaks of the open review only, never of the drug (many are new forms or uses of approved products) or
            # of the application's past (a resubmission follows a Complete Response Letter older than the archive).
            _pd = next((r for r in up if str(r.get("type") or "").upper() == "PDUFA" and r.get("d")
                        and str(r.get("st") or "").lower() != "under review"), None)
            _at = str(((_pd or {}).get("_d") or {}).get("app_type") or "")
            # Red team 2027-01-01: answered only for a supplement, where the product is approved by definition. For an
            # original NDA or BLA the open review cannot answer the question: about 20 of them name a drug the FDA has
            # already approved in another form, use or combination (Zegalogue, Epidiolex, Wakix, Lifyorli), and "no
            # decision on record" under "Has X been approved?" read as "no".
            # 2027-01-01: an original application whose drug the FDA has already approved in another form or use is
            # answered from that approval, read from the FDA's own letter (_prior_approvals.json), never from the review.
            _pa = prior_answer(slug) if _pd and _at not in ("sNDA", "sBLA") else None
            if _pa:
                qa.append(_pa)
            if _pd and _at in ("sNDA", "sBLA"):
                _dp = _pd.get("dp") or "day"
                qa.append((f"Has {name} been approved by the FDA?",
                           f"Yes. The FDA has already approved {name} for the uses and forms on its current label. The "
                           f"review now open is of a supplement ({_at}), which asks the FDA to change that label; "
                           f"pdufa.bio has no FDA decision on record in it. "
                           + (f"{_gw.expected_by(_pd)['who']} says the FDA is expected to decide by {pretty(_pd['d'], _dp)}. "
                              if _gw.expected_by(_pd) else
                              f"The FDA's goal date to decide (PDUFA date) "
                              f"{'is' if _dp == 'day' else 'falls in'} {pretty(_pd['d'], _dp)}. ")
                           + f"Drugs@FDA is the full "
                           f"record of the product's approvals."))
        qa.append(("Where does this data come from?",
                   "FDA announcements, sponsor press releases and SEC filings. Each FDA decision links its "
                   "own page, which names its source or says plainly that it has none."))
        faq_html = "<h2>Questions</h2>" + "".join(
            f"<h3 style='font-size:15px;margin:14px 0 4px'>{esc(q)}</h3>"
            f"<p style='color:var(--mut2)'>{esc(a)}</p>" for q, a in qa)
        faq_ld = ('<script type="application/ld+json">' + json.dumps(
            {"@context": "https://schema.org", "@type": "FAQPage",
             "url": f"{BASE}/drug/{slug}",
             "mainEntity": [
                 {"@type": "Question", "name": q, "acceptedAnswer":
                     # 2026-12-25 (OMW): the answers are plain text (the page escapes them); stripping "tags" cut
                     # "<50% ... >=" out of Datroway's indications, so the structured data said "PD-L1 =50%".
                     {"@type": "Answer", "text": a}}
                 for q, a in qa]},
            separators=(",", ":")) + "</script>")
        name = _page_name

        # /calendar carries 47% of Bing impressions at position 5.04 and the 08-29 ranking
        # map's finding is that almost nothing links it with descriptive anchor text -- the
        # nav word "Calendar" is boilerplate. One dated, descriptive anchor from every drug
        # page is the cheapest honest signal we can send it.
        # 2026-12-31 (year-turn check): the year was a literal 2026, so from Jan 1, 2027 every drug page said the
        # upcoming dates were "on the 2026 PDUFA calendar". No year now: /calendar keeps the old year's grid into
        # January (build_hub_lede), so "the 2027 PDUFA calendar" would name a page still headed 2026.
        cal_link = ('<p><a class="lit" href="/calendar">All upcoming FDA decision dates on '
                    'the PDUFA calendar</a></p>')
        body = (f'<p style="color:var(--mut2);max-width:72ch">{lede}</p>'
                + (f"<p>{hubs}</p>" if hubs else "")
                + cal_link
                + "<h2>About this program</h2>"
                + f'<p style="max-width:72ch">{" ".join(about)}</p>'
                + "<h2>Catalyst history</h2>" + "".join(events)
                + faq_html + faq_ld)

        # 2026-12-07 (SEO thread): Bing cuts titles at 70 characters and 465 drug titles ran past it. Each title lists
        # its forms richest first and keeps the first that fits: " | pdufa.bio" goes first, then the trailing words,
        # then the parenthetical second name; the drug's own name, the outcome and the date stay.
        from title_fit import TITLE_LIMIT as _TL

        def _fit(forms):
            forms = [f for f in forms if f]
            for f in forms:
                if len(html.unescape(f)) <= _TL:
                    return f
            return min(forms, key=lambda f: len(html.unescape(f)))

        _bare = re.sub(r"\s*\([^)]*\)", "", name).strip() or name   # "xanomeline-trospium (Cobenfy)" -> first name
        _names = [name] + ([_bare] if _bare != name else [])
        title = _fit([f"{n}{t}" for n in _names for t in (
            ": FDA Decision Dates &amp; Catalyst History | pdufa.bio", ": FDA Decision Dates &amp; Catalyst History",
            ": FDA Decision Dates | pdufa.bio", ": FDA Decision Dates", " FDA Catalysts")])
        if (_ap_first or not up) and _ap_name != name:
            _names = [_ap_name] + [x for x in _names if x != _ap_name]
        if (not up or _ap_first) and dec0 is not None and dec0[2] == "sourced":
            # decided and nothing pending: the title answers "{drug} pdufa date / fda approval" with the outcome
            _ok = dec0[1] == "Approved"
            _word = (("Announced" if _ok else "Complete Response Letter announced") if dec0[3]
                     else ("Supplement Approved" if _ok and _supp_kind else "Approved" if _ok
                           else "Complete Response Letter"))
            _short = ("FDA Approval Announced" if _ok else "FDA CRL Announced") if dec0[3] else \
                     ("FDA Supplement Approved" if _ok and _supp_kind else "FDA Approved" if _ok else "FDA CRL")
            _d = pretty(dec0[0])
            title = _fit([f"{n}{t}" for n in _names for t in (
                f" FDA {'Approval' if _ok else 'Decision'}: {_word} {_d} | pdufa.bio",
                f" FDA {'Approval' if _ok else 'Decision'}: {_word} {_d}",
                f" {_short} {_d} | pdufa.bio", f" {_short} {_d}")])
        # 2026-11-27 (Bing AI citations): "<drug> pdufa date" is the query shape we win most often
        # (asundexian 78%, cemdisiran 59%), and the drug page answered it only in the description.
        # A drug with a live day-precision PDUFA date now states that date in its title, from the
        # same row the description uses. Month or quarter estimates keep the default title: a
        # title never promotes an estimate to a day.
        _upd = next((r for r in up
                     if str(r.get("type") or "").upper() == "PDUFA"
                     and str(r.get("st") or "").lower() != "under review"
                     and (r.get("dp") or "day") == "day"
                     and re.match(r"^\d{4}-\d{2}-\d{2}$", str(r.get("d") or ""))), None)
        if _upd is not None:
            _d = pretty(_upd["d"])
            # 2027-01-02 (OMW): a day the company only expects a decision by is not titled a PDUFA date
            _tl = "FDA Decision Expected by" if _gw.expected_by(_upd) else "PDUFA Date:"
            title = _fit([f"{n} {_tl} {_d}{t}" for n in _names for t in (
                " and Catalyst History | pdufa.bio", " | pdufa.bio", "")])
        # Clause-fitting, not slicing: desc[:158] cut two long drug names mid-word on the first
        # run ("...links its primary sourc"), which is the exact defect test_meta_lengths exists
        # to block. Clauses are dropped whole, never cut.
        # Audit 2026-09-08c item 1: the description IS the snippet. Camizestrant earned 29 Bing
        # impressions at position 4.62 and zero clicks because the description said "FDA
        # catalyst dates and outcomes" while the body said "approved ... as Etcamah". When the
        # latest real decision is on record, the description states it: outcome, date, brand.
        # PRIORITY (audit 09-09 item 3, corrected after the first run): a PENDING FDA decision
        # outranks history. /drug/apitegromab led with "Complete Response Letter on September 23,
        # 2025" while a September 30, 2026 PDUFA date sat on the same page -- and the query is
        # "apitegromab pdufa date". So: live PDUFA date first, then the decision on record, then
        # any other upcoming catalyst.
        up_pdufa = next((r for r in up
                         if str(r.get("type") or "").upper() == "PDUFA"
                         and str(r.get("st") or "").lower() != "under review"), None)
        brand_desc = ""
        if up_pdufa is not None:
            when = (full_date(up_pdufa["d"]) if (up_pdufa.get("dp") or "day") == "day"
                    else pretty(up_pdufa["d"], up_pdufa.get("dp") or "day"))
            brand_desc = (f"{name}: FDA decision expected by {when}, per {_gw.expected_by(up_pdufa)['who']}."
                          if _gw.expected_by(up_pdufa) else f"{name}: FDA PDUFA date {when}.")
        elif dec0 is not None and dec0[2] != "sourced":
            brand_desc = (f"{name}: our record shows "
                          + ("an FDA approval" if dec0[1] == "Approved" else "a Complete Response Letter")
                          + f" on {full_date(dec0[0])}, "
                          + ("inferred from the price move." if dec0[2] == "inferred" else "source not yet cited."))
        elif dec0 is not None and dec0[1] == "Approved":
            bl = (brands.get(slug) or {}).get("brands") or []
            # 2026-12-24 (PR 862 red team): /drug/bevacizumab said "approved ... as Zirabev", Pfizer's biosimilar; the
            # cache lists every brand of the molecule. The brand on that day's Drugs@FDA approval wins (Lytenava); with
            # no such match, a list of several brands names none.
            bn = (str(_dfa_it.get("brand") or "") if _dfa_it else (bl[0] if len(bl) == 1 else ""))
            bn = bn[:1].upper() + bn[1:].lower() if bn.isupper() else bn
            # 2026-12-25 (OMW): with no Drugs@FDA brand for that day, the approved row's own brand, as the sponsor writes it
            # never where Drugs@FDA lists that brand's approval as a supplement: RYZUMVI predates its Oct 16, 2026
            # presbyopia supplement, and "approved ... as RYZUMVI" would read as a new brand
            if not bn and d.get("row_brand"):
                global _DFA
                if _DFA is None:
                    _DFA = _load_dfa()
                _rb = str(d["row_brand"]).lower()
                if not any(str(it.get("brand") or "").lower().startswith(_rb) and it.get("kind") == "efficacy supplement"
                           for it in _DFA):
                    bn = str(d["row_brand"])
            # Drugs@FDA's brand as written for the page: no code in brackets ("Imdelltra (Amg757)"), release and
            # strength suffixes in capitals ("Jakafi XR"), and none at all when the page's own name already carries
            # that brand ("Padcev Ejfv", "Lecanemab Autoinjector" on LEQEMBI IQLIK)
            bn = re.sub(r"\s*\([^)]*\)", "", bn).strip()
            bn = " ".join(w.upper() if len(w) == 2 and w.isalpha() else w for w in bn.split())
            if bn and (_dfa_toks(bn.split()[0]) & _dfa_toks(name) or _supp_of):
                bn = ""
            if _ap_name != name:
                bn = ""
            _dn = name if _ap_combo else _ap_name     # "Revuforj (revumenib)", never "(pre-emptive therapy)"
            brand_desc = ((f"{_dn}: FDA approval announced {full_date(dec0[0])}" if dec0[3] else
                           (f"{_dn}: FDA approved a supplemental application for {bn} on {full_date(dec0[0])}"
                            if bn and bn.lower() not in name.lower() else
                            f"{_dn}: FDA approved a supplemental application on {full_date(dec0[0])}") if _supp_kind else
                           f"{_dn}: FDA approved {_ap_name} on {full_date(dec0[0])}" if _ap_combo else
                           f"{_dn}: FDA approved on {full_date(dec0[0])}")
                          + (f" as {bn}" if bn and bn.lower() not in name.lower() and not _supp_kind else "") + ".")
        elif dec0 is not None and dec0[1] == "CRL":
            brand_desc = (f"{name}: a Complete Response Letter was announced {full_date(dec0[0])}." if dec0[3] else
                          f"{name}: FDA issued a Complete Response Letter on {full_date(dec0[0])}.")
        elif up:
            # Audit 2026-09-09 item 3: the same argument for the OTHER half of the corpus. A
            # drug still under review has one fact a searcher wants, and it was not in the
            # snippet either. A quarter-only estimate is stated as the quarter, never promoted
            # to a date we do not have.
            n0 = up[0]
            if str(n0.get("st") or "").lower() == "under review":
                brand_desc = (f"{name}: under FDA review; no action date has been publicly "
                              f"disclosed.")
            else:
                brand_desc = (f"{name}: next tracked catalyst is a "
                              f"{str(n0.get('type') or 'catalyst')} "
                              f"{(prep(n0.get('dp')) + ' ') if prep(n0.get('dp')) else ''}"
                              f"{pretty(n0['d'], n0.get('dp') or 'day')}.")
        desc = brand_desc or f"{name}: FDA catalyst dates and outcomes."
        # 2026-12-16 (OMW item 7, Bing): 844 of 1,001 drug descriptions spent their spare room on
        # the filler "Catalyst history we track." The indication of the very row the first sentence
        # dates (the pending PDUFA, the decision on record, or the next catalyst) says what the drug
        # is for, which is what a searcher checks before clicking. Only that row's indication, and
        # only when every matching row agrees on it, so the clause never pairs a date with the
        # wrong use.
        ind_extra = ""
        if brand_desc:
            if up_pdufa is not None:
                _src = [up_pdufa]
            elif dec0 is not None:
                _src = [r for r in rs if _isfda(r) and arch.get(_dkey(r)) == dec0[1]
                        and FAD.get(_dkey(r), _dday(r)) == dec0[0]]
            else:
                _src = up[:1]
            _ii = {re.sub(r"\s+", " ", str((r.get("_d") or {}).get("indication") or "")).strip().rstrip(".")
                   for r in _src}
            # No fallback to the drug's other rows: red team, /drug/encaleret -- its May 8, 2027 PDUFA row
            # has no indication and the only one on record (chronic hypoparathyroidism) is a Phase 3
            # readout's. Borrowing it would have paired the PDUFA date with the wrong use.
            # 2026-12-16: an indication with an abbreviation ("M. abscessus", "incl. biliary atresia") reads to a
            # search engine as a sentence that starts in lower case (tests/test_meta_lengths.py), so it keeps the
            # old filler rather than a reworded indication.
            if len(_ii) == 1 and next(iter(_ii)) and not re.search(r"\.\s+[a-z]", next(iter(_ii))):
                ind_extra = f" Indication: {next(iter(_ii))}."
        # lengths are measured as written to the page (escaped), the way test_meta_lengths reads them
        if ind_extra and len(esc(desc + ind_extra)) <= 158:
            desc += ind_extra
        else:
            ind_extra = ""
        for extra in ((f" For {', '.join(comps[:1]).rstrip('.')}." if comps else ""),
                      ("" if ind_extra else
                       " Catalyst history we track." if brand_desc else " FDA decision history."),
                      " Facts only."):
            if extra and len(esc(desc + extra) if ind_extra else desc + extra) <= 158:
                desc += extra

        page = SHELL.format(title=esc(html.unescape(title)), desc=esc(desc),
                            canon=f"{BASE}/drug/{slug}", h1=esc(name), body=body)
        if not a.dry_run:
            os.makedirs(os.path.join(OUT, slug), exist_ok=True)
            open(os.path.join(OUT, slug, "index.html"), "w", encoding="utf-8").write(page)
        written += 1
        index_items.append((name, slug, len(events)))

    # the index page: the crawl path in
    items = "".join(
        f'<a class="row" href="/drug/{esc(s)}"><span class="t">{esc(n)}</span>'
        f'<span class="d">{c} event{"s" if c != 1 else ""}</span></a>'
        for n, s, c in sorted(index_items, key=lambda x: x[0].lower()))
    idx_lede = (f"This page lists {written} drugs with an FDA decision date or clinical readout "
                f"we track, each with its full catalyst history and sourced outcomes.")
    idx = SHELL.format(
        title="FDA Drug Decision Index: Every Drug We Track | pdufa.bio",
        desc=esc(idx_lede[:158]),
        canon=f"{BASE}/drug", h1="Drugs we track",
        body=f'<p style="color:var(--mut2);max-width:72ch">{esc(idx_lede)}</p>' + items)
    if not a.dry_run:
        open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(idx)

    # ALIAS REDIRECTS: people search the generic name ("arimoclomol"), the page lives under the
    # brand ("miplyffa"). A 301 is honest routing, not a claim, and it consolidates authority on
    # one URL instead of splitting it. Managed as a deterministic block: every /drug/* redirect in
    # vercel.json is replaced wholesale by this computed, sorted set, so reruns cannot accumulate
    # strays and a drug that vanishes takes its alias with it.
    aliases = {}
    for slug, d in sorted(drugs.items()):
        m = re.search(r"\(([a-z][a-z0-9 -]{5,40})\)", d["name"])
        if not m:
            continue
        gslug = slugify(m.group(1))
        if gslug and gslug != slug and gslug not in drugs:
            aliases.setdefault(gslug, slug)
    # Connector-tail slugs retired 2026-11-01 keep their inbound links: 301 to the drug's page.
    for old in ("calquence-plus", "lifileucel-plus", "keytruda-and", "opdivo-in", "gedatolisib-with",
                "bictegravir-and"):
        new = old.rsplit("-", 1)[0]
        if new in drugs and old not in drugs:
            aliases.setdefault(old, new)
    # 2026-11-20: stage-named pages folded into the drug ("brepocitinib-phase" -> "brepocitinib") keep their inbound
    # links. They live here, not hand-added to vercel.json, because this block replaces every /drug/ redirect.
    _fp = os.path.join(HERE, "_drug_slug_folds.json")
    if os.path.exists(_fp):
        for old, new in sorted(json.load(open(_fp, encoding="utf-8")).get("folds", {}).items()):
            if new in drugs and old not in drugs:
                aliases.setdefault(old, new)
    vj =os.path.join(SITE, "vercel.json")
    if os.path.exists(vj) and not a.dry_run:
        cfg = json.load(open(vj, encoding="utf-8"))
        rd = [r for r in cfg.get("redirects", [])
              if not str(r.get("source", "")).startswith("/drug/")]
        for g, s in sorted(aliases.items()):
            rd.append({"source": f"/drug/{g}", "destination": f"/drug/{s}", "permanent": True})
        # 2026-11-18: a drug page that left the site (no sourced event names it any more) 301s to its
        # company's ticker page instead of 404ing (_drug_pages_retired.json); it drops out if it gets a page again.
        _rp = os.path.join(HERE, "_drug_pages_retired.json")
        if os.path.exists(_rp):
            for g, dst in sorted(json.load(open(_rp, encoding="utf-8")).get("pages", {}).items()):
                if g not in drugs and g not in aliases:
                    rd.append({"source": f"/drug/{g}", "destination": dst, "permanent": True})
        cfg["redirects"] = rd
        json.dump(cfg, open(vj, "w", encoding="utf-8"), indent=1)
    print(f"generic-name aliases: {len(aliases)} redirect(s) (e.g. "
          + ", ".join(f"/drug/{g}->{s}" for g, s in list(sorted(aliases.items()))[:3]) + ")")

    print(f"drug pages written: {written} (+ index)")
    print(f"rejected as not-a-drug-name: {len(rejected)}")
    for r in rejected[:8]:
        print(f"   {r!r}")
    if a.dry_run:
        print("DRY RUN -- nothing written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
