"""00S engine: a V10 that really turns. 90 degree V, five throws, two rods on each pin, four cams, forty valves.
CAR_Control: engine_turns (crank revolutions, key this), engine_auto (revolutions per second, keeps turning), cutaway (1 = left bank and crankcase cut open), engine_fire (combustion glow).
Everything follows one angle, `theta` on ENGINE. Pistons, rods and valves come from the exact crank and cam geometry, nothing is keyed.
Bore 84.5 mm and the firing order 1-6-5-10-2-7-3-8-4-9 follow the 5.2 V10; stroke, rods and valve gear are sized to fit this car."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
import susp
from susp import lathe, rod, bar, helix

ZC, X0, PITCH = .495, .8955, .115                     # crank height, first cylinder, cylinder spacing
R, ROD, CROWN, BORE = .042, .150, .029, .04225
DECK = R + ROD + CROWN + .001
STAG = .0113                                          # the two rods of a pin sit side by side
FIRE = {0: 0, 4: 144, 1: 288, 2: 432, 3: 576}         # throw -> crank angle at which its right cylinder fires; the left one follows 90 degrees later
TILT, LV, RB, LIFT, C0, EXP = math.radians(11), .1022, .015, .009, math.cos(math.radians(75)), 1.5
BASE = .352                                           # joint between head and cam cover, along the bank
FRONT, BACK = .838, 1.425                             # block faces
INNER = [(-.0802, .20), (.0802, .20), (.0802, .3535), (.060, .3995), (-.060, .3995), (-.0802, .3535)]     # room taken by head and cam gear, seen from the front
OLD = ['Engine_Block'] + [f'{n}_{s}' for s in 'LR' for n in ('Cam_Cover', *[f'Coil_{i}' for i in range(5)])] + ['Oil_Cap']     # stand-ins that are replaced
CUT_HIDES = ['Plenum'] + [f'{n}_{s}' for s in 'LR' for n in ('Throttle', *[f'Runner_{i}' for i in range(5)])]
S2 = math.sqrt(.5)
bank = lambda q: Matrix(((1, 0, 0), (0, S2, q * S2), (0, -q * S2, S2))).to_4x4()                       # local z = along the cylinders, local x = along the car
def place(q, x=0.): M = bank(q); M.translation = (x, 0, ZC); return M
def lift(a): return LIFT * max(0., (math.cos(a) - C0) / (1 - C0)) ** EXP

# ---------- solids
def move(part, M): return [M @ Vector(v) for v in part[0]], part[1]
def prism(poly, x0, x1):
    """Outline in (y, z) pushed along x."""
    n = len(poly); return [Vector((x, *p)) for x in (x0, x1) for p in poly], [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
def disc(y, z, r, n=48): return [(y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def hull(pts):
    p = sorted(set((round(a, 6), round(b, 6)) for a, b in pts)); c = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); out = []
    for seq in (p, p[::-1]):
        h = []
        for q in seq:
            while len(h) > 1 and c(h[-2], h[-1], q) <= 0: h.pop()
            h.append(q)
        out += h[:-1]
    return out
def boolean(sc, me, parts, mat, op='DIFFERENCE'):
    """Cut parts out of me; the new faces take the cutter's material."""
    a = bpy.data.objects.new('_a', me); b = bpy.data.objects.new('_b', susp.mesh('_b', parts)); b.data.materials.append(mat)
    for o in (a, b): sc.collection.objects.link(o)
    m = a.modifiers.new('u', 'BOOLEAN'); m.operation, m.solver, m.use_self, m.object, m.material_mode = op, 'EXACT', True, b, 'TRANSFER'; bpy.context.view_layer.update()
    r = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for o in (a, b): d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    bm = bmesh.new(); bm.from_mesh(r); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5); bm.to_mesh(r); bm.free(); return r
def join(name, groups):
    """One mesh from [(mesh, material)], each keeping its own material."""
    bm = bmesh.new(); mats = []
    for me, mat in groups:
        k = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table(); mats.append(mat)
        for f in bm.faces[k:]: f.material_index = len(mats) - 1
    r = bpy.data.meshes.new(name); bm.to_mesh(r); bm.free(); [r.materials.append(m) for m in mats]; return r

