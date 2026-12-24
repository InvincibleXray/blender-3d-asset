"""00R wheels: the 0E/0F design (5 twin spokes) as one blended solid, so the spokes run into the rim with real fillets.
Local frame as in 00E: Z = axle, +Z outward, angles of the left wheel (0 = rearward, 90 = up). One 72 degree sector is
described as a distance field (round blends between hub, spokes and barrel), turned into a mesh and repeated five times.
`python fix_wheel.py` writes assets/wheel_mesh.npz (about a minute); geometry()/add() only read that file."""
import numpy as np, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = HERE / 'assets/wheel_mesh.npz'
AXLES = {'Front': dict(x=-1220., y=834., z=327.5, widen=0.), 'Rear': dict(x=1400., y=810., z=345.5, widen=30.)}
BARREL = [(238, -108), (244, -116), (256.5, -116), (258, -114.5), (258, -113), (253.5, -110.2), (253.5, 110.2), (258, 113), (258, 114.5), (256.5, 116),
          (250, 116), (246, 113), (240, 104), (234, 96), (234, 68), (238, 62)]
TOP = [(0, 80.5), (60, 80.5), (80, 80.8), (100, 82), (140, 86.5), (190, 94), (222, 100.5), (238, 105.), (250, 110.)]      # r, face height
BACK = [(0, 40), (92, 40), (112, 56), (140, 60.5), (190, 70), (228, 77), (250, 82)]                                    # r, back height
WIDTH = [(64, 30), (100, 27.5), (140, 25), (190, 22), (228, 21), (250, 22)]                                              # r, spoke width
SPLIT = (2., 7.5)                       # half angle between the twins at r 64 and r 250
HUB_R, DRAFT = 92., .07
BLEND_RIM, BLEND_HUB, BLEND_TWIN = 11., 16., 5.      # fillet radii (mm)
CHAMFER, EDGE = 2.6, 1.3                 # highlight facet and its rounding
LUG_R, LUG_FLOOR, PCD, VALVE = 12.5, 55.6, 112., 126.     # floors sit .2 mm under the bolt heads and the cap
DECIMATE = .09

def union(a, b, r): return np.maximum(r, np.minimum(a, b)) - np.hypot(np.maximum(r - a, 0), np.maximum(r - b, 0))
def inter(a, b, r): return -union(-a, -b, r)
def poly(P, x, y):
    """Signed distance to a closed polygon (negative inside)."""
    P = np.array(P, float); d = np.full(x.shape, 1e9); ins = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
        ex, ey = bx - ax, by - ay; t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (x - ax - t * ex) ** 2 + (y - ay - t * ey) ** 2)
        c = (ay > y) != (by > y)
        if ey: ins ^= c & (x < ex * (y - ay) / ey + ax)
    return np.where(ins, -1, 1) * np.sqrt(d)
def smooth_table(T, w):
    from scipy.interpolate import PchipInterpolator
    T = np.array(T, float).copy(); T[:, 1] += w * np.clip((T[:, 0] - 64) / 186, 0, None); f = PchipInterpolator(T[:, 0], T[:, 1]); hi = T[-1, 0]
    return lambda r: f(np.clip(r, 0, hi)) + (r > hi) * (r - hi) * float(f.derivative()(hi))
def field(widen):
    top, back, width = smooth_table(TOP, widen), smooth_table(BACK, widen), smooth_table(WIDTH, 0)
    barrel = [(r, z + (widen if z > 0 else -widen)) for r, z in BARREL]
    a0, a1 = np.radians(SPLIT); A, B = np.array([64 * np.cos(a0), 64 * np.sin(a0)]), np.array([250 * np.cos(a1), 250 * np.sin(a1)])
    u = (B - A) / np.linalg.norm(B - A)
    def f(r, t, z):                                       # t: angle from the middle of the spoke pair, |t| <= 36 deg
        x, y = r * np.cos(t), np.abs(r * np.sin(t))
        w = width(np.clip(r, 64, 250)) / 2 - DRAFT * np.clip(top(r) - z, 0, 40)
        s1 = np.abs((x - A[0]) * -u[1] + (y - A[1]) * u[0]) - w
        s2 = np.abs((x - A[0]) * -u[1] + (-y - A[1]) * u[0]) - w
        plan = union(union(s1, s2, BLEND_TWIN), r - HUB_R + DRAFT * np.clip(top(r) - z, 0, 40), BLEND_HUB)
        plan = np.maximum(plan, r - 247.)
        h = (z - top(r)) * .97
        d = inter(inter(plan, h, EDGE), (plan + h) * .7071 + CHAMFER * .7071, EDGE)
        d = inter(d, back(r) - z, 2.)
        d = union(d, poly(barrel, r, z), BLEND_RIM)
        d = np.maximum(d, np.minimum(r - 253.5, 110.2 + widen - z)); d = np.maximum(d, z - 116. - widen)      # the blends stay off the tyre seat and the lip edge
        # centre bore with the cap pocket, then the five lug pockets and bolt holes
        bore = np.minimum(r - 28., np.maximum(r - 34., 64.6 - z)); d = inter(d, -bore, 1.2)
        tl = np.abs(t) - np.pi / 5; lug = np.sqrt(r * r + (PCD / 2) ** 2 - r * PCD * np.cos(tl))
        d = inter(d, -np.maximum(lug - LUG_R, LUG_FLOOR - z), 1.4)
        return np.maximum(d, 7.5 - lug)
    return f

