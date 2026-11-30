# -*- coding: utf-8 -*-
"""Guard: fetch_fda_hde reads the FDA's HDE listing as printed and never replaces the cache on a misread.

2026-11-30 (moat: device decisions; HDEs are not in openFDA's pma.json). Two parts:
  1. Logic, on a SYNTHETIC page shaped like the FDA's listing (invented devices and companies, so no fixture can be
     mistaken for a real approval):
       * columns are found by the five headers (order free); with no header row nothing is read
       * a row's date (m/d/yyyy or dd-Mon-yyyy), H-number, device, company name lines and indication are kept; the
         docket number and the address are not; the source's own line breaks are spaces
       * a row with no date, a short or merged row, a supplement number, an address where the company name should be,
         a docket number as the device, a date before its H-number's year or after today, or two different rows for
         one H-number is counted as unparsed, never guessed
       * a two-line company name gets no ticker
       * the pull is refused when too few rows parse, too many rows fail, a known row is missing or has another
         date or device, or a committed row is missing
       * a ticker only from an exact one-company SEC name
  2. The committed _fda_hde.json, when present: every row has an H-number, an ISO date, the HDE database link built
     from that number, pathway HDE, and a ticker only with a recorded match method; the known rows are as recorded.

    python tests/test_fda_hde_cache.py        (PLANT=1 redates the known row in the fixture; the guard must fail)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import fetch_fda_hde as H  # noqa: E402

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


HEAD = ("<thead><tr><th>Approval Date</th><th>HDE Number and Docket Number</th><th>Device Name</th>"
        "<th>Company Name and Address</th><th>Device Description / Device Indications</th></tr></thead>")
ROW = ('<tr><td>{d}</td><td><p>{h}<br>FDA-2099-M-0001</p></td><td><p>{name}</p></td>'
       '<td><p>{co}</p><p>100 Synthetic Way</p><p>Nowhere, ZZ 00000</p></td><td><p>{ind}</p></td></tr>')
rows = [
    dict(d="08/14/2099", h="H990001", name="QUILL\n  SHUNT&trade; System", co="Zephyrquill Medical, Inc.",
         ind="The device is indicated for a synthetic condition."),
    dict(d="3/5/2099", h="H990002", name="Synthetic Stent", co="Twinname Corp<br>Neurowidget Division",
         ind="Synthetic indication &amp; more."),
    dict(d="02-Jan-2099", h="H990003", name="Known Device", co="Unlisted Devices LLC", ind=""),
]
# company cells shaped like the real listing's: city lines without a street word or a spaced ZIP (2026-11-30 red team)
CITY = {"H990011": ("Quillgate Therapeutics, Inc.<br>Philadelphia, PA<br>19103", "Quillgate Therapeutics, Inc."),
        "H990012": ("Zephyrcure, Ltd.<br>Portsmouth, NH03801", "Zephyrcure, Ltd."),
        "H990013": ("Quillwork Medical PLC<br>England", "Quillwork Medical PLC"),
        "H990014": ("Zephyrcure, Ltd.<br>Topaz Building<br>Matam, Haifa 31905, Israel", "Zephyrcure, Ltd."),
        "H990015": ("Quillgate Medical, Inc.<span> 1 Main St, Town, ZZ</span>", "Quillgate Medical, Inc."),
        # the real H120003 cell: a 'City, ST' line whose state (CO) reads as the company word 'Co'
        "H990016": ("Quillvivo Perfusion, Inc.<br>Englewood, CO<br>80110", "Quillvivo Perfusion, Inc."),
        # a real two-line name still joins (a division, then its company)
        "H990017": ("Quillgate Spine<br>Quillgate Medical, Inc.<br>Memphis, TN 38132",
                    "Quillgate Spine Quillgate Medical, Inc.")}
rows += [dict(d="06/01/2099", h=k, name="City Shape " + k[-2:], co=v[0], ind="") for k, v in CITY.items()]
BAD = [   # each must be counted and reported, never read
    '<tr><td>pending</td><td><p>H990004</p></td><td>Odd Row</td><td>Someone</td><td>x</td></tr>',
    '<tr><td>01/01/2099</td><td>H990005</td><td colspan="3">Merged Row</td></tr>',
    ROW.format(d="01/01/2099", h="H990006/S001", name="Supplement Row", co="Someone Inc", ind=""),
    ROW.format(d="01/01/2099", h="H990007", name="Address Row", co="12 Kennesaw Rd", ind="").replace(
        "<p>12 Kennesaw Rd</p><p>100 Synthetic Way</p>", "<p>Kennesaw, GA 30144</p>"),
    ROW.format(d="01/01/2099", h="H990008", name="FDA-2099-M-0008", co="Someone Inc", ind=""),
    ROW.format(d="01/01/2019", h="H200009", name="Before Its Number", co="Someone Inc", ind=""),
    ROW.format(d="01/01/2099", h="H990010", name="Dup Device", co="Someone Inc", ind=""),
    ROW.format(d="01/02/2099", h="H990010", name="Dup Device", co="Someone Inc", ind=""),
]
if os.environ.get("PLANT") == "1":
    rows[2]["d"] = "03-Jan-2099"      # the known row redated: the pull must be refused
page = ("<html><body><p>Content current as of:</p><p><time>08/27/2099</time></p><table>" + HEAD + "<tbody>"
        "<tr><td>Approval Date</td><td>HDE Number</td><td>Device</td><td>Company</td><td>Indication</td></tr>"
        + "".join(ROW.format(**r) for r in rows) + "".join(BAD) + "</tbody></table></body></html>")

H.MIN_ROWS, H.KNOWN, H.MAX_BAD = 3, {"H990003": ("2099-01-02", "Known", "Unlisted Devices, LLC")}, 0.75
TODAY = "2099-12-31"
tmp = os.path.join(HERE, "tests", "_tmp_hde_cache.json")
try:
    parsed, n, bad = H.parse(page, TODAY)
    by = {r["id"]: r for r in parsed}
    check(n == len(rows) + len(BAD), f"header rows counted or a row lost: {n} table rows")
    check(set(by) == {"H990001", "H990002", "H990003"} | set(CITY), f"rows kept: {sorted(by)}")
    check(len(bad) == len(BAD), f"bad rows: {bad}")           # each dropped H990010 copy is reported
    for k, (_, want) in CITY.items():
        check((by.get(k) or {}).get("applicant") == want, f"{k}: company {(by.get(k) or {}).get('applicant')!r}")
    r = by.get("H990001") or {}
    check(r.get("decision_date") == "2099-08-14", f"date misread: {r}")
    check(r.get("trade_name") == "QUILL SHUNT\u2122 System", f"device name misread: {r.get('trade_name')!r}")
    check(r.get("applicant") == "Zephyrquill Medical, Inc.", f"company not the name lines: {r.get('applicant')!r}")
    check("FDA-2099" not in json.dumps(r) and "Synthetic Way" not in json.dumps(r), "docket or address leaked")
    r2 = by.get("H990002") or {}
    check(r2.get("decision_date") == "2099-03-05", f"single-digit date misread: {r2}")
    check(r2.get("applicant") == "Twinname Corp Neurowidget Division", f"two-line company misread: {r2}")
    check(r2.get("indication") == "Synthetic indication & more.", f"indication misread: {r2.get('indication')!r}")
    check((by.get("H990003") or {}).get("decision_date") == "2099-01-02", "dd-Mon-yyyy date misread")
    unclosed = page.replace("</tbody>", '<tr><td>01/01/2099<td>H990016<td>Unclosed<td>Someone Inc<td>x</tr></tbody>')
    uc = H.parse(unclosed, TODAY)
    check(uc[1] == n + 1 and any("H990016" in b for b in uc[2]), "a row with unclosed cells was not counted")
    check((by.get("H990003") or {}).get("indication") is None, "an empty indication was not None")
    # columns come from the header, not from their order
    swapped = page.replace("<th>Device Name</th><th>Company Name and Address</th>",
                           "<th>Company Name and Address</th><th>Device Name</th>")
    sp = {x["id"]: x for x in H.parse(swapped, TODAY)[0]}
    check((sp.get("H990001") or {}).get("applicant", "").startswith("QUILL"), "swapped header not followed")
    nohead = H.parse(page.replace(HEAD, "").replace("<tr><td>Approval Date</td><td>HDE Number</td>", "<tr><td>x</td>"
                                                    "<td>y</td>"), TODAY)
    check(nohead[0] == [], "rows were read with no header row")
    json.dump({"rows": [{"id": "H990001", "decision_date": "2099-08-14"}, {"id": "H990003",
                                                                         "decision_date": "2099-01-02"}]}, open(tmp, "w"))
    why = H.problems(parsed, n, bad, tmp)
    check(why == "", f"a good pull was refused: {why}")
    json.dump({"rows": [{"id": "H990001"}, {"id": "H990077"}]}, open(tmp, "w"))
    check("committed rows missing" in H.problems(parsed, n, bad, tmp), "a pull without a committed row was accepted")
    json.dump({"rows": [{"id": "H990001", "decision_date": "2099-08-13"}]}, open(tmp, "w"))
    check("another approval date" in H.problems(parsed, n, bad, tmp), "a redated committed row was accepted")
    os.remove(tmp)
    check("known row" in H.problems([x for x in parsed if x["id"] != "H990003"] + [dict(parsed[0], id="H990019")],
                                    n, bad, tmp), "a pull without the known row was accepted")
    check("known row" in H.problems([dict(x, trade_name="Other") if x["id"] == "H990003" else x for x in parsed],
                                    n, bad, tmp), "a known row with another device was accepted")
    check("known row" in H.problems([dict(x, applicant="Unlisted Devices LLC Austin, TX") if x["id"] == "H990003"
                                     else x for x in parsed], n, bad, tmp), "a known row with an address joined passed")
    check("did not parse" in H.problems(parsed, n, bad * 3, tmp), "too many unparsed rows were accepted")
    check("only" in H.problems(parsed[:2], n, bad, tmp), "too few rows were accepted")
    sec = {H.D.norm("Zephyrquill Medical, Inc."): "ZZQA", H.D.norm("Twinname Corp"): "ZZQB",
           H.D.norm("Twinname Corp Neurowidget Division"): "ZZQB"}
    out = {x["id"]: x for x in H.rows_with_tickers(parsed, sec, {})}
    check(out["H990001"]["ticker"] == "ZZQA" and out["H990001"]["ticker_match"] == "sec_name", "exact name not matched")
    check(all((out.get(k) or {}).get("ticker") is None for k in ("H990002", "H990003")),
          "a ticker was given to a two-line company or without a match")
    check(out["H990001"]["fda_url"].endswith("cfhde/hde.cfm?id=H990001") and out["H990001"]["pathway"] == "HDE",
          f"HDE link or pathway wrong: {out['H990001']}")
    m = H.P_CURRENT.search(page)
    check(m and H.iso(m.group(1)) == "2099-08-27", "content-current date not read")
    early = {x["id"] for x in H.parse(page, "2099-06-30")[0]}
    check(early and "H990001" not in early, "a date after today was accepted")
    check(H.problems(parsed, n, bad, tmp) == "" or os.environ.get("PLANT") == "1", "fixture pull refused")
finally:
    if os.path.exists(tmp):
        os.remove(tmp)

# 2. the committed cache
H2 = __import__("importlib").reload(H)
cache = os.path.join(HERE, "_fda_hde.json")
if os.path.isfile(cache):
    c = json.load(open(cache, encoding="utf-8"))
    rs = c.get("rows") or []
    check(len(rs) >= H2.MIN_ROWS, f"committed cache has {len(rs)} rows")
    ids = set()
    for r in rs:
        rid = r.get("id") or ""
        check(re.fullmatch(r"H\d{6}", rid) is not None, f"bad HDE number {rid!r}")
        check(rid not in ids, f"duplicate {rid}")
        ids.add(rid)
        check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("decision_date") or "") is not None, f"{rid}: bad date")
        check(r.get("fda_url") == H2.D.HDE_URL.format(id=rid), f"{rid}: link not built from its number")
        check(r.get("pathway") == "HDE", f"{rid}: pathway {r.get('pathway')!r}")
        check(bool(r.get("ticker")) == bool(r.get("ticker_match")), f"{rid}: ticker without a match method")
    by = {r.get("id"): r.get("decision_date") for r in rs}
    for hid, (d, _, _) in H2.KNOWN.items():
        check(by.get(hid) == d, f"known row {hid} is {by.get(hid)}, expected {d}")

if fails:
    print("FAIL test_fda_hde_cache:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print(f"ok test_fda_hde_cache: synthetic listing parsed and every refusal fired"
      + (f"; committed cache {len(rs)} rows" if os.path.isfile(cache) else "; no committed cache yet"))
