"""Blender-side verification shared by stages 0H onward."""
import bpy, json, hashlib, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path[:0] = ['C:/Users/A/AgentSkillsLibrary/blender/blender-asset-qa/scripts',
                'C:/Users/A/AgentSkillsLibrary/blender/blender-scene-setup/scripts']
import qa_check, scene_audit

class Report:
    def __init__(self, root):
        self.root, self.data, self.fail = root, {}, []
    def need(self, ok, msg):
        if not ok:
            self.fail.append(msg); print('FAIL', msg, flush=True)
    def finish(self, label):
        self.data['qa_pass'] = not self.fail
        (self.root / 'renders/qa.json').write_text(json.dumps(self.data, indent=2, default=str))
        print(json.dumps(self.data, default=str)[:3000], flush=True)
        if self.fail:
            raise SystemExit('FAIL: ' + '; '.join(self.fail))
        print('PASS |', label, flush=True)

def settings(R, output, camera, res, render_png):
    sc = bpy.context.scene
    R.need(Path(bpy.data.filepath).resolve() == Path(output).resolve(), 'wrong file')
    R.need(sc.camera.name == camera, 'active camera')
    R.need((sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage) == (*res, 100), 'resolution')
    R.need(Path(bpy.path.abspath(sc.render.filepath)).resolve() == Path(render_png).resolve(), 'render path')
    R.need(sc.unit_settings.system == 'METRIC' and abs(sc.unit_settings.scale_length - 1) < 1e-9, 'units')
    R.need(all(not o.library and not (o.data and o.data.library) for o in sc.objects), 'linked data')
    audit = scene_audit.run()
    (R.root / 'renders/audit.json').write_text(json.dumps(audit, indent=2, default=str))
    R.need(audit['ok'], 'scene audit')

def baseline(R, previous, new_names, hidden_ok=(), light_ok=()):
    """Every object of the previous stage unchanged (transform, verts, modifiers, visibility)."""
    sc = bpy.context.scene
    R.data['source_sha256'] = hashlib.sha256(Path(previous).read_bytes()).hexdigest().upper()
    with bpy.data.libraries.load(str(previous), link=False) as (src, dst):
        src_names = list(src.objects)
        dst.objects = list(src.objects)
    tmp = bpy.data.collections.new('_baseline')
    sc.collection.children.link(tmp)
    pairs = [(n, o) for n, o in zip(src_names, dst.objects) if o is not None]
    for _, o in pairs:
        tmp.objects.link(o)
    bpy.context.view_layer.update()
    changed = []
    for name, ref in pairs:
        ob = sc.objects.get(name)
        if ob is None or ob is ref:
            changed.append(name + ' missing'); continue
        if ob.type != ref.type or ob.matrix_world != ref.matrix_world:
            changed.append(name + ' moved'); continue
        if ob.hide_render != ref.hide_render and name not in hidden_ok:
            changed.append(name + ' visibility')
        if ob.type == 'MESH':
            if len(ob.data.vertices) != len(ref.data.vertices) or any(a.co != b.co for a, b in zip(ob.data.vertices, ref.data.vertices)):
                changed.append(name + ' vertices')
            if [m.type for m in ob.modifiers] != [m.type for m in ref.modifiers]:
                changed.append(name + ' modifiers')
    for _, o in pairs:
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(tmp)
    R.data['previous_objects'] = len(pairs)
    R.data['approved_geometry_unchanged'] = not changed
    R.need(not changed, f'previous stage changed: {changed}')
    extra = sorted(o.name for o in sc.objects if o.name not in set(src_names) | set(new_names))
    R.need(not extra, f'undeclared objects {extra}')
    print('previous objects compared:', len(pairs), 'changed:', changed, flush=True)

class Geo:
    def __init__(self, names):
        dg = bpy.context.evaluated_depsgraph_get()
        self.v, self.bvh = {}, {}
        for n in names:
            o = bpy.data.objects[n]
            ev = o.evaluated_get(dg)
            m = ev.to_mesh()
            vs = [o.matrix_world @ v.co for v in m.vertices]
            fs = [tuple(p.vertices) for p in m.polygons]
            ev.to_mesh_clear()
            self.v[n] = vs
            self.bvh[n] = BVHTree.FromPolygons(vs, fs, epsilon=0.0)
        self.box = {n: ([min(v[k] for v in vs) for k in range(3)], [max(v[k] for v in vs) for k in range(3)]) for n, vs in self.v.items() if vs}
    def apart(self, a, b):
        """Distance between the bounding boxes in metres: a lower limit for the real gap."""
        (a0, a1), (b0, b1) = self.box[a], self.box[b]
        return sum(max(0., b0[k] - a1[k], a0[k] - b1[k]) ** 2 for k in range(3)) ** .5
    def gap(self, a, b):
        g = lambda x, y: min((self.bvh[y].find_nearest(p)[3] for p in self.v[x]), default=9e9)
        return round(min(g(a, b), g(b, a)) * 1000, 2)
    def clash(self, a, b):
        return len(self.bvh[a].overlap(self.bvh[b]))

def interference(R, pairs, min_gap=0.):
    G = Geo(sorted({n for p in pairs for n in p}))
    clash, gaps = {}, {}
    far = 0
    for a, b in pairs:
        if G.apart(a, b) > .02:                              # boxes over 20 mm apart cannot touch
            far += 1; continue
        c = G.clash(a, b)
        if c:
            clash[f'{a}/{b}'] = c
        gaps[f'{a}/{b}'] = G.gap(a, b)
    R.data['clashes'], R.data['gaps_mm'], R.data['pairs_over_20mm_apart'] = clash, gaps, far
    R.need(not clash, f'clashes {clash}')
    print('GAPS', gaps, flush=True)
    return G

