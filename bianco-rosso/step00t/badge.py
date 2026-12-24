"""Emblem of 00T: gold wolf (the wolf of Rome) on a black shield, with a real opening in the nose behind it; the same shield on the wheel caps; name and V10 plate at the back.
Emblem frame in mm: u to the reader's right, v up, h outwards."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import engine
from susp import lathe, rod, mesh
from wheel import cut, fuse
from config import NAME
from parts import *
W, H_ = 27., 66.
HALF = [(0., -.5), (.50, -.28), (.86, .02), (1., .34), (.93, .47), (.55, .46), (0., .5)]
# half a wolf's head seen from the front: (u, v, height)
P = dict(top=(0, .56, .50), ei=(.15, .66, .34), tip=(.45, 1.02, .16), eo=(.58, .48, .14), ear=(.40, .60, .08), c1=(.66, .20, .16), c2=(.78, -.10, .06), c3=(.57, -.10, .22), c4=(.58, -.38, .06), c5=(.38, -.36, .24), jaw=(.25, -.63, .16), chin=(0, -.80, .20),
         brow=(0, .26, .66), arch=(.36, .36, .52), root=(.16, .44, .56), e1=(.12, .10, .44), e2=(.40, .22, .30), e3=(.27, .05, .30), m0=(0, .06, .74), m1=(.17, -.10, .60), n0=(0, -.26, .98), n1=(.13, -.30, .84), n2=(.07, -.44, .86), n3=(0, -.47, .92), m2=(.24, -.38, .46), lip=(0, -.60, .58))
EDGE = 'top ei tip eo c1 c2 c3 c4 c5 jaw chin lip n3 n0 m0 brow'.split()
FOLD = 'top-root root-arch arch-eo ei-ear ear-eo ei-root brow-e1 brow-root arch-e2 e1-e2 e2-e3 e3-e1 e2-c1 e2-c3 m0-e1 e1-m1 m1-e3 m1-n1 n0-n1 n1-n2 n2-n3 m1-m2 m2-n2 c3-m2 c5-m2 m2-lip m2-jaw e3-c3 m0-m1'.split()

def smooth(pts, n):
    q = [np.array(p, float) for p in pts]; q = [2 * q[0] - q[1]] + q + [2 * q[-1] - q[-2]]; out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.arange(n) / n: out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(q[-2])]
def outline(k=1.):
    q = smooth([(x * W, v * H_) for x, v in HALF[:4]], 12); q += [tuple(np.array(q[-1]) + (np.array((.93 * W, .47 * H_)) - q[-1]) * t) for t in (.5, 1)] + smooth([(x * W, v * H_) for x, v in HALF[4:]], 8)[1:]
    ring = q + [(-x, v) for x, v in q[-2:0:-1]]; return [(x * k, v * k) for x, v in ring]                       # counter-clockwise
def inset(ring, d):
    """Parallel outline d inside the given one. Points that would fold over in a corner all go to the corner's new tip."""
    P = np.array(ring, float); n = len(P); u = np.roll(P, -1, 0) - P; L = np.hypot(*u.T); u /= L[:, None]; m = np.stack([-u[:, 1], u[:, 0]], 1); b = np.roll(m, 1, 0) + m; q = P + b * d * 2 / np.maximum((b * b).sum(1), .5)[:, None]
    if d <= 0: return [tuple(x) for x in q]
    w = q[:, None] - P[None]; t = np.clip((w * u[None]).sum(2), 0, L[None]); far = np.sqrt((((w - u[None] * t[..., None])) ** 2).sum(2)).min(1); ok = far > d - .02; g = [i for i in range(n) if ok[i]]
    for i, j in zip(g, g[1:] + g[:1]):
        k = (j - i) % n
        if k < 2: continue
        a, c, e, f = q[i], q[i] - q[(i - 1) % n], q[j], q[j] - q[(j + 1) % n]; x = c[0] * f[1] - c[1] * f[0]; tip = a + c * ((e - a)[0] * f[1] - (e - a)[1] * f[0]) / x
        for z in range(1, k): q[(i + z) % n] = tip
    q[:, 0] = np.where(P[:, 0] > .01, np.maximum(q[:, 0], 0), np.where(P[:, 0] < -.01, np.minimum(q[:, 0], 0), 0)); return [tuple(x) for x in q]
