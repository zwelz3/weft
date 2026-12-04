const fs = require('fs'); const path = require('path');
const { S } = require('./common');
const REPO = process.env.KOTAR_REPO || path.join(S, 'kotar-repo');
const LINK = 'weft-link';

// showDirectoryPicker has no headless UI, so the picker returns an OPFS folder that the
// driver keeps byte-identical with the model checkout (KOTAR_REPO).
const pickerStub = `(() => {
  window.showDirectoryPicker = async () => {
    const root = await navigator.storage.getDirectory();
    return root.getDirectoryHandle('${LINK}', { create: true });
  };
})();`;

function repoFiles() {
  return fs.readdirSync(REPO).filter(f => f.endsWith('.sysml')).sort()
    .map(f => ({ name: f, text: fs.readFileSync(path.join(REPO, f), 'utf8') }));
}

async function seed(page, files) {
  await page.evaluate(async ({ LINK, files }) => {
    const root = await navigator.storage.getDirectory();
    try { await root.removeEntry(LINK, { recursive: true }); } catch (e) {}
    const d = await root.getDirectoryHandle(LINK, { create: true });
    for (const f of files) {
      const h = await d.getFileHandle(f.name, { create: true });
      const w = await h.createWritable(); await w.write(f.text); await w.close();
    }
  }, { LINK, files });
}

async function read(page) {
  return page.evaluate(async (LINK) => {
    const root = await navigator.storage.getDirectory();
    const d = await root.getDirectoryHandle(LINK);
    const out = {};
    async function walk(dir, p) {
      for await (const [n, h] of dir.entries()) {
        if (h.kind === 'directory') { out[p + n + '/'] = null; await walk(h, p + n + '/'); }
        else out[p + n] = await (await h.getFile()).text();
      }
    }
    await walk(d, '');
    return out;
  }, LINK);
}

function writeBack(files) {
  const changed = [];
  for (const [name, text] of Object.entries(files)) {
    if (text === null || name.includes('/')) continue;
    if (!name.endsWith('.sysml')) continue;
    const p = path.join(REPO, name);
    const old = fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : null;
    if (old !== text) { fs.writeFileSync(p, text); changed.push(name); }
  }
  return changed;
}

module.exports = { pickerStub, repoFiles, seed, read, writeBack, REPO, LINK };
