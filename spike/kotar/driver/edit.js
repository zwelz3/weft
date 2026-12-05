// usage: node edit.js <edit-name>; performs one graphical edit on KOTAR_REPO's working tree
// and writes Kotar's folder back to it.
const C = require('./common'); const D = require('./diag'); const L = require('./link');
const fs = require('fs');
const actions = require('./actions');
(async () => {
  const name = process.argv[2];
  const act = actions[name];
  if (!act) throw new Error('no action ' + name);
  const { ctx, page } = await D.boot();
  const bad = await D.verifySeed(page);
  if (bad.length) throw new Error('folder differs from repo before edit: ' + bad);
  await D.maximize(page);
  console.log(await C.shot(page, `e-${name}-0-before${process.env.KOTAR_TAG || ''}`));
  C.log('requests.log', `${new Date().toISOString()} MARK edit ${name} start`);
  await act(page, D, C);
  await page.waitForTimeout(8000);
  C.log('requests.log', `${new Date().toISOString()} MARK edit ${name} end`);
  console.log(await C.shot(page, `e-${name}-1-after${process.env.KOTAR_TAG || ''}`));
  const tag = process.env.KOTAR_TAG || '';
  if (process.env.KOTAR_VERSIONS) {
    await page.getByText('versions', { exact: true }).last().click().catch(e => console.log('no versions item', e.message));
    await page.waitForTimeout(3000);
    console.log(await C.shot(page, `e-${name}-2-versions${tag}`));
    const txt = await page.innerText('body');
    require('fs').writeFileSync(`${C.LOGS}/versions-${name}${tag}.txt`, txt);
  }
  const files = await L.read(page);
  console.log('folder entries', Object.keys(files));
  console.log('changed', L.writeBack(files));
  await ctx.close();
})().catch(e => { console.error(e); process.exit(1); });