def steps(*seg):
    """Grid lines: (end, spacing) segments from the first value on."""
    out = [seg[0]]
    for end, h in seg[1:]:
        n = max(1, round((end - out[-1]) / h)); out += list(np.linspace(out[-1], end, n + 1)[1:])
    return np.array(out)
def mesh(widen):
    f, w = field(widen), widen
    R = steps(26.2, (72, 1.15), (246, 1.6), (260, .7)); Z = steps(-118.3 - w, (-106 - w, 1.2), (36, 6.), (41.5, .9), (106 + w, 1.35), (118 + w, .6))
    T = np.linspace(-np.pi / 5, np.pi / 5, 193); nt = len(T) - 1
    r, t, z = np.meshgrid(R, T, Z, indexing='ij'); D = f(r, t, z); D[:, -1] = D[:, 0]
    S = D < 0
    # surface nets: one vertex per crossed cell, one quad per crossed edge (periodic in angle)
    c = [slice(None, -1), slice(1, None)]
    cs = np.stack([D[i, :, :][:, j, :][:, :, k] for i in c for j in c for k in c], -1)
    act = (cs.min(-1) < 0) & (cs.max(-1) >= 0); idx = -np.ones(act.shape, int); idx[act] = np.arange(act.sum())
    I, J, K = np.nonzero(act); cs = cs[act]; pos = np.zeros((len(I), 3)); cnt = np.zeros(len(I))
    cor = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(cor[a] - cor[b]).sum() == 1:
                da, db = cs[:, a], cs[:, b]; m = (da < 0) != (db < 0); q = np.where(m, da / np.where(m, da - db, 1), 0)[:, None]
                pos += m[:, None] * (cor[a] + q * (cor[b] - cor[a])); cnt += m
    pos /= cnt[:, None]
    at = lambda L, i, q: L[i] + q * (L[i + 1] - L[i])
    V = np.c_[at(R, I, pos[:, 0]), at(T, J, pos[:, 1]), at(Z, K, pos[:, 2])]
    F = []
    i, j, k = np.nonzero(S[:-1] != S[1:]); ok = (j < nt) & (k > 0) & (k < len(Z) - 1); i, j, k = i[ok], j[ok], k[ok]; jm = (j - 1) % nt
    q = np.c_[idx[i, jm, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, jm, k]]; F.append(np.where(S[i, j, k][:, None], q, q[:, ::-1])); wrap = [j == 0]
    i, j, k = np.nonzero(S[:, :-1] != S[:, 1:]); ok = (i > 0) & (i < len(R) - 1) & (k > 0) & (k < len(Z) - 1); i, j, k = i[ok], j[ok], k[ok]
    q = np.c_[idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1]]; F.append(np.where(S[i, j, k][:, None], q, q[:, ::-1])); wrap.append(np.zeros(len(i), bool))
    i, j, k = np.nonzero(S[:, :, :-1] != S[:, :, 1:]); ok = (i > 0) & (i < len(R) - 1) & (j < nt); i, j, k = i[ok], j[ok], k[ok]; jm = (j - 1) % nt
    q = np.c_[idx[i - 1, jm, k], idx[i, jm, k], idx[i, j, k], idx[i - 1, j, k]]; F.append(np.where(S[i, j, k][:, None], q, q[:, ::-1])); wrap.append(j == 0)
    F = np.vstack(F); wrap = np.concatenate(wrap); assert F.min() >= 0
    low = wrap[:, None] & (V[F, 1] > 0)                    # these corners belong to the sector before
    n = len(V); VV, FF = [], []
    for s in range(5):
        VV.append(np.c_[V[:, 0] * np.cos(V[:, 1] + s * 2 * np.pi / 5), V[:, 0] * np.sin(V[:, 1] + s * 2 * np.pi / 5), V[:, 2]])
        FF.append(F + np.where(low, (s - 1) % 5, s) * n)
    return project(np.vstack(VV), f), np.vstack(FF)
def cart(f, P):
    t = (np.arctan2(P[:, 1], P[:, 0]) + np.pi / 5) % (2 * np.pi / 5) - np.pi / 5
    return f(np.hypot(P[:, 0], P[:, 1]), t, P[:, 2])
def grad(f, P, h=.05):
    return np.stack([(cart(f, P + e) - cart(f, P - e)) / (2 * h) for e in np.eye(3) * h], 1)
