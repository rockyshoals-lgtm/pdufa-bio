# -*- coding: utf-8 -*-
"""apply_1230b_sigappr.py -- writes _fda_approval_letter_stamps.json, the e-signature stamps on 2025-2026 FDA
original approval letters, for /research/fda-letter-signing-times (build_fda_signature_times.py).

Source: each letter's PDF on accessdata.fda.gov (drugsatfda_docs/appletter), read on 2026-12-30 by WebFetch. The
letters are the 2025 and 2026 items of kind "new application" in _fda_approvals_months.json (Drugs@FDA action date).
The raw reads (OMW notes, r1230/appr_stamps_2025.json, 164 rows, and appr_stamps_2026.json, 145 rows) are passed as
arguments; this script cleans them and writes the data file. Idempotent: same inputs, same file.

Counting rule (mirrors the CRL rule in build_fda_signature_times.py):
  * the latest stamp in time (not document order) counts;
  * a letter counts only when that stamp's date equals its Drugs@FDA action date; a letter signed on a later day is
    a corrected or reissued letter (or, for one row, a later supplement letter), not counted, reason given;
  * designated medical gas approvals (carbon dioxide, oxygen, nitrogen, nitrous oxide, medical air, helium and
    similar) are left out, reason "designated medical gas";
  * a letter that two Drugs@FDA rows share (one PDF for two applications) is counted once;
  * letters not read (fetch failed) and letters whose text shows no stamp are kept, not counted, by reason;
  * every stamp of a counted letter must match the build script's STAMP regex.

Changes against the raw reads (each from the FDA letter PDF itself):
  * FIXES below: the ten 2025 letters the first pass could not fetch (WebFetch budget), read on 2026-12-30 in this
    round, stamps quoted verbatim from each PDF (Exdensur, Vybrique, Rybrevant Faspro, Boncresa, Oziltus, Myqorzo,
    Jascayd, Mucinex 12HR Cold & Fever Multi-Symptom, Yartemlea, Nereus). Exdensur's stamp is dated 12/17/2025,
    a day after its 2025-12-16 action date, so it is not counted.
  * The Wegovy (NDA 218316, 2025-12-22) row's Drugs@FDA link points at a later letter: read 2026-12-30, the PDF
    approves NDA 215256/S-031 and NDA 218316/S-003, signed 05/05/2026 08:29:43 PM. Not counted, reason given.
  * Two 2026 approvals in _fda_approvals_months.json have no letter link in Drugs@FDA (Pylarify TruVu, NDA 220089,
    2026-03-06; Tiocystin, NDA 212927, 2026-06-02); added as rows, not counted, reason "no letter". The script adds
    any 2025-2026 "new application" item missing from the reads the same way.
  * Two link faults mended (url_of): Vybrique's 'httpS://' scheme and Wegovy's doubled link.
  * Spot-check 2026-12-30: ten random counted 2025 letters re-read (Khindivi, Avgemsi, Atzumi, Javadin, Nufymco,
    Nuzolvence, Conexxence, Zusduri, Tonmya, Otezla XR) and Ctexli's 01:10:09 AM stamp; every stamp matched the
    first pass verbatim. Kindosys (2026, link ends s001) stays unread.

    python apply_1230b_sigappr.py <appr_stamps_2025.json> <appr_stamps_2026.json>
"""
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "_fda_approval_letter_stamps.json")
STAMP = re.compile(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})\s*([AP]M)")
GAS = re.compile(r"\b(carbon dioxide|oxygen|nitrogen|nitrous oxide|medical air|air|helium|carbon monoxide|argon)\b",
                 re.I)

