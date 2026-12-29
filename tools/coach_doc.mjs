#!/usr/bin/env node
// Keeps coach.html, the page that explains Coach, true to Coach's code in index.html. Node only, no packages.
//
//   node tools/coach_doc.mjs            What changed in Coach since the page was last checked, and which parts of the page to read again.
//   node tools/coach_doc.mjs stamp      Record that the page matches the code. Run it last: after the page is right and BUILD is bumped.
//        after:newName                  New code: file it under the part of the page that describes it (after,life:newName for two parts).
//        skip:newName                   Or say it's a screen or a helper that the page doesn't need to describe.
//        --wording                      No rule changed, only screens, wording or clean-up. Without it, a changed rule needs a line in "What's changed".
import fs from 'node:fs'; import vm from 'node:vm'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const ROOT = process.env.ROOT || fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, ''), PAGE = `${ROOT}/coach.html`;
const stop = m => { console.error(m); process.exit(2); };
let page = fs.readFileSync(PAGE, 'utf8'); const app = fs.readFileSync(`${ROOT}/index.html`, 'utf8');
const block = id => new RegExp(`<script[^>]* id="${id}">([\\s\\S]*?)</script>`).exec(page)?.[1] ?? stop(`coach.html has lost its ${id} block.`);

// The page compares itself with the live app using these same functions, so there is only one copy of them.
const C = vm.createContext({}); vm.runInContext(block('coachCheck'), C); const { coachPieces, coachHash, coachDiff } = C;
let map; try { map = JSON.parse(block('coachMap')); } catch { stop('The coachMap block in coach.html isn’t valid JSON. After a merge, keep either side whole, then run this again.'); }
map = { also: [], skip: [], parts: {}, code: {}, ...map };
const d = coachDiff(app, map) || stop('Could not find BUILD and trainPlan in index.html.'), P = coachPieces(app, map.also);
const title = id => new RegExp(`<section[^>]* id="${id}"[\\s\\S]*?<h2>([\\s\\S]*?)</h2>`).exec(page)?.[1] || id;
const partsOf = n => Object.keys(map.parts).filter(id => map.parts[id].includes(n)), some = l => l.join(', ');

// What a piece of code looked like when the page was last checked: the newest commit where its fingerprint matches.
function before(names) { const out = {}; let log = []; try { log = execFileSync('git', ['-C', ROOT, 'log', '-80', '--format=%h', '--', 'index.html'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).split('\n').filter(Boolean); } catch { }
  for (const c of log) { const left = names.filter(n => !(n in out)); if (!left.length) break; let old; try { old = coachPieces(execFileSync('git', ['-C', ROOT, 'show', `${c}:index.html`], { encoding: 'utf8', maxBuffer: 1 << 26, stdio: ['ignore', 'pipe', 'ignore'] }), map.also); } catch { break; }
    for (const n of left) if (old[n] && coachHash(old[n]) === map.code[n]) out[n] = old[n]; } return out; }
// The stretches where two lists differ, as [from, to, from, to] places in each.
function gaps(X, Y) { let s = 0, e = 0; while (s < X.length && s < Y.length && X[s] === Y[s]) s++; while (e < Math.min(X.length, Y.length) - s && X[X.length - 1 - e] === Y[Y.length - 1 - e]) e++;
  const n = X.length - s - e, m = Y.length - s - e, w = m + 1, out = []; if (n * m > 5e7) return [[s, s + n, s, s + m]];
  const L = new Uint16Array((n + 1) * w); for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i * w + j] = X[s + i] === Y[s + j] ? L[(i + 1) * w + j + 1] + 1 : Math.max(L[(i + 1) * w + j], L[i * w + j + 1]);
  for (let i = 0, j = 0; i < n || j < m;) { if (i < n && j < m && X[s + i] === Y[s + j]) { i++; j++; continue; } const a = i, b = j; while ((i < n || j < m) && !(i < n && j < m && X[s + i] === Y[s + j])) if (j >= m || (i < n && L[(i + 1) * w + j] >= L[i * w + j + 1])) i++; else j++; out.push([s + a, s + i, s + b, s + j]); } return out; }
// The words that differ between two versions of a piece, with a little of what's around them. Lines first, then words inside the lines that differ.
function words(a, b) { const A = a.split('\n'), B = b.split('\n'), cut = l => l.join('\n').match(/[\w$.]+|\s+|[^\w\s$.]/g) || [], text = (T, i, j) => T.slice(Math.max(0, i), j).join('').replace(/\s+/g, ' '), clip = t => !t.trim() ? 'nothing' : t.length > 260 ? `${t.slice(0, 190)} … ${t.slice(-60)}` : t;
  return gaps(A, B).flatMap(([i0, i1, j0, j1]) => { const X = cut(A.slice(i0, i1)), Y = cut(B.slice(j0, j1)), H = []; gaps(X, Y).forEach(g => { const z = H[H.length - 1]; if (z && g[0] - z[1] < 9) { z[1] = g[1]; z[3] = g[3]; } else H.push([...g]); });
    return H.map(([p, q, r, t]) => `${text(X, p - 8, p)}[was: ${clip(text(X, p, q))}] [now: ${clip(text(Y, r, t))}]${text(X, q, q + 6)}`); }); }

