"""Guard (2026-12-11 ET): CG Oncology's BOND-003 Cohort P poster (SUO 2026) keeps its company-posted presentation
resolution, and BriaCell's two Bria-ABC SABCS 2026 analyses stay tied to BriaCell's Dec 11, 2026 release with a
reported entry (apply_1212_posters.py has the sources)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1212_posters import POSTERS, RELEASES, BRIA_URL
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    by = {r['id']: r for r in rows}
    bad = []
    for rid, f in POSTERS.items():
        res = ((by.get(rid) or {}).get('_d') or {}).get('resolution') or {}
        if res.get('kind') != 'presentation' or res.get('date') != f['date'] or res.get('url') != f['url']:
            bad.append(f'{rid} lost its company-posted presentation resolution')
    man = {m['id']: m for m in json.load(open(os.path.join(ROOT, 'readout_reported_manual.json'), encoding='utf-8'))['reported']}
    for rid, f in RELEASES.items():
        res = ((by.get(rid) or {}).get('_d') or {}).get('resolution') or {}
        if res.get('state') != 'sponsor_release' or res.get('url') != BRIA_URL or res.get('date') != f['date']:
            bad.append(f'{rid} lost its BriaCell Dec 11 release resolution')
        m = man.get(rid) or {}
        if m.get('source_url') != BRIA_URL or m.get('reported_date') != f['date']:
            bad.append(f'{rid} lost its reported entry')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- CGON poster keeps its presentation resolution; BCTX analyses stay tied to the Dec 11 release.')


if __name__ == '__main__':
    main()
