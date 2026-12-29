// Drives the installed Windows app through its debugging port. Usage: node drive.mjs first|offline <shots folder>
import { chromium } from 'playwright-core';
import { execSync } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const [mode, shots] = process.argv.slice(2), APP = 'https://gabecarv.github.io/liftplan/';
const wait = ms => new Promise(r => setTimeout(r, ms)); let bad = 0;
const check = (name, ok, more = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name} ${more}`); if (!ok) bad++; };
const until = async (fn, ms = 30000) => { const end = Date.now() + ms; let v; while (Date.now() < end) { try { v = await fn(); if (v) return v; } catch {} await wait(300); } return v; };

const b = await until(() => chromium.connectOverCDP('http://127.0.0.1:9222'), 60000);
const ctx = b.contexts()[0], page = await until(() => ctx.pages().find(p => p.url().startsWith(APP)), 40000);
check('LiftPlan opens in the window', !!page, ctx.pages().map(p => p.url()).join());
if (!page) process.exit(1);
const errs = []; page.on('pageerror', e => errs.push(String(e)));
check('app code runs', await until(() => page.evaluate(() => typeof BUILD === 'string')), await page.evaluate(() => BUILD).catch(String));
check('no access to the Rust side from the web page', await page.evaluate(async () => { try { await window.__TAURI_INTERNALS__.invoke('plugin:opener|open_url', { url: 'https://example.com' }); return false; } catch { return true; } }));

if (mode === 'first') {
  await page.click('#wlDemo'); await wait(800);
  for (const t of ['today', 'exercises', 'schedule', 'coach', 'trends', 'history', 'settings']) {
    await page.evaluate(t => { STATE.tab = t; render(); }, t); await wait(500);
    const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    check(`${t} fits the window`, over <= 1, String(over));
    await page.screenshot({ path: path.join(shots, `${t}.png`) }).catch(() => {});
  }
  await page.evaluate(() => { DB.settings.rest = 77; save(); });
  check('offline copy is ready', await until(() => page.evaluate(async () => !!(await caches.match('./index.html')) && !!navigator.serviceWorker.controller), 40000));
  // Playwright redirects downloads to its own folder; put Windows' normal behaviour back.
  await (await b.newBrowserCDPSession()).send('Browser.setDownloadBehavior', { behavior: 'default' });
  await page.evaluate(() => saveFile('LiftPlan test.csv', 'text/csv', 'a,b'));
  check('exports land in Downloads', !!await until(() => fs.existsSync(path.join(os.homedir(), 'Downloads', 'LiftPlan test.csv')), 10000));
  const n = ctx.pages().length;
  await page.evaluate(() => { const a = document.createElement('a'); a.href = 'https://example.com/'; a.target = '_blank'; document.body.append(a); a.click(); a.remove(); }); await wait(2500);
  check('outside links leave the app alone', page.url().startsWith(APP) && ctx.pages().length === n);
  check('outside links open in the browser', !!await until(() => /msedge\.exe|chrome\.exe|firefox\.exe/i.test(execSync('tasklist').toString()), 10000));
  await page.evaluate(() => { location.href = 'coach.html'; });
  check('How Coach works opens inside', !!await until(() => page.url().endsWith('/coach.html') && page.evaluate(() => document.body.innerText.length > 500), 15000));
  await page.goBack(); await until(() => page.evaluate(() => typeof BUILD === 'string'));
} else {
  check('internet really is blocked', await page.evaluate(() => fetch('https://liftplan-push.gabecarv.workers.dev/key?' + Date.now()).then(() => false, () => true)));
}
check('workouts are kept', await page.evaluate(() => DB.settings.rest === 77 && DB.workouts.length > 0));
await page.evaluate(() => { STATE.tab = 'today'; render(); }); await wait(500);
await page.screenshot({ path: path.join(shots, `${mode}-home.png`) }).catch(() => {});
check('no errors', !errs.length, errs.join(' | '));
process.exit(bad ? 1 : 0);
