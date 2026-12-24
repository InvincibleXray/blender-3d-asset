"""00S panels: side windows that drop into the doors, opening bonnet with a real front boot under it."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import susp
from extras import add, pair, gas_strut

BAR_X, DROP, WIN_KEYS = -.694, .307, 8                # the glass is split behind the quarterlight bar; metres it drops; shapes per travel
BONNET_HINGE, BONNET_MAX = (-1.168, 0, .792), 48.

def skin(o):
    """The object's mesh with only its smoothing applied."""
    keep = [m.show_viewport for m in o.modifiers]
    for m in o.modifiers: m.show_viewport = m.type == 'SUBSURF'
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for m, k in zip(o.modifiers, keep): m.show_viewport = k
    return me

# ---------- windows
def split_glass(sc, col):
    """Front of the quarterlight bar the glass stays in the door; the rest becomes the moving window."""
    for s in 'LR':
        o = sc.objects[f'Side_Glass_{s}']; me = skin(o); o.modifiers.remove(next(m for m in o.modifiers if m.type == 'SUBSURF')); M = o.matrix_world; inv = M.inverted(); n = (M.to_3x3().transposed() @ Vector((1, 0, 0))).normalized(); part = {}
        for k, gap in (('moving', .0015), ('fixed', -.0015)):
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=inv @ Vector((BAR_X + gap, 0, 0)), plane_no=n, clear_inner=k == 'moving', clear_outer=k == 'fixed')
            part[k] = me.copy(); bm.to_mesh(part[k]); bm.free()
        name = o.data.name; o.data = part['moving']; o.data.name = name
        q = o.copy(); q.data = part['fixed']; q.name = q.data.name = f'Vent_Glass_{s}'; q['stage'] = '00S'; col.objects.link(q); bpy.data.meshes.remove(me)

def windows(sc, rig, ctrl):
    """The glass keeps to its own curve through the slot at the waist and hangs upright inside the door."""
    for s, q in (('L', -1), ('R', 1)):
        o = sc.objects[f'Side_Glass_{s}']; M = o.matrix_world; inv = M.inverted(); P = np.array([M @ v.co for v in o.data.vertices]); x, y, z = P[:, 0], q * P[:, 1], P[:, 2]
        T = BVHTree.FromPolygons([Vector(p) for p in P], [tuple(f.vertices) for f in o.data.polygons])
        def F(x, z):                                                          # the glass surface itself, y outward
            r = []
            for a, b in zip(x, z):
                h = T.ray_cast(Vector((a, q * 1.2, b)), Vector((0, -q, 0)))[0]; r.append(q * h.y if h else q * T.find_nearest(Vector((a, q * .85, b)))[0].y)
            return np.array(r)
        xs = np.linspace(x.min(), x.max(), 24); lo = np.array([z[abs(x - t) < .035].min() for t in xs]); zb = np.interp(x, xs, lo) + .012; yb = F(x, zb); slope = np.interp(x, xs, np.convolve(np.pad(np.interp(xs, *(lambda i: (x[i], ((yb - F(x, zb + .02)) / .02)[i]))(np.argsort(x))), 2, 'edge'), np.ones(5) / 5, 'valid')); far = .003
        def Y(zz): d = np.maximum(zb - zz, 0); return np.where(zz >= zb, F(x, np.maximum(zz, zb)), yb + far * (1 - np.exp(-d * slope / far)) - .014 * np.minimum(d / .05, 1) ** 2 * (3 - 2 * np.minimum(d / .05, 1)))
        o.shape_key_add(name='Up', from_mix=False); Y0 = Y(z)
        for j in range(1, WIN_KEYS + 1):
            zz = z - DROP * j / WIN_KEYS; N = np.stack([x, q * (y + Y(zz) - Y0), zz], 1); k = o.shape_key_add(name=f'Down {j}', from_mix=False)
            for d, p in zip(k.data, N): d.co = inv @ Vector(p)
            rig.drive(o.data.shape_keys, f'key_blocks["{k.name}"].value', -1, f'max(0,1-abs({WIN_KEYS}*window_{s}-{j}))', ctrl, f'window_{s}')