def lobe(x, w, nose, n=72):
    """Cam lobe for a flat bucket: the outline is the envelope of the lift curve, so cam and bucket always touch."""
    P = []
    for i in range(n):
        a = -math.pi + 2 * math.pi * i / n; h = 1e-4; H = RB + lift(a); d = (lift(a + h) - lift(a - h)) / (2 * h); g = nose + a; P.append((H * math.cos(g) - d * math.sin(g), H * math.sin(g) + d * math.cos(g)))
    return prism(P, x - w / 2, x + w / 2)

def meshes(sc, M):
    """Shared parts, each in its own frame."""
    F = lambda name, parts: susp.fuse(name, parts, sc); X = Vector((1, 0, 0)); Z = Vector((0, 0, 1)); out = {}
    top, bot = CROWN, -.020; g = lambda z: [(top - z - .0008, .0416), (top - z - .0008, .0380), (top - z + .0008, .0380), (top - z + .0008, .0416)]
    prof = [(top - .020, .004), (top - .020, .030), (top - .017, .0345), (0 + top - bot, .0345), (top - bot, .0413), (top - .0135 + .0025, .0413), (top - .0135 + .002, .0416)]
    rings = (.0245, .0200, .0155); body = [(top, .0)]
    # crown at t = 0, measured downwards
    P = [(.009, .004), (.009, .029), (.012, .0345), (top - bot, .0345), (top - bot, .0412), (.018, .0412)]
    for z in sorted(rings): t = top - z; P += [(t + .0008, .0414), (t + .0008, .0382), (t - .0008, .0382), (t - .0008, .0414)]
    P += [(.0012, .0414), (0, .0402)]
    crown = lathe((0, 0, top), (0, 0, 0), P, 64); boss = [rod((q * .0135, 0, 0), (q * .0365, 0, 0), .0150, 32) for q in (-1, 1)]; pis = F('p', [boss[0], boss[1], crown])
    pis = boolean(sc, pis, [rod((-.05, 0, 0), (.05, 0, 0), .0101, 32, .0002)], M['machined'])
    sink = max(lift(t / 2 - peak(1, 0, e) + 2 * math.pi * k) - (R + ROD - piston(1, 0, t)[0]) * math.cos(TILT) for e in (-1, 1) for t in np.radians(np.arange(270, 451)) for k in (0, 1))
    down = Matrix.Translation((0, 0, -(R + ROD))); pis = boolean(sc, pis, [move(rod((w, 0, -.0015 - sink - .0013), (w, 0, .03), .0180, 40, .0002), down @ seat(0, e)) for e in (-1, 1) for w in (-.0175, .0175)], M['machined'])
    seal = [lathe((0, 0, z + .0007), (0, 0, z), [(0, .0386), (.0014, .0386), (.0014, .0420), (0, .0420)], 64, True) for z in rings]
    out['Piston'] = join('Piston', [(pis, M['machined']), (F('r', seal[:1]), M['steel']), (F('r', seal[1:2]), M['steel']), (F('r', seal[2:]), M['dark']), (F('w', [lathe((-.0355, 0, 0), X, [(0, .0060), (0, .0098), (.071, .0098), (.071, .0060)], 32, True)]), M['steel'])])
    W = .0100; ring = lambda z, ri, ro, w: lathe((-w, 0, z), (0, 0, z), [(0, ri), (0, ro - .001), (.001, ro), (2 * w - .001, ro), (2 * w, ro - .001), (2 * w, ri)], 48, True)
    beam = prism([(-.0085, -.0125), (.0085, -.0125), (.0125, -ROD + .0245), (-.0125, -ROD + .0245)], -.0070, .0070)
    r = F('rod', [beam, ring(0, .0102, .0160, .0090), ring(-ROD, .0223, .0292, W), *[rod((0, q * .0268, -ROD - .013), (0, q * .0268, -ROD + .013), .0052, 16) for q in (-1, 1)]])
    r = boolean(sc, r, [prism([(-.0050, -.022), (.0050, -.022), (.0080, -ROD + .036), (-.0080, -ROD + .036)], q * .0060 - .0035, q * .0060 + .0035) for q in (-1, 1)], M['forged'])
    out['Rod'] = join('Rod', [(r, M['forged'])])
    for k, rv in (('Intake', .0160), ('Exhaust', .0137)):                     # pair of valves with buckets; origin at the seat, stem along local z
        v = []
        for q in (-1, 1): c = Vector((q * .0175, 0, 0)); v += [(F('v', [lathe(c - Z * .0015, c + Z, [(0, rv - .001), (.0006, rv), (.0022, rv), (.0045, rv * .72), (.0085, rv * .40), (.015, .0030), (.030, .0026), (LV - .0035, .0026), (LV - .0030, .0022)], 40)]), M['valve' if k == 'Intake' else 'hot'])]
        for q in (-1, 1): c = Vector((q * .0175, 0, LV)); v += [(F('b', [lathe(c, c - Z, [(0, .0130), (.0006, .0143), (.020, .0143), (.020, .0128), (.0032, .0128), (.0032, .0010)][::-1], 40)]), M['steel'])]
        out[k] = join(k + '_Valves', v)
    out['Spring'] = join('Valve_Springs', [(F('s', [helix((q * .0175, 0, 0), (q * .0175, 0, .0445), .0095, .0014, 6, 8, 24)]), M['spring']) for q in (-1, 1)])
    u = lathe((0, 0, 0), (0, 0, -1), [(0, .012), (.0006, .028), (.002, .034), (.0045, .030), (.006, .014)], 32); out['Flame'] = join('Flame', [(F('f', [u]), M['flame'])])
    # crankshaft about the origin, throw 0 with its pin straight up
    webs = []; mains = [(FRONT - .066, X0 - .0435)] + [(X0 + PITCH * i + .0435, X0 + PITCH * (i + 1) - .0435) for i in range(4)] + [(X0 + 4 * PITCH + .0435, 1.433)]
    parts = [rod((mains[0][0], 0, 0), (FRONT + .004, 0, 0), .0195, 40)] + [rod((a - .004, 0, 0), (b + .004, 0, 0), .0260, 48) for a, b in [(FRONT + .0055, mains[0][1])] + mains[1:]]
    for i in range(5):
        a = math.pi / 4 - math.radians(FIRE[i]); e = lambda r, d=0.: (r * math.cos(a + d), r * math.sin(a + d)); x = X0 + PITCH * i; parts.append(rod((x - .025, *e(R)), (x + .025, *e(R)), .0221, 40))
        w = hull(disc(*e(R), .0275, 40) + disc(0, 0, .034, 40) + [e(.0700, math.pi + d) for d in np.linspace(-1.05, 1.05, 24)])
        for q in (-1, 1): webs.append(prism(w, x + q * .0333 - .0098, x + q * .0333 + .0098))
    out['Crankshaft'] = join('Crankshaft', [(F('c', webs + parts), M['crank'])])
    teeth = prism([(r * math.cos(t), r * math.sin(t)) for i in range(96) for t, r in ((2 * math.pi * i / 96, .0752), (2 * math.pi * (i + .25) / 96, .0790), (2 * math.pi * (i + .5) / 96, .0790), (2 * math.pi * (i + .75) / 96, .0752))], 1.4368, 1.4464)
    face = [lathe((1.4330, 0, 0), (2, 0, 0), [(0, .034), (.001, .036), (.003, .036), (.003, .0735), (.0215, .0735), (.0230, .072), (.0230, .046), (.017, .042), (.017, .020)], 64)] + [rod((1.445, .060 * math.cos(t), .060 * math.sin(t)), (1.4585, .060 * math.cos(t), .060 * math.sin(t)), .0042, 6, .0005) for t in np.arange(9) * 2 * math.pi / 9]
    out['Flywheel'] = join('Flywheel', [(F('f', [teeth] + face), M['steel'])])
    x = FRONT - .066; out['Crank_Pulley'] = join('Crank_Pulley', [(F('p', [lathe((x - .004, 0, 0), (2, 0, 0), [(0, .010), (0, .022), (.004, .024), (.004, .056), (.006, .060), (.010, .060), (.012, .056), (.014, .060), (.016, .056), (.018, .060), (.022, .060), (.024, .056), (.024, .026), (.027, .024)], 64)] + [rod((x - .012, 0, 0), (x + .001, 0, 0), .013, 6, .001)]), M['dark'])])
    return out

