// node --test tests/alerts_decisions_cron.test.mjs   (run by tests/test_alerts_decisions.py)
// The decision-day sender end to end, with the store and Resend faked: who gets mail, once, and retries on failure.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';

Object.assign(process.env, { KV_REST_API_URL: 'https://kv.test', KV_REST_API_TOKEN: 't', RESEND_API_KEY: 're_test',
  ALERTS_SECRET: 'x'.repeat(40), ALERTS_LIVE: '1', CRON_SECRET: 'cs' });
await import('./_armed_vnda_fixture.mjs');   // the Vanda row stays armed for these tests after its Dec 11 CRL
const { READ_LUA } = await import('../pdufa_site_src/api/_live_read.mjs');
const handler = (await import('../pdufa_site_src/api/cron/alerts-decisions.mjs')).default;

const db = new Map();
let calls = [], resendFails = 0, failStatus = 500;
const smem = k => (db.get(k) instanceof Set ? db.get(k) : (db.set(k, new Set()), db.get(k)));
globalThis.fetch = async (url, init) => {
  const body = JSON.parse(init.body);
  if (url === 'https://kv.test') {
    const [cmd, ...a] = body; let r = null;
    if (cmd === 'SET') { if (a.includes('NX') && db.has(a[0])) r = null; else { db.set(a[0], a[1]); r = 'OK'; } }
    else if (cmd === 'GET') r = db.get(a[0]) ?? null;
    else if (cmd === 'MGET') r = a.map(k => db.get(k) ?? null);
    else if (cmd === 'EVAL' && a[0] === READ_LUA) r = [db.get(a[2]) ?? null, db.get(a[3]) ?? null];
    else if (cmd === 'EVAL' && a[0].includes('SADD')) { const s = smem(a[2]); a.slice(4).forEach(x => s.add(x)); r = 1; }
    else if (cmd === 'EVAL') { r = db.get(a[2]) === a[3] ? (db.delete(a[2]), 1) : 0; }
    else if (cmd === 'SMEMBERS') r = [...smem(a[0])];
    else if (cmd === 'SADD') { const s = smem(a[0]); r = a.slice(1).filter(x => !s.has(x) && s.add(x)).length; }
    else if (cmd === 'SREM') { const s = smem(a[0]); r = a.slice(1).filter(x => s.delete(x)).length; }
    else if (cmd === 'EXPIRE') r = 1;
    else throw new Error('unexpected kv ' + cmd);
    return { ok: true, json: async () => ({ result: r }) };
  }
  if (url === 'https://api.resend.com/emails/batch') {
    calls.push({ key: init.headers['Idempotency-Key'], mails: body });
    assert.equal(init.headers['x-batch-validation'], 'permissive');
    if (resendFails > 0) { resendFails--; return { ok: false, status: failStatus }; }
    return { ok: true, status: 200, json: async () => ({ data: [] }) };
  }
  throw new Error('unexpected fetch ' + url);
};
const run = async (auth = 'Bearer cs') => {
  let code, out; const res = { setHeader() {}, status(c) { code = c; return this; }, json(o) { out = o; return this; }, end() { return this; } };
  await handler({ headers: { authorization: auth } }, res); return { code, out };
};
const id = e => crypto.createHash('sha256').update(e).digest('hex').slice(0, 24);
const NOWISH = Date.now();
// The post's times follow the clock: reconcile() withdraws a post still unconfirmed three days after its source, so
// fixed dates (Dec 11) made these tests fail from Dec 14, 21:30 UTC on, with no change to the sender.
const isoAgo = ms => new Date(NOWISH - ms).toISOString();
const vnda = { id: 'pdufa_vnda_2026-12-12', ticker: 'VNDA', kind: 'approval', status: 'posted', checks: 1, rechecked_at: isoAgo(60000),
  text: 'Vanda\'s SEC filing (8-K) says: "Vanda Pharmaceuticals Announces FDA Approval of Quimilza"', page: '/pdufa/VNDA-imsidolimab',
  source: { label: 'SEC EDGAR, 8-K accepted', url: 'https://www.sec.gov/x', published_at: isoAgo(180000), channel: 'edgar' },
  posted_at: isoAgo(150000), run_ms: NOWISH - 120000 };
