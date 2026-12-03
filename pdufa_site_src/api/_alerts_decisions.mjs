// DRAFT (not live): the decision-day email, built from a post of the every-minute news watch.
//
// Pure helpers (no store, no network), so tests/alerts_decisions.test.mjs can check them. The cron that sends is
// api/cron/alerts-decisions.mjs.
//
// What goes out, and when:
//  - Only a post the watch made from a primary source (an SEC filing or the sponsor's own news feed) and then read
//    again: status "confirmed" (the full review agreed), or status "posted" after the right-after re-read of the
//    source succeeded (rechecked_at set). A paused or retracted post never goes out, nor one live:control withdraws
//    or hides, nor any post while the owner has stopped posting.
//  - Only a post made in the last 6 hours, so switching alerts on never mails old decisions.
//  - The email repeats the post: the source's own headline, quoted and attributed, the source and its link, the
//    times in Eastern (RULE 1), and the drug's page. Facts only. No outlook, no opinion, no advice.
import { etLabel, isRetracted, reconcile } from './_live_check.mjs';

export const MAX_AGE_MS = 6 * 3600000;

// The weekly digest's facts-only guard (alerts/render_digest.py), applied to the words this file writes. The quoted
// headline is the sponsor's own words and is not ours to change.
export const BANNED = /\b(probabilit|odds|likely|expect|predict|forecast|buy|sell|target price|run-?up|upside|downside)/i;

const plain = x => !!x && typeof x === 'object' && !Array.isArray(x);

/** The posts that may be mailed now, oldest first. control: readControl(live:control); armed: _watch_armed.mjs;
 *  since: when mail of this kind was first switched on (ms), so switching it on never mails earlier posts. */
export function postsToSend(state, control, armed, nowMs, since = nowMs) {
  if (!plain(state) || !plain(state.pub)) return [];
  if (!plain(control) || control.bad || control.hide === true || control.publish === false) return [];
  if (!armed || armed.publish !== true) return [];
  const rk = plain(control.retract) ? Object.keys(control.retract) : [];
  const ids = new Set([...(armed.rows || []).map(r => r.id), ...Object.keys(state.pub)]);
  if (rk.some(k => !ids.has(k))) return [];          // a retract that names nothing: /api/v1/live hides every post, so do we
  // The reviewed build's withdrawals and outcomes (as the watch applies them) count at once, before its next write.
  const pub = reconcile(state.pub, { ...armed, retract: { ...(plain(armed.retract) ? armed.retract : {}), ...(plain(control.retract) ? control.retract : {}) } }, nowMs);
  return Object.entries(pub)
    .filter(([id, p]) => plain(p) && p.id === id && !isRetracted(control.retract, id) && !isRetracted(armed.retract, id))
    .filter(([, p]) => p.status === 'confirmed' || (p.status === 'posted' && (Number(p.checks) || 0) >= 1 && !!p.rechecked_at))
    .filter(([, p]) => p.kind === 'approval' || p.kind === 'crl')
    .filter(([, p]) => { const t = Number(p.run_ms); return Number.isFinite(t) && t <= nowMs && t >= since && nowMs - t <= MAX_AGE_MS; })
    .filter(([, p]) => plain(p.source) && /^https:\/\//i.test(String(p.source.url || '')) && typeof p.text === 'string' && p.text.trim())
    .sort((a, b) => Number(a[1].run_ms) - Number(b[1].run_ms))
    .map(([, p]) => p);
}

const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const when = iso => { const t = Date.parse(iso); return Number.isFinite(t) ? etLabel(t) : ''; };

/** {subject, text, html, headers} for one post and one reader. Throws when the postal address is missing or when the
 *  words this file adds fail the facts-only guard. */
export function composeDecision(p, { site, unsubUrl, postal }) {
  if (!postal || !String(postal).trim()) throw new Error('postal_address_missing');
  const what = p.kind === 'approval' ? 'an FDA approval' : 'an FDA complete response letter';
  const subject = `${p.ticker}: company reports ${what}`;
  const page = /^\/[A-Za-z0-9/_.-]*$/.test(String(p.page || '')) ? site + p.page : site + '/live';
  const src = p.source;
  const lines = [
    ['Source', `${src.label || 'primary source'}: ${src.url}`],
    ['Source time', when(src.published_at)],
    ['Posted on pdufa.bio', when(p.posted_at)],
    ...(p.rechecked_at ? [['Source read again', when(p.rechecked_at)]] : []),
    ...(p.status === 'confirmed' ? [['Status', 'confirmed by the full review']] : [['Status', 'read from the source and read again; the full review follows']]),
  ].filter(([, v]) => v);
  const intro = `pdufa.bio decision alert for ${p.ticker}.`;
  const foot1 = 'Facts only, not investment advice. If the full review changes this post, the page shows it.';
  const foot2 = 'You get this email because you asked pdufa.bio for decision-day alerts.';
  const ours = [subject, intro, foot1, foot2, ...lines.map(([k]) => k), lines.find(([k]) => k === 'Status')[1]].join('\n')
    .replace('not investment advice', '');
  if (BANNED.test(ours)) throw new Error('facts_only_check_failed');

  const text = [intro, '', p.text, '', ...lines.map(([k, v]) => `${k}: ${v}`), `Page: ${page}`, '', foot1, foot2,
    `Unsubscribe: ${unsubUrl}`, String(postal).trim()].join('\n');
  const html = `<div style="font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-size:15px;line-height:1.5;color:#111;max-width:560px">
<p style="margin:0 0 12px"><strong>${esc(intro)}</strong></p>
<p style="margin:0 0 12px">${esc(p.text)}</p>
<table style="border-collapse:collapse;font-size:14px;margin:0 0 12px">${lines.map(([k, v]) =>
    `<tr><td style="padding:2px 12px 2px 0;color:#555;vertical-align:top">${esc(k)}</td><td style="padding:2px 0">${k === 'Source'
      ? `${esc(src.label || 'primary source')}: <a href="${esc(src.url)}">${esc(src.url)}</a>` : esc(v)}</td></tr>`).join('')}</table>
<p style="margin:0 0 16px"><a href="${esc(page)}">Open the page on pdufa.bio</a></p>
<p style="margin:0;font-size:12px;color:#666">${esc(foot1)} ${esc(foot2)} <a href="${esc(unsubUrl)}">Unsubscribe</a>.<br>${esc(String(postal).trim())}</p>
</div>`;
  const headers = { 'List-Unsubscribe': `<${unsubUrl}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' };
  return { subject, text, html, headers };
}
