#!/usr/bin/env node
// Keeps privacy.html, the privacy policy, true to what LiftPlan really saves and sends. Node only, no packages.
//
//   node tools/privacy_doc.mjs            What changed in how the app handles data since the policy was last checked, and which parts to read again.
//   node tools/privacy_doc.mjs stamp      Record that the policy matches the code. Run it last, after the words are right.
//        sends:site:example.com           File something new under the part of the policy that covers it (sends,delete:site:example.com for two parts).
//        skip:setting:sound               Or say the policy doesn't need to mention it, because it isn't about the person or never leaves the device.
//        --wording                        Nothing about people's data changed. Without it, a change needs a line in "What's changed".
//   node tools/privacy_doc.mjs release    Run by GitHub just before each release. Stops the release if the policy is behind; otherwise puts today's build and date on it.
//
// What it watches: sites the app talks to or links to, phone features it uses, what it saves, quiz questions, files it reads,
// the code that sends data, the online services, and new pages or folders. It can't see what an outside script does once loaded:
// Tesseract (cdnjs) fetches its reader and English data from cdn.jsdelivr.net, so a new outside script needs a look by hand.
import fs from 'node:fs'; import path from 'node:path'; import { createHash } from 'node:crypto'; import { fileURLToPath } from 'node:url';
const ROOT = process.env.ROOT || fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, ''), PAGE = `${ROOT}/privacy.html`, MAP = `${ROOT}/tools/privacy_map.json`;
const stop = m => { console.error(m); process.exit(2); }, read = f => fs.readFileSync(path.join(ROOT, f), 'utf8'), hash = s => createHash('sha256').update(s).digest('hex').slice(0, 12), some = l => l.join(', ');
let page = fs.readFileSync(PAGE, 'utf8'), map; try { map = JSON.parse(fs.readFileSync(MAP, 'utf8')); } catch (e) { stop(`tools/privacy_map.json can’t be read (${e.message}). After a merge, keep either side whole, then run this again.`); }

