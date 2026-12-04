// Reads the in-tab SysML v2 API (standard REST endpoints) for the open workspace.
async function snapshot(page) {
  return page.evaluate(async () => {
    const j = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); };
    const projects = await j('/svc/sysmlv2/projects');
    const out = { projects: projects.map(p => ({ id: p['@id'], name: p.name, created: p.created })) };
    for (const p of projects) {
      const branches = await j(`/svc/sysmlv2/projects/${p['@id']}/branches`);
      const commits = await j(`/svc/sysmlv2/projects/${p['@id']}/commits?page%5Bsize%5D=200`);
      out[p['@id']] = { branches: branches.map(b => ({ id: b['@id'], name: b.name, head: b.head && b.head['@id'] })), commits: commits.map(c => ({ id: c['@id'], created: c.created, description: c.description })) };
    }
    return out;
  });
}
async function elements(page, projectId, commitId) {
  return page.evaluate(async ({ projectId, commitId }) => {
    const all = []; let url = `/svc/sysmlv2/projects/${projectId}/commits/${commitId}/elements?page%5Bsize%5D=1000`;
    for (let i = 0; i < 50 && url; i++) {
      const r = await fetch(url); const body = await r.json(); all.push(...body);
      const link = r.headers.get('link') || ''; const m = link.match(/<([^>]+)>;\s*rel="next"/); url = m ? m[1] : null;
    }
    return all;
  }, { projectId, commitId });
}
module.exports = { snapshot, elements };