# ---------- front boot
def boot(sc, col):
    """Moulded tray that follows the bonnet's outline, with a deep carpeted tub, a seal and a liner under the bonnet."""
    M = bpy.data.materials; o = sc.objects['Bonnet']; me = skin(o); W = o.matrix_world; V = [W @ v.co for v in me.vertices]; T = BVHTree.FromPolygons(V, [tuple(p.vertices) for p in me.polygons])
    bm = bmesh.new(); bm.from_mesh(me); e = [e for e in bm.edges if e.is_boundary]; nxt = {}
    for k in e:
        for a, b in (tuple(k.verts), tuple(k.verts)[::-1]): nxt.setdefault(a.index, []).append(b.index)
    loop = [e[0].verts[0].index]; prev = None
    while True:
        a = next(b for b in nxt[loop[-1]] if b != prev); prev = loop[-1]
        if a == loop[0]: break
        loop.append(a)
    bm.free(); C = np.array([-1.70, 0.]); R = np.array([V[i][:2] for i in loop]) - C; ang = np.arctan2(R[:, 1], R[:, 0]); rad = np.hypot(*R.T); i = np.argsort(ang); ang, rad = ang[i], rad[i]
    rect = lambda x0, x1, w, r: (np.array([(x0 + x1) / 2, 0.]), (x1 - x0) / 2, w, r)
    RIM, LOW = rect(-1.965, -1.455, .425, .07), rect(-1.925, -1.485, .385, .06); corner = [math.atan2(b * s, a - C[0]) for a, b in ((-1.965, .425), (-1.455, .425)) for s in (-1, 1)]
    A = np.sort(np.unique(np.concatenate([np.linspace(-math.pi, math.pi, 240, endpoint=False), ang[np.r_[True, np.diff(ang) > .004]]]).round(5))); A = A[np.r_[True, np.diff(A) > .0035]]; U = np.stack([np.cos(A), np.sin(A)], 1); edge = np.interp(A, ang, rad, period=2 * math.pi)
    co = sc.objects['Cowl']; ce = co.evaluated_get(bpy.context.evaluated_depsgraph_get()); cm = ce.to_mesh(); K = BVHTree.FromPolygons([co.matrix_world @ v.co for v in cm.vertices], [tuple(p.vertices) for p in cm.polygons]); ce.to_mesh_clear(); full = edge.copy()
    for i, a in enumerate(A):
        if abs(a) < 1.2:
            for r in np.arange(.2, edge[i], .002):
                if K.ray_cast(Vector((*(C + U[i] * r), .60)), Vector((0, 0, 1)), .25)[0] is not None: edge[i] = r - .012; break
    edge = np.array([min(edge[i - 1], edge[i], edge[(i + 1) % len(A)]) for i in range(len(A))])
    def box(b):                                                              # distance from C to a rounded rectangle, by marching
        c, hx, hy, r = b; lo, hi = np.zeros(len(A)), np.full(len(A), 1.5)
        for _ in range(40):
            m = (lo + hi) / 2; p = np.abs(C + U * m[:, None] - c) - [hx - r, hy - r]; d = np.hypot(*np.maximum(p, 0).T) + np.minimum(p.max(1), 0) - r; lo, hi = np.where(d < 0, m, lo), np.where(d < 0, hi, m)
        return lo
    def under(p, drop):
        q = Vector((*p, 0)); h = T.ray_cast(q, Vector((0, 0, 1)))
        if h[0] is None: a, n, *_ = T.find_nearest(Vector((*p, .65))); a, n, *_ = T.find_nearest(Vector((*p, a.z))); n = n if n.z > 0 else -n; z = a.z - ((p[0] - a.x) * n.x + (p[1] - a.y) * n.y) / n.z
        else: z = h[0].z
        return z - drop
    def ring(r, drop, lamps=None):                                           # lamps: a shallower drop next to the headlamp housings
        ease = lambda a: min(1, max(0, a)) ** 2 * (3 - 2 * min(1, max(0, a)))
        return [Vector((*p, under(p, drop if lamps is None else drop + (lamps - drop) * ease((-1.83 - p[0]) / .06) * ease((abs(p[1]) - .20) / .10)))) for p in C + U * r[:, None]]
    rim, low = box(RIM), box(LOW); g = lambda t: edge + (np.minimum(rim, edge - .03) - edge) * t
    inset = lambda d: g(np.minimum(d / np.maximum(edge - rim, .03), 1))
    top = ring(np.minimum(rim, edge - .03), .064, .040)
    down = [Vector((*(C + U[i] * (np.minimum(rim, edge - .03)[i] * (1 - t) + low[i] * t)), top[i].z * (1 - t) + .262 * t)) for t in (.06, .5, .9) for i in range(len(A))]; n = len(A)
    foot = [Vector((*(C + U[i] * (low[i] - .012)), .250)) for i in range(n)]; rings = [ring(full - .0045, .0145), ring(inset(.018), .0145), ring(inset(.026), .058, .034), top, down[:n], down[n:2 * n], down[2 * n:], foot, [Vector((*(C + U[i] * low[i] * .55), .250)) for i in range(n)]]
    v = [p for r in rings for p in r] + [Vector((*C, .250))]; f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)] + [((len(rings) - 1) * n + i, (len(rings) - 1) * n + (i + 1) % n, len(v) - 1) for i in range(n)]
    def shell(name, v, f, mat, t, off, angle=.6):
        m = susp.mesh(name, [(v, f)]); b = bmesh.new(); b.from_mesh(m)
        if sum(p.normal.z * p.calc_area() for p in b.faces) < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        b.to_mesh(m); b.free(); x = add(col, name, m, mat, angle); s = x.modifiers.new('Thickness', 'SOLIDIFY'); s.thickness, s.offset = t, off; return x
    shell('Boot_Tray', v, f, M['Trim | satin black'], .003, -1)
    k = [Vector((*(C + U[i] * low[i] * t), .2535)) for t in (.945, .5) for i in range(n)] + [Vector((*C, .2535))]
    shell('Boot_Carpet', k, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)], M['Cabin | carpet'], .006, 1)
    # seal round the opening
    r = np.array(ring(inset(.0125), .0095)); V2, F2 = [], []; m, n0, n = 10, n, 220
    for _ in range(4): d = np.r_[0, np.cumsum(np.linalg.norm(np.roll(r, -1, 0) - r, axis=1))]; r = np.stack([np.interp(np.arange(n) * d[-1] / n, d, np.r_[r[:, k], r[:1, k]]) for k in range(3)], 1); r = (np.roll(r, 1, 0) + 2 * r + np.roll(r, -1, 0)) / 4       # even spacing, soft corners
    for i in range(n):
        d = Vector(r[(i + 1) % n] - r[i - 1]).normalized(); a = d.cross(Vector((0, 0, 1))).normalized(); b = a.cross(d); V2 += [Vector(r[i]) + (a * math.cos(2 * math.pi * j / m) + b * math.sin(2 * math.pi * j / m)) * .0045 for j in range(m)]
    F2 = [(i * m + j, i * m + (j + 1) % m, (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j) for i in range(n) for j in range(m)]; add(col, 'Boot_Seal', susp.mesh('Boot_Seal', [(V2, F2)]), M['Seal | EPDM rubber'], 1.2); n = n0
    # liner under the bonnet
    e2 = [ring(inset(.030) * t, d) for t, d in ((1, .0050), (.985, .0095), (.80, .0095), (.5, .0095), (.2, .0095))]; v = [p for q in e2 for p in q] + [Vector((*C, under(C, .0095)))]
    shell('Bonnet_Liner', v, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(4) for i in range(n)] + [(4 * n + i, 4 * n + (i + 1) % n, len(v) - 1) for i in range(n)], M['Injection moulded housing'], .0015, -1)
    # latch: striker on the bonnet, catch on the tray
    z = under((-2.02, 0), 0); add(col, 'Bonnet_Striker', susp.fuse('Bonnet_Striker', [susp.rod((-2.012, -.014, z - .003), (-2.012, -.014, z - .032), .0028), susp.rod((-2.012, .014, z - .003), (-2.012, .014, z - .032), .0028), susp.rod((-2.012, -.0165, z - .032), (-2.012, .0165, z - .032), .0028)], sc), M['Satin aluminium'])
    c = lambda x0, x1, z0, z1: susp.bar((x0, -.026, z + z0), (x1, .026, z + z1), .0012)
    add(col, 'Boot_Latch', susp.fuse('Boot_Latch', [c(-2.026, -1.998, -.063, -.040), c(-2.026, -2.018, -.045, -.028), c(-2.006, -1.998, -.045, -.028)], sc), M['Satin aluminium'])
    col['strut'] = [under((-1.80, .470), .031), under((-1.43, .505), .030)]; bpy.data.meshes.remove(me)

