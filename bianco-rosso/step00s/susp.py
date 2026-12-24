"""00S running gear: double wishbones, coil-over dampers, uprights, steering rack, driveshafts, subframes, gearbox.
Points are (dx from the wheel centre, a = distance from the car's centre line, z), metres. Left side is built, right side is its mirror.
The wheels stay on the ground; the body moves on them. Arms, dampers and shafts follow by constraints, so nothing has to be keyed."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector

KING = {'Front': .780, 'Rear': .756}                  # ball joints; the front pair is also the steering axis
AX = {'Front': dict(x=-1.22, z=.327, low=(.185, .44, .200), up=(.475, .50, .500), coil=(-.07, .62, .222, .47, .62), link=(.11, .747, .250, .42), cv=.16, shaft=.013,
                    rail=(.40, .200), top=(.42, .500), cut=(.172, .56), brk=1),
      'Rear': dict(x=1.40, z=.345, low=(.222, .42, .235), up=(.478, .47, .462), coil=(.07, .60, .258, .43, .485), link=(-.11, .735, .272, .42), cv=.20, shaft=.015,
                   rail=(.375, .235), top=(.37, .462), cut=(.186, .505), brk=-1)}
HALF = .16                                            # half the distance between an arm's two chassis bushes

# ---------- mesh parts as (verts, faces)
def basis(d):
    d = Vector(d).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); return d, u, d.cross(u)
def lathe(p, q, prof, n=32, ring=False):
    """Turned part around the line p to q; prof = (metres from p, radius). ring: the profile is a closed loop, otherwise both ends are capped."""
    p = Vector(p); d, u, w = basis(Vector(q) - p); V, F = [], []; m = len(prof)
    for t, r in prof: V += [p + d * t + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
    for k in range(m if ring else m - 1):
        a, b = k * n, (k + 1) % m * n; F += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
    if not ring: F += [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]
    return V, F
def rod(p, q, r, n=24, c=.0015):
    L = (Vector(q) - Vector(p)).length; return lathe(p, q, [(0, r - c), (c, r), (L - c, r), (L, r - c)], n)
def ball(p, r, n=24):
    p = Vector(p); k = 10; return lathe(p - Vector((0, 0, r)), p, [(r - r * math.cos(math.pi * i / k), r * math.sin(math.pi * i / k)) for i in range(1, k)], n)
def bar(lo, hi, c=.003):
    """Box with small chamfers."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); lo, hi = Vector(lo), Vector(hi)
    for v in bm.verts: v.co = Vector((lo[i] if v.co[i] < 0 else hi[i] for i in range(3)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=c, segments=2, affect='EDGES'); bm.verts.index_update()
    r = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return r
def helix(p, q, R, r, turns, n=10, step=28):
    p = Vector(p); L = (Vector(q) - p).length; d, u, w = basis(Vector(q) - p); N = int(turns * step); C = []
    for i in range(N + 1):
        t = i / N; e = min(1, t * turns / .8, (1 - t) * turns / .8); h = r + (L - 2 * r) * t                        # ends lie almost flat on their seats
        a = 2 * math.pi * turns * t; C.append(p + d * h + (u * math.cos(a) + w * math.sin(a)) * R)
    V, F = [], []
    for i, c in enumerate(C):
        t = (C[min(i + 1, N)] - C[max(i - 1, 0)]).normalized(); a = (c - p - d * (c - p).dot(d)).normalized(); b = t.cross(a)
        V += [c + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
    for i in range(N): F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    F += [tuple(reversed(range(n))), tuple(range(N * n, (N + 1) * n))]; return V, F

def mesh(name, parts):
    import bmesh
    V, F = [], []
    for v, f in parts: k = len(V); V += v; F += [tuple(i + k for i in q) for q in f]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def fuse(name, parts, sc):
    """One clean solid out of overlapping parts."""
    if len(parts) == 1: return mesh(name, parts)
    a = bpy.data.objects.new('_a', mesh('_a', parts[:-1])); b = bpy.data.objects.new('_b', mesh('_b', parts[-1:]))
    for o in (a, b): sc.collection.objects.link(o)
    m = a.modifiers.new('u', 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'EXACT'; m.use_self = True; m.object = b; bpy.context.view_layer.update()
    e = a.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); me.name = name
    for o in (a, b): d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-5); bm.to_mesh(me); bm.free(); return me

def opening(o, x, z):
    """Cut a clean window in an arch wall. The smoothing is applied first, the thickness stays a modifier."""
    import bmesh
    for m in o.modifiers: m.show_viewport = m.type == 'SUBSURF'
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.name = o.data.name
    o.modifiers.remove(next(m for m in o.modifiers if m.type == 'SUBSURF')); M = o.matrix_world; inv = M.inverted(); bm = bmesh.new(); bm.from_mesh(me)
    lim = ((0, x - .205), (0, x + .205), (2, z[0]), (2, z[1]))
    for i, v in lim:
        n = Vector((0, 0, 0)); n[i] = 1; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=inv @ (n * v), plane_no=(M.to_3x3().transposed() @ n).normalized())
    def inside(f): c = M @ f.calc_center_median(); return lim[0][1] < c.x < lim[1][1] and z[0] < c.z < z[1]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f)], context='FACES'); bm.to_mesh(me); bm.free(); o.data = me
    for m in o.modifiers: m.show_viewport = True

