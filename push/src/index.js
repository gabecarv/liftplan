import { DurableObject } from 'cloudflare:workers';

const enc = new TextEncoder();
const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const un64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const join = (...a) => { const o = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of a) { o.set(x, i); i += x.length; } return o; };
const EC = { name: 'ECDSA', namedCurve: 'P-256' }, DH = { name: 'ECDH', namedCurve: 'P-256' };

// Only real push services, so nobody can point this at other sites.
const HOSTS = /^([a-z0-9-]+\.)*(push\.apple\.com|fcm\.googleapis\.com|push\.services\.mozilla\.com|notify\.windows\.com)$/;
const okSub = (s, env) => { try { const u = new URL(s.endpoint); return ((u.protocol === 'https:' && HOSTS.test(u.hostname)) || u.origin === env.TEST_PUSH) && un64(s.keys.p256dh).length === 65 && un64(s.keys.auth).length === 16; } catch { return false; } };

async function hkdf(salt, ikm, info, len) {
  const k = await crypto.subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, k, len * 8));
}
/** Encrypt a message for one phone (RFC 8291, aes128gcm). */
async function seal(sub, text) {
  const theirs = un64(sub.keys.p256dh), me = await crypto.subtle.generateKey(DH, true, ['deriveBits']);
  const mine = new Uint8Array(await crypto.subtle.exportKey('raw', me.publicKey));
  const pub = await crypto.subtle.importKey('raw', theirs, DH, false, []);
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: pub }, me.privateKey, 256));
  const ikm = await hkdf(un64(sub.keys.auth), shared, join(enc.encode('WebPush: info\0'), theirs, mine), 32);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const key = await crypto.subtle.importKey('raw', await hkdf(salt, ikm, enc.encode('Content-Encoding: aes128gcm\0'), 16), 'AES-GCM', false, ['encrypt']);
  const iv = await hkdf(salt, ikm, enc.encode('Content-Encoding: nonce\0'), 12);
  const body = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, join(enc.encode(text), new Uint8Array([2]))));
  return join(salt, new Uint8Array([0, 0, 16, 0, 65]), mine, body);
}

export class Phone extends DurableObject {
  /** Used only on the object named "keys": one signing key pair for the whole service. */
  async keys() {
    let k = await this.ctx.storage.get('vapid');
    if (!k) {
      const p = await crypto.subtle.generateKey(EC, true, ['sign', 'verify']);
      k = { pub: b64(await crypto.subtle.exportKey('raw', p.publicKey)), jwk: await crypto.subtle.exportKey('jwk', p.privateKey) };
      await this.ctx.storage.put('vapid', k);
    }
    return k;
  }
  async schedule(sub, alerts) {
    if (!alerts.length) { await this.ctx.storage.deleteAlarm(); await this.ctx.storage.delete('alerts'); if (sub) await this.ctx.storage.put('sub', sub); return 0; }
    await this.ctx.storage.put({ sub, alerts }); await this.ctx.storage.setAlarm(alerts[0].t); return alerts.length;
  }
  async forget() { await this.ctx.storage.deleteAlarm(); await this.ctx.storage.deleteAll(); }
  async test(sub) { return this.send(sub, { title: 'LiftPlan notifications work', body: 'You’ll get one like this when it’s time for a set.' }); }
  async alarm() {
    const { sub, alerts } = Object.fromEntries(await this.ctx.storage.get(['sub', 'alerts'])); if (!sub || !alerts) return;
    const now = Date.now(), due = alerts.filter(a => a.t <= now + 500), a = due.at(-1);
    // Send first: a failure throws and Cloudflare retries. After ten minutes the round has passed, so let it go.
    if (a && now - a.t < 600000) { const s = await this.send(sub, a); if (s === 404 || s === 410) return this.forget(); if (s === 429 || s >= 500) throw new Error('push service said ' + s); if (s >= 400) console.error('push rejected', s); }
    // Read again: the timer may have changed while that was sending.
    const left = (await this.ctx.storage.get('alerts') || []).filter(a => a.t > now + 500);
    if (left.length) { await this.ctx.storage.put('alerts', left); await this.ctx.storage.setAlarm(left[0].t); } else await this.ctx.storage.delete('alerts');
  }
  async send(sub, { title, body, t }) {
    const k = await this.env.PHONE.get(this.env.PHONE.idFromName('keys')).keys();
    const part = o => b64(enc.encode(JSON.stringify(o)));
    // Apple refuses the token (BadJwtToken) if sub is a URL with a path, so send the bare site address.
    const head = part({ typ: 'JWT', alg: 'ES256' }) + '.' + part({ aud: new URL(sub.endpoint).origin, exp: Math.floor(Date.now() / 1000) + 43200, sub: this.env.APP });
    const key = await crypto.subtle.importKey('jwk', k.jwk, EC, false, ['sign']);
    const jwt = head + '.' + b64(await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, enc.encode(head)));
    const r = await fetch(sub.endpoint, { method: 'POST', headers: { TTL: '600', Urgency: 'high', Topic: 'liftplan-set', 'Content-Encoding': 'aes128gcm', 'Content-Type': 'application/octet-stream', Authorization: 'vapid t=' + jwt + ', k=' + k.pub }, body: await seal(sub, JSON.stringify({ title, body, t })) });
    if (!r.ok) console.error(r.status, (await r.text()).slice(0, 200)); return r.status;
  }
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), cors = { 'Access-Control-Allow-Origin': env.APP, 'Access-Control-Allow-Headers': 'content-type', 'Access-Control-Max-Age': '86400', Vary: 'Origin' };
    const out = (o, status = 200) => Response.json(o, { status, headers: cors });
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method === 'GET' && url.pathname === '/') return new Response('LiftPlan notifications are running.', { headers: cors });
    if (req.method === 'GET' && url.pathname === '/key') return out({ key: (await env.PHONE.get(env.PHONE.idFromName('keys')).keys()).pub });
    if (req.method !== 'POST' || req.headers.get('Origin') !== env.APP) return out({ error: 'not allowed' }, 403);
    let b; try { const s = await req.text(); if (s.length > 20000) throw 0; b = JSON.parse(s); } catch { return out({ error: 'bad request' }, 400); }
    if (!/^[0-9a-f-]{36}$/.test(b.id || '')) return out({ error: 'bad id' }, 400);
    const phone = env.PHONE.get(env.PHONE.idFromName('phone:' + b.id));
    if (url.pathname === '/off') { await phone.forget(); return out({ ok: true }); }
    if (!okSub(b.sub, env)) return out({ error: 'bad subscription' }, 400);
    const sub = { endpoint: b.sub.endpoint, keys: { p256dh: b.sub.keys.p256dh, auth: b.sub.keys.auth } };
    if (url.pathname === '/test') { const s = await phone.test(sub); return out({ status: s }, s < 300 ? 200 : 502); }
    if (url.pathname === '/schedule') {
      const now = Date.now(); if (!Array.isArray(b.alerts) || b.alerts.length > 100) return out({ error: 'bad alerts' }, 400);
      const alerts = b.alerts.filter(a => Number.isFinite(a?.t) && a.t > now && a.t < now + 864e5).map(a => ({ t: a.t, title: String(a.title).slice(0, 80), body: String(a.body).slice(0, 160) })).sort((x, y) => x.t - y.t);
      return out({ scheduled: await phone.schedule(sub, alerts) });
    }
    return out({ error: 'not found' }, 404);
  }
};
