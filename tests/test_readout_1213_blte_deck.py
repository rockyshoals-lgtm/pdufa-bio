"""Guard (2026-12-13): Belite Bio's DRAGON talk at FLORetina ICOOR 2026 (Dec 3) is shown as a company-posted
presentation, linking the deck Belite posted on its investor site (apply_1213_blte_deck.py has the source)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1213_blte_deck import POSTERS
    s = open(os.path.join(ROOT, 'pdufa_site_src', 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    by = {r['id']: r for r in rows}
    bad = []
    for rid, f in POSTERS.items():
        res = ((by.get(rid) or {}).get('_d') or {}).get('resolution') or {}
        if res.get('kind') != 'presentation' or res.get('date') != f['date'] or res.get('url') != f['url']:
            bad.append(f'{rid} lost its company-posted presentation resolution')
    if bad:
        print('FAIL --', '; '.join(bad)); sys.exit(1)
    print('OK -- Belite Bio FLORetina deck keeps its company-posted presentation resolution.')


if __name__ == '__main__':
    main()
