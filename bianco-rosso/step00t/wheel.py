"""Hubs, floating discs and brakes of 00T. Everything is made in the axle frame (mm, see config.py) and set on both sides."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
import engine
from susp import lathe, rod, bar, mesh
from config import *
from parts import *
def solid(sc, me, parts, op, mat=None):
    """Fast exact boolean for closed parts (separate solids may overlap each other: they are joined one after the other)."""
    sc = bench(); a = bpy.data.objects.new('_a', me); sc.collection.objects.link(a); a.data.materials.append(mat) if not a.data.materials else None; b = bpy.data.objects.new('_b', mesh('_b', parts)); b.data.materials.append(mat); sc.collection.objects.link(b)
    m = a.modifiers.new('u', 'BOOLEAN'); m.operation, m.solver, m.object = op, 'MANIFOLD', b; m.material_mode = 'TRANSFER'; r = worked(a)
    for o in (a, b): d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    bm = bmesh.new(); bm.from_mesh(r); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4); bm.to_mesh(r); bm.free(); assert len(r.vertices), 'empty boolean'; return r
def cut(sc, me, parts, mat): return solid(sc, me, parts, 'DIFFERENCE', mat)
def fuse(name, parts, sc, first=1):
    """Join closed parts into one solid; the first `first` parts do not touch each other."""
    me = mesh(name, parts[:first]); i = first
    while i < len(parts): n = len(parts) - i if first > 1 else 1; me = solid(sc, me, parts[i:i + n], 'UNION'); i += n
    me.materials.clear(); return me
V = lambda x, y, o: Vector((x, y, o)); TAU = 2 * math.pi

def frame(hub, side):
    """Axle frame -> world. The right side is the mirror image of the left one."""
    c = hub.matrix_world.translation; s = -1 if side == 'L' else 1
    M = Matrix(((1, 0, 0), (0, 0, s), (0, 1, 0))).to_4x4() * .001; M[3][3] = 1; M.translation = c; return M
def ring(prof, n=128): return lathe(V(0, 0, 0), V(0, 0, 1), prof, n, ring=True)
def turn(prof, n=128): return lathe(V(0, 0, 0), V(0, 0, 1), prof, n)
def at(r, deg, o): a = math.radians(deg); return V(r * math.cos(a), r * math.sin(a), o)
def cyl(r, deg, o0, o1, rad, n=24, c=.6): return rod(at(r, deg, o0), at(r, deg, o1), rad, n, c)
def plug(r, deg, o0, o1, rad, c, n=20):
    """Drill with a chamfer at the outer end."""
    p = at(r, deg, o0); return lathe(p, p + V(0, 0, 1), [(0, rad), (o1 - o0 - c, rad), (o1 - o0 + 1, rad + c + 1)], n)
def hexkey(p, d, r, depth): return lathe(p + d * -depth, p + d, [(0, r), (depth + 2, r)], 6)

def hub_parts(sc):
    steel, race, dark = material('Hub | machined steel', (.58, .57, .56), .28, 1.), material('Bearing | ground steel', (.62, .62, .63), .16, 1., .04, 90), material('Seal | black rubber', (.012, .012, .013), .55)
    five = [90 + 36 + 72 * i for i in range(5)]
    body = fuse('_h', [turn([(-54, 34), (-53, 37.5), (-23, 37.5), (-22.6, 38), (-21.8, 47), (-20.5, 48), (8, 46.5), (13, 50), (15.4, 58), (16, 74), (17, 75), (30.6, 75), (31.8, 73.8), (31.8, 36.4), (32.6, 35.7), (38.2, 35.7), (39.2, 34.7), (39.2, 27.4), (45.4, 27.4), (46.4, 26.4)])], sc)
    tools = [lathe(V(0, 0, 0), V(0, 0, 1), [(28.5, 20.0), (29, 20.4), (45.2, 20.4), (48, 23.2)], 64)] + [plug(56, a, 5, 31.8, 7.1, 1.2, 28) for a in five] + [cyl(56, a + 36, 5, 40, 10.5, 32) for a in five]
    body = cut(sc, body, tools, steel)
    nut = fuse('_n', [lathe(V(0, 0, 0), V(0, 0, 1), [(29.2, 17.6), (30, 18.8), (31.6, 18.8), (32, 17.2), (41.4, 17.2), (42, 16.4)], 6), turn([(29.2, 18.6), (29.6, 19.6), (31.2, 19.6), (31.6, 19)], 64)], sc)
    nut = cut(sc, nut, [turn([(28, 10.7), (50, 10.7)], 48)], steel)
    shaft = fuse('_s', [turn([(29.1, 9.6), (29.6, 10.5)] + [(30 + .75 * i, 10.5 - .55 * (i % 2)) for i in range(21)] + [(46, 10.4), (47, 9.4)], 48)], sc); shaft = cut(sc, shaft, [turn([(45, .8), (46, 1.2), (47.2, 3)], 32)], steel)
    bearing = [fuse('_b', [ring([(-35.7, 39.4), (-35.7, 62), (-35, 62.8), (-24.8, 62.8), (-24, 62), (-24, 53.4), (-25, 52.6), (-25, 39.4)])], sc), fuse('_c', [ring([(-24.95, 40.6), (-24.95, 51.8), (-23.6, 51.6), (-22.7, 50.4), (-23.2, 40.2)])], sc)]
    bearing[0] = cut(sc, bearing[0], [plug(58.2, a, -40, -24, 1.8, .5) for a in range(0, 360, 60)], race)
    return engine.join('_hub', [(body, steel), (nut, race), (shaft, race)]), engine.join('_bearing', [(bearing[0], race), (bearing[1], dark)]), [steel, race, race], [race, dark]

def lug_parts(sc, floor=56.):
    out = []
    for i in range(5):
        a = 126 + 72 * i; p, d = at(56, a, 0), V(0, 0, 1); prof = [(12, 4.8), (13, 5.9)] + [(14 + .75 * k, 6.55 - .6 * (k % 2)) for k in range(33)] + [(39, 6.5), (floor - 1.2, 6.5), (floor - .3, 7.3)]
        head = lathe(p, p + d, [(floor - .2, 9.4), (floor + 10.6, 9.4), (floor + 12, 8.2)], 6); wash = lathe(p, p + d, [(floor - .2, 10.2), (floor + .2, 10.6), (floor + 1.8, 10.6), (floor + 2.6, 9.4)], 40)
        out.append((fuse('_l', [lathe(p, p + d, prof, 24), wash, head], sc), None))
    return engine.join('_lugs', out)

def disc_parts(sc, ax, steel):
    c = ROTOR[ax]; R, r0, (a, b), t, rows = c['R'], c['r'], c['o'], c['plate'], c['rows']; core, hat, pin = material('Brake disc | cast core', (.36, .35, .34), .55, 1., .06, 300, .00005), material('Disc bell | grey anodised', (.56, .56, .57), .38, 1., .025, 400), material('Hub | machined steel', (.58, .57, .56), .28, 1.)
    n = 160; ch = 1.; swirl = lambda r: 26 * ((r - r0) / (R - r0)) ** 1.15; pitch = 360 / VANES; inner = r0 + 11
    faces = [ring([(a, r0 + ch), (a, R - ch), (a + ch, R), (a + t, R), (a + t, r0), (a + ch, r0)], n), ring([(b - t, r0), (b - t, R), (b - ch, R), (b, R - ch), (b, r0 + ch), (b - ch, r0)], n)]
    vanes = []
    for i in range(VANES):
        P = [(r, i * pitch + swirl(r)) for r in np.linspace(inner, R - 2.5, 7)]; V_, F_ = [], []
        for k, (r, g) in enumerate(P):
            w = math.degrees((2.0 + 1.1 * math.sin(math.pi * k / 6)) / r); V_ += [at(r, g + s * w, o) for s, o in ((-1, a + t - 1), (1, a + t - 1), (1, b - t + 1), (-1, b - t + 1))]
        for k in range(6): F_ += [(4 * k + j, 4 * k + (j + 1) % 4, 4 * k + 4 + (j + 1) % 4, 4 * k + 4 + j) for j in range(4)]
        vanes.append((V_, F_ + [(3, 2, 1, 0), (24, 25, 26, 27)]))
    body = fuse('_d', faces + vanes, sc, 2); cuts = []
    for j, r in enumerate(rows):                                               # each hole lies half way between two vanes; every row skips where the next one drills
        for i in range(VANES):
            if (i + j) % 2: continue
            g = (i + .5) * pitch + swirl(max(r, r0)); p = at(r, g, 0); cuts.append(lathe(p, p + V(0, 0, 1), [(a - 1, 4.0), (a + .7, 2.7), (b - .7, 2.7), (b + 1, 4.0)], 20))
    rb = r0 - 2; w = r0 - 128.; bob = [360 / BOBBINS * i + 9 for i in range(BOBBINS)]; mid = b - 6
    body = cut(sc, body, cuts + [cyl(rb, g, a - 3, b + 3, 7.4, 40, .2) for g in bob], core)
    five = [126 + 72 * i for i in range(5)]
    bell = fuse('_e', [ring([(32.2, 36.2), (32.2, 95), (30, 99.5 + min(w, 0) * .5), (b + 7, 107.5 + w), (b + 2, 110 + w), (b - 1.4, 110.5 + w), (b - 9.6, 110.5 + w), (b - 10, 111.1 + w), (b - 10, r0 - 2.6), (b - 9, r0 - 1.6), (b - 2, r0 - 1.6), (b - 1, r0 - 2.6), (b - 1, 115.2 + w), (b + 4, 114 + w), (b + 8, 112 + w), (34, 104 + w * .5), (38.6, 99.5), (39.6, 97.5), (39.6, 82), (39.0, 81.2), (38.2, 80), (38.2, 74.5), (39.0, 73.4), (39.6, 72.6), (39.6, 37.2), (38.6, 36.2)], n)], sc)
    slots = []
    for g in bob: q = at(106 + w, g + 18, b + 13); d = at(1, g + 18, 0); slots.append(lathe(q - d * 16, q + d * 16, [(0, 6.2), (32, 6.2)], 28))                # cooling windows in the bell wall
    bell = cut(sc, bell, slots + [plug(56, g, 25, 39.6, 7.6, .8, 32) for g in five] + [plug(89, g + 9, 25, 39.6, 3.4, 1.0, 24) for g in range(0, 360, 36)] + [plug(56, g + 36, 25, 39.6, 3.3, 3.2, 24) for g in five] + [cyl(rb, g, b - 14, b + 3, 7.4, 40, .2) for g in bob], hat)
    B = []
    for g in bob:
        p = at(rb, g, 0); u = lathe(p, p + V(0, 0, 1), [(b - 13.4, 5.6), (b - 13, 6.0), (b - 12, 7.15), (b - .5, 7.15), (b + .1, 6.5)], 40); B.append((cut(sc, fuse('_p', [u], sc), [hexkey(p + V(0, 0, b + .1), V(0, 0, 1), 3.4, 3)], pin), pin))
    B += [(mesh('_z', [lathe(p, p + V(0, 0, 1), [(b + .14, 6.9), (b + .14, 8.7), (b + .3, 8.9), (b + .55, 8.8), (b + .55, 6.9)], 40, True)]), pin) for g in bob for p in [at(rb, g, 0)]]
    screws = [(cut(sc, fuse('_q', [lathe(p, p + V(0, 0, 1), [(33.4, 2.7), (36.2, 2.7), (38.7, 5.2), (39.2, 5.4)], 28)], sc), [hexkey(p + V(0, 0, 39.2), V(0, 0, 1), 2.1, 2)], pin), pin) for g in five for p in [at(56, g + 36, 0)]]
    # friction faces are machined steel, everything between them stays cast
    body.materials.clear(); body.materials.append(steel); body.materials.append(core)
    for f in body.polygons:
        z, r = f.center.z, math.hypot(f.center.x, f.center.y); f.material_index = 0 if abs(f.normal.z) > .3 and (z > b - 1.5 or z < a + 1.5) else 1
    bm = bmesh.new(); mats = [steel, core, hat, pin]
    for me, idx in [(body, None), (bell, 2)] + [(m, 3) for m, _ in B + screws]:
        k = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        if idx is not None:
            for f in bm.faces[k:]: f.material_index = idx
    out = bpy.data.meshes.new('_disc'); bm.to_mesh(out); bm.free(); return out, mats

def polar(q, r, o, c): g = math.radians(c['angle']) + q / c['rm']; return V(r * math.cos(g), r * math.sin(g), o)
def plate(c, outline, o0, o1, holes=()):
    """Flat piece between o0 and o1; outline in (q, r)."""
    n = len(outline); return [polar(q, r, o, c) for o in (o0, o1) for q, r in outline], [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
def face_o(c, q, r): return c['o'][1] - 3.5 * ((r - c['rm']) / 50) ** 2 - 4.5 * (q / c['L']) ** 2

def caliper_parts(sc, ax, side):
    import caliper as cast
    c = CAL[ax]; d = np.load(cast.A / f'caliper_{ax}.npz'); me = bpy.data.meshes.new('_c'); g = math.radians(c['angle']); me.from_pydata([V(x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g), o) for x, y, o in d['V'].tolist()], [], d['F'].tolist()); me.update()
    R, a, b = c['rotor']; steel, alu = material('Bolt | zinc steel', (.60, .58, .54), .28, 1., .06, 200), material('Piston | hard anodised', (.30, .27, .22), .30, 1.); flip = -1 if side == 'L' else 1      # letters read clockwise on both sides of the car
    red = material('Caliper | gloss red cast', (.560, .004, .003), .27, 0., .05, 40, .00004, Coat_Weight=.8, Coat_Roughness=.07); white = material('Caliper | white letters', (.80, .80, .78), .35)
    word = warp(text(' '.join(NAME), width=c['text'], spacing=1.08), lambda x, y, z: polar(flip * x, c['rm'] + y, face_o(c, x, c['rm'] + y) - .5 + 1.3 * z, c))
    small = []
    for s in (-1, 1):
        for r in c['bolts']:
            q = s * c['ends']; p = polar(q, r, 0, c); z = V(0, 0, 1); o1 = c['o'][1] - 13.5; head = lathe(p, p + z, [(o1 + .05, 7.9), (o1 + .3, 8.25), (o1 + 1.4, 8.25), (o1 + 1.7, 7.6), (o1 + 8.2, 7.6), (o1 + 9, 6.8)], 40)
            small.append((cut(sc, fuse('_s', [head], sc), [hexkey(p + z * (o1 + 9), z, 4.1, 4.5)], steel), steel))
    e = c['L']; t = (polar(e + 1, 0, 0, c) - polar(e, 0, 0, c)); t = Vector((-math.sin(g + e / c['rm']), math.cos(g + e / c['rm']), 0)); z = V(0, 0, 1)
    for o in (a - 26, b + 24):                                                # bleed nipples on the upper end, rubber caps on them
        t2 = t if ax == 'Front' else Vector((math.sin(g - e / c['rm']), -math.cos(g - e / c['rm']), 0)); p = polar(e if ax == 'Front' else -e, c['rm'] + 4, o, c)
        small.append((fuse('_v', [lathe(p, p + t2, [(-3, 4), (3.2, 4), (3.6, 3.6), (3.6, 2.6), (6, 2.6)], 6)], sc), steel)); small.append((fuse('_w', [lathe(p, p + t2, [(5.9, 3.0), (6.1, 3.7), (13, 3.5), (15, 2.6), (15.6, 1.2)], 24)], sc), material('Seal | black rubber', (.012, .012, .013), .55)))
    P1 = c['pad'][1]; tab = 16 if ax == 'Rear' else 26; pr = P1 + 7.
    for q in (-tab, tab): small.append((fuse('_r', [rod(polar(q, pr, a - 19, c), polar(q, pr, b + 19, c), 2.6, 24, .4)], sc), steel))      # pad pins
    leaf = [(q, pr + 3.0 + (.0 if abs(q) > tab - 5 else 0)) for q in np.linspace(-tab - 5, tab + 5, 15)]
    spring = [polar(q, r + dr, o, c) for q, r in leaf for dr, o in ((0, a + 5), (0, b - 5), (.8, b - 5), (.8, a + 5))]; F = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(14) for j in range(4)] + [(3, 2, 1, 0), (56, 57, 58, 59)]
    small.append((mesh('_f', [(spring, F)]), steel))
    body = me; body.materials.clear()
    for q in c['pistons']:
        for s in (0, 1):
            p = polar(q, c['rp'], 0, c); z0, z1 = (b + 14.1, b + 28.5) if s else (a - 14.1, a - 28.5); d_ = V(0, 0, 1 if s else -1); q0 = p + V(0, 0, z0)
            small.append((cut(sc, fuse('_k', [lathe(q0, q0 + d_, [(0, c['bore'] - 1.2), (.8, c['bore'] - .15), (14.4, c['bore'] - .15)], 64)], sc), [lathe(q0 - d_, q0 + d_, [(0, c['bore'] - 5), (10, c['bore'] - 5)], 48)], alu), alu))
    return engine.join('_cal', [(body, red), (word, white)] + small), [red, white] + [m for _, m in small]

def upright_parts(sc, ax):
    import caliper as cast
    d = np.load(cast.A / f'upright_{ax}.npz'); me = mesh('_u', [([Vector(v) for v in d['V'].tolist()], [tuple(f) for f in d['F'].tolist()])]); iron, steel = material('Upright | cast aluminium', (.42, .42, .43), .50, 1., .05, 120, .00009), material('Bolt | zinc steel', (.60, .58, .54), .28, 1., .06, 200); z0 = CAL[ax]['boss'] - 15.3; bolts = []
    for x, y in cast.lugs(ax): p, k = V(x, y, z0), V(0, 0, -1); bolts.append((fuse('_b', [lathe(p, p + k, [(.05, 10.4), (.4, 10.8), (1.8, 10.8), (2.2, 10.4)], 40), lathe(p, p + k, [(1.8, 8.2), (8.6, 8.2), (9.4, 7.3)], 6)], sc), steel))
    return engine.join('_up', [(me, iron)] + bolts), [iron] + [steel] * 2

def pad_parts(sc, ax):
    c = CAL[ax]; R, a, b = c['rotor']; r0, r1, h = c['pad']; tab = 16 if ax == 'Rear' else 26; pr = r1 + 7.; fric, back = material('Brake pad | friction', (.045, .042, .040), .85, 0., .08, 260, .00012), material('Brake pad | backing plate', (.16, .16, .165), .45, 1., .08, 90); out = []
    arc = lambda q0, q1, r, n: [(q, r) for q in np.linspace(q0, q1, n)]
    shoe = [(-h + 3, r0)] + arc(-h + 5, h - 5, r0, 12) + [(h - 3, r0), (h, r0 + 3), (h, r1 - 3), (h - 3, r1)] + arc(h - 5, -h + 5, r1, 12) + [(-h + 3, r1), (-h, r1 - 3), (-h, r0 + 3)]
    k = 7.5 if ax == 'Front' else 5.5
    base = [(-h - 1.5, r0 - 1.5)] + arc(-h + 3, h - 3, r0 - 1.5, 12) + [(h + 1.5, r0 - 1.5), (h + 1.5, r1 - 2)] + [(h - 2, r1 + 1)] + [(tab + k, r1 + 1), (tab + k - 1.5, r1 + 12), (tab - k + 1.5, r1 + 12), (tab - k, r1 + 1)] + arc(tab - k - 3, -tab + k + 3, r1 + 1, 6) + [(-tab + k, r1 + 1), (-tab + k - 1.5, r1 + 12), (-tab - k + 1.5, r1 + 12), (-tab - k, r1 + 1), (-h + 2, r1 + 1), (-h - 1.5, r1 - 2)]
    for s in (0, 1):
        z = (b + RUN, b + 10.5, b + 14) if s else (a - RUN, a - 10.5, a - 14); f, p = [mesh('_x', [plate(c, l, min(u), max(u))]) for l, u in ((shoe, z[:2]), (base, z[1:]))]
        f = cut(sc, f, [plate(c, [(-1.6, r0 - 5), (1.6, r0 - 5), (1.6, r1 + 5), (-1.6, r1 + 5)], min(z[0], z[0] + (8 if s else -8)) - (3 if s else 0), max(z[0], z[0] + (8 if s else -8)) + (0 if s else 3))], fric)          # wear groove
        p = cut(sc, p, [rod(polar(q, pr, a - 40, c), polar(q, pr, b + 40, c), 3.1, 24, .1) for q in (-tab, tab)], back)
        out += [(f, fric), (p, back)]
    return engine.join('_pads', out), [m for _, m in out]
RUN = .5

def build(sc, col):
    O = sc.objects; hub, bearing, hm, bm_ = hub_parts(sc); lugs = lug_parts(sc); chrome = O['Lugs_FrontL'].data.materials[0]
    for ax in ('Front', 'Rear'):
        pads, pm = pad_parts(sc, ax); up, um = upright_parts(sc, ax)
        for s in 'LR':
            H, K = O[f'Hub_{ax}{s}'], O[f'Knuckle_{ax}{s}']; M = frame(H, s); disc, dm = disc_parts(sc, ax, turned(H)) if s == 'L' else (disc_l.copy(), [turned(H)] + dm[1:]); disc_l = disc.copy() if s == 'L' else None; cal, cm = caliper_parts(sc, ax, s)
            for name, src, mats, par, ang in ((f'Hub_Face_{ax}{s}', hub.copy(), hm, H, .5), (f'Hub_Bearing_{ax}{s}', bearing.copy(), bm_, K, .5), (f'Lugs_{ax}{s}', lugs.copy(), [chrome] * 5, H, .5), (f'Disc_{ax}{s}', disc, dm, H, .5), (f'Caliper_{ax}{s}', cal, cm, K, .7), (f'Pads_{ax}{s}', pads.copy(), pm, K, .6), (f'{ax}_Upright_{s}', up.copy(), um, K, .7)):
                src.transform(M)
                if s == 'R': src.flip_normals()
                o = put(name, src, mats, par, col, ang)
                if name.startswith('Caliper') or 'Upright' in name:                                # the casting is rounded everywhere: no hard edges in its paint
                    sharp = np.zeros(len(o.data.edges), bool); o.data.attributes['sharp_edge'].data.foreach_get('value', sharp); cast = np.zeros(len(o.data.edges), bool); idx = {e.key: e.index for e in o.data.edges}
                    for f in o.data.polygons:
                        if f.material_index == 0: cast[[idx[k] for k in f.edge_keys]] = True
                    o.data.attributes['sharp_edge'].data.foreach_set('value', sharp & ~cast)