const [mode, ...rest] = process.argv.slice(2), behind = d.changed.length + d.added.length + d.gone.length;
if (mode && mode !== 'stamp') stop(`Unknown command “${mode}”. Use no command to check, or stamp.`);

if (!mode) {
  if (!behind) { console.log(`coach.html is up to date. Coach’s code hasn’t changed since the page was last checked, in build ${map.build}.`); process.exit(0); }
  console.log(`coach.html was last checked in build ${map.build}. Coach has changed since then (this copy is build ${d.build}).\n`);
  if (d.parts.length) console.log(`Read these parts of the page against the new code:\n${d.parts.map(id => `  #${id}, “${title(id)}”: ${some(map.parts[id].filter(n => d.changed.includes(n) || d.gone.includes(n)))}`).join('\n')}\n`);
  const old = before(d.changed); d.changed.forEach(n => { const l = old[n] ? words(old[n], P[n]) : ['the old version isn’t in this clone’s history']; console.log(`${n} changed:\n${l.slice(0, 12).map(x => '  ' + x).join('\n')}${l.length > 12 ? `\n  and ${l.length - 12} more places` : ''}`); });
  if (d.gone.length) console.log(`Gone from the code: ${some(d.gone)}`);
  if (d.added.length) console.log(`New code that isn’t filed yet: ${some(d.added)}\n  File each one when you stamp, as part:name or skip:name. The parts are ${some(Object.keys(map.parts))}.`);
  console.log(`\nThen: fix the words, add a line at the top of “What’s changed” if a rule changed, check the worked numbers (page-numbers.js, in the project’s coach-tests folder), and run\n  node tools/coach_doc.mjs stamp`); process.exit(1);
}

const wording = rest.includes('--wording'), filed = new Set(d.changed.concat(d.gone));
for (const a of rest.filter(x => x !== '--wording')) { const [w, n] = a.split(':'); if (!n) stop(`“${a}” should look like after:name or skip:name.`); if (!(n in P)) stop(`There is no top-level “${n}” in Coach’s part of index.html.`);
  for (const id in map.parts) map.parts[id] = map.parts[id].filter(x => x !== n); map.skip = map.skip.filter(x => x !== n);
  if (w === 'skip') map.skip.push(n); else { filed.add(n); w.split(',').forEach(id => map.parts[id] ? map.parts[id].push(n) : stop(`The page has no part called “${id}”. The parts are ${some(Object.keys(map.parts))}.`)); } }
const news = coachHash(/<ul[^>]* id="log">([\s\S]*?)<\/ul>/.exec(page)?.[1] ?? stop('coach.html has lost its “What’s changed” list.')); // so a changed rule can't be stamped without a new line there
const lost = d.gone; for (const id in map.parts) map.parts[id] = map.parts[id].filter(n => !lost.includes(n)); map.skip = map.skip.filter(n => n in P);
const loose = Object.keys(P).filter(n => !map.skip.includes(n) && !partsOf(n).length); if (loose.length) stop(`Not stamped. This code isn’t filed yet: ${some(loose)}\nAdd part:name or skip:name for each. The parts are ${some(Object.keys(map.parts))}.`);
const empty = Object.keys(map.parts).filter(id => !new RegExp(`<section[^>]* id="${id}"`).test(page)); if (empty.length) stop(`Not stamped. The page has no section with id ${some(empty)}.`);
if (filed.size && map.build && !wording && map.news === news) stop(`Not stamped. Coach’s rules changed (${some([...filed])}), but “What’s changed” has no new line.\nAdd <li data-build="${d.build}">…<small>Build ${d.build}</small></li> at the top of the list, or use --wording if no rule changed.`);
map.build = d.build; map.news = news; map.date = new Date().toISOString().slice(0, 10); map.code = Object.fromEntries(Object.keys(P).filter(n => !map.skip.includes(n)).sort().map(n => [n, coachHash(P[n])]));
const list = l => '[' + l.map(x => JSON.stringify(x)).join(',') + ']', text = `{\n"build":${JSON.stringify(map.build)},\n"date":${JSON.stringify(map.date)},\n"news":${JSON.stringify(map.news)},\n"also":${list(map.also)},\n"skip":${list([...map.skip].sort())},\n"parts":{\n${Object.entries(map.parts).map(([id, l]) => ` ${JSON.stringify(id)}:${list(l)}`).join(',\n')}},\n"code":{\n${Object.entries(map.code).map(([n, h]) => ` ${JSON.stringify(n)}:${JSON.stringify(h)}`).join(',\n')}}\n}`;
page = page.replace(/(<script[^>]* id="coachMap">)[\s\S]*?(<\/script>)/, (_, a, b) => `${a}\n${text}\n${b}`); fs.writeFileSync(PAGE, page);
console.log(`Stamped. coach.html now matches Coach in build ${d.build} (${Object.keys(map.code).length} pieces of code).`);
