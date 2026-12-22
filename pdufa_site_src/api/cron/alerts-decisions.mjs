// DRAFT (not live): the decision-day email (vercel.json cron, every minute).
//
// Off, and touching neither the store nor Resend, unless one of these is set in Vercel by the owner:
//   ALERTS_LIVE=1        mail every confirmed reader who chose decision-day alerts (alerts:list:decisions)
//   ALERTS_OWNER_TO      mail this one address only, and nobody else even when ALERTS_LIVE=1: the owner's own test
// and RESEND_API_KEY, ALERTS_SECRET (32+ characters) and the store are set. Mail to readers also needs
// ALERTS_POSTAL_ADDRESS (CAN-SPAM); without it nothing goes to readers.
//
// Which posts go out: _alerts_decisions.mjs postsToSend (re-read or confirmed posts of the news watch, last 6 hours and
// none from before the mode was first switched on, none while the owner has stopped, hidden or withdrawn them).
// Each reader gets each post at most once: alerts:done:<post> holds who it went to, marked before the send. The mark is
// taken back only when Resend plainly refused the whole request (nothing sent), so the next minute tries again; after
// a timeout, a server error or anything unclear it stays, because a second email is worse than a missed one.
// Only Vercel's cron may call this ("Authorization: Bearer CRON_SECRET").
import { SITE, senderReady, LIVE, normEmail, validEmail, emailId, unsubUrl, sendBatch, wantsTicker, kv } from '../_alerts.mjs';
import { READ_LUA } from '../_live_read.mjs';
import { readState, readControl } from '../_live_check.mjs';
import { postsToSend, composeDecision } from '../_alerts_decisions.mjs';
import ARMED from '../_watch_armed.mjs';

const DONE_TTL = String(7 * 86400);
const BUDGET_MS = 25000;                                      // last batch starts by 25 s; each takes at most 12 s
const RETRY = new Set([401, 403, 429]);                       // refused before anything was sent
const MARK = "redis.call('SADD', KEYS[1], unpack(ARGV, 2)); return redis.call('EXPIRE', KEYS[1], ARGV[1])";
const UNLOCK = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0";

export default async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const secret = (process.env.CRON_SECRET || '').trim();
  if (!secret || req.headers.authorization !== `Bearer ${secret}`) return res.status(401).json({ error: 'unauthorized' });
  const ownerRaw = normEmail(process.env.ALERTS_OWNER_TO || '');
  const owner = validEmail(ownerRaw) ? ownerRaw : '';
  // A mistyped test address never falls through to the whole list.
  if (ownerRaw && !owner) { console.error('alerts_decisions_held: ALERTS_OWNER_TO is not a valid address'); return res.status(200).json({ ok: true, held: 'owner_address_invalid' }); }
  if (!senderReady(owner)) return res.status(200).json({ ok: true, off: true });
  const postal = (process.env.ALERTS_POSTAL_ADDRESS || '').trim();
  if (!owner && !postal) { console.error('alerts_decisions_held: ALERTS_POSTAL_ADDRESS is not set'); return res.status(200).json({ ok: true, held: 'postal_address_missing' }); }

  const started = Date.now(), token = String(started);
  try { if (await kv('SET', 'alerts:dlock', token, 'NX', 'EX', '55') !== 'OK') return res.status(200).json({ ok: true, busy: true }); }
  catch { return res.status(503).json({ error: 'store_unavailable' }); }
  const sent = [], failed = [];
  try {
    const [v, c] = await kv('EVAL', READ_LUA, '2', 'live:state', 'live:control');
    const state = readState(v);
    if (!state) return res.status(200).json({ ok: true, held: 'live_state_damaged' });
    // When this mode was first switched on: posts from before it are never mailed.
    const sinceKey = 'alerts:dsince:' + (owner ? 'owner' : 'list');
    await kv('SET', sinceKey, String(started), 'NX');
    const sv = Number(await kv('GET', sinceKey)), since = Number.isFinite(sv) && sv > 0 ? sv : started;
    const posts = postsToSend(state, readControl(c), ARMED, started, since);
    if (!posts.length) return res.status(200).json({ ok: true, posts: 0 });

    // Readers: the owner alone, or the decision-day list. An id whose record is gone or no longer asks for
    // decision-day mail is skipped.
    let readers;
    if (owner) readers = [{ id: emailId(owner), email: owner }];
    else {
      const ids = (await kv('SMEMBERS', 'alerts:list:decisions') || []).filter(x => /^[0-9a-f]{24}$/.test(x));
      readers = [];
      for (let i = 0; i < ids.length; i += 100) {
        const chunk = ids.slice(i, i + 100);
        const recs = await kv('MGET', ...chunk.map(x => 'alerts:sub:' + x));
        chunk.forEach((id, j) => {
          try { const r = JSON.parse(recs[j]); if (r && r.freq === 'decisions' && validEmail(r.email) && emailId(r.email) === id) readers.push({ id, email: r.email, tickers: Array.isArray(r.tickers) ? r.tickers : [] }); } catch {}
        });
      }
    }

    let batches = 0;
    for (const p of posts) {
      if (Date.now() - started > BUDGET_MS) break;
      const doneKey = `alerts:done:${p.id}:${p.run_ms}`;
      const done = new Set(await kv('SMEMBERS', doneKey) || []);
      // a reader who asked for some tickers only gets their posts (2026-12-22, single-event alerts)
      const todo = readers.filter(r => !done.has(r.id) && wantsTicker(r.tickers, p.ticker)).sort((a, b) => a.id < b.id ? -1 : 1);
      let stop = false;
      for (let i = 0; i < todo.length; i += 100) {
        if (Date.now() - started > BUDGET_MS) { stop = true; break; }
        const chunk = todo.slice(i, i + 100);
        let mails;
        try {
          mails = chunk.map(r => ({ to: r.email, ...composeDecision(p, { site: SITE, unsubUrl: unsubUrl(r.id),
            postal: postal || 'Sent by pdufa.bio to its owner as a test.' }) }));
        } catch (e) { console.error('alerts_decisions_compose', p.id, e.message); failed.push(p.id); break; }   // this post only; later posts still go
        const ids = chunk.map(r => r.id);
        if (batches++) await new Promise(r => setTimeout(r, 600));          // Resend: 2 requests a second
        await kv('EVAL', MARK, '1', doneKey, DONE_TTL, ...ids);
        const status = await sendBatch(mails, `dec-${p.id}-${p.run_ms}-${emailId(ids.join(','))}`);
        if (status >= 200 && status < 300) { sent.push({ id: p.id, n: chunk.length }); continue; }
        console.error('alerts_decisions_send', p.id, status);
        failed.push({ id: p.id, status });
        if (RETRY.has(status)) await kv('SREM', doneKey, ...ids).catch(() => {});
        stop = true; break;
      }
      if (stop) break;
    }
    return res.status(200).json({ ok: true, mode: owner ? 'owner' : (LIVE ? 'list' : 'off'), sent, failed });
  } catch (e) {
    console.error('alerts_decisions_error', e.message);
    return res.status(503).json({ error: 'store_unavailable', sent });
  } finally {
    await kv('EVAL', UNLOCK, '1', 'alerts:dlock', token).catch(() => {});
  }
};
