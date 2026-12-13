// Runs inside the web game (loaded by export_world.js): collects the static world as triangles.
window.__snap = () => { const m = new Map(); scene.updateMatrixWorld(true); scene.traverse(o => { if (o.isMesh) m.set(o.uuid, o.matrixWorld.elements.join(',')); }); return m; };
window.__export = (before) => {
  const after = __snap();
  const targetSet = new Set(); for (const t of targets) t.g.traverse(o => targetSet.add(o.uuid));
  const groups = {}, stats = {};
  const add = (name) => groups[name] || (groups[name] = { pos: [], nrm: [], col: [] });
  const tmp = new THREE.Vector3(), nm = new THREE.Matrix3();
  scene.traverse(o => {
    if (!o.isMesh || !o.visible) return;
    let vis = true; for (let p = o; p; p = p.parent) if (!p.visible) vis = false; if (!vis) return;
    if (o === sky) return;
    if (before.get(o.uuid) !== after.get(o.uuid)) { stats.moving = (stats.moving || 0) + 1; return; }
    if (targetSet.has(o.uuid)) { stats.target = (stats.target || 0) + 1; return; }
    const mat = Array.isArray(o.material) ? o.material[0] : o.material;
    const e = o.matrixWorld.elements; if (e[13] < -100) { stats.room = (stats.room || 0) + 1; return; }
    let g = o.geometry; if (!g.attributes.position) return;
    g = g.index ? g.toNonIndexed() : g;
    const P = g.attributes.position, C = g.attributes.color, N = g.attributes.normal;
    const base = mat.color ? mat.color : new THREE.Color(1, 1, 1);
    let name = 'static';
    if (mat.map && mat.vertexColors && P.count > 50000) name = 'terrain';
    else if (mat.transparent && mat.opacity < .9) name = 'water';
    else if (mat.map) name = 'textured';
    const G = add(name);
    nm.getNormalMatrix(o.matrixWorld);
    const flat = mat.flatShading || !N;
    for (let i = 0; i < P.count; i += 3) {
      const v = [0, 1, 2].map(k => tmp.fromBufferAttribute(P, i + k).applyMatrix4(o.matrixWorld).clone());
      let fn = null;
      if (flat) fn = new THREE.Vector3().subVectors(v[1], v[0]).cross(new THREE.Vector3().subVectors(v[2], v[0])).normalize();
      for (let k = 0; k < 3; k++) {
        G.pos.push(+v[k].x.toFixed(3), +v[k].y.toFixed(3), +v[k].z.toFixed(3));
        const n = flat ? fn : tmp.fromBufferAttribute(N, i + k).applyMatrix3(nm).normalize();
        G.nrm.push(+n.x.toFixed(3), +n.y.toFixed(3), +n.z.toFixed(3));
        const r = base.r * (C ? C.getX(i + k) : 1), gg = base.g * (C ? C.getY(i + k) : 1), b = base.b * (C ? C.getZ(i + k) : 1);
        G.col.push(+r.toFixed(3), +gg.toFixed(3), +b.toFixed(3));
      }
    }
    stats[name] = (stats[name] || 0) + P.count / 3;
  });
  const hz = HORIZON;
  return JSON.stringify({ stats, horizon: [hz.r, hz.g, hz.b], fog: [scene.fog.near, scene.fog.far], groups,
    targets: targets.map(t => [t.g.position.x, t.g.position.y, t.g.position.z]) });
};