# letter URL -> stamps (verbatim, document order) and a note, read 2026-12-30 from the FDA PDF.
FIXES = {
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761458Orig1s000ltr.pdf": {"stamps": ["12/17/2025 11:50:09 AM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Exdensur)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/210858Orig1s000ltr.pdf": {"stamps": ["12/16/2025 09:41:54 AM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Vybrique)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761433Orig1s000ltr.pdf": {"stamps": ["12/17/2025 04:24:10 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Rybrevant Faspro)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761456Orig1s000ltr.pdf": {"stamps": ["12/19/2025 02:23:09 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Boncresa)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761457Orig1s000ltr.pdf": {"stamps": ["12/19/2025 05:06:22 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Oziltus)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/219083Orig1s000ltr.pdf": {"stamps": ["12/19/2025 12:22:15 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Myqorzo)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/220449Orig1s000ltr.pdf": {"stamps": ["12/19/2025 10:09:09 AM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Jascayd)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/217338Orig1s000ltr.pdf": {"stamps": ["12/22/2025 05:15:23 PM", "12/22/2025 05:15:56 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Mucinex 12HR Cold & Fever Multi-Symptom)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/761152Orig1s000ltr.pdf": {"stamps": ["12/23/2025 05:00:43 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Yartemlea)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2025/220152Orig1s000ltr.pdf": {"stamps": ["12/30/2025 05:24:36 PM"],
        "note": "first pass not fetched (budget); read 2026-12-30 in this round (Nereus)"},
    "https://www.accessdata.fda.gov/drugsatfda_docs/appletter/2026/215256s031,218316s00ltr.pdf": {
        "stamps": ["05/05/2026 08:29:43 PM"],
        "note": "read 2026-12-30: the PDF approves NDA 215256/S-031 and NDA 218316/S-003, not the original approval",
        "reason": "letter on file is a later supplement letter (NDA 218316/S-003, signed 2026-05-05), not the 2025-12-22 original approval"},
}


def parse(s):
    m = STAMP.fullmatch(s.strip())
    if not m:
        return None
    mo, da, yr, h, mi, se, ap = m.groups()
    hh = int(h) % 12 + (12 if ap.upper() == "PM" else 0)
    return dt.datetime(int(yr), int(mo), int(da), hh, int(mi), int(se))


def loose(s):
    """A stamp printed without the leading zero (medical gas letters, '2/03/2025 09:56:04AM'), read for the reason only."""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})\s*([AP]M)", s.strip())
    if not m:
        return None
    mo, da, yr, h, mi, se, ap = m.groups()
    return dt.datetime(int(yr), int(mo), int(da), int(h) % 12 + (12 if ap == "PM" else 0), int(mi), int(se))


def url_of(u):
    """Drugs@FDA link as given, with two link faults mended: an upper-case scheme ('httpS://') and a link repeated
    after its own folder prefix (the Wegovy row)."""
    u = u.strip()
    i = u.lower().rfind("https://")
    if i > 0:
        u = u[i:]
    return "https://" + u[8:] if u.lower().startswith("https://") else u


def is_gas(r):
    return bool(re.search(r"MG_?ltr\.pdf$", r["letter"], re.I)) or bool(GAS.fullmatch(
        re.sub(r",?\s*(usp|nf|compressed|refrigerated liquid)$", "", (r.get("brand") or "").strip(), flags=re.I)))