def housings(sc, M):
    """Block, heads and covers, each closed and cut open."""
    F = lambda name, parts, mat: join(name, [(susp.fuse(name, parts, sc), mat)]); T = {q: place(q) for q in (-1, 1)}; W = Matrix.Translation((0, 0, ZC)); xs = [X0 + PITCH * i for i in range(5)]
    slab = lambda q, poly, a, b: move(prism(poly, a, b), T[q]); rect = lambda u0, u1, s0, s1: [(u0, s0), (u1, s0), (u1, s1), (u0, s1)]
    solid = [move(prism(disc(0, 0, .0860, 40), FRONT, BACK), W)] + [slab(q, rect(-.058, .058, .02, DECK), FRONT, BACK) for q in (-1, 1)]
    solid += [move(prism(hull(disc(0, 0, .0935, 48)), BACK - .012, BACK + .070), W), move(prism(disc(0, 0, .1010, 48), BACK + .058, BACK + .070), W)]                        # clutch housing
    for q in (-1, 1): solid += [slab(q, rect(-.063, .063, DECK - .012, DECK), FRONT + .002, BACK - .002)] + [slab(q, rect(q * .056 - (.008 if q < 0 else 0), q * .056 + (.008 if q > 0 else 0), .075, DECK - .010), x - .004, x + .004) for x in [x + PITCH / 2 for x in xs[:4]]]
    solid += [move(bar((FRONT + .006, -.052, -.0905), (BACK - .080, .052, -.070), .003), W)] + [move(rod((x, y, -.0935), (x, y, -.085), .0045, 6, .0006), W) for x in np.linspace(FRONT + .02, BACK - .10, 8) for y in (-.044, .044)]
    block = F('b', solid, M['cast'])
    cav = [move(prism(disc(0, 0, .0790, 56), x - .0466, x + .0466), W) for x in xs]; line = [move(rod((FRONT - .01, 0, 0), (BACK + .02, 0, 0), .0264, 48, .0002), W), move(prism(disc(0, 0, .0815, 56), BACK + .0055, BACK + .08), W)]
    block = boolean(sc, block, cav + line, M['cast']); block = boolean(sc, block, [move(rod((x + q * -STAG, 0, .055), (x + q * -STAG, 0, DECK + .01), BORE, 64, .0002), T[q]) for q in (-1, 1) for x in xs], M['bore'])
    n = Vector((0, -S2, -S2)); C = T[-1]                                         # what the exhibition cut takes away: everything below-left of the left cylinder plane
    wedge = lambda a, b: [move(prism([(-.30, -.30), (0, -.30), (0, .60), (-.30, .60)], a, b), C)]                                                             # left bank: local -y points outwards
    knife = wedge(FRONT + .012, BACK - .010); H = {'Engine_Block_V10': (block, boolean(sc, block.copy(), knife, M['cut']))}
    roof = [(-.0415, DECK - .003), (.0415, DECK - .003), (.0415, DECK + .0028), (0, DECK + .0108), (-.0415, DECK + .0028)]
    for q, side in ((-1, 'Left'), (1, 'Right')):
        out = [(-.060, DECK + .0006), (.060, DECK + .0006), (.060, .285), (.080, .312), (.080, BASE - .0006), (-.080, BASE - .0006), (-.080, .312), (-.060, .285)]
        h = F('h', [slab(q, out, FRONT, BACK)], M['cast']); xc = [x + q * -STAG for x in xs]
        ch = susp.mesh('c', [move(prism(roof, x - .05, x + .05), T[q]) for x in xc]); ch = boolean(sc, ch, [move(rod((x, 0, DECK - .01), (x, 0, DECK + .03), .0413, 64, .0002), T[q]) for x in xc], M['bore'], 'INTERSECT')
        ch = [([v.co.copy() for v in ch.vertices], [tuple(p.vertices) for p in ch.polygons])]; h = boolean(sc, h, ch, M['bore'])
        wells = [slab(q, rect(-.0705, .0705, .3160, .36), FRONT + .012, BACK - .012)]
        for x in xc:
            for e in (-1, 1):                                                 # spring wells, bucket bores, stem guides
                V = T[q] @ seat(x, e)
                for w in (-.0175, .0175): wells += [move(rod((w, 0, .0495), (w, 0, .115), .0122, 24, .0002), V), move(rod((w, 0, .0660), (w, 0, .115), .0146, 32, .0002), V), move(rod((w, 0, .012), (w, 0, .06), .0035, 24, .0002), V), move(lathe((w, 0, -.004), (w, 0, 1), [(0, .0168 if e * q < 0 else .0145), (.0095, .0168 if e * q < 0 else .0145), (.0150, .0082), (.0215, .0035)], 32), V)]
        for e in (-1, 1): _, s, u = cam(q, e); wells.append(slab(q, disc(u, s, .0127, 32), FRONT + .003, BACK - .003))
        wells += [move(rod((x, 0, DECK - .002), (x, 0, DECK + .03), .0058, 24, .0002), T[q]) for x in xc] + [move(rod((x, 0, DECK + .0225), (x, 0, .36), .0084, 24, .0002), T[q]) for x in xc]
        h = boolean(sc, h, wells, M['bore']); H['Head_' + side] = (h, boolean(sc, h.copy(), knife, M['cut']) if q < 0 else None)
        # cam cover: the ribbed cover of the car, turned to the true bank angle and hollowed; it carries the coils
        src = sc.objects['Cam_Cover_' + 'RL'[q < 0]]; old = Matrix.Translation((0, q * .300, .740)) @ Matrix.Rotation(-q * math.radians(34), 4, 'X'); T0 = T[q] @ Matrix.Translation((0, 0, BASE + .034)) @ old.inverted()
        c = src.data.copy(); c.transform(Matrix.Translation((.0035, 0, 0)) @ T0 @ src.matrix_world); c.materials.clear(); c.materials.append(M['cover']); c = boolean(sc, c, [slab(q, [(-.0705, BASE - .01), (.0705, BASE - .01), (.0705, BASE + .012), (.060, BASE + .029), (-.060, BASE + .029), (-.0705, BASE + .012)], .852, 1.408)] + [slab(q, disc(cam(q, e)[2], cam(q, e)[1], .0127, 32), FRONT + .003, BACK - .003) for e in (-1, 1)], M['bore'])
        H['Cam_Cover_' + side] = (c, boolean(sc, c.copy(), knife, M['cut']) if q < 0 else None)
        plug = lambda x, p, n=24: move(lathe((x, 0, DECK + .0065), (x, 0, 1), p, n), T[q])
        H['Spark_Plugs_' + side] = (join('Plugs', [(susp.fuse('p', [plug(x, [(0, .0030), (.0004, .0048), (.0165, .0050), (.0170, .0074), (.026, .0074), (.0265, .0055)], 24) for x in xc], sc), M['steel']), (susp.fuse('p', [plug(x, [(.0267, .0030), (.0267, .0050), (.050, .0046), (.052, .0030), (.0600, .0030)]) for x in xc], sc), M['ceramic']), (susp.fuse('p', [plug(x, [(.0602, .0020), (.0602, .0068), (.108, .0068), (.110, .0050)]) for x in xc], sc), M['dark'])]), None)
        co = sc.objects['Coil_0_' + 'RL'[q < 0]]; g = []
        for x in xc: m = co.data.copy(); m.transform(Matrix.Translation((x - .955, 0, 0)) @ T0 @ co.matrix_world); g.append((m, M['gloss']))
        H['Coils_' + side] = (join('Coils', g), None)
        if q > 0: oil = lambda p: move(lathe((.9415, -.036, BASE + .054), (.9415, -.036, 1), p, 40), T[q]); H['Oil_Filler'] = (join('Oil_Filler', [(susp.fuse('o', [oil([(0, .021), (.024, .021), (.0245, .0290), (.026, .0305), (.034, .0305), (.036, .0285)]), move(bar((.9185, -.0405, BASE + .080), (.9645, -.0315, BASE + .099), .002), T[q])], sc), M['gloss'])]), None)
    top = BASE + .030; f0, f1 = FRONT - .026, FRONT - .0006; face = lambda q, u, s, r, d, n=32: move(rod((f0 - d, u, s), (f0 + .004, u, s), r, n, .001), T[q])
    case = [move(prism(disc(0, 0, .0860, 48), f0, f1), W), move(prism([(-.112, .06), (.112, .06), (.112, .196), (-.112, .196)], f0 + .006, f1), W), move(rod((f0 - .008, 0, 0), (f0 + .004, 0, 0), .040, 48, .0015), W)]
    for q in (-1, 1):
        case += [slab(q, [(-.074, .02), (.074, .02), (.0765, .30), (.0765, top - .012), (.0645, top), (-.0645, top), (-.0765, top - .012), (-.0765, .30)], f0, f1), slab(q, hull(disc(cam(q, 1)[2], cam(q, 1)[1], .027, 24) + disc(cam(q, -1)[2], cam(q, -1)[1], .027, 24) + disc(0, .10, .030, 24)), f0 - .007, f0 + .004)]
        case += [face(q, cam(q, e)[2], cam(q, e)[1], .0195, .011) for e in (-1, 1)] + [face(q, u, s, .0048, .0045, 6) for u, s in [(e * .0675, s) for e in (-1, 1) for s in (.125, .185, .245, .305, .355)]] + [face(q, cam(q, e)[2] + .013 * math.cos(t), cam(q, e)[1] + .013 * math.sin(t), .0028, .0135, 6) for e in (-1, 1) for t in (.5, 2.6, 4.7)]
    case += [move(rod((f0 - .0045, .072 * math.cos(t), .072 * math.sin(t)), (f0 + .004, .072 * math.cos(t), .072 * math.sin(t)), .0048, 6, .001), W) for t in np.linspace(math.pi * 1.1, math.pi * 1.9, 5)]
    case = join('t', [(susp.fuse('t', case, sc), M['cast'])])
    case = boolean(sc, case, [move(rod((FRONT - .06, 0, 0), (FRONT + .01, 0, 0), .0202, 40, .0002), W)], M['bore']); H['Timing_Case'] = (case, None); return H

