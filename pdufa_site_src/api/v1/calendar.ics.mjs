import { DATA, DATA_BUILT_AT, resolveTier, meter, TIERS, fail, head } from './_lib.mjs';
import crypto from 'node:crypto';
import { proRows, proEvent, stamp } from './_ics_pro.mjs';
import SEQ from './_ics_pro_seq.mjs';
export default async (req,res)=>{
  const rid='req_'+crypto.randomUUID().slice(0,18);
  const {tier,key}=await resolveTier(req);
  if(tier===null) return fail(res,401,'invalid_key','Unknown API key.',{request_id:rid});
  if(!TIERS[tier].depth) return fail(res,403,'tier_forbidden',
    'Subscribable .ics calendar feeds are a Pro feature.',
    {request_id:rid,_upgrade:'https://www.pdufa.bio/pricing?ref=api_ics'});
  const m=await meter(req,tier,key,1); head(res,{rid,tier,m,cost:1});
  const q=req.query||{};
  let rows=proRows(DATA);
  if(q.ticker){const s=String(q.ticker).toLowerCase().split(',').map(x=>x.trim());rows=rows.filter(e=>s.includes(String(e.t).toLowerCase()));}
  if(q.type) rows=rows.filter(e=>String(e.type).toLowerCase()===String(q.type).toLowerCase());
  const L=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//pdufa.bio//catalyst calendar//EN','CALSCALE:GREGORIAN','X-WR-CALNAME:pdufa.bio catalysts'];
  // 2027-01-02 (OMW): events from _ics_pro.mjs (a decided row dated only by its announcement sits on the FDA's own
  // action day where an FDA record gives one). SEQUENCE and LAST-MODIFIED come from the state build_pro_ics_seq.mjs
  // stores with the dataset, so they rise only when an event's content changes and are the same on every request.
  // DTSTAMP is LAST-MODIFIED: this feed has no METHOD, and RFC 5545 3.8.7.2 then makes DTSTAMP the time the
  // event's information was last revised (it was the request time).
  for(const e of rows){
    const ev=proEvent(e), st=stamp(ev,SEQ.events,DATA_BUILT_AT,e.ua);
    L.push('BEGIN:VEVENT',`UID:${ev.uid}`,`DTSTAMP:${st.lm}`,`SEQUENCE:${st.seq}`,`LAST-MODIFIED:${st.lm}`,
      ...ev.lines,'END:VEVENT');
  }
  L.push('END:VCALENDAR');
  res.setHeader('Content-Type','text/calendar; charset=utf-8');
  res.status(200).send(L.join('\r\n'));
};