def rounded(ring, step=1.2, times=26):
    """The same outline with soft corners, always a little inside it."""
    P = np.array(ring + ring[:1]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = int(L[-1] / step) // 2 * 2; t = np.linspace(0, L[-1], n, endpoint=False); q = np.stack([np.interp(t, L, P[:, i]) for i in (0, 1)], 1)
    for _ in range(times): q = q / 2 + (np.roll(q, 1, 0) + np.roll(q, -1, 0)) / 4
    return [tuple(x) for x in q]
def loft(ring, prof, closed):
    """Walk the profile (inset, height) along the outline."""
    n = len(ring); L = [[Vector((*p, h)) for p in inset(ring, d)] for d, h in prof]; m = len(L); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) % m * n + (i + 1) % n, (j + 1) % m * n + i) for j in range(m if closed else m - 1) for i in range(n)]
    return [p for r in L for p in r], F + ([] if closed else [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))])

def shell(name, ring, prof, closed, raw=False):
    me = mesh(name, [loft(ring, prof, closed)]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if raw: r = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return r
    bm.to_mesh(me); bm.free(); return me

def wolf(size, relief, base):
    """Faceted head in relief as one closed solid, and the two eye inlays."""
    names = list(P); half = [Vector(P[k][:2]) for k in names]; I = names.index; e = [(I(a), I(b)) for a, b in zip(EDGE, EDGE[1:] + EDGE[:1])] + [tuple(I(x) for x in f.split('-')) for f in FOLD]
    r = delaunay_2d_cdt(half, e, [[I(k) for k in EDGE]], 1, 1e-6); assert len(r[0]) == len(half), 'folds cross each other'
    poly = [half[I(k)] for k in EDGE]; bm = bmesh.new(); s = size / 1.82
    def tri(q, m):
        vs = [bm.verts.new((m * half[r[3][i][0]].x * s, (half[r[3][i][0]].y + .80) * s, base + .4 + P[names[r[3][i][0]]][2] * relief)) for i in q]; f = bm.faces.new(vs if m > 0 else vs[::-1]); f.material_index = int({names[r[3][i][0]] for i in q} <= {'n0', 'n1', 'n2', 'n3'})
    for q in r[2]: tri(q, 1); tri(q, -1)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); rim = [x for x in bm.edges if x.is_boundary]; ex = bmesh.ops.extrude_edge_only(bm, edges=rim); low = [v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)]
    for v in low: v.co.z = base - .5
    bmesh.ops.contextual_create(bm, geom=[x for x in bm.edges if x.is_boundary]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    folds = [x for x in bm.edges if x.calc_face_angle(0) > .12 and min(v.co.z for v in x.verts) > base]; bmesh.ops.bevel(bm, geom=folds, offset=.016 * s, segments=2, affect='EDGES', clamp_overlap=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new('_w'); bm.to_mesh(me); bm.free(); T = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(f.vertices) for f in me.polygons]); eyes = []
    c = sum((Vector(P[k][:2]) for k in ('e1', 'e2', 'e3')), Vector((0, 0))) / 3
    for m in (-1, 1):
        q = [c + (Vector(P[k][:2]) - c) * .80 for k in ('e1', 'e2', 'e3')]; xy = [(m * p.x * s, (p.y + .8) * s) for p in q]; z = [T.ray_cast(Vector((*p, 90)), Vector((0, 0, -1)))[0].z for p in xy]
        eyes.append(([Vector((*p, h - .3)) for p, h in zip(xy, z)] + [Vector((*p, h + .035 * s * .5)) for p, h in zip(xy, z)], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]))
    return me, mesh('_e', eyes)