def project(P, f, n=4):
    for _ in range(n):
        g = grad(f, P); step = cart(f, P)[:, None] * g / np.maximum((g * g).sum(1), .3)[:, None]
        P = P - step * np.minimum(1, .8 / (np.linalg.norm(step, axis=1) + 1e-9))[:, None]
    return P
def normals(f, P):
    g = sum(grad(f, P, h) for h in (.15, .5)); return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)

def spin(P):
    c, s = np.cos(np.radians(18)), np.sin(np.radians(18))      # one spoke pair points straight up (90 = 18 + 72), bolts sit between the pairs
    return np.c_[P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c, P[:, 2]]
def build():
    out = {}
    for ax, A in AXLES.items():
        V, F = mesh(A['widen']); print(ax, len(V), 'raw verts', len(F), 'quads')
        np.savez(HERE / f'work/wheel/raw.npz', V=V, F=F)
        subprocess.run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe', '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(Path(__file__).resolve()), '--', 'reduce', str(DECIMATE)], check=True, stdout=subprocess.DEVNULL)
        d = np.load(HERE / 'work/wheel/small.npz'); f = field(A['widen']); P = project(d['V'], f, 2)
        out[ax + '_V'], out[ax + '_F'], out[ax + '_N'] = spin(P), d['F'], spin(normals(f, P))
        print(ax, len(P), 'verts', len(d['F']), 'tris', 'off surface max', np.abs(cart(f, P)).max().round(3))
    np.savez_compressed(DATA, **out)
def reduce(ratio):
    import bpy
    d = np.load(HERE / 'work/wheel/raw.npz'); me = bpy.data.meshes.new('raw'); me.from_pydata(d['V'].tolist(), [], d['F'].tolist())
    o = bpy.data.objects.new('raw', me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    np.savez(HERE / 'work/wheel/small.npz', V=np.array([tuple(v.co) for v in e.vertices]), F=np.array([tuple(p.vertices) for p in e.polygons]))

SEATED = {(f'Valve_{a}_{s}', f'Alloy_{a}_{s}') for a in AXLES for s in 'LR'}
def geometry():
    """The wheels live in assets/wheel_mesh.npz (exact normals), not in the shared json."""
    assert DATA.exists(), 'run python fix_wheel.py first'
    return dict(lofts={f'{k}_{a}_{s}': {} for k in ('Alloy', 'Valve') for a in AXLES for s in 'LR'})      # names only
def add(sc, P, coll, kit):
    import bpy
    D = np.load(DATA); new, old = [], []
    for ax, A in AXLES.items():
        for s in 'LR':
            src = sc.objects[f'Wheel_{ax}{s}']; gear = next(c for c in src.users_collection if c.name.startswith('Running gear'))
            def place(V):                                      # wheel frame -> hub frame (metres); the right wheel is the mirror image
                return np.c_[V[:, 0], -V[:, 2] if s == 'L' else V[:, 2], V[:, 1]] / 1000
            def obj(name, V, F, N=None):
                me = bpy.data.meshes.new(name); me.from_pydata(place(V).tolist(), [], (F if s == 'L' else F[:, ::-1]).tolist()); me.update()
                me.materials.append(src.data.materials[0])
                uv = me.uv_layers.new(name='Panel layout'); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
                uv.data.foreach_set('uv', (V[li][:, :2] / 520 + .5).ravel())
                me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
                if N is not None: me.normals_split_custom_set_from_vertices((place(N * 1000)).tolist())
                o = bpy.data.objects.new(name, me); gear.objects.link(o); bpy.data.collections['Body key receivers'].objects.link(o)
                o.parent = src.parent; o.matrix_local = src.matrix_local.copy(); o['stage'] = '00R'; o['rotates_with_hub'] = True; new.append(o); return o
            obj(f'Alloy_{ax}_{s}', D[ax + '_V'], D[ax + '_F'], D[ax + '_N'])
            n, a, zc = 20, np.radians(VALVE), 88. + A['widen']; ph = np.arange(n) * 2 * np.pi / n
            prof = [(236.5, 4.2), (227., 4.2), (225.8, 5.2), (219.6, 5.2), (219., 4.6)]
            V = np.vstack([np.c_[np.full(n, q), c * np.cos(ph), zc + c * np.sin(ph)] for q, c in prof])
            V = np.c_[V[:, 0] * np.cos(a) - V[:, 1] * np.sin(a), V[:, 0] * np.sin(a) + V[:, 1] * np.cos(a), V[:, 2]]
            quads = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
            tri = [(q[0], q[1], q[2]) for q in quads] + [(q[0], q[2], q[3]) for q in quads] + [(0, j + 1, j) for j in range(1, n - 1)] + [(4 * n, 4 * n + j, 4 * n + j + 1) for j in range(1, n - 1)]
            v = obj(f'Valve_{ax}_{s}', V, np.array(tri)[:, ::-1]); v.data.set_sharp_from_angle(angle=.6)
            old.append(src.name)
    return new, old

if __name__ == '__main__':
    if 'reduce' in sys.argv: reduce(float(sys.argv[-1]))
    else: build()