const reset = () => { db.clear(); calls = []; resendFails = 0; failStatus = 500; db.set('live:state', JSON.stringify({ pub: { [vnda.id]: vnda } }));
  db.set('alerts:dsince:owner', '1'); db.set('alerts:dsince:list', '1'); };

test('only the cron may call it', async () => {
  reset(); assert.equal((await run('Bearer nope')).code, 401); assert.equal(calls.length, 0);
});

test('owner test mode: the owner alone gets it, once, even with readers on the list', async () => {
  reset(); process.env.ALERTS_OWNER_TO = 'owner@example.com';
  db.set('alerts:sub:' + id('r@example.com'), JSON.stringify({ email: 'r@example.com', freq: 'decisions' })); smem('alerts:list:decisions').add(id('r@example.com'));
  const a = await run();
  assert.equal(a.out.mode, 'owner');
  assert.equal(calls.length, 1); assert.deepEqual(calls[0].mails.map(m => m.to[0]), ['owner@example.com']);
  assert.match(calls[0].mails[0].text, /Quimilza/);
  await run(); assert.equal(calls.length, 1, 'never twice');
  delete process.env.ALERTS_OWNER_TO;
});

test('list mode: decision-day readers only, no postal address no mail, a failed send is tried again', async () => {
  reset(); delete process.env.ALERTS_POSTAL_ADDRESS;
  for (const [e, f] of [['a@example.com', 'decisions'], ['b@example.com', 'weekly'], ['c@example.com', 'decisions']]) {
    db.set('alerts:sub:' + id(e), JSON.stringify({ email: e, freq: f })); smem('alerts:list:decisions').add(id(e));
  }
  smem('alerts:list:decisions').add(id('gone@example.com'));      // record deleted
  assert.equal((await run()).out.held, 'postal_address_missing'); assert.equal(calls.length, 0);
  process.env.ALERTS_POSTAL_ADDRESS = '1 Main St, Town, ST 00000';
  failStatus = 429; resendFails = 1;                              // refused before sending: tried again
  const a = await run(); assert.equal(a.out.failed[0].status, 429); assert.equal(calls.length, 1);
  const b = await run(); assert.equal(calls.length, 2);
  assert.deepEqual(calls[1].mails.map(m => m.to[0]).sort(), ['a@example.com', 'c@example.com']);
  assert.match(calls[1].mails[0].text, /1 Main St/);
  assert.equal(calls[0].key, calls[1].key, 'same idempotency key on the retry');
  await run(); assert.equal(calls.length, 2, 'never twice');
});

test('after a timeout or server error the mark stays: never a second email', async () => {
  for (const st of [500, 0, 409, 422]) {
    reset(); process.env.ALERTS_POSTAL_ADDRESS = 'p'; failStatus = st; resendFails = 1;
    db.set('alerts:sub:' + id('a@example.com'), JSON.stringify({ email: 'a@example.com', freq: 'decisions' })); smem('alerts:list:decisions').add(id('a@example.com'));
    await run(); await run(); assert.equal(calls.length, 1, String(st));
  }
});

test('switching on never mails posts from before; a mistyped test address mails nobody', async () => {
  reset(); process.env.ALERTS_POSTAL_ADDRESS = 'p'; db.delete('alerts:dsince:list');
  db.set('alerts:sub:' + id('a@example.com'), JSON.stringify({ email: 'a@example.com', freq: 'decisions' })); smem('alerts:list:decisions').add(id('a@example.com'));
  await run(); assert.equal(calls.length, 0, 'post older than the switch-on');
  assert.ok(Number(db.get('alerts:dsince:list')) > vnda.run_ms, 'switch-on time recorded');
  db.set('alerts:dsince:list', String(Date.now() - 5000));
  db.set('live:state', JSON.stringify({ pub: { [vnda.id]: { ...vnda, run_ms: Date.now() - 1000 } } }));
  await run(); assert.equal(calls.length, 1, 'a post after it goes out');
  reset(); process.env.ALERTS_OWNER_TO = 'not-an-address';
  smem('alerts:list:decisions').add(id('a@example.com')); db.set('alerts:sub:' + id('a@example.com'), JSON.stringify({ email: 'a@example.com', freq: 'decisions' }));
  assert.equal((await run()).out.held, 'owner_address_invalid'); assert.equal(calls.length, 0);
  delete process.env.ALERTS_OWNER_TO;
});

