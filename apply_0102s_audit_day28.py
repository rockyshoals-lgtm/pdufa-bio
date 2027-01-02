# -*- coding: utf-8 -*-
"""apply_0102s_audit_day28.py -- two items from the Jan 2, 2027 (Day 28) outside audit, checked at the source.

1. argenx, efgartigimod pediatric gMG (pdufa_argx_2027-02-28). The event page said "The company has given this
   window, not a day." argenx's Q3 2026 results slides (6-K, Oct 22, 2026, argxq326.htm in 0001697862-26-000034,
   read 2027-01-02) do print "PDUFA date of February 18, 2027", but on a pipeline slide whose text lists four
   efgartigimod programs (Pediatric gMG, IMNM, Ocular MG, Autoinjector) and then four statuses, and the statuses
   follow the programs in order, matching the release program by program (pediatric gMG first). The results release the same day ties pediatric gMG to "February 2027" only.
   So the month stays (no day is shown), and the page now says what each document says instead of "not a day".
   _d.window_note_public carries that sentence; build_upcoming_csv passes it as "_window_note"; inject_event_status
   prints it in place of the generic line. Only rows that carry the field change.
2. Biohaven (pdufa_bhvn_2027-03-31): the FDA's Feb 8, 2027 advisory committee meeting on troriluzole (Federal
   Register 2026-25515, already on the event page and /adcomm) now also shows on /ticker/BHVN, from the row's
   adcom_* fields, for any open row whose meeting date is today or later (Eastern). No other row has one today.
Idempotent.
"""
import io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
SLIDES = "https://www.sec.gov/Archives/edgar/data/1697862/000169786226000034/argxq326.htm"
NOTE = 'argenx\'s results release of Oct 22, 2026 gives the PDUFA target action date for pediatric gMG as February 2027. Its results slides the same day print "PDUFA date of February 18, 2027" in a pipeline table whose four statuses follow its four efgartigimod programs in order and match the release program by program, which places that day with pediatric gMG. pdufa.bio shows the month until argenx states the day in text.'
DATE_NOTE_OLD = ("argenx stated the PDUFA target action date as February 2027, with no day. The row is keyed to the "
                 "month's last day as a sort key only; it is not a stated goal day.")
DATE_NOTE_NEW = 'argenx\'s results release states the PDUFA target action date as February 2027, with no day. Its results slides the same day print "PDUFA date of February 18, 2027" in the pediatric gMG position of a pipeline table, not in text, so no day is shown. The row is keyed to the month\'s last day as a sort key only; it is not a stated goal day.'


def dataset():
    src = io.open(DS, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    asc = src[i:j] == json.dumps(rows, indent=1, ensure_ascii=True)
    r = next(x for x in rows if x["id"] == "pdufa_argx_2027-02-28")
    d = r["_d"]
    assert d.get("date_note") in (DATE_NOTE_OLD, DATE_NOTE_NEW), "date_note changed; re-verify"
    want = {"window_note_public": NOTE, "date_note": DATE_NOTE_NEW, "slides_source_url": SLIDES,
            "slides_quote": "PDUFA date of February 18, 2027", "slides_checked": "2027-01-02"}
    if all(d.get(k) == v for k, v in want.items()):
        return False
    d.update(want)
    io.open(DS, "w", encoding="utf-8").write(src[:i] + json.dumps(rows, indent=1, ensure_ascii=asc) + src[j:])
    return True


def corrections():
    CP = os.path.join(HERE, "_corrections.json")
    c = json.load(io.open(CP, encoding="utf-8"))
    page = "/pdufa/ARGX-efgartigimod-pediatric-gmg"
    if any(e.get("page") == page and e.get("date") == "2027-01-02" for e in c["entries"]):
        return False
    c["entries"].append({
        "date": "2027-01-02",
        "page": page,
        "was": "The page said of the February 2027 PDUFA window for efgartigimod in pediatric gMG: \"The company has given this window, not a day.\"",
        "now": "The page says what each argenx document says. The Oct 22, 2026 results release gives February 2027 for pediatric gMG. The results slides the same day print \"PDUFA date of February 18, 2027\", in a pipeline table whose statuses follow its programs in order and match the release, which places that day with pediatric gMG. pdufa.bio shows the month until argenx states the day in text.",
        "source": "argenx results release (6-K exhibit 99.1, Oct 22, 2026): https://www.sec.gov/Archives/edgar/data/1697862/000169786226000034/a02earningspressreleaseq3.htm ; results slides (6-K, Oct 22, 2026): " + SLIDES,
    })
    json.dump(c, io.open(CP, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    io.open(CP, "a", encoding="utf-8").write("\n")
    return True


if __name__ == "__main__":
    print("dataset", dataset())
    print("corrections", corrections())