def clean(raw):
    out, seen = [], set()
    for r in raw:
        r = dict(r, letter=url_of(r["letter"]))
        fx = FIXES.get(r["letter"])
        stamps = list(fx["stamps"]) if fx else list(r.get("stamps") or [])
        note = fx["note"] if fx else (r.get("note") or "")
        row = {"app": r["app"], "brand": (r.get("brand") or "").strip(), "sponsor": r.get("sponsor") or "",
               "action_date": r["date"], "letter": r["letter"], "stamps": stamps, "counted_stamp": None,
               "counted": False, "reason": "", "read_on": "2026-12-30",
               "how": "FDA letter PDF read on accessdata.fda.gov"}
        if is_gas(r):
            row["reason"] = "designated medical gas"
            ts = [loose(s) for s in stamps]
            if ts and all(ts):
                row["counted_stamp"] = [s for s, t in zip(stamps, ts) if t == max(ts)][0]
            out.append(row)
            continue
        if not stamps and not r["letter"]:
            row["reason"] = "no letter: Drugs@FDA gives no approval letter link"
            out.append(row)
            continue
        if not stamps:
            row["reason"] = ("not read: the letter PDF could not be fetched" if "fetch failed" in note
                             else "no stamp: the letter text shows no e-signature stamp")
            out.append(row)
            continue
        ts = [parse(s) for s in stamps]
        bad = [s for s, t in zip(stamps, ts) if t is None]
        if bad:
            raise SystemExit(f"stamp does not match STAMP: {r['letter']} {bad}")
        last = max(ts)
        row["counted_stamp"] = stamps[ts.index(last)]
        if fx and fx.get("reason"):
            row["reason"] = fx["reason"]
        elif r["letter"] in seen:
            row["reason"] = "same letter as another row (one PDF for two applications), counted once"
        elif last.date().isoformat() != r["date"]:
            if re.search(r"s00[1-9]ltr\.pdf$", r["letter"], re.I) and "Orig1s000" not in r["letter"]:
                row["reason"] = (f"letter on file is a later supplement letter, signed {last.date().isoformat()}, "
                                 f"not the {r['date']} approval")
            elif last.date().isoformat() > r["date"]:
                row["reason"] = (("corrected letter, " if "corrected" in r["letter"].lower() else "")
                                 + f"signed on a later day: last stamp dated {last.date().isoformat()}, after the "
                                 f"{r['date']} action date")
            else:
                row["reason"] = f"last stamp dated {last.date().isoformat()}, before the {r['date']} action date"
        else:
            row["counted"] = True
        if not row["counted"] and not row["reason"]:
            raise SystemExit(f"no reason: {r['letter']}")
        if row["counted"]:
            seen.add(r["letter"])
        out.append(row)
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    raw = []
    for p in argv[1:]:
        raw += json.load(io.open(p, encoding="utf-8"))
    have = {(r["app"], r["date"]) for r in raw}
    months = json.load(io.open(os.path.join(HERE, "_fda_approvals_months.json"), encoding="utf-8"))
    for m in sorted(months):
        if m[:4] not in ("2025", "2026"):
            continue
        for it in months[m]["items"]:
            if it.get("kind") == "new application" and (it["app"], it["date"]) not in have:
                raw.append({"app": it["app"], "brand": it.get("brand") or "", "sponsor": it.get("sponsor") or "",
                            "date": it["date"], "letter": it.get("letter") or "", "stamps": [],
                            "note": "" if it.get("letter") else "no letter link"})
    raw.sort(key=lambda r: (r["date"], r["app"], r["letter"]))
    rows = clean(raw)
    doc = {"_note": ("E-signature stamps on FDA original approval letters (Drugs@FDA 'new application' approvals), "
                     "2025-2026, read from each letter PDF on accessdata.fda.gov on 2026-12-30. Stamps are quoted as "
                     "printed, in document order. counted_stamp is the latest stamp in time. A letter is counted when "
                     "that stamp's date is its Drugs@FDA action date; designated medical gas approvals, letters "
                     "signed on a later day (corrected letters), letters two rows share (counted once), unread "
                     "letters and letters with no stamp are not counted, each with its reason. The stamps print no "
                     "zone; they read as US Eastern clock time (see build_fda_signature_times.py). Written by "
                     "apply_1230b_sigappr.py."),
           "read_on": "2026-12-30", "letters": rows}
    s = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(s)
    n = sum(r["counted"] for r in rows)
    from collections import Counter
    why = Counter(re.sub(r"\d{4}-\d{2}-\d{2}", "D", r["reason"]) for r in rows if not r["counted"])
    print(f"{OUT}: {len(rows)} rows, {n} counted; not counted {dict(why)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
