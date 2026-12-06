"""TEMP (thread branch only): pull keyword windows from source pages and EDGAR full-text search hits."""
import json, re, sys, urllib.request, urllib.parse
sys.path.insert(0, ".")
from pdufa_evidence import fetch, SEC_UA

ROWS = {
 "pdufa_cogt_2026-12-30": ("https://www.sec.gov/Archives/edgar/data/1622229/000119312526341315/cogt-ex99_1.htm", r"NonAdv|Nonadvanced|non-advanced|ISM\b|indolent"),
 "pdufa_gild_2027-02-02": ("https://www.sec.gov/Archives/edgar/data/882095/000088209526000031/gild-20260630.htm", r"once-weekly|weekly|lenacapavir|Yeztugo"),
 "pdufa_vstm_2027-02-07": ("https://www.sec.gov/Archives/edgar/data/1526119/000110465926123386/tm2628982d2_ex99-1.htm", r"\bNDA\b|blister|PDUFA"),
 "pdufa_eton_2027-03-29": ("https://www.sec.gov/Archives/edgar/data/1710340/000143774926032600/ex_1025429.htm", r"\bNDA\b|6 to 11|six to|ages"),
 "pdufa_imnm_2027-04-28": ("https://www.sec.gov/Archives/edgar/data/1472012/000119312526344577/imnm-ex99_1.htm", r"desmoid|\bNDA\b"),
 "pdufa_bmrn_2027-02-28": ("https://www.sec.gov/Archives/edgar/data/1048477/000104847726000021/earningsrelease-2nov26ex991.htm", r"achondroplasia|sNDA|supplemental"),
 "pdufa_phvs_2027-04-23": ("https://www.sec.gov/Archives/edgar/data/1830487/000119312526384472/phvs-ex99_1.htm", r"\bNDA\b|on-demand|attacks"),
 "pdufa_hrmy_2027-04-01": ("https://www.sec.gov/Archives/edgar/data/1802665/000110465926090086/hrmy-20260804xex99d1.htm", r"Pitolisant GR|GR\b"),
 "pdufa_jazz_2027-04-16": ("https://www.sec.gov/Archives/edgar/data/1232524/000123252426000056/a3q26earningsrelease.htm", r"cannabidiol|Epidiolex|capsule"),
 "pdufa_nvo_mim8_2026-09-30": ("https://www.sec.gov/Archives/edgar/data/353278/000162828026069805/caq32026.htm", r"denecimig|Mim8"),
 "pdufa_nvo_2026-12-31": ("https://www.sec.gov/Archives/edgar/data/353278/000162828026069805/caq32026.htm", r"CagriSema.{0,200}(US|FDA|United States)|(US|FDA).{0,200}CagriSema"),
}
SEARCH = {
 "pdufa_vrtx_2026-11-30": '"povetacicept"',
 "pdufa_insm_2027-01-28": '"ARIKAYCE" "supplemental"',
 "pdufa_kpti_2027-06-28": '"selinexor" "myelofibrosis" "supplemental"',
 "pdufa_nvo_2026-12-31": '"CagriSema" "FDA"',
}

def windows(text, pat, w=450, cap=12):
    out = []
    for m in re.finditer(pat, text or "", re.I):
        s = max(0, m.start() - w); out.append(text[s:m.end() + w])
        if len(out) >= cap: break
    return out

res = {}
for rid, (url, pat) in ROWS.items():
    t = fetch(url)
    res[rid] = {"url": url, "read": bool(t), "windows": windows(t, pat)}
for rid, q in SEARCH.items():
    u = "https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode({"q": q, "dateRange": "custom", "startdt": "2026-05-01", "enddt": "2026-12-06", "forms": "8-K,10-Q,6-K"})
    hits = []
    try:
        req = urllib.request.Request(u, headers={"User-Agent": SEC_UA})
        j = json.load(urllib.request.urlopen(req, timeout=40))
        for h in j.get("hits", {}).get("hits", [])[:6]:
            adsh, fn = h["_id"].split(":", 1)
            cik = h["_source"]["ciks"][0].lstrip("0")
            hits.append({"url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{adsh.replace('-','')}/{fn}",
                         "date": h["_source"].get("file_date"), "form": h["_source"].get("form"), "names": h["_source"].get("display_names")})
    except Exception as e:  # noqa: BLE001
        hits = [{"error": str(e)}]
    key = rid + "::search"
    res[key] = {"query": q, "hits": hits, "docs": []}
    for h in hits[:3]:
        if "url" in h:
            t = fetch(h["url"])
            pat = q.split('"')[1]
            res[key]["docs"].append({"url": h["url"], "read": bool(t), "windows": windows(t, pat, 500, 6)})
json.dump(res, open("_dump_out.json", "w"), indent=1, ensure_ascii=False)
print("done", {k: (v.get("read"), len(v.get("windows", v.get("hits", [])))) for k, v in res.items()})