const app = read('index.html'), BUILD = /^const BUILD='([^']+)'/m.exec(app)?.[1] ?? stop('Could not find BUILD in index.html.');
const FEATURES = { location: /navigator\.geolocation/, bluetooth: /bluetooth\.requestDevice/, 'camera or microphone': /getUserMedia/, 'reading the clipboard': /clipboard\.read/, notifications: /requestPermission|pushManager/, 'share menu': /navigator\.share\b/, 'motion sensors': /DeviceMotionEvent|DeviceOrientationEvent/, contacts: /navigator\.contacts/, cookies: /document\.cookie|cookieStore/, 'session storage': /sessionStorage/, 'browser database': /indexedDB/, 'live connection': /new (WebSocket|EventSource|RTCPeerConnection)/, beacon: /sendBeacon/, 'sign-in': /navigator\.credentials/ };
const SENDS = /\bfetchT?\(|\b(push|cal|sync)Call\(|sendBeacon|XMLHttpRequest|new (WebSocket|EventSource)|createElement\('script'\)|navigator\.geolocation|requestDevice|const [A-Z_]*(URL|FILE|SIGN)='https|\bmapsLink=/;
/** Everything the policy has to account for, as {name: fingerprint}. The fingerprint is '' when only being there matters. */
function facts() {
  const F = {}, add = (n, v = '') => { F[n] = v; };
  const names = fs.readdirSync(ROOT, { withFileTypes: true }).filter(e => !/^(\.git|node_modules)$/.test(e.name));
  names.forEach(e => { if (e.isDirectory()) add('folder:' + e.name); });
  const pages = names.filter(e => e.isFile() && /\.html$/.test(e.name) && e.name !== 'privacy.html').map(e => e.name); pages.forEach(p => add('page:' + p));
  for (const f of [...pages, ...names.filter(e => e.isFile() && /\.m?js$/.test(e.name)).map(e => e.name)]) {
    const s = read(f);
    for (const m of s.matchAll(/(?:https?|wss?):\/\/([a-z0-9-]+(?:\.[a-z0-9-]+)+)/gi)) add('site:' + m[1].toLowerCase().replace(/^www\./, ''));
    for (const k in FEATURES) if (FEATURES[k].test(s)) add('uses:' + k);
    for (const m of s.matchAll(/['"](liftplan[.-][\w.-]+)['"]/g)) add('key:' + m[1].replace(/^liftplan-v\d+$/, 'liftplan-v'));
    for (const m of s.matchAll(/type="file" id="(\w+)"/g)) add('file:' + m[1]);
  }
  for (const m of app.matchAll(/\bDB\.(\w+)/g)) add('saves:' + m[1]);
  for (const m of app.matchAll(/\bDB\.settings\.(\w+)/g)) add('setting:' + m[1]);
  let name = null; const P = {}; for (const l of app.split('\n')) { const m = /^(?:async )?(?:function\*? |const |let |var )([\w$]+)/.exec(l); if (m) P[name = m[1]] = l; else if (/^\s/.test(l)) { if (name) P[name] += '\n' + l; } else name = null; }
  for (const m of (P.goalSheet || '').matchAll(/\{k:'(\w+)'[^{}]{0,80}h:'/g)) add('question:' + m[1]);
  for (const n in P) if (SENDS.test(P[n]) || map.also.includes(n)) add('code:' + n, hash(P[n]));
  for (const n of map.also) if (!(n in P)) add('code:' + n, 'gone');
  // Anything with its own Cloudflare settings is an online service: every script in its folder counts.
  const walk = d => fs.readdirSync(path.join(ROOT, d), { withFileTypes: true }).flatMap(e => e.name === 'node_modules' ? [] : e.isDirectory() ? walk(`${d}/${e.name}`) : [`${d}/${e.name}`]);
  const dirs = new Set(names.filter(e => e.isDirectory() && fs.existsSync(path.join(ROOT, e.name, 'wrangler.jsonc'))).map(e => e.name)), conf = [...dirs].map(d => `${d}/wrangler.jsonc`);
  if (fs.existsSync(path.join(ROOT, 'wrangler.jsonc'))) { conf.push('wrangler.jsonc'); const d = /"main":\s*"([\w-]+)\//.exec(read('wrangler.jsonc'))?.[1]; if (d) dirs.add(d); }
  [...conf, ...[...dirs].flatMap(walk).filter(f => /\.m?[jt]s$/.test(f))].forEach(f => add('service:' + f, hash(read(f))));
  return F;
}
const F = facts(), parts = map.parts, partsOf = n => Object.keys(parts).filter(id => parts[id].includes(n)), filed = n => map.skip.includes(n) || partsOf(n).length;
const title = id => new RegExp(`<section[^>]* id="${id}"[\\s\\S]*?<h2>([\\s\\S]*?)</h2>`).exec(page)?.[1] || id;
const words = p => hash((/<main>[\s\S]*<\/main>/.exec(p)?.[0] ?? stop('privacy.html has lost its <main>.')).replace(/\s+/g, ' ')), LOG = p => hash(/<ul[^>]* id="log">([\s\S]*?)<\/ul>/.exec(p)?.[1] ?? stop('privacy.html has lost its “What’s changed” list.'));
const added = Object.keys(F).filter(n => !filed(n)).sort(), gone = [...new Set([...Object.values(parts).flat(), ...map.skip])].filter(n => !(n in F)).sort(), changed = Object.keys(F).filter(n => F[n] && filed(n) && map.code[n] !== F[n]).sort();
const behind = added.length + gone.length + changed.length, edited = map.words !== words(page), blanks = page.match(/data-fill="[^"]*"/g) || [];
const [mode, ...rest] = process.argv.slice(2); if (mode && !['stamp', 'release'].includes(mode)) stop(`Unknown command “${mode}”. Use no command to check, or stamp, or release.`);

function report() {
  if (!behind) return edited ? console.log('The words in privacy.html changed since it was last stamped. Run: node tools/privacy_doc.mjs stamp') : console.log(`privacy.html is up to date. How LiftPlan handles data hasn’t changed since the policy was last checked, in build ${map.build}.`);
  console.log(`privacy.html was last checked in build ${map.build}. How LiftPlan handles data may have changed since (this copy is build ${BUILD}).\n`);
  const hit = [...new Set([...changed, ...gone].flatMap(partsOf))]; if (hit.length) console.log(`Read these parts of the policy against the new code:\n${hit.map(id => `  #${id}, “${title(id)}”: ${some([...changed, ...gone].filter(n => parts[id].includes(n)))}`).join('\n')}\n`);
  if (added.length) console.log(`New, and not filed yet: ${some(added)}\n  Say where the policy covers each one when you stamp, as part:name, or skip:name if it isn’t about the person.\n  The parts are ${some(Object.keys(parts))}.\n`);
  if (gone.length) console.log(`Gone from the app: ${some(gone)}\n`);
  console.log('Then: fix the words, add a line at the top of “What’s changed” if people’s data is handled differently, and run\n  node tools/privacy_doc.mjs stamp');
}
if (!mode) { report(); process.exit(behind || edited ? 1 : 0); }

const setText = (id, t) => { const re = new RegExp(`(<[a-z]+[^>]* id="${id}"[^>]*>)[^<]*`); if (!re.test(page)) stop(`privacy.html has lost its #${id}.`); page = page.replace(re, (_, a) => a + t); };
const day = d => d.toLocaleDateString('en-US', { timeZone: 'America/Chicago', month: 'long', day: 'numeric', year: 'numeric' });
if (mode === 'release') {
  if (behind || edited) { report(); stop('\nRelease stopped: the privacy policy has to match the app first. The live app is unchanged.'); }
  if (blanks.length) stop(`Release stopped: privacy.html still has blanks to fill in (${some(blanks)}). The live app is unchanged.`);
  setText('checked', `Checked against LiftPlan build ${BUILD} on ${day(new Date())}.`); fs.writeFileSync(PAGE, page); console.log(`The privacy policy matches build ${BUILD}.`); process.exit(0);
}

const wording = rest.includes('--wording');
for (const a of rest.filter(x => x !== '--wording')) { const i = a.indexOf(':'), w = a.slice(0, i), n = a.slice(i + 1); if (i < 1 || !(n in F)) stop(`“${a}” should look like sends:site:example.com or skip:setting:sound, and name something the check listed.`);
  for (const id in parts) parts[id] = parts[id].filter(x => x !== n); map.skip = map.skip.filter(x => x !== n);
  if (w === 'skip') map.skip.push(n); else w.split(',').forEach(id => parts[id] ? parts[id].push(n) : stop(`The policy has no part called “${id}”. The parts are ${some(Object.keys(parts))}.`)); }
const loose = Object.keys(F).filter(n => !filed(n)); if (loose.length) stop(`Not stamped. These aren’t filed yet: ${some(loose)}\nAdd part:name or skip:name for each. The parts are ${some(Object.keys(parts))}.`);
const lost = Object.keys(parts).filter(id => !new RegExp(`<section[^>]* id="${id}"`).test(page)); if (lost.length) stop(`Not stamped. The policy has no section with id ${some(lost)}.`);
const real = [...changed, ...gone, ...added].filter(n => !map.skip.includes(n)); if (real.length && map.log && !wording && LOG(page) === map.log) stop(`Not stamped. Data handling changed (${some(real)}), but “What’s changed” has no new line.\nAdd one at the top of the list, or use --wording if people’s data is handled the same way.`);
for (const id in parts) parts[id] = parts[id].filter(n => n in F).sort(); map.skip = map.skip.filter(n => n in F).sort();
if (LOG(page) !== map.log) setText('changed', `Last changed ${day(new Date())}.`);
Object.assign(map, { build: BUILD, log: LOG(page), words: words(page), code: Object.fromEntries(Object.keys(F).filter(n => F[n]).sort().map(n => [n, F[n]])) });
setText('checked', `Checked against LiftPlan build ${BUILD}.`);
fs.writeFileSync(PAGE, page); fs.writeFileSync(MAP, JSON.stringify(map, null, 1) + '\n'); console.log(`Stamped. privacy.html matches build ${BUILD} (${Object.keys(F).length} things checked).${blanks.length ? `\nStill to fill in before it can go live: ${some(blanks)}` : ''}`);
