# -*- coding: utf-8 -*-
"""apply_1225zh_immx_interim.py -- Immix's NEXICART-2 row was marked Reported on interim data (idempotent).

OMW second pass, 2026-12-25, looking for trials marked as reported on interim data only (the Cardiff error, #963):
  Guidance (Immix 8-K, Mar 30, 2026, the row's guidance_text): enrollment in NEXICART-2 complete, "with topline results
    expected in Q3 2026".
  Immix release (8-K exhibit 99.1), LOS ANGELES, Sep 29, 2026: "Immix Biopharma Announces 89% Complete Response Rate at
    Interim Update Across All NEXICART-2 Patients" ... "in an interim update across all forty-five NEXICART-2
    patients"; "NEXICART-2 final readout and BLA submission are planned in 2027" (a bullet says mid-2027).
  apply_1011_guided_q3_resolutions.py marked the row Reported (day Sep 29, outcome positive) though its own review line
  says "Interim data, not a final readout". Immix's Dec 2026 ASH release still calls its NXC-201 results interim.
So the row goes back to its guided window (Q3 2026, Guided), leaves readout_reported_manual.json, records the Sep 29
release as interim_release (readout_interim.py), and carries a hand-checked no-topline resolution, so every surface
says "Window passed, no topline announced; interim data released Sep 29, 2026". One /corrections entry.
"""
import datetime as dt
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(HERE, "pdufa_site_src", "api", "v1", "dataset.mjs")
MANUAL = os.path.join(HERE, "readout_reported_manual.json")
CORR = os.path.join(HERE, "_corrections.json")
RID = "readout_immx_2026-09-30"
TODAY = "2026-12-25"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
REL = "https://www.sec.gov/Archives/edgar/data/1873835/000149315226044761/ex99-1.htm"
ENTRY = {
    "date": TODAY, "page": "/ticker/IMMX",
    "was": ("Immix Biopharma's NEXICART-2 trial of NXC-201, guided to topline results in Q3 2026, was marked "
            "\u201cReported\u201d on Sep 29, 2026, as a positive readout."),
    "now": ("Window passed, no topline announced; interim data released Sep 29, 2026. Immix's release calls it \u201can "
            "interim update across all forty-five NEXICART-2 patients\u201d and says the \u201cNEXICART-2 final readout "
            "and BLA submission are planned in 2027\u201d."),
    "source": f"Immix Biopharma release, Sep 29, 2026 (SEC 8-K exhibit 99.1): {REL}"}


def main():
    src = io.open(DATASET, encoding="utf-8").read()
    i, j = src.index("["), src.rindex("]") + 1
    rows = json.loads(src[i:j])
    n = 0
    r = next(x for x in rows if x["id"] == RID)
    d = r["_d"]
    if r.get("st") == "Reported":
        r.update({"st": "Guided", "d": "2026-09-30", "dp": "quarter", "dm": "2026-09", "url": d["source_url"], "ua": NOW})
        d.pop("review", None)
        d.pop("reported_source_url", None)
        d.setdefault("date_history", []).append({
            "date": "2026-09-30", "changed": TODAY,
            "why": ("Immix's Sep 29, 2026 release is an interim update; Immix plans the NEXICART-2 final readout in "
                    "2027. The row returns to its guided Q3 2026 window and the release is recorded as interim data. "
                    "Was 2026-09-29 (day), marked Reported.")})
        d["interim_release"] = {"date": "2026-09-29", "url": REL,
                                "headline": "Immix Biopharma Announces 89% Complete Response Rate at Interim Update "
                                            "Across All NEXICART-2 Patients",
                                "quote": "in an interim update across all forty-five NEXICART-2 patients",
                                "source": "Immix release, Los Angeles, Sep 29, 2026 (8-K exhibit 99.1)",
                                "checked": TODAY}
        d["resolution"] = {"state": "no_topline", "checked": TODAY, "reviewed": TODAY,
                           "searched": "Immix releases and 8-K exhibits through Dec 2026, read 2026-12-25",
                           "basis": ("read by hand 2026-12-25: the Sep 29, 2026 release is an interim update; Immix "
                                     "plans the NEXICART-2 final readout and BLA submission in 2027")}
        io.open(DATASET, "w", encoding="utf-8", newline="").write(
            src[:i] + json.dumps(rows, indent=1, ensure_ascii=src.isascii()) + src[j:])
        n += 1
    mraw = io.open(MANUAL, encoding="utf-8").read()
    man = json.loads(mraw)
    keep = [e for e in man["reported"] if e.get("id") != RID]
    if len(keep) != len(man["reported"]):
        man["reported"] = keep
        io.open(MANUAL, "w", encoding="utf-8").write(
            json.dumps(man, indent=1, ensure_ascii=mraw.isascii()) + ("\n" if mraw.endswith("\n") else ""))
        n += 1
    craw = io.open(CORR, encoding="utf-8").read()
    cor = json.loads(craw)
    if not any(e.get("page") == "/ticker/IMMX" and "NEXICART-2" in e.get("was", "") for e in cor["entries"]):
        cor["entries"].append(ENTRY)
        io.open(CORR, "w", encoding="utf-8").write(
            json.dumps(cor, indent=1, ensure_ascii=craw.isascii()) + ("\n" if craw.endswith("\n") else ""))
        n += 1
    ack_p = os.path.join(HERE, "_readout_watch_ack.json")
    araw = io.open(ack_p, encoding="utf-8").read()
    ack = json.loads(araw)
    if not any(a.get("id") == RID for a in ack["acks"]):
        ack["acks"].append({"id": RID, "reason": (
            "2026-12-25: guided Q3 2026 topline not released; Immix's Sep 29, 2026 release is an interim update and the "
            "final readout is planned in 2027. Served 'Window passed, no topline announced; interim data released Sep "
            "29, 2026' (resolution reviewed by hand 2026-12-25).")})
        io.open(ack_p, "w", encoding="utf-8").write(
            json.dumps(ack, indent=1, ensure_ascii=araw.isascii()) + ("\n" if araw.endswith("\n") else ""))
        n += 1
    # /screener: the row's entry, patched in place (a local sync_screener_data run would move rows that depend on
    # CI-only inputs); the rebuild's sync writes the same entry.
    import re
    import sys
    sys.path.insert(0, HERE)
    import sync_screener_data as ssd
    page = os.path.join(HERE, "pdufa_site_src", "screener", "index.html")
    pat = re.compile(r"(const DATA=)(\[.*?\])(;\s*\nconst q=)", re.S)
    doc = io.open(page, encoding="utf-8").read()
    m = pat.search(doc)
    data = json.loads(m.group(2))
    want = ssd.screener_row(r)
    for k, e in enumerate(data):
        if e.get("t") == "IMMX" and e.get("name") == r["name"] and e != want:
            data[k] = want
            new = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            io.open(page, "w", encoding="utf-8").write(doc[:m.start(2)] + new + doc[m.end(2):])
            n += 1
            break
    print(f"{n} change(s)")


if __name__ == "__main__":
    main()
