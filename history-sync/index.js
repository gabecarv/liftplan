import { DurableObject } from 'cloudflare:workers';

const MAX_BLOB = 1_500_000, MAX_BODY = 4_000_000, MAX_TOTAL = 60_000_000, PAGE = 1_500_000, MAX_ITEMS = 500;

/**
 * One person's synced copy: a table of locked records. Devices lock and unlock them with a key that never comes here,
 * so this only sees scrambled names, scrambled contents, sizes and times.
 */
export class Vault extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.sql = ctx.storage.sql;
  }
  /** Tables are made only for a real vault, so a mistyped code leaves nothing behind. */
  open() { return this.sql.exec("SELECT name FROM sqlite_master WHERE type='table' AND name='rec'").toArray().length > 0; }
  create() {
    if (this.open()) return { ok: true };
    this.ctx.storage.transactionSync(() => {
      this.sql.exec('CREATE TABLE rec (k TEXT PRIMARY KEY, seq INTEGER NOT NULL, size INTEGER NOT NULL, blob TEXT NOT NULL) WITHOUT ROWID');
      this.sql.exec('CREATE UNIQUE INDEX rec_seq ON rec (seq)');
    });
    return { ok: true };
  }
  /** Everything changed after `since`, oldest first, a page at a time. */
  pull(since) {
    if (!this.open()) return { gone: true };
    const recs = []; let size = 0, more = false, seq = since;
    for (const r of this.sql.exec('SELECT k, seq, blob FROM rec WHERE seq > ? ORDER BY seq', since)) {
      if (recs.length && size + r.blob.length > PAGE) { more = true; break; }
      recs.push([r.k, r.seq, r.blob]); size += r.blob.length; seq = r.seq;
    }
    return { recs, seq, more };
  }
  /** Each item is [key, the version the device last saw, contents]. One that changed since then is refused, so nothing is overwritten unseen. */
  push(items) {
    if (!this.open()) return { gone: true };
    return this.ctx.storage.transactionSync(() => {
      let { seq, total } = this.sql.exec('SELECT COALESCE(MAX(seq),0) AS seq, COALESCE(SUM(size),0) AS total FROM rec').one();
      const ok = [], clash = [];
      for (const [k, prev, blob] of items) {
        const old = this.sql.exec('SELECT seq, size FROM rec WHERE k = ?', k).toArray()[0];
        if ((old?.seq || 0) !== prev) { clash.push(k); continue; }
        total += blob.length - (old?.size || 0); if (total > MAX_TOTAL) throw new Error('full');
        this.sql.exec('INSERT INTO rec (k, seq, size, blob) VALUES (?, ?, ?, ?) ON CONFLICT (k) DO UPDATE SET seq = excluded.seq, size = excluded.size, blob = excluded.blob', k, ++seq, blob.length, blob);
        ok.push([k, seq]);
      }
      return { ok, clash };
    });
  }
  async wipe() { await this.ctx.storage.deleteAll(); return { ok: true }; }
}

const hex = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('liftplan-sync:' + s)))].map(b => b.toString(16).padStart(2, '0')).join('');
const goodItem = x => Array.isArray(x) && x.length === 3 && /^[0-9a-f]{32}$/.test(x[0]) && Number.isSafeInteger(x[1]) && x[1] >= 0 && typeof x[2] === 'string' && x[2].length <= MAX_BLOB && /^[A-Za-z0-9+/=]+$/.test(x[2]);

export default {
  async fetch(req, env) {
    const url = new URL(req.url), cors = { 'Access-Control-Allow-Origin': env.APP, 'Access-Control-Allow-Headers': 'content-type', 'Access-Control-Max-Age': '86400', Vary: 'Origin' };
    const out = (o, status = 200) => Response.json(o, { status, headers: { ...cors, 'Cache-Control': 'no-store' } });
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method === 'GET' && url.pathname === '/') return new Response('LiftPlan sync is running.', { headers: cors });
    if (req.method !== 'POST' || req.headers.get('Origin') !== env.APP) return out({ error: 'not allowed' }, 403);
    let b; try { const s = await req.text(); if (s.length > MAX_BODY) throw 0; b = JSON.parse(s); } catch { return out({ error: 'bad request' }, 400); }
    // The token is made from the sync code by a one-way function, and the vault's name is a hash of the token. Neither gives back the code.
    if (!/^[0-9a-f]{64}$/.test(b?.token || '')) return out({ error: 'bad token' }, 400);
    const vault = env.VAULT.get(env.VAULT.idFromName(await hex(b.token)));
    let r;
    if (url.pathname === '/create') r = await vault.create();
    else if (url.pathname === '/pull') { if (!Number.isSafeInteger(b.since) || b.since < 0) return out({ error: 'bad since' }, 400); r = await vault.pull(b.since); }
    else if (url.pathname === '/push') {
      if (!Array.isArray(b.items) || b.items.length > MAX_ITEMS || !b.items.every(goodItem)) return out({ error: 'bad items' }, 400);
      try { r = await vault.push(b.items); } catch (e) { if (/full/.test(e.message)) return out({ error: 'full' }, 507); throw e; }
    }
    else if (url.pathname === '/wipe') r = await vault.wipe();
    else return out({ error: 'not found' }, 404);
    return r.gone ? out({ error: 'no such sync' }, 404) : out(r);
  }
};
