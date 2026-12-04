// Opens a copy of a git checkout, .git included, as the linked folder; makes edit 1; writes the
// whole folder, .git included, back to a separate directory for inspection with git.
const C = require('./common'); const D = require('./diag'); const L = require('./link');
const fs = require('fs'); const path = require('path');
const actions = require('./actions');
const SRC = process.argv[2], OUT = process.argv[3], WAIT = Number(process.argv[4] || 60000);
function walk(dir, rel = '') {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(d => d.isDirectory() ? walk(path.join(dir, d.name), rel + d.name + '/') : [{ path: rel + d.name, b64: fs.readFileSync(path.join(dir, d.name)).toString('base64') }]);
}
(async () => {
  const { ctx, page } = await C.open({ initScript: L.pickerStub });
  await page.goto(C.BASE + 'LICENSE.txt');
  await page.evaluate(async ({ LINK, entries }) => {
    const root = await navigator.storage.getDirectory();
    try { await root.removeEntry(LINK, { recursive: true }); } catch (e) {}
    const top = await root.getDirectoryHandle(LINK, { create: true });
    for (const e of entries) {
      const parts = e.path.split('/'); let d = top;
      for (const p of parts.slice(0, -1)) d = await d.getDirectoryHandle(p, { create: true });
      const h = await d.getFileHandle(parts.at(-1), { create: true });
      const w = await h.createWritable(); await w.write(Uint8Array.from(atob(e.b64), c => c.charCodeAt(0))); await w.close();
    }
  }, { LINK: L.LINK, entries: walk(SRC) });
  C.log('requests.log', `${new Date().toISOString()} MARK gitprobe seeded with .git`);
  await page.goto(C.BASE);
  await page.waitForTimeout(20000);
  await D.maximize(page);
  await actions['add-part'](page, D, C);
  await page.waitForTimeout(WAIT);
  console.log(await C.shot(page, 'g-1-after'));
  await page.getByText('versions', { exact: true }).last().click().catch(() => {});
  await page.waitForTimeout(3000);
  console.log(await C.shot(page, 'g-2-scm'));
  fs.writeFileSync(`${C.LOGS}/gitprobe-body.txt`, await page.innerText('body'));
  const entries = await page.evaluate(async (LINK) => {
    const out = [];
    async function rec(d, rel) { for await (const [n, h] of d.entries()) { if (h.kind === 'directory') await rec(h, rel + n + '/'); else { const b = new Uint8Array(await (await h.getFile()).arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); out.push({ path: rel + n, b64: btoa(s) }); } } }
    await rec(await (await navigator.storage.getDirectory()).getDirectoryHandle(LINK), '');
    return out;
  }, L.LINK);
  fs.rmSync(OUT, { recursive: true, force: true });
  for (const e of entries) { const p = path.join(OUT, e.path); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, Buffer.from(e.b64, 'base64')); }
  console.log('entries', entries.length);
  C.log('requests.log', `${new Date().toISOString()} MARK gitprobe end`);
  await ctx.close();
})().catch(e => { console.error(e); process.exit(1); });
