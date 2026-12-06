"""TEMP (thread branch only): pull keyword windows from source pages and EDGAR full-text search hits."""
import json, re, sys, urllib.request, urllib.parse
sys.path.insert(0, ".")
from pdufa_evidence import fetch, SEC_UA

ROWS = {
 "pdufa_hnsbf_2026-12-19": ("https://www.hansabiopharma.com/files/Main/1219/4317024/2026-03-04-bla-fda-pdufa-dec-imlifidase-pr-eng-final.pdf", r"Biologics License|BLA|desensitiz|transplant"),
 "pdufa_camrf_2026-12-18": ("https://www.camurus.com/media/press-releases/2026/camurus-nda-resubmission-for-cam2029-in-acromegaly-accepted-for-review-by-the-us-fda/", r"New Drug Application|NDA|acromegaly"),
 "pdufa_kpti_2027-06-28": ("https://www.sec.gov/Archives/edgar/data/1503802/000119312526395517/d141487d8k.htm", r"sNDA|supplemental|myelofibrosis"),
 "pdufa_gild_2027-02-02": ("https://www.sec.gov/Archives/edgar/data/882095/000088209526000046/gild-20260930.htm", r"once-weekly|weekly oral|lenacapavir"),
}
SEARCH0 = {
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
SEARCH = {"pdufa_gild_2027-02-02": '"lenacapavir" "weekly"', "pdufa_cogt_2026-12-30": '"NonAdvSM" "New Drug Application"'}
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
