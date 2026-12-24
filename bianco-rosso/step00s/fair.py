"""00S surface fairing: moves control points along their normals so curvature changes evenly (that is what a gloss reflection shows).
Edges, creases and the two rows beside every border stay where they are, so all seams keep their gaps."""
import bpy, bmesh, math, subprocess, tempfile
from pathlib import Path
from mathutils.kdtree import KDTree
import numpy as np

def fair(o, region=None, data=.02, crease=16., rings=2, limit=.012, passes=2, plate=0.):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.normal_update()
    N = len(bm.verts); M = np.array(o.matrix_world); cl = bm.edges.layers.float.get('crease_edge')
    sharp = {e.index for e in bm.edges if len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(crease) or (cl and e[cl] > .1) or e.link_faces[0].material_index != e.link_faces[1].material_index}
    lock = {v.index for e in bm.edges if len(e.link_faces) != 2 for v in e.verts}; hard = {v.index for e in bm.edges if e.index in sharp for v in e.verts}
    for _ in range(rings - 1): lock |= {e.other_vert(bm.verts[i]).index for i in list(lock) for e in bm.verts[i].link_edges}
    lock |= hard
    x0 = np.array([v.co for v in bm.verts]); W = x0 @ M[:3, :3].T + M[:3, 3]
    if region is not None: lock |= {i for i in range(N) if not region(*W[i])}
    free = np.array(sorted(set(range(N)) - lock)); x = x0.copy()
    if not len(free): bm.free(); return 0, 0
    near = set(free.tolist())
    for _ in range(3): near |= {e.other_vert(bm.verts[i]).index for i in list(near) for e in bm.verts[i].link_edges}
    ids = np.array(sorted(near)); at = {i: k for k, i in enumerate(ids)}; m = len(ids); fk = np.array([at[i] for i in free])
    for _ in range(passes):
        for v, p in zip(bm.verts, x): v.co = p
        bm.normal_update(); n = np.array([bm.verts[i].normal for i in ids])
        li, lj, lv, ok = [], [], [], np.zeros(m, bool)                         # curvature at each point (inverse-length Laplacian)
        for k, i in enumerate(ids):
            es = bm.verts[i].link_edges
            if i in hard or len(es) != 4 or any(e.other_vert(bm.verts[i]).index not in at for e in es): continue
            ok[k] = True; l = np.array([e.calc_length() for e in es]); w = 1 / l; w *= 4 / (l.mean() * l.sum())
            for e, q in zip(es, w): li += [k, k]; lj += [at[e.other_vert(bm.verts[i]).index], k]; lv += [q, -q]
        g = [(at[a], at[b], e.calc_length()) for e in bm.edges if e.index not in sharp for a, b in [(e.verts[0].index, e.verts[1].index)] if a in at and b in at and ok[at[a]] and ok[at[b]]]
        with tempfile.TemporaryDirectory() as t:                             # change of curvature along each edge is minimised outside Blender
            np.savez(t + '/in.npz', m=m, n=n, fk=fk, li=li, lj=lj, lv=lv, g=np.array(g), P=x[ids], data=data, plate=plate)
            subprocess.run(['python', str(Path(__file__).with_name('solve.py')), t + '/in.npz', t + '/d.npy'], check=True, timeout=60); d = np.load(t + '/d.npy')
        d = limit * np.tanh(d / limit); x[free] += d[:, None] * n[fk]
    for v, p in zip(o.data.vertices, x): v.co = p
    bm.free(); o.data.update(); t = np.linalg.norm(x - x0, axis=1)
    return len(free), round(float(t.max()) * 1000, 2)

def ramp(v, a, b): t = min(1, max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t)
STRONG = dict(data=.00005, rings=1, crease=40., limit=.03, passes=4)
# third item: how much of the strong result is used at a point, so it fades out instead of stopping
JOBS = [('Rear_Quarter', dict(data=.004), None), ('Front_Bumper', dict(data=.004, region=lambda x, y, z: abs(y) > .5 and z > .3), None),
        ('Rear_Quarter', dict(STRONG, plate=45.), lambda x, y, z: 1 - ramp(x, 1.25, 1.88)),
        ('Front_Bumper', dict(STRONG, limit=.012), lambda x, y, z: ramp(abs(y), .28, .56) * ramp(z, .27, .36))]
def faded(o, k, w):
    old = [v.co.copy() for v in o.data.vertices]; r = fair(o, **k)
    if w is None: return r
    strip = bpy.data.objects.get(o.name.replace('Rear_Quarter_', 'Rear_Quarter_Seam_')); kd = None
    if strip and strip != o:
        kd = KDTree(len(strip.data.vertices)); [kd.insert(strip.matrix_world @ v.co, i) for i, v in enumerate(strip.data.vertices)]; kd.balance()
    for v, c in zip(o.data.vertices, old):
        p = o.matrix_world @ c; f = w(*p) * (ramp(kd.find(p)[2], .012, .06) if kd else 1); v.co = c + (v.co - c) * f
    o.data.update(); return r
def build(sc):
    for n, k, w in JOBS:
        for o in [o for o in sc.objects if o.name in (n, n + '_L', n + '_R')]: print('FAIR', o.name, 'points, max mm', faded(o, k, w), flush=True)