def shield(sc, k=1., name=True, deep=True):
    """Emblem parts [(object name, mesh, material)] in the emblem frame."""
    gold, black, red, white = material('Emblem | polished gold', (.86, .56, .20), .22, 1., .04, 120), material('Emblem | black enamel', (.006, .006, .007), .10, Coat_Weight=1., Coat_Roughness=.03), material('Emblem | red enamel', (.60, .006, .006), .12, Coat_Weight=1., Coat_Roughness=.03), material('Emblem | white enamel', (.82, .82, .80), .14, Coat_Weight=1.)
    r = outline(k); t = 2.8 if name else 1.5; lift = 1. if name else .55; e = t + .04
    rim = shell('_r', r, [(0, -1), (0, 1.5 * lift), (.12 * t, 2.2 * lift), (.35 * t, 2.65 * lift), (.65 * t, 2.65 * lift), (.88 * t, 2.2 * lift), (t, 1.5 * lift), (t, -1)], True)
    prof = [(e, -.95), (e, .8 * lift), (e + .3, 1.1 * lift)]; top = 1.1 * lift
    field = [shell('_f', r, prof, False, True)]
    if deep: field += [shell('_g', rounded(r), [(6.9, -6), (6.5, -5.6), (6.5, -.5)], False, True)] + [lathe(Vector((0, v, 0)), Vector((0, v, -1)), [(5.5, 3.2), (13, 3.2), (13.6, 3.9), (15, 3.6), (17, 2.4)], 24) for v in (-12, 14)]
    field = fuse('_f', field, sc); head, eyes = wolf(34.5 * k if name else 36 * k, 4.4 * k ** .5 if name else 2.6, top); drop = Matrix.Translation((0, (-19.5 if name else -14) * k, 0)); head.transform(drop); eyes.transform(drop)
    out = [('Rim', rim, gold), ('Field', field, black), ('Wolf', head, [gold, material('Emblem | wolf nose', (.010, .009, .009), .62)]), ('Eyes', eyes, material('Emblem | wolf eye', (.75, .010, .006), .5, Emission_Color=(1., .02, .01, 1), Emission_Strength=.25))]
    if name:
        word = warp(text(' '.join(NAME), width=40.5, spacing=1.06), lambda x, y, z: Vector((x, y + 23.3, top - .3 + 1.3 * z))); out.append(('Name', word, gold))
        for n, m, q in (('White', white, -1), ('Red', red, 1)): out.append((n, mesh('_l', [([Vector((q * x, v, h)) for h in (top - .3, top + .45) for x, v in ((.35, 17.6), (20.5, 17.6), (19.6, 18.9), (.35, 18.9))], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])]), m))
    return out

def tree(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); T = BVHTree.FromPolygons([o.matrix_world @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons]); e.to_mesh_clear(); return T
def seat(T, p, d, side):
    """Frame on a surface: hit point, reader's right, up, outwards."""
    q, n, *_ = T.ray_cast(Vector(p), Vector(d)); n = n if n.dot(Vector(d)) < 0 else -n; s = Vector(side); n = (n - s * n.dot(s)).normalized(); return q, s, n.cross(s), n

def nose(sc, col):
    O = sc.objects; B = O['Front_Bumper']; T = tree(B); p, s, up, n = seat(T, (-3, 0, .4252), (1, 0, 0), (0, -1, 0))
    dip = {v: (T.ray_cast(p + up * v * .001 + n * .05, -n)[0] - p).dot(n) * 1000 for v in (-33, -22, -11, 11, 22, 33)}; v = np.array(list(dip)); a, b = np.linalg.lstsq(np.stack([v ** 2, v], 1), np.array(list(dip.values())), rcond=None)[0]; print('INFO nose curve', round(a, 6), round(b, 5), {k: round(h - a * k * k - b * k, 2) for k, h in dip.items()})
    at = lambda u, v, h: p + (s * u + up * v + n * (h + a * v * v + b * v)) * .001
    for k, me, m in shield(sc): put('Badge_' + k, warp(me, at), m, O['CAR_Body'], col, .02 if k == 'Wolf' else .6)
    blk = bpy.data.materials['Trim | satin black']; r = rounded(outline()); put('Badge_Lip', warp(shell('_o', r, [(3.5, -1.3), (3.9, -1.36), (4.6, -1.7), (5.1, -2.3), (5.4, -3.1), (5.5, -4), (5.5, -10), (4.5, -10), (4.5, -4.7), (2., -4.7), (2., -3.8), (3.5, -3.8)], True), at), bpy.data.materials['Paint | Bianco'], O['CAR_Body'], col)
    floor = cut(sc, fuse('_f', [shell('_h', r, [(5.75, -14.6), (5.75, -13), (6.0, -12.75)], False, True)], sc), [lathe(Vector((0, v, 0)), Vector((0, v, -1)), [(11, 6.3), (13.5, 4.7), (16, 4.7)], 32) for v in (-12, 14)], None); put('Badge_Floor', warp(floor, at), material('Badge seat | dark grey', (.055, .055, .058), .5, 0., .06, 90), O['CAR_Body'], col)            # hide this one when the camera flies through the opening
    put('Badge_Socket', warp(shell('_s', r, [(4.4, -10.2), (5.6, -10.2), (5.6, -24), (4.4, -24)], True), at), blk, O['CAR_Body'], col)
    c = put('Badge_Cutter', warp(shell('_k', r, [(3.4, 22), (3.4, -20)], False), at), blk, O['CAR_Body'], col); c.display_type = 'WIRE'; c.hide_render = True; c.hide_viewport = True
    ref = B.copy(); ref.name = 'Front_Bumper_Uncut'; ref['stage'] = STAGE; col.objects.link(ref); ref.hide_render = ref.hide_viewport = True                     # same panel without the hole: lends its smooth surface to the cut one
    m = B.modifiers.new('Opening behind the emblem', 'BOOLEAN'); m.operation, m.solver, m.object = 'DIFFERENCE', 'EXACT', c
    m = B.modifiers.new('Keep the paint smooth', 'DATA_TRANSFER'); m.object = ref; m.use_loop_data = True; m.data_types_loops = {'CUSTOM_NORMAL'}; m.loop_mapping = 'POLYINTERP_NEAREST'

