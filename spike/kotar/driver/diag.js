const L = require('./link');
const C = require('./common');
async function boot(opts = {}) {
  const { ctx, page } = await C.open({ initScript: L.pickerStub });
  if (opts.reset !== false) {
    await page.goto(C.BASE + 'LICENSE.txt');
    await L.seed(page, L.repoFiles());
    C.log('requests.log', `${new Date().toISOString()} MARK seeded folder from kotar-repo working tree`);
  }
  await page.goto(C.BASE);
  await page.waitForTimeout(20000);
  if (opts.file) { await page.getByText(opts.file, { exact: true }).first().click().catch(() => {}); await page.waitForTimeout(2000); }
  return { ctx, page };
}
async function maximize(page) {
  for (let i = 0; i < 3; i++) {
    if (await page.getByRole('button', { name: /Restore Secondary Side Bar/ }).count()) break;
    await page.getByRole('button', { name: /Maximize Secondary Side Bar/ }).first().click().catch(() => {});
    await page.waitForTimeout(1500);
  }
  await page.getByRole('button', { name: 'Fit the drawing in the view' }).click().catch(() => {});
  await page.waitForTimeout(1500);
}
async function nodes(page) {
  return page.evaluate(() => {
    const out = [];
    document.querySelectorAll('[data-id], [data-element-id], [data-node-id], [data-qname]').forEach(e => {
      const r = e.getBoundingClientRect();
      if (r.width < 2) return;
      const a = {}; for (const at of e.attributes) if (at.name.startsWith('data-') || at.name === 'class') a[at.name] = at.value.slice(0, 120);
      out.push({ tag: e.tagName, text: (e.textContent || '').trim().slice(0, 50), x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), a });
    });
    return out;
  });
}
async function verifySeed(page) {
  const got = await L.read(page);
  const want = Object.fromEntries(L.repoFiles().map(f => [f.name, f.text]));
  const bad = Object.keys(want).filter(k => got[k] !== want[k]).concat(Object.keys(got).filter(k => !(k in want)));
  return bad;
}
async function find(page, text) {
  return page.evaluate((text) => {
    const out = [];
    for (const e of document.querySelectorAll('body *')) {
      const own = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
      if (own !== text) continue;
      const r = e.getBoundingClientRect();
      if (r.width < 1) continue;
      let anc = e, path = [];
      for (let i = 0; i < 4 && anc; i++, anc = anc.parentElement) path.push(anc.tagName.toLowerCase() + (anc.className && typeof anc.className === 'string' ? '.' + anc.className.split(/\s+/).slice(0, 2).join('.') : ''));
      out.push({ x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), w: Math.round(r.width), h: Math.round(r.height), path: path.join(' < ') });
    }
    return out;
  }, text);
}
async function clickText(page, text, { index = 0, dbl = false, filter } = {}) {
  let hits = await find(page, text);
  if (filter) hits = hits.filter(filter);
  if (!hits[index]) throw new Error('not found: ' + text + ' ' + JSON.stringify(hits));
  const h = hits[index];
  if (dbl) await page.mouse.dblclick(h.x, h.y); else await page.mouse.click(h.x, h.y);
  return h;
}
// A point on the canvas whose topmost diagram element is the named package's own background.
async function emptyPointIn(page, pkg) {
  return page.evaluate((pkg) => {
    const own = (e) => { const n = e && e.querySelector(':scope > .nd-pkg-name'); return n ? n.textContent.replace(/«[^»]*»/g, '').trim() : null; };
    const p = [...document.querySelectorAll('.nd-package')].find(e => own(e) === pkg);
    if (!p) return null;
    const r = p.getBoundingClientRect();
    for (let fy = 0.15; fy < 0.95; fy += 0.05) for (let fx = 0.03; fx < 0.97; fx += 0.03) {
      const x = r.x + r.width * fx, y = r.y + r.height * fy;
      const t = document.elementFromPoint(x, y);
      if (!t || t.closest('.nd-node')) continue;
      const pk = t.closest('.nd-package');
      if (pk !== p) continue;
      let clear = true;
      for (const [dx, dy] of [[-30,0],[30,0],[0,-30],[0,30]]) { const u = document.elementFromPoint(x+dx, y+dy); if (!u || u.closest('.nd-node') || u.closest('.nd-package') !== p) clear = false; }
      if (clear) return { x: Math.round(x), y: Math.round(y) };
    }
    return null;
  }, pkg);
}
async function drag(page, from, to, steps = 25) {
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  for (let i = 1; i <= steps; i++) { await page.mouse.move(from.x + (to.x - from.x) * i / steps, from.y + (to.y - from.y) * i / steps); await page.waitForTimeout(40); }
  await page.waitForTimeout(600);
}
module.exports = { boot, maximize, nodes, verifySeed, find, clickText, emptyPointIn, drag };
