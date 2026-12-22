// Sign-up, confirm and unsubscribe endpoints (2026-12-22): rate limits, ticker checks, one-click confirm via POST,
// unsubscribe pages that work without /alerts. node --test tests/alerts_signup.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
process.env.ALERTS_LIVE = '1'; process.env.RESEND_API_KEY = 'r'; process.env.ALERTS_SECRET = 's'.repeat(40);
process.env.KV_REST_API_URL = 'https://kv.test'; process.env.KV_REST_API_TOKEN = 't';
const db = new Map(); let mails = [];
const smem = k => (db.get(k) instanceof Set ? db.get(k) : (db.set(k, new Set()), db.get(k)));
globalThis.fetch = async (url, init) => {
  const body = JSON.parse(init.body);
  if (url === 'https://kv.test') {
    const [cmd, ...a] = body; let r = null;
    if (cmd === 'SET') { db.set(a[0], a[1]); r = 'OK'; }
    else if (cmd === 'GET') r = db.get(a[0]) ?? null;
    else if (cmd === 'INCR') { r = (Number(db.get(a[0])) || 0) + 1; db.set(a[0], String(r)); }
    else if (cmd === 'EXPIRE') r = 1;
    else if (cmd === 'DEL') r = db.delete(a[0]) ? 1 : 0;
    else if (cmd === 'SADD') { smem(a[0]).add(a[1]); r = 1; }
    else if (cmd === 'SREM') r = smem(a[0]).delete(a[1]) ? 1 : 0;
    else if (cmd === 'SISMEMBER') r = smem(a[0]).has(a[1]) ? 1 : 0;
    else throw new Error('kv ' + cmd);
    return { ok: true, json: async () => ({ result: r }) };
  }
  if (url === 'https://api.resend.com/emails') { mails.push(body); return { ok: true, json: async () => ({}) }; }
  throw new Error('fetch ' + url);
};
const sub = (await import('../pdufa_site_src/api/alerts/subscribe.mjs')).default;
const conf = (await import('../pdufa_site_src/api/alerts/confirm.mjs')).default;
const unsub = (await import('../pdufa_site_src/api/alerts/unsubscribe.mjs')).default;
const { emailId, unsubToken } = await import('../pdufa_site_src/api/_alerts.mjs');
const call = async (h, req) => {
  let code = 200, out, sent;
  const res = { setHeader() {}, status(c) { code = c; return this; }, json(o) { out = o; return this; }, send(x) { sent = x; return this; }, end() { return this; } };
  await h({ headers: {}, query: {}, ...req }, res); return { code, out, sent };
};
const post = (body, ip = '1.1.1.1') => call(sub, { method: 'POST', body, headers: { 'x-forwarded-for': ip } });

test('a sign-up for some tickers, confirmed by the button, not by opening the link', async () => {
  db.clear(); mails = [];
  const a = await post({ email: 'A@Example.com', tickers: 'mlys, gild', consent: true });
  assert.equal(a.code, 200); assert.equal(mails.length, 1);
  assert.match(mails[0].text, /MLYS, GILD/);
  const token = mails[0].text.match(/token=([A-Za-z0-9_-]+)/)[1];
  const g = await call(conf, { method: 'GET', query: { token } });
  assert.match(g.sent, /Confirm my alerts/); assert.equal(smem('alerts:list:decisions').size, 0, 'GET alone never subscribes');
  const p = await call(conf, { method: 'POST', query: { token } });
  assert.match(p.sent, /subscribed to decision alerts for MLYS, GILD/);
  const rec = JSON.parse(db.get('alerts:sub:' + emailId('a@example.com')));
  assert.deepEqual(rec.tickers, ['MLYS', 'GILD']); assert.equal(rec.freq, 'decisions');
  assert.ok(smem('alerts:list:decisions').has(emailId('a@example.com')));
});

test('unreadable tickers, no consent and bad addresses are refused with a reason', async () => {
  db.clear(); mails = [];
  assert.equal((await post({ email: 'b@example.com', tickers: 'BRK-B', consent: true })).code, 400);
  assert.equal((await post({ email: 'b@example.com', consent: false })).code, 400);
  assert.equal((await post({ email: 'nope', consent: true })).code, 400);
  assert.equal(mails.length, 0);
});

test('per-IP and per-address limits; an existing subscriber can change their choice', async () => {
  db.clear(); mails = [];
  for (let i = 0; i < 5; i++) assert.equal((await post({ email: `u${i}@example.com`, consent: true }, '9.9.9.9')).code, 200);
  assert.equal((await post({ email: 'u9@example.com', consent: true }, '9.9.9.9')).code, 429, 'sixth from one IP in an hour');
  assert.equal(mails.length, 5);
  smem('alerts:list').add(emailId('old@example.com'));
  await post({ email: 'old@example.com', tickers: 'VNDA', consent: true }, '2.2.2.2');
  assert.equal(mails.length, 6, 'already on the list still gets a confirmation for the new choice');
  await post({ email: 'old@example.com', consent: true }, '3.3.3.3');
  assert.equal(mails.length, 6, 'second within 10 minutes: same answer, no mail');
});

test('unsubscribe: GET shows a button, the button and the mail app\'s one-click both delete', async () => {
  db.clear();
  const id = emailId('c@example.com'); const t = unsubToken(id);
  db.set('alerts:sub:' + id, '{}'); smem('alerts:list:decisions').add(id); smem('alerts:list').add(id);
  const g = await call(unsub, { method: 'GET', query: { id, t } });
  assert.match(g.sent, /Unsubscribe this address/); assert.ok(smem('alerts:list:decisions').has(id), 'GET changes nothing');
  const p = await call(unsub, { method: 'POST', query: { id, t }, body: {} });
  assert.match(p.sent, /You are unsubscribed/); assert.equal(db.has('alerts:sub:' + id), false);
  smem('alerts:list:decisions').add(id);
  const o = await call(unsub, { method: 'POST', query: { id, t }, body: { 'List-Unsubscribe': 'One-Click' } });
  assert.deepEqual(o.out, { ok: true }); assert.equal(smem('alerts:list:decisions').has(id), false);
  assert.equal((await call(unsub, { method: 'GET', query: { id, t: 'bad' } })).code, 400);
});