def caps(sc, col):
    O = sc.objects; from wheel import frame
    gold = None
    for ax in ('Front', 'Rear'):
        for s in 'LR':
            H = O[f'Hub_{ax}{s}']; M = frame(H, s); parts = shield(sc, .455, False, False); q = 1 if s == 'L' else -1
            for k, me, m in parts:
                gold = gold or m; me.transform(M @ Matrix(((q, 0, 0, 0), (0, 1, 0, -.6), (0, 0, 1, 82.75), (0, 0, 0, 1)))); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); put(f'Cap_{k}_{ax}{s}', me, m, H, col, .02 if k == 'Wolf' else .6)
            me = O[f'Badge_{ax}{s}'].data; me.materials.clear(); me.materials.append(bpy.data.materials['Emblem | black enamel']); ring = mesh('_i', [lathe(Vector((0, 0, 0)), Vector((0, 0, 1)), [(81.6, 16.7), (82.8, 16.7), (83.2, 17.1), (83.2, 17.6), (82.8, 18.0), (81.6, 18.0)], 96, True)]); ring.transform(M); bm = bmesh.new(); bm.from_mesh(ring); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ring); bm.free(); put(f'Cap_Ring_{ax}{s}', ring, gold, H, col)

def back(sc, col):
    O = sc.objects; steel = material('Lettering | satin steel', (.88, .88, .89), .30, 1., .05, 150); T = tree(O['Tail_Band']); p, s, up, n = seat(T, (3, 0, .8475), (-1, 0, 0), (0, 1, 0))
    def on(x, y, z): q, m, *_ = T.ray_cast(p + s * x + up * y + n * .03, -n); m = m if m.dot(n) > 0 else -m; return q + m * (-.0008 + .0032 * z)
    put('Rear_Name', warp(text(' '.join(NAME), height=.024, spacing=1.5, bevel=.013), on), steel, O['CAR_Body'], col)
    L = O['Louvre_5']; T = tree(L); p, s, up, n = seat(T, (1.556, 0, 2), (0, 0, -1), (0, 1, 0)); w, h, k, lean = 52., 17., 7., math.radians(24)                  # wedge that faces the viewer behind the car
    u2, n2 = up * math.cos(lean) + n * math.sin(lean), n * math.cos(lean) - up * math.sin(lean); mid = p + n * (h * math.sin(lean) + .6) * .001
    def at(u, v, z):
        q = mid + (s * u + u2 * v + n2 * z) * .001
        if z >= 0: return q
        hit = T.ray_cast(q + n * .05, -n)[0]; return (hit or T.find_nearest(q)[0]) - n * .001
    ring = [(-w + k, -h), (w - k * 1.7, -h), (w - k * .7, -h + k * .7), (w, h - k), (w - k * .4, h - k * .3), (w - k, h), (-w + k * 1.7, h), (-w + k * .7, h - k * .7), (-w, -h + k), (-w + k * .4, -h + k * .3)]
    par = L.parent; put('V10_Plate', warp(mesh('_p', [loft(ring, [(3, -1), (.3, -1), (0, .2), (0, 2.6), (.5, 3.1), (1.6, 3.1), (2.1, 2.6), (2.1, 2.3), (2.4, 2.0), (3.2, 2.0)], False)]), at), material('Plate | brushed aluminium', (.70, .70, .71), .34, 1.), par, col)
    put('V10_Letters', warp(text('V10', height=19, spacing=1.08), lambda x, y, z: at(x - 14, y, 1.7 + 1.5 * z)), material('Emblem | black enamel', (.006, .006, .007), .1), par, col); put('V10_Size', warp(text('5.2', height=10, spacing=1.05), lambda x, y, z: at(x + 31, y - 4.4, 1.7 + 1.5 * z)), material('Emblem | red enamel', (.6, .006, .006), .12), par, col)
def build(sc, col): nose(sc, col); caps(sc, col); back(sc, col)