def build(sc, rig, root, body, ctrl, rad, rolled):
    """Called by rig.build once the wheels hang on their own pivots."""
    O, M = sc.objects, bpy.data.materials; col = bpy.data.collections.new('00S  |  Running gear'); sc.collection.children.link(col)
    ALU, CAST, BLK, SAT, RED, RUB = (M[k] for k in ('Satin aluminium', 'Engine | cast aluminium', 'Engine | wrinkle black', 'Trim | satin black', 'Accent | gloss red', 'Seal | EPDM rubber'))
    def put(name, parts, mat, parent, angle=.6):
        me = fuse(name, parts, sc) if isinstance(parts, list) else parts; me.materials.clear(); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=angle)
        o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00S'; bpy.context.view_layer.update(); rig.hang(o, parent); return o
    def both(name, parts, mat, parents, angle=.6):
        me = fuse(name + '_L', parts, sc); mr = me.copy(); mr.name = name + '_R'; mr.transform(Matrix.Scale(-1, 4, (0, 1, 0))); mr.flip_normals()
        for s, m in (('L', me), ('R', mr)): put(f'{name}_{s}', m, mat, parents[s], angle)
    def point(name, p, parent): return rig.empty(name, Matrix.Translation(p), parent, col, .03, 'SPHERE')
    def aim(name, p, target, parent, stretch=False):
        """Empty at p whose local Y looks at the target empty; at rest its constraint changes nothing."""
        y = (target.matrix_world.translation - Vector(p)).normalized(); x = Vector((1, 0, 0)); x = (x - y * x.dot(y)).normalized(); z = x.cross(y)
        W = Matrix((x, y, z)).transposed().to_4x4(); W.translation = p; e = rig.empty(name, W, parent, col, .05, 'SINGLE_ARROW')
        c = e.constraints.new('STRETCH_TO' if stretch else 'DAMPED_TRACK'); c.target = target
        if stretch: c.rest_length = (target.matrix_world.translation - Vector(p)).length; c.volume = 'NO_VOLUME'
        else: c.track_axis = 'TRACK_Y'
        bpy.context.view_layer.update(); return e
    for ax, k in AX.items():
        X, a0 = k['x'], KING[ax]; f = ax[0]; dc, ea, ez, ta, tz = k['coil']; ld, la, lz, li = k['link']; br = k['brk']
        P = lambda dx, a, z, s=-1: Vector((X + dx, s * a, z))
        carrier = {s: O[f'Knuckle_{ax}{s}'] for s in 'LR'}; par = {n: {} for n in ('low', 'up', 'top', 'eye', 'spring', 'link', 'shaft')}
        L = (P(dc, ta, tz) - P(dc, ea, ez)).length; perch, hat = .30, .88
        for s, q in (('L', -1), ('R', 1)):
            bl, bu = point(f'{ax}_Ball_Low_{s}', P(0, a0, k['low'][0], q), carrier[s]), point(f'{ax}_Ball_Up_{s}', P(0, a0, k['up'][0], q), carrier[s])
            par['low'][s] = aim(f'{ax}_Arm_Low_Pivot_{s}', P(0, *k['low'][1:], q), bl, body); par['up'][s] = aim(f'{ax}_Arm_Up_Pivot_{s}', P(0, *k['up'][1:], q), bu, body)
            top, eye = point(f'{ax}_Damper_Top_{s}', P(dc, ta, tz, q), body), point(f'{ax}_Damper_Eye_{s}', P(dc, ea, ez, q), par['low'][s])
            T = par['top'][s] = aim(f'{ax}_Damper_Top_Aim_{s}', top.matrix_world.translation, eye, body); W = par['eye'][s] = aim(f'{ax}_Damper_Eye_Aim_{s}', eye.matrix_world.translation, top, par['low'][s])
            d = (top.matrix_world.translation - eye.matrix_world.translation) / L
            seat = point(f'{ax}_Spring_Seat_{s}', eye.matrix_world.translation + d * L * perch, W); par['spring'][s] = aim(f'{ax}_Spring_Aim_{s}', eye.matrix_world.translation + d * L * hat, seat, T, True)
            hold = body
            if ax == 'Front':
                hold = O.get('Steering_Rack_Slide') or rig.pivot('Steering_Rack_Slide', Matrix.Translation((X + ld, 0, lz)), body, col, 1)
            par['link'][s] = aim(f'{ax}_Link_Aim_{s}', P(ld, li, lz, q), point(f'{ax}_Link_Ball_{s}', P(ld, la, lz, q), carrier[s]), hold)
            cv = aim(f'{ax}_Shaft_Aim_{s}', P(0, k['cv'], k['z'], q), point(f'{ax}_Shaft_Joint_{s}', P(0, a0, k['z'], q), carrier[s]), body)
            sp = bpy.data.objects.new(f'{ax}_Shaft_Spin_{s}', None); sp.empty_display_size = .05; sp['stage'] = '00S'; col.objects.link(sp); sp.parent = cv; bpy.context.view_layer.update()
            e, V = rolled(ax, s, q); rig.drive(sp, 'rotation_euler', 1, f'{q}*-{e}/{rad[ax]:.5f}', ctrl, *V); par['shaft'][s] = sp
        if ax == 'Front': rig.drive(O['Steering_Rack_Slide'], 'location', 1, f'{ld}*sin(atan(tn))', ctrl, (bpy.data.objects['CAR_Path'], 'tn'))
        def arm(bz, ia, iz, r):
            b = P(0, a0, bz); parts = []
            for q in (-1, 1):
                i = P(q * HALF, ia, iz); parts += [rod(b + (i - b).normalized() * .004, i, r), lathe(i - Vector((.017, 0, 0)), i, [(0, .0135), (.0015, .015), (.0325, .015), (.034, .0135)])]
            c, e = b.lerp(P(-HALF, ia, iz), .62), b.lerp(P(HALF, ia, iz), .62)
            return parts + [rod(c, e, r * .8), lathe(b - Vector((0, 0, .013)), b, [(0, .013), (.002, .0155), (.024, .0155), (.026, .013)])]
        both(f'{ax}_Arm_Upper', arm(k['up'][0], *k['up'][1:], .0095), ALU, par['up'])
        lz_eye = k['low'][0] + (k['low'][2] - k['low'][0]) * (a0 - ea) / (a0 - k['low'][1])
        eye = P(dc, ea, ez); foot = P(dc, ea, lz_eye)
        both(f'{ax}_Arm_Lower', arm(*k['low'], .0125) + [rod(P(dc - .02, ea, ez - .001), P(dc - .013, ea, ez - .001), .011), rod(P(dc + .013, ea, ez - .001), P(dc + .02, ea, ez - .001), .011),
             bar(foot + Vector((-.0198, -.010, -.004)), (foot.x - .0132, foot.y + .010, ez)), bar(foot + Vector((.0132, -.010, -.004)), (foot.x + .0198, foot.y + .010, ez))], ALU, par['low'])
        top = P(dc, ta, tz)
        both(f'{ax}_Damper_Body', [rod(eye - Vector((.0115, 0, 0)), eye + Vector((.0115, 0, 0)), .0125), lathe(eye, top, [(.004, .008), (.03, .010), (.036, .019), (L * .60, .019), (L * .60 + .004, .016)]),
             lathe(eye, top, [(L * perch - .012, .024), (L * perch - .008, .0405), (L * perch - .001, .0405), (L * perch - .001, .024)])], SAT, par['eye'])
        both(f'{ax}_Damper_Rod', [lathe(eye, top, [(L * .52, .0068), (L * .52 + .001, .0072), (L - .012, .0072), (L - .011, .0068)]), rod(top - Vector((.0115, 0, 0)), top + Vector((.0115, 0, 0)), .0125),
             lathe(eye, top, [(L * hat + .001, .016), (L * hat + .001, .0405), (L * hat + .007, .0405), (L * hat + .012, .016)])], ALU, par['top'])
        me = mesh('spring', [helix(eye.lerp(top, perch), eye.lerp(top, hat), .0335, .0048, 6.4 if ax == 'Front' else 5.2)]); mr = me.copy(); mr.transform(Matrix.Scale(-1, 4, (0, 1, 0))); mr.flip_normals()
        for s, m in (('L', me), ('R', mr)): m.name = f'{ax}_Spring_{s}'; put(m.name, m, RED, par['spring'][s], 1.2)
        t0, t1 = P(ld, la, lz), P(ld, li, lz); d = (t0 - t1).normalized()
        both(f'{ax}_Link', [rod(t1, t0, .0075), ball(t0, .0125), ball(t1, .0125), lathe(t1 + d * .16, t0, [(0, .0075), (.002, .0115), (.03, .0115), (.032, .0075)], 6)], ALU, par['link'])
        # upright: bearing ring, ball-joint legs, link arm, caliper bracket
        c = P(0, a0, k['z']); y = Vector((0, 1, 0))
        ring = lathe(c - y * .018, c + y, [(0, .045), (0, .064), (.003, .067), (.033, .067), (.036, .064), (.036, .045)], 48, True)
        z0, z1 = k['low'][0] + .0165, k['up'][0] - .0165
        both(f'{ax}_Upright', [ring, bar(P(-.020, a0 + .012, z0), P(.020, a0 - .012, k['z'] - .055)), bar(P(-.018, a0 + .011, k['z'] + .055), P(.018, a0 - .011, z1)),
             rod(P(ld * .42, a0, k['z'] - .045), P(ld, la + .002, lz + .0135), .0105), rod(P(ld, la, lz + .013), P(ld, la, lz + .026), .0135),
             rod(P(br * .045, a0, k['z'] + .035), P(br * .098, a0 - .022, k['z'] + .062), .012)], CAST, carrier)
        # driveshaft: joint, boot, shaft
        c0, c1 = P(0, k['cv'], k['z']), P(0, a0, k['z']); D = (c1 - c0).length; r = k['shaft']
        both(f'{ax}_Shaft', [lathe(c0, c1, [(0, .030), (.002, .033), (.030, .033), (.032, .030), (.032, r), (D - .062, r), (D - .062, .030), (D - .058, .035), (D - .006, .035), (D - .003, .031)], 40)]
             + [rod(c0 + Vector((.024 * math.cos(t), 0, .024 * math.sin(t))) + y * -.028, c0 + Vector((.024 * math.cos(t), 0, .024 * math.sin(t))) + y * -.0365, .0042, 6, .0006) for t in np.arange(6) * math.pi / 3], ALU, par['shaft'])
        def boot(u, v, big, n=5):
            l = (v - u).length; pr = [(l * i / (2 * n), big + (r + .004 - big) * i / (2 * n) - (.0035 if i % 2 else 0)) for i in range(2 * n + 1)]
            return lathe(u, v, [(0, r + .0008)] + pr + [(l, r + .0008)], 40, True)
        dv = (c1 - c0) / D
        both(f'{ax}_Shaft_Boot_In', [boot(c0 + dv * .0335, c0 + dv * .105, .030)], RUB, par['shaft'], .9); both(f'{ax}_Shaft_Boot_Out', [boot(c1 - dv * .0635, c1 - dv * .125, .030)], RUB, par['shaft'], .9)
        # subframe with its brackets
        (ra, rz), (ua, uz) = k['rail'], k['top']; E = HALF + .035; cr = E - .01; parts = []
        for q in (-1, 1):
            B = lambda x0, x1, a_, b_, z0, z1: bar((X + x0, min(q * a_, q * b_), z0), (X + x1, max(q * a_, q * b_), z1))
            parts += [B(-E, E, ra - .02, ra + .02, rz - .02, rz + .02), B(-E, E, ua - .018, ua + .018, uz - .018, uz + .018)]
            for w in (-1, 1): parts += [B(w * cr - .0175, w * cr + .0175, min(ra, ua) - .012, max(ra, ua) - .002, rz, uz)]
            for (ia, iz), base in ((k['low'][1:], ra), (k['up'][1:], ua)):
                for w in (-1, 1):
                    for g in (-1, 1): m = w * HALF + g * .0255; parts += [B(m - .0035, m + .0035, base, ia + .014, iz - .0145, iz + .0145)]
            for g in (-1, 1): m = dc + g * .0165; parts += [B(m - .0035, m + .0035, ua, ta + .012, tz - .013, tz + .013)]
            if ax == 'Front': parts += [B(dc - .022, dc + .022, ua - .016, ua - .002, uz, tz + .013), B(dc - .022, dc + .022, ua - .016, ta + .012, tz + .0145, tz + .022), B(dc - .0205, dc - .013, ua - .01, ta + .012, tz - .013, tz + .018), B(dc + .013, dc + .0205, ua - .01, ta + .012, tz - .013, tz + .018)]
            else: parts += [B(ld - .014, ld + .014, ra - .01, ra + .018, rz, lz + .011), B(ld - .014, ld + .014, ra, li - .014, lz - .009, lz + .009)]
        for w in (-1, 1): parts += [bar((X + w * cr - .0168, -ra, rz - .0165), (X + w * cr + .0168, ra, rz + .0165))]
        put(f'{ax}_Subframe', parts, BLK, body)
        wall = 'Front_Liner_Wall' if ax == 'Front' else 'Arch_Wall'                                                  # opening in the arch wall for the arms and the shaft
        for s in 'LR': opening(O[f'{wall}_{s}'], X, k['cut'])
    # front differential with propshaft, steering rack, gearbox
    y = Vector((0, 1, 0)); x = AX['Front']['x']; z = AX['Front']['z']
    c = Vector((x, 0, z)); w = AX['Front']['cv'] - .038
    put('Front_Differential', [lathe(c - y * w, c, [(0, .034), (.004, .040), (.05, .042), (.07, .070), (w, .076), (2 * w - .07, .070), (2 * w - .05, .042), (2 * w - .004, .040), (2 * w, .034)], 48),
         lathe(c, c + Vector((1, 0, 0)), [(0, .05), (.085, .040), (.12, .034), (.125, .030), (.13, .017), (.365, .017), (.37, .015)], 40), bar((x - .03, -.05, .2165), (x + .03, .05, z)), bar((x - .1675, -.03, .184), (x + .1675, .03, .2175))], CAST, body)
    lx, lz = x + AX['Front']['link'][0], AX['Front']['link'][2]
    put('Steering_Rack', [lathe((lx, -.35, lz), (lx, 0, lz), [(0, .0112), (.002, .016), (.008, .012), (.014, .017), (.020, .0125), (.026, .018), (.032, .013), (.038, .0195), (.044, .015), (.05, .020), (.65, .020), (.656, .015), (.662, .0195), (.668, .013), (.674, .018), (.68, .0125), (.686, .017), (.692, .012), (.698, .016), (.70, .0112)], 32),
         *[b for q in (-.285, .285) for b in (bar((lx - .012, q - .015, lz - .046), (lx + .012, q + .015, lz - .01)), bar((lx - .012, q - .015, lz - .046), (x + .1675, q + .015, lz - .034)))]], SAT, body)
    put('Steering_Rack_Rod', [rod((lx, -AX['Front']['link'][3] + .008, lz), (lx, AX['Front']['link'][3] - .008, lz), .0085)], ALU, O['Steering_Rack_Slide'])
    X, z, w = AX['Rear']['x'], AX['Rear']['z'], AX['Rear']['cv'] - .038; c = Vector((X, 0, z))
    g = Vector((X + .096, 0, .415)); e = Vector((1, 0, 0)); fl = lambda t, r: [(t, r - .010), (t, r), (t + .014, r), (t + .014, r - .010)]          # behind the engine: main case, end cover
    case = [(0, .070), (.004, .086)] + fl(.012, .093) + [(.17, .084)] + fl(.19, .092) + [(.33, .072)] + fl(.35, .082) + [(.40, .058), (.41, .050)]
    ribs = []
    for i in range(8):                                                       # ribs along the case, bolts round the flanges
        q = math.pi / 4 * i + math.pi / 8; u = Vector((0, math.cos(q), math.sin(q))); ribs += [rod(g + e * .030 + u * .082, g + e * .186 + u * .080, .006, 10), rod(g + e * .208 + u * .078, g + e * .346 + u * .070, .005, 10)]
        for t, r in ((.204, .085), (.364, .075)): ribs.append(rod(g + e * (t - .002) + u * r, g + e * (t + .007) + u * r, .0055, 6, .0008))
    put('Gearbox', [lathe(c - y * w, c, [(0, .036), (.004, .044), (.03, .047), (.045, .060), (2 * w - .045, .060), (2 * w - .03, .047), (2 * w - .004, .044), (2 * w, .036)], 48),
         bar((X - .045, -.040, .27), (X + .13, .040, .372), .008)] + ribs + [lathe(g, g + e, case, 48)], CAST, body)
    return col
