// node --test tests/alerts_decisions.test.mjs   (run by tests/test_alerts_decisions.py)
// The decision-day email: only re-read or confirmed posts of the news watch, once per reader, facts only, and nothing
// at all unless the owner switched it on in Vercel.
import test from 'node:test';
import assert from 'node:assert/strict';
import { check } from '../pdufa_site_src/api/_live_check.mjs';
import REAL from '../pdufa_site_src/api/_watch_armed.mjs';
import './_armed_vnda_fixture.mjs';   // the Vanda row stays armed for these tests after its Dec 11 CRL
import { postsToSend, composeDecision, BANNED, MAX_AGE_MS } from '../pdufa_site_src/api/_alerts_decisions.mjs';

const NOW = Date.parse('2026-12-11T21:40:00Z');           // Fri Dec 11, 2026, 4:40 PM ET
const post = (o = {}) => ({ id: 'pdufa_vnda_2026-12-12', ticker: 'VNDA', kind: 'approval',
  text: 'Vanda\'s SEC filing (8-K) says: "Vanda Pharmaceuticals Announces FDA Approval of Quimilza"',
  source: { label: 'SEC EDGAR, 8-K accepted', url: 'https://www.sec.gov/Archives/edgar/data/1347178/x.htm', published_at: '2026-12-11T16:30:00-05:00', channel: 'edgar' },
  posted_at: '2026-12-11T16:31:00-05:00', run_ms: NOW - 9 * 60000, page: '/pdufa/VNDA-imsidolimab', status: 'posted',
  checks: 1, rechecked_at: '2026-12-11T16:32:00-05:00', ...o });
const st = (...ps) => ({ pub: Object.fromEntries(ps.map(p => [p.id, p])) });
const ARMED = { publish: true, rows: REAL.rows };

test('a re-read or confirmed post goes out; a fresh, paused, retracted or old one does not', () => {
  assert.equal(postsToSend(st(post()), {}, ARMED, NOW, 0).length, 1);
  assert.equal(postsToSend(st(post({ status: 'confirmed', checks: 0, rechecked_at: undefined })), {}, ARMED, NOW, 0).length, 1);
  assert.equal(postsToSend(st(post({ checks: 0, rechecked_at: undefined })), {}, ARMED, NOW).length, 0, 'not yet read again');
  assert.equal(postsToSend(st(post({ checks: 1, rechecked_at: undefined })), {}, ARMED, NOW).length, 0, 'SEC re-read skipped, never read');
  for (const s of ['paused', 'retracted', 'held', undefined])
    assert.equal(postsToSend(st(post({ status: s })), {}, ARMED, NOW).length, 0, String(s));
  assert.equal(postsToSend(st(post({ run_ms: NOW - MAX_AGE_MS - 1 })), {}, ARMED, NOW).length, 0, 'older than 6 hours');
  assert.equal(postsToSend(st(post({ run_ms: NOW + 60000 })), {}, ARMED, NOW).length, 0, 'from the future');
  assert.equal(postsToSend(st(post({ kind: 'other' })), {}, ARMED, NOW).length, 0);
  assert.equal(postsToSend(st(post()), {}, ARMED, NOW, NOW - 60000).length, 0, 'before the switch-on');
  assert.equal(postsToSend(st(post()), {}, { ...ARMED, retract: { 'pdufa_vnda_2026-12-12': 'x' } }, NOW).length, 0, 'withdrawn in the build');
  assert.equal(postsToSend(st(post()), {}, { ...ARMED, publish: undefined }, NOW).length, 0, 'publish must be true');
  assert.equal(postsToSend(st(post({ source: { url: 'http://x' } })), {}, ARMED, NOW).length, 0);
  assert.equal(postsToSend({ pub: { 'pdufa_vnda_2026-12-12': post({ id: 'other' }) } }, {}, ARMED, NOW).length, 0, 'key and id must agree');
});

test('the owner\'s stop, hide or retraction stops the email too', () => {
  const s = st(post());
  for (const c of [{ publish: false }, { hide: true }, { bad: true }, { retract: { 'pdufa_vnda_2026-12-12': 'x' } }, { retract: { typo: 'x' } }, null])
    assert.equal(postsToSend(s, c, ARMED, NOW).length, 0, JSON.stringify(c));
  assert.equal(postsToSend(s, {}, { ...ARMED, publish: false }, NOW).length, 0);
  assert.equal(postsToSend(s, { publish: true, retract: { 'pdufa_cort_2026-12-17': 'x' } }, ARMED, NOW, 0).length, 1, 'another post retracted');
  assert.equal(postsToSend(null, {}, ARMED, NOW).length, 0);
});

test('the email repeats the post, facts only, with unsubscribe and postal address', () => {
  const m = composeDecision(post(), { site: 'https://www.pdufa.bio', unsubUrl: 'https://www.pdufa.bio/api/alerts/unsubscribe?id=a&t=b', postal: '1 Main St' });
  assert.equal(m.subject, 'VNDA: company reports an FDA approval');
  assert.match(m.text, /Announces FDA Approval of Quimilza/);
  assert.match(m.text, /https:\/\/www\.sec\.gov\/Archives/);
  assert.match(m.text, /Dec 11, 2026, 4:30 PM ET/);           // Eastern (RULE 1)
  assert.match(m.text, /https:\/\/www\.pdufa\.bio\/pdufa\/VNDA-imsidolimab/);
  assert.match(m.text, /not investment advice/);
  assert.match(m.text, /1 Main St$/);
  assert.equal(m.headers['List-Unsubscribe-Post'], 'List-Unsubscribe=One-Click');
  assert.match(m.html, /Unsubscribe<\/a>/);
  const crl = composeDecision(post({ kind: 'crl', status: 'confirmed' }), { site: 'https://www.pdufa.bio', unsubUrl: 'u', postal: 'p' });
  assert.equal(crl.subject, 'VNDA: company reports an FDA complete response letter');
  assert.throws(() => composeDecision(post(), { site: 's', unsubUrl: 'u', postal: '' }), /postal_address_missing/);
  const evil = composeDecision(post({ text: '<script>x</script>', page: 'javascript:alert(1)' }), { site: 'https://www.pdufa.bio', unsubUrl: 'u', postal: 'p' });
  assert.ok(!evil.html.includes('<script>'));
  assert.match(evil.text, /Page: https:\/\/www\.pdufa\.bio\/live/);
  assert.ok(!BANNED.test('company reports an FDA approval'));
});

test('Dec 12: a Vanda filing naming Quimilza or imsidolimab posts, and the post would be mailed', () => {
  const vnda = REAL.rows.find(r => r.t === 'VNDA');
  assert.equal(vnda.d, '2026-12-12');
  assert.ok(vnda.terms.includes('Quimilza') && vnda.terms.includes('imsidolimab'));
  for (const title of ['Vanda Pharmaceuticals Announces FDA Approval of Quimilza (imsidolimab) for Generalized Pustular Psoriasis',
                       'Vanda Pharmaceuticals Announces FDA Approval of Quimilza for the Treatment of GPP Flares',
                       'Vanda Pharmaceuticals Receives Complete Response Letter for Imsidolimab in Generalized Pustular Psoriasis']) {
    const c = check({ channel: 'edgar', cik: vnda.cik, title, exDay: '2026-12-11', atMs: NOW - 3 * 60000, url: 'https://www.sec.gov/x' },
                    { ...REAL, status: {}, retract: {} }, {}, NOW);
    assert.ok(c.ok, title + ': ' + c.why);
    assert.equal(c.row.id, 'pdufa_vnda_2026-12-12');
  }
});
