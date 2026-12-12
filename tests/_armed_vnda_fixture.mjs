// Frozen fixture (2026-12-11): the Vanda imsidolimab (Quimilza) row as it was armed before its decision.
// Vanda announced a complete response letter on Dec 11, 2026, so build_watch_armed.py no longer arms the row and
// tests written around the Dec 12 goal date (real-world wordings of a Vanda release or 8-K) lost their subject.
// Importing this module puts the row back into the armed list, with its pre-decision status, for the test run
// only. It changes no site file.
import REAL from '../pdufa_site_src/api/_watch_armed.mjs';

export const VNDA_ROW = {
  aliases: [], avoid: [], cik: 1347178, cls: [], company: 'Vanda Pharmaceuticals Inc.', d: '2026-12-12',
  feeds: ['https://vandapharmaceuticalsinc.gcs-web.com/rss/news-releases.xml'], forms: [],
  id: 'pdufa_vnda_2026-12-12', ind: ['Generalized', 'GPP', 'psoriasis', 'pustular'], name: 'Imsidolimab',
  need: ['pustular psoriasis', 'GPP'], paren: [], partners: [], phrases: ['generalized pustular psoriasis', 'GPP'],
  shared: [], siblings: [], t: 'VNDA', terms: ['imsidolimab', 'Quimilza'], tok: ['flares', 'flare'],
  url: '/pdufa/VNDA-imsidolimab',
};

if (!REAL.rows.some(r => r.id === VNDA_ROW.id)) REAL.rows.push({ ...VNDA_ROW });
REAL.status = REAL.status || {};
REAL.status[VNDA_ROW.id] = { dcd: '', oc: '', st: 'Upcoming', url: VNDA_ROW.url };

export default REAL;
