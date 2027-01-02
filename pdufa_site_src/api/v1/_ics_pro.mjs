/* _ics_pro.mjs -- the events of the keyed Pro feed /api/v1/calendar.ics, shared by the function and by
   build_pro_ics_seq.mjs (which stores each event's content hash, SEQUENCE and LAST-MODIFIED in _ics_pro_seq.mjs).

   2027-01-02 (OMW): a decided PDUFA row whose sponsor stated no goal date (_d.goal_unsourced) is dated by its
   announcement day, so the feed put NVS Khondaya on Dec 15, 2026 though the FDA approved it on Dec 14. As in
   /calendar.ics and /calendar/pdufa.ics (build_calendar_feed.row_event, build_pdufa_ics.decision_day), such a row
   moves to the FDA's own action day where an FDA letter or record gives one (_d.fda_action_date, and
   _d.decision_date_unsourced not set), with that day and its FDA record in the notes; one known only from the announcement
   (decision_date_unsourced) stays on that day and its title says "FDA decision announced". A sourced goal date is
   not moved. The UID is the row id, never the date, so a moved entry updates in place.

   SEQUENCE rises by one only when an event's own content (DTSTART, DTEND, SUMMARY, DESCRIPTION, LOCATION, STATUS,
   URL) changes; see stamp() and build_pro_ics_seq.mjs. This module changes nothing about keys, tiers, metering or
   which rows a key can see. */
import crypto from 'node:crypto';

export const esc = s => String(s || '').replace(/[\\;,]/g, m => '\\' + m).replace(/\n/g, '\\n');
const ISO = /^\d{4}-\d{2}-\d{2}$/;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const human = d => `${MON[+d.slice(5, 7) - 1]} ${+d.slice(8, 10)}, ${d.slice(0, 4)}`;
const CONTENT = new Set(['DTSTART', 'DTEND', 'SUMMARY', 'DESCRIPTION', 'LOCATION', 'STATUS', 'URL']);

/* The rows the feed can carry (before a key's ticker/type filters). */
export const proRows = data => data.filter(e => e.dp === 'day' && e.d);

/* {day, note, announced} for a row: the day its entry sits on. */
export function proDay(e) {
  const dd = e._d || {};
  const d = String(e.d).slice(0, 10);
  if (e.type === 'PDUFA' && e.dp === 'day' && String(e.st || '').toLowerCase() === 'decided' && dd.goal_unsourced) {
    const ann = String(dd.announcement_date || e.dcd || '').slice(0, 10);
    const fad = String(dd.fda_action_date || '').slice(0, 10);
    if (ISO.test(ann) && d === ann) {
      if (dd.decision_date_unsourced)
        return { day: d, announced: true,
          note: `Announced on ${human(ann)}; the FDA's action day is not in a public FDA record.` };
      // the notes name the FDA's day and its record only: a row's date is not always the announcement's own day
      // (UCB's Kygevvi row sits on the first trading day after UCB's 4 PM ET release)
      if (ISO.test(fad) && fad !== d) {
        const fsrc = /^https:\/\//.test(String(dd.fda_action_source_url || '')) ? dd.fda_action_source_url : '';
        return { day: fad, announced: false,
          note: `The FDA acted on ${human(fad)}.` + (fsrc ? ` Source for the FDA's action day: ${fsrc}` : '') };
      }
    }
  }
  return { day: d, announced: false, note: '' };
}

const propName = l => (String(l).match(/^([A-Za-z0-9-]+)/) || ['', ''])[1].toUpperCase();

/* SHA-1 of the content lines, in the order written (the same rule as ics_seq.content_hash). */
export const contentHash = lines =>
  crypto.createHash('sha1').update(lines.filter(l => CONTENT.has(propName(l))).join('\n')).digest('hex');

/* {uid, lines, hash}: the event's UID and its content lines (no DTSTAMP, SEQUENCE or LAST-MODIFIED). */
export function proEvent(e) {
  const { day, note, announced } = proDay(e);
  const summary = String(e.st || '').toLowerCase() === 'withdrawn'
    ? e.t + ' — ' + e.type + ' WITHDRAWN ' + ((e._d && e._d.withdrawn_date) || '') + ' (no FDA decision): ' + e.name
    : announced ? `${e.t} FDA decision announced (${e.oc}): ${e.name}`
    : e.t + ' — ' + e.type + ': ' + e.name;
  const lines = [`DTSTART;VALUE=DATE:${day.replace(/-/g, '')}`, `SUMMARY:${esc(summary)}`,
    `DESCRIPTION:${esc((e.ta || '') + ' · ' + (note ? note + ' · ' : '') + 'pdufa.bio — facts, not investment advice.')}`,
    `URL:${String(e.url).startsWith('http') ? e.url : 'https://www.pdufa.bio' + e.url}`];
  return { uid: `${e.id}@pdufa.bio`, lines, hash: contentHash(lines) };
}

/* A UTC timestamp as iCalendar's YYYYMMDDTHHMMSSZ, or '' when it does not parse. */
export function icsStamp(v) {
  if (!v) return '';
  if (/^\d{8}T\d{6}Z$/.test(String(v))) return String(v);
  const t = Date.parse(String(v));
  return Number.isNaN(t) ? '' : new Date(t).toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
}

/* {seq, lm} for an event from the stored state ({uid: [hash16, seq, lastModified]}).
   Stored hash matches: the stored values. Differs (the data changed since the state was built, e.g. a data fix merged
   before the next daily rebuild): one above the stored SEQUENCE, LAST-MODIFIED the data build time (never earlier
   than the stored one). Not stored: SEQUENCE 0, LAST-MODIFIED the row's last change or the data build time.
   Deterministic for a given dataset and state, so every request serves the same values. */
export function stamp(ev, state, dataBuiltAt, rowUa) {
  const s = (state || {})[ev.uid];
  const built = icsStamp(dataBuiltAt);
  if (s && s[0] === ev.hash.slice(0, 16)) return { seq: s[1], lm: s[2] };
  if (s) return { seq: s[1] + 1, lm: [built, s[2]].filter(Boolean).sort().pop() };
  return { seq: 0, lm: icsStamp(rowUa) || built || '20260101T000000Z' };
}
