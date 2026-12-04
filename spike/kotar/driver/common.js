const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const S = process.env.KOTAR_WORK;
if (!S) throw new Error('set KOTAR_WORK to a writable directory');
const SHOTS = path.join(S, 'kotar-shots');
const LOGS = path.join(S, 'kotar-logs');
const PROFILE = path.join(S, 'kotar-profile');
fs.mkdirSync(SHOTS, { recursive: true });
fs.mkdirSync(LOGS, { recursive: true });
const BASE = 'http://127.0.0.1:8080/';

function log(file, line) {
  fs.appendFileSync(path.join(LOGS, file), line + '\n');
}

async function open({ initScript } = {}) {
  const ctx = await chromium.launchPersistentContext(PROFILE, {
    viewport: { width: 1600, height: 1000 },
    deviceScaleFactor: 1,
    args: process.env.KOTAR_NETLOG ? [`--log-net-log=${process.env.KOTAR_NETLOG}`, '--net-log-capture-mode=Default'] : [],
  });
  if (initScript) await ctx.addInitScript(initScript);
  const page = ctx.pages()[0] || (await ctx.newPage());
  const stamp = () => new Date().toISOString();
  ctx.on('request', (r) => {
    const u = new URL(r.url());
    const local = ['127.0.0.1', 'localhost'].includes(u.hostname) || ['data:', 'blob:'].includes(u.protocol);
    log('requests.log', `${stamp()} ${local ? 'LOCAL' : 'REMOTE'} ${r.method()} ${r.url().slice(0, 300)}`);
  });
  ctx.on('requestfailed', (r) => log('requests.log', `${stamp()} FAILED ${r.url().slice(0, 300)} ${r.failure() && r.failure().errorText}`));
  page.on('console', (m) => log('console.log', `${stamp()} [${m.type()}] ${m.text().slice(0, 2000)}`));
  page.on('pageerror', (e) => log('console.log', `${stamp()} [pageerror] ${e.message}`));
  return { ctx, page };
}

async function shot(page, name) {
  const p = path.join(SHOTS, name + '.png');
  await page.screenshot({ path: p });
  return p;
}

module.exports = { open, shot, S, SHOTS, LOGS, BASE, log };
