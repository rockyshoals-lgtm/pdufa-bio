"""Guard (2026-12-13): J&J's AURIGA final efficacy and safety poster at ASH 2026 (abstract #4028, Dec 13) is shown as a company-posted
presentation, linking the poster J&J posted on J&J Medical Connect (apply_1213_jnj_auriga.py has the source)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from apply_1213_jnj_auriga import POSTERS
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
    print('OK -- J&J AURIGA poster keeps its company-posted presentation resolution.')


if __name__ == '__main__':
    main()