test('a stop in live:control, a paused post or a busy run sends nothing', async () => {
  reset(); process.env.ALERTS_POSTAL_ADDRESS = 'p';
  db.set('alerts:sub:' + id('a@example.com'), JSON.stringify({ email: 'a@example.com', freq: 'decisions' })); smem('alerts:list:decisions').add(id('a@example.com'));
  db.set('live:control', JSON.stringify({ publish: false })); await run(); assert.equal(calls.length, 0);
  db.delete('live:control'); db.set('live:state', JSON.stringify({ pub: { [vnda.id]: { ...vnda, status: 'paused' } } })); await run(); assert.equal(calls.length, 0);
  db.set('live:state', JSON.stringify({ pub: { [vnda.id]: vnda } })); db.set('alerts:dlock', 'other');
  assert.equal((await run()).out.busy, true); assert.equal(calls.length, 0);
  assert.equal(db.get('alerts:dlock'), 'other', 'another run\'s lock is left alone');
});

test('switched off: no store read and no mail', () => {
  const code = `globalThis.fetch=async()=>{throw new Error('fetch')};process.env.CRON_SECRET='cs';
    const h=(await import(${JSON.stringify(new URL('../pdufa_site_src/api/cron/alerts-decisions.mjs', import.meta.url).href)})).default;
    let o;await h({headers:{authorization:'Bearer cs'}},{setHeader(){},status(){return this},json(x){o=x;return this}});console.log(JSON.stringify(o));`;
  const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^(ALERTS_|RESEND|KV_|UPSTASH)/.test(k)));
  for (const extra of [{}, { KV_REST_API_URL: 'https://kv.test', KV_REST_API_TOKEN: 't', RESEND_API_KEY: 'r', ALERTS_SECRET: 'x'.repeat(40) }]) {
    const r = spawnSync(process.execPath, ['--input-type=module', '-e', code], { env: { ...env, ...extra }, encoding: 'utf8' });
    assert.equal(r.status, 0, r.stderr); assert.deepEqual(JSON.parse(r.stdout), { ok: true, off: true });
  }
});

test('single-event alerts: a reader who picked tickers gets only their decisions (2026-12-22)', async () => {
  reset(); process.env.ALERTS_POSTAL_ADDRESS = 'p';
  for (const [e, t] of [['all@example.com', undefined], ['vnda@example.com', ['VNDA']], ['mlys@example.com', ['MLYS', 'GILD']], ['empty@example.com', []]]) {
    db.set('alerts:sub:' + id(e), JSON.stringify({ email: e, freq: 'decisions', ...(t ? { tickers: t } : {}) })); smem('alerts:list:decisions').add(id(e));
  }
  await run();
  assert.equal(calls.length, 1);
  assert.deepEqual(calls[0].mails.map(m => m.to[0]).sort(), ['all@example.com', 'empty@example.com', 'vnda@example.com']);
});

test('parseTickers and wantsTicker', async () => {
  const { parseTickers, wantsTicker, MAX_TICKERS } = await import('../pdufa_site_src/api/_alerts.mjs');
  assert.deepEqual(parseTickers(' mlys, $gild;MLYS  brk.b '), { tickers: ['MLYS', 'GILD', 'BRK.B'], bad: null });
  assert.deepEqual(parseTickers('mlys/gild'), { tickers: ['MLYS', 'GILD'], bad: null });
  assert.deepEqual(parseTickers('$MLYS.'), { tickers: ['MLYS'], bad: null });
  assert.equal(parseTickers('BRK-B').bad, 'BRK-B', 'an unreadable token is reported, never read as every decision');
  assert.equal(parseTickers('MLYS Madrigal', new Set(['MLYS'])).bad, 'MADRIGAL', 'an untracked ticker is reported');
  assert.deepEqual(parseTickers(undefined), { tickers: [], bad: null });
  assert.equal(parseTickers(Array.from({ length: MAX_TICKERS + 1 }, (_, i) => 'T' + i)).bad, 'too_many');
  assert.equal(wantsTicker([], 'VNDA'), true);
  assert.equal(wantsTicker(undefined, 'VNDA'), true);
  assert.equal(wantsTicker(['IRD'], 'IRD/VTRS'), true);
  assert.equal(wantsTicker(['MLYS'], 'VNDA'), false);
});