def seat(x, e):
    """Frame at a valve pair's seat inside a bank; e = -1 or 1 side in local y. Local z runs up the stem."""
    a = -e * TILT; M = Matrix.Rotation(a, 4, 'X'); M.translation = (x, e * .018, DECK + .006); return M
def cam(q, e):
    p = seat(0, e) @ Vector((0, 0, LV + RB + .0001)); return e, p.z, p.y

def build(sc):
    """New parts at rest; the rig comes later. Runs before the rig so that everything hangs on the car body."""
    import look
    from extras import material, shared
    D = bpy.data.materials; O = sc.objects; col = bpy.data.collections.new('00S  |  V10'); sc.collection.children.link(col)
    M = dict(cast=D['Engine | cast aluminium'], dark=D['Trim | satin black'], gloss=D['Trim | gloss black'], cover=D['Engine | dark red cover'],
             machined=material('V10 | machined alloy', (.72, .73, .74), Metallic=1., Roughness=.24), bore=material('V10 | honed bore', (.55, .56, .57), Metallic=1., Roughness=.30), forged=material('V10 | forged steel', (.30, .31, .33), Metallic=1., Roughness=.36),
             crank=material('V10 | polished crank', (.58, .59, .61), Metallic=1., Roughness=.17), steel=material('V10 | steel', (.42, .43, .45), Metallic=1., Roughness=.26), valve=material('V10 | intake valve', (.62, .63, .65), Metallic=1., Roughness=.20),
             hot=material('V10 | exhaust valve', (.40, .27, .17), Metallic=1., Roughness=.30), spring=material('V10 | valve spring', (.70, .55, .22), Metallic=1., Roughness=.28), ceramic=material('V10 | plug ceramic', (.86, .85, .82), Roughness=.25), cut=material('V10 | cut face', (.80, .80, .78), Roughness=.45),
             flame=material('V10 | combustion', (1., .42, .08), Emission_Strength=14.))
    M['flame'].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1., .34, .05, 1)
    S = meshes(sc, M); H = housings(sc, M)
    def put(name, me, W): me.shade_smooth(); me.set_sharp_from_angle(angle=.55); o = O.get(name) or bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00S'; o.matrix_world = W; return o
    for name, (a, b) in H.items():
        for suffix, me in (('', a), ('_Cut', b)):
            if me: me.name = name + suffix; put(name + suffix, me, Matrix.Identity(4))
    for n in ('Crankshaft', 'Flywheel', 'Crank_Pulley'): put(n, S[n], Matrix.Translation((0, 0, ZC)))
    for q in (-1, 1):
        for i in range(5):
            no = i + 1 + (5 if q < 0 else 0); W = place(q, X0 + PITCH * i - q * STAG); s = piston(q, i, 0.); put(f'Piston_{no}', S['Piston'], W @ Matrix.Translation((0, 0, s[0]))); put(f'Rod_{no}', S['Rod'], W @ Matrix.Translation((0, 0, s[0])) @ Matrix.Rotation(s[1], 4, 'X')); put(f'Flame_{no}', S['Flame'], W @ Matrix.Translation((0, 0, DECK + .004)))
            for e in (-1, 1): k = kind(q, e); V = W @ seat(0, e); put(f'{k}_Valves_{no}', S[k], V @ Matrix.Translation((0, 0, -lift(-peak(q, i, e))))); put(f'{k}_Springs_{no}', S['Spring'], V @ Matrix.Translation((0, 0, .0500)))
        for e in (-1, 1):
            k = kind(q, e); _, s, u = cam(q, e); T = place(q); down = T.to_3x3() @ (seat(0, e).to_3x3() @ Vector((0, 0, -1))); b0 = math.atan2(down.z, down.y); parts = [rod((FRONT + .0045, 0, 0), (BACK - .0045, 0, 0), .0112, 32)]
            for i in range(5):
                x = X0 + PITCH * i - q * STAG; parts += [lobe(x + w, .0135, b0 - peak(q, i, e)) for w in (-.0175, .0175)] + ([lathe((x + PITCH / 2 - .009, 0, 0), (9, 0, 0), [(0, .0112), (.0005, .0135), (.0175, .0135), (.018, .0112)], 32)] if i < 4 else [])
            W = Matrix.Translation(T @ Vector((0, u, s))); put(f'Camshaft_{k}_{"Left" if q < 0 else "Right"}', join('cam', [(susp.fuse('c', parts, sc), M['steel'])]), W)
    for n in OLD: O[n].hide_render = True; O[n].hide_set(True)
    o = O['Plenum']; W = o.matrix_world; inv = W.inverted(); me = o.data = o.data.copy()
    for v in me.vertices:
        w = W @ v.co; lim = max(.02, w.z - ZC - .118)
        if abs(w.y) > lim: w.y = math.copysign(lim, w.y); v.co = inv @ w
    for q, side in ((-1, 'L'), (1, 'R')):                                    # intake runners end inside the cover's skin
        for i in range(5): o = O[f'Runner_{i}_{side}']; m = o.data.copy(); m.transform(o.matrix_world); m = boolean(sc, m, [move(prism(INNER, .80, 1.46), place(q))], o.data.materials[0]); m.transform(o.matrix_world.inverted()); m.shade_smooth(); m.set_sharp_from_angle(angle=.6); o.data = m
    # floor of the engine bay: opening for the crankcase
    o = O['Engine_Bay']; W = o.matrix_world; inv = W.inverted(); bm = bmesh.new(); bm.from_mesh(o.data); lim = ((0, .750), (0, BACK + .080), (1, -.142), (1, .142))
    for a, v in lim: n = Vector((0, 0, 0)); n[a] = 1; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=inv @ (n * v), plane_no=(W.to_3x3().transposed() @ n).normalized())
    inside = lambda f: (lambda c: lim[0][1] < c.x < lim[1][1] and abs(c.y) < .142 and c.z < .53)(W @ f.calc_center_median()); bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f)], context='FACES'); bm.to_mesh(o.data); bm.free()

