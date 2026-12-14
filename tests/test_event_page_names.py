"""Guard (2026-12-13): a PDUFA row's sourced other names (_d.other_names) and newest company data (_d.latest_data)
show on its event page (inject_event_names.py). Camurus CAM2029's page showed only the code, so a search on its
trade names (Oclaiz, Oczyesa) did not reach it."""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'pdufa_site_src')


def main():
    s = open(os.path.join(SITE, 'api', 'v1', 'dataset.mjs'), encoding='utf-8').read()
    rows = json.loads(s[s.index('['):s.rindex(']') + 1])
    bad, n = [], 0
    for r in rows:
        d = r.get('_d') or {}
        u = str(r.get('url') or '')
        if r.get('type') != 'PDUFA' or not u.startswith('/pdufa/') or not (d.get('other_names') or d.get('latest_data')):
            continue
        p = os.path.join(SITE, u.strip('/'), 'index.html')
        if not os.path.exists(p):
            continue
        n += 1
        body = open(p, encoding='utf-8').read()
        for k in ('other_names', 'latest_data'):
            if d.get(k) and html.escape(str(d[k])) not in body:
                bad.append(f'{r["id"]} {k}')
    if bad:
        print('FAIL -- event page lacks its sourced field:', ', '.join(bad)); sys.exit(1)
    print(f'OK -- {n} event page(s) carry their other names / latest company data.')


if __name__ == '__main__':
    main()