def build(sc):
    col = bpy.data.collections.new('00S  |  Panels'); sc.collection.children.link(col); split_glass(sc, col); boot(sc, col)
def link(sc, rig, body, ctrl):
    O = sc.objects; col = bpy.data.collections['00S  |  Panels']; windows(sc, rig, ctrl)
    p = rig.pivot('Bonnet_Hinge', Matrix.Translation(BONNET_HINGE), body, col, 1)
    for n in ('Bonnet', 'Bonnet_Liner', 'Bonnet_Striker'): rig.hang(O[n], p)
    rig.drive(p, 'rotation_euler', 1, 'radians(bonnet)', ctrl, 'bonnet')
    for s, q in (('L', -1), ('R', 1)):
        gas_strut(sc, rig, col, f'Boot_{s}', q, Vector((-1.80, q * .470, col['strut'][0])), Vector((-1.43, q * .505, col['strut'][1])), body, p, -.029)
    l = bpy.data.lights.new('Boot light', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .55, .04; l.color = (1, .97, .92); b = bpy.data.objects.new(l.name, l); col.objects.link(b); b['stage'] = '00S'
    b.location = (-1.47, 0, .655); b.rotation_euler = (Vector((-1.80, 0, .25)) - b.location).to_track_quat('-Z', 'Y').to_euler(); b.visible_camera = b.visible_glossy = b.visible_transmission = False
    bpy.context.view_layer.update(); rig.hang(b, body); rig.drive(l, 'energy', -1, '14*min(1,bonnet/12)', ctrl, 'bonnet')                                        # comes on as the bonnet opens