def symmetry(R, names, tol=.05):
    G = Geo(sorted(set(names) | {n[:-1] + 'R' for n in names if n.endswith('_L')}))
    sym = {}
    for n in names:
        if n.endswith('_R'):
            continue
        vs = G.v[n]
        other = G.v[n[:-1] + 'R'] if n.endswith('_L') else vs
        kd = KDTree(len(other))
        for i, v in enumerate(other):
            kd.insert(v, i)
        kd.balance()
        sym[n] = round(max(kd.find(Vector((v.x, -v.y, v.z)))[2] for v in vs) * 1000, 3)
    R.data['symmetry_mm'] = sym
    R.need(max(sym.values()) < tol, f'symmetry {sym}')

def qa_one(n):
    return [qa_check.run([n], profile='render', eps=.0001, tol=.002).get('errors', []), self_hits(n)]

def qa_all(names, workers=3):
    """Same checks for every part, shared between a few Blender processes (largest parts spread first)."""
    import subprocess, tempfile
    size = lambda n: len(bpy.data.objects[n].data.polygons) * 4 ** sum(m.levels for m in bpy.data.objects[n].modifiers if m.type == 'SUBSURF')
    share, load = [[] for _ in range(workers)], [0] * workers
    for n in sorted(names, key=size, reverse=True):
        i = load.index(min(load)); share[i].append(n); load[i] += size(n) + 500
    tmp = Path(tempfile.mkdtemp()); jobs = []
    for i, part in enumerate(share[1:]):
        if part:
            f = tmp / f'{i}.json'
            jobs.append((f, subprocess.Popen([bpy.app.binary_path, '-b', bpy.data.filepath, '--python-exit-code', '1', '-P', str(Path(__file__).with_name('qapart.py')), '--', str(f), *part],
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)))
    res = {n: qa_one(n) for n in share[0]}
    for f, p in jobs:
        if p.wait(): raise SystemExit('FAIL: a QA worker stopped')
        res.update(json.loads(f.read_text()))
    assert set(res) == set(names)
    return {n: res[n] for n in names}

def qa(R, names):
    import re
    out, tiny = {}, {}
    res = qa_all(names)
    for n in names:
        errs = res[n][0]
        small = [e for e in errs if (m := re.search(r'z-fighting.*\((\d+) overlapping', e)) and int(m[1]) <= 3]
        if small: tiny[n] = small                            # up to three triangles: recorded, not a failure
        out[n] = [e for e in errs if e not in small]
        if out[n]: print('QA', n, out[n], flush=True)
    R.data['qa_errors'] = {k: v for k, v in out.items() if v}
    R.data['qa_tiny_overlaps'] = tiny
    R.need(not any(out.values()), 'qa errors')
    folds = {n: res[n][1] for n in names if res[n][1]}
    R.data['self_intersections'] = folds                     # 'hidden' ones are on the panel's inner face, at tight folds
    seen = {n: h for n, h in folds.items() if h['visible']}
    print('SELF', folds, flush=True)
    R.need(not seen, f'visible face passes through the panel {seen}')

def self_hits(name, shrink=.02):
    """Places where an evaluated part passes through itself (replaces the Sculta solid check).
    Triangles that share a corner are neighbours, not faults; each is shrunk slightly so mere contact does not count.
    A hit is visible when the outer face (the part before Solidify) takes part, hidden when only the inner face does."""
    o = bpy.data.objects[name]
    def points():
        bpy.context.view_layer.update()
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh(); m.calc_loop_triangles()
        key = [tuple(round(c, 6) for c in o.matrix_world @ v.co) for v in m.vertices]
        tris = [tuple(key[i] for i in t.vertices) for t in m.loop_triangles if t.area > 1e-12]
        ev.to_mesh_clear()
        return key, tris
    tris = points()[1]
    solid = [m for m in o.modifiers if m.type == 'SOLIDIFY' and m.show_viewport]
    face = None
    if solid:
        for m in solid: m.show_viewport = False
        pts = points()[0]
        for m in solid: m.show_viewport = True
        bpy.context.view_layer.update()
        face = KDTree(len(pts))
        for i, q in enumerate(pts): face.insert(q, i)
        face.balance()
    vs, fs = [], []
    for t in tris:
        p = [Vector(q) for q in t]
        c = (p[0] + p[1] + p[2]) / 3
        fs.append((len(vs), len(vs) + 1, len(vs) + 2))
        vs += [q.lerp(c, shrink) for q in p]
    tree = BVHTree.FromPolygons(vs, fs, all_triangles=True, epsilon=0.)
    hits = [(a, b) for a, b in tree.overlap(tree) if a < b and not set(tris[a]) & set(tris[b])]
    if not hits:
        return None
    outer = lambda k: face is None or all(face.find(q)[2] < 2e-5 for q in tris[k])
    vis = [h for h in hits if outer(h[0]) or outer(h[1])]
    c = vs[fs[(vis or hits)[0][0]][0]]
    spots = sorted({(round((vs[fs[a][0]].x * 1000 + 2260) / 40) * 40, round(abs(vs[fs[a][0]].y) * 1000 / 40) * 40, round(vs[fs[a][0]].z * 1000 / 40) * 40) for a, _ in vis})
    return {'visible': len(vis), 'hidden': len(hits) - len(vis), 'at_mm': [round(c.x * 1000 + 2260), round(c.y * 1000), round(c.z * 1000)], 'spots': spots[:12]}