def kind(q, e): return 'Intake' if e * q < 0 else 'Exhaust'                    # intake faces the V: local -y on the right bank, +y on the left
def fires(q, i): return math.radians(FIRE[i] + (90 if q < 0 else 0))
def peak(q, i, e): return (fires(q, i) + math.radians(360 + (110 if kind(q, e) == 'Intake' else -110))) / 2                                  # cam angle of full lift
def angle(q, i, t): return t - fires(q, i)                                    # crank angle past this cylinder's firing point
def piston(q, i, t): a = angle(q, i, t); return R * math.cos(a) + math.sqrt(ROD ** 2 - (R * math.sin(a)) ** 2), -math.asin(R * math.sin(a) / ROD)

def link(sc, rig, body, ctrl):
    O = sc.objects; col = bpy.data.collections['00S  |  V10']; E = rig.empty('ENGINE', Matrix.Translation((1.12, 0, ZC)), body, col, .2, 'PLAIN_AXES'); E['theta'] = 0.
    rig.drive(E, '["theta"]', -1, f'{2 * math.pi:.8f}*(engine_turns+engine_auto*frame/24)', ctrl, 'engine_turns', 'engine_auto'); T = (E, 'theta')
    p = rig.pivot('Crank_Pivot', Matrix.Translation((0, 0, ZC)), body, col, 0); rig.drive(p, 'rotation_euler', 0, 'theta', ctrl, T)
    for n in ('Crankshaft', 'Flywheel', 'Crank_Pulley'): rig.hang(O[n], p)
    for q in (-1, 1):
        for i in range(5):
            no = i + 1 + (5 if q < 0 else 0); base = rig.empty(f'Cylinder_{no}', place(q, X0 + PITCH * i - q * STAG), body, col, .03, 'PLAIN_AXES'); f = fires(q, i); a = f'(theta-{f:.8f})'; s = f'({R}*cos{a}+sqrt({ROD ** 2:.6f}-({R}*sin{a})*({R}*sin{a})))'
            def child(o, par, M): o.parent = par; o.matrix_parent_inverse = Matrix.Identity(4); o.rotation_mode = 'XYZ'; o.matrix_basis = M
            pi, ro, fl = O[f'Piston_{no}'], O[f'Rod_{no}'], O[f'Flame_{no}']; child(pi, base, Matrix.Translation((0, 0, piston(q, i, 0.)[0]))); child(ro, pi, Matrix.Identity(4)); child(fl, base, Matrix.Translation((0, 0, DECK + .004)))
            rig.drive(pi, 'location', 2, s, ctrl, T); rig.drive(ro, 'rotation_euler', 0, f'-asin({R}*sin{a}/{ROD})', ctrl, T)
            d = f'fmod(theta-{f:.8f}+{4 * math.pi * 5000:.6f},{4 * math.pi:.8f})'; glow = f'max(0.0005,engine_fire*(1-{d}/1.3))'
            for k in (0, 1): rig.drive(fl, 'scale', k, f'min(1,1.6*{glow})', ctrl, T, 'engine_fire')
            rig.drive(fl, 'scale', 2, f'0.7+max(0,{DECK - CROWN - .001:.6f}-{s})/0.0065*0.9', ctrl, T)
            for k in ('hide_render', 'hide_viewport'): rig.drive(fl, k, -1, f'engine_fire*(1-{d}/1.3)<0.01', ctrl, T, 'engine_fire')
            for e in (-1, 1):
                k = kind(q, e); v, sp = O[f'{k}_Valves_{no}'], O[f'{k}_Springs_{no}']; h = rig.empty(f'{k}_Seat_{no}', base.matrix_world @ seat(0, e), body, col, .01, 'PLAIN_AXES'); hs = rig.empty(f'{k}_Spring_Seat_{no}', h.matrix_world @ Matrix.Translation((0, 0, .0500)), body, col, .01, 'PLAIN_AXES')
                child(v, h, Matrix.Identity(4)); child(sp, hs, Matrix.Identity(4)); L = f'{LIFT}*pow(max(0,(cos(theta/2-{peak(q, i, e):.8f})-{C0:.8f})/{1 - C0:.8f}),{EXP})'; rig.drive(v, 'location', 2, '-' + L, ctrl, T); rig.drive(sp, 'scale', 2, f'1-{L}/0.0445', ctrl, T)
        for e in (-1, 1):
            n = f'Camshaft_{kind(q, e)}_{"Left" if q < 0 else "Right"}'; c = rig.pivot(n + '_Pivot', O[n].matrix_world.copy(), body, col, 0); rig.hang(O[n], c); rig.drive(c, 'rotation_euler', 0, 'theta/2', ctrl, T)
    for o in list(col.objects):                                               # closed or cut open
        cut = O.get(o.name + '_Cut')
        if cut:
            for k in ('hide_render', 'hide_viewport'): rig.drive(o, k, -1, 'cutaway>0.5', ctrl, 'cutaway'); rig.drive(cut, k, -1, 'cutaway<0.5', ctrl, 'cutaway')
    for n in CUT_HIDES + ['Coils_Left']:
        for k in ('hide_render', 'hide_viewport'): rig.drive(O[n], k, -1, 'cutaway>0.5', ctrl, 'cutaway')
