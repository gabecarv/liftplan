import { DurableObject } from 'cloudflare:workers';

/** One calendar. Holds the latest copy of the schedule and nothing else. */
export class Feed extends DurableObject {
  async put(ics) { await this.ctx.storage.put('cal', { ics, at: Date.now() }); }
  async get() { return (await this.ctx.storage.get('cal')) || null; }
  async clear() { await this.ctx.storage.deleteAll(); }
}
const hex = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('liftplan-feed:' + s)))].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 40);

export default {
  async fetch(req, env) {
    const url = new URL(req.url), cors = { 'Access-Control-Allow-Origin': env.APP, 'Access-Control-Allow-Headers': 'content-type', 'Access-Control-Max-Age': '86400', Vary: 'Origin' };
    const out = (o, status = 200) => Response.json(o, { status, headers: cors });
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method === 'GET' || req.method === 'HEAD') {
      if (url.pathname === '/') return new Response('LiftPlan calendars are running.');
      const m = url.pathname.match(/^\/([0-9a-f]{40})\.ics$/), c = m && await env.FEED.get(env.FEED.idFromName(m[1])).get();
      if (!c) return new Response('Not found', { status: 404 });
      return new Response(req.method === 'HEAD' ? null : c.ics, { headers: { 'Content-Type': 'text/calendar; charset=utf-8', 'Cache-Control': 'private, no-cache', 'Last-Modified': new Date(c.at).toUTCString(), 'X-Robots-Tag': 'noindex' } });
    }
    if (req.method !== 'POST' || req.headers.get('Origin') !== env.APP) return out({ error: 'not allowed' }, 403);
    let b; try { const s = await req.text(); if (s.length > 300000) throw 0; b = JSON.parse(s); } catch { return out({ error: 'bad request' }, 400); }
    if (!/^[0-9a-f-]{36}$/.test(b?.id || '')) return out({ error: 'bad id' }, 400);
    // The phone keeps the id. The link is a one-way hash of it, so someone with the link can read but never change the calendar.
    const feed = await hex(b.id), cal = env.FEED.get(env.FEED.idFromName(feed));
    if (url.pathname === '/off') { await cal.clear(); return out({ ok: true }); }
    if (url.pathname === '/save') {
      if (typeof b.ics !== 'string' || !b.ics.startsWith('BEGIN:VCALENDAR\r\n') || !b.ics.endsWith('END:VCALENDAR\r\n')) return out({ error: 'bad calendar' }, 400);
      await cal.put(b.ics); return out({ feed });
    }
    return out({ error: 'not found' }, 404);
  }
};
