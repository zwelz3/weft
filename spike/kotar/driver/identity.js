const C = require('./common'); const D = require('./diag'); const A = require('./api'); const fs = require('fs');
(async () => {
  const { ctx, page } = await D.boot({ reset: false });
  const snap = await A.snapshot(page);
  const p = snap.projects.find(x => x.name === 'weft-link');
  const commits = snap[p.id].commits.slice().sort((a, b) => a.created.localeCompare(b.created));
  const names = ['Pump', 'CentrifugalPump', 'BootLoader', 'valve', 'Skid', 'transferRate', 'pump1', 'Components', 'Interfaces'];
  const dump = [];
  let prev = null;
  for (const c of commits) {
    const els = await A.elements(page, p.id, c.id);
    const ids = new Set(els.map(e => e['@id']));
    const named = els.filter(e => names.includes(e.declaredName)).map(e => ({ id: e['@id'], type: e['@type'], name: e.declaredName, short: e.declaredShortName, owner: e.owningNamespace && e.owningNamespace['@id'] }));
    const sat = els.filter(e => /Satisf/.test(e['@type'])).map(e => e['@id']);
    const kept = prev ? [...prev].filter(i => ids.has(i)).length : null;
    dump.push({ commit: c.id, created: c.created, description: c.description, n: els.length, keptFromPrev: kept, prevN: prev ? prev.size : null, named, satisfy: sat });
    fs.writeFileSync(`${C.LOGS}/api-elements-${c.created.replace(/[:.]/g, '')}.json`, JSON.stringify(els));
    prev = ids;
  }
  fs.writeFileSync(`${C.LOGS}/api-identity.json`, JSON.stringify(dump, null, 1));
  for (const d of dump) console.log(d.created, d.n, 'kept', d.keptFromPrev, '/', d.prevN);
  await ctx.close();
})();
