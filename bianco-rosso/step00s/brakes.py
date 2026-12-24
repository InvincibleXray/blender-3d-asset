"""00S brake lines: flexible hose from every caliper to the subframe, steel lines to the pressure unit and master cylinder."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
import susp
from extras import material

def tube(pts, r, n=12, step=.012):
    """Bent steel line: straight runs with rounded corners."""
    P = [Vector(p) for p in pts]; C = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        k = min(.028, (b - a).length * .45, (c - b).length * .45); u, v = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        C += [u.lerp(b, t).lerp(b.lerp(v, t), t) for t in np.linspace(0, 1, 9)]
    C.append(P[-1]); V, F = [], []; N = None
    for i, c in enumerate(C):
        d = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); N = (N - d * N.dot(d)).normalized() if N else susp.basis(d)[1]; m = d.cross(N)
        V += [c + (N * math.cos(2 * math.pi * k / n) + m * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
    for i in range(len(C) - 1): F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    return V, F + [tuple(reversed(range(n))), tuple(range((len(C) - 1) * n, len(C) * n))]

HOSE = {'Front': dict(u=(-1.068, .7675, .400), b=(-1.035, .446, .400), post=.418, sag=.055), 'Rear': dict(u=(1.250, .7465, .405), b=(1.215, .402, .400), post=.373, sag=.055)}

def build(sc, rig, body, ctrl):
    O, M = sc.objects, bpy.data.materials; col = bpy.data.collections['00S  |  Running gear']; BLK, ALU, CAST = M['Trim | satin black'], M['Satin aluminium'], M['Engine | cast aluminium']
    rub = material('Brake hose | rubber', (.012, .012, .013), Roughness=.55); steel = material('Brake line | coated steel', (.20, .21, .20), Metallic=.9, Roughness=.38); red = M['Accent | gloss red']
    def put(name, parts, mat, parent, angle=.6):
        me = susp.fuse(name, parts, sc) if isinstance(parts, list) else parts; me.name = name; me.materials.clear(); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=angle)
        o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00S'; bpy.context.view_layer.update(); rig.hang(o, parent); return o
    def both(name, parts, mat, parents):
        me = susp.fuse(name + '_L', parts, sc); mr = me.copy(); mr.transform(Matrix.Scale(-1, 4, (0, 1, 0))); mr.flip_normals()
        for s, m in (('L', me), ('R', mr)): put(f'{name}_{s}', m, mat, parents[s])
    fixed = dict(L=body, R=body)
    for ax, h in HOSE.items():
        carrier = {s: O[f'Knuckle_{ax}{s}'] for s in 'LR'}; A = lambda x, a, z: Vector((x, -a, z)); u, b = A(*h['u']), A(*h['b']); y = Vector((0, 1, 0))
        both(f'{ax}_Hose_Union', [susp.rod(u - y * .010, u + y * .006, .0085, 6, .001), susp.rod(u + y * .005, u + y * .026, .0066, 20, .001)], ALU, carrier)
        both(f'{ax}_Hose_Bracket', [susp.bar((b.x - .014, -h['post'] - .003, b.z - .016), (b.x + .014, -h['post'] + .001, b.z + .016), .0008), susp.bar((b.x - .011, b.y + .004, b.z - .0175), (b.x + .011, -h['post'], b.z - .0125), .0008), susp.bar((b.x - .011, b.y + .004, b.z - .0175), (b.x + .011, b.y + .009, b.z + .012), .0008), susp.rod(b - y * .012, b + y * .021, .0066, 20, .001)], BLK, fixed)
        for s, q in (('L', -1), ('R', 1)):
            c = bpy.data.curves.new(f'{ax}_Hose_{s}', 'CURVE'); c.dimensions = '3D'; c.bevel_depth, c.bevel_resolution, c.resolution_u, c.use_fill_caps = .0048, 4, 28, True; sp = c.splines.new('BEZIER'); sp.bezier_points.add(1)
            m = lambda p: Vector((p.x, -q * p.y, p.z)); e = [(u + y * .024, Vector((.0, .12, -h['sag'] * 1.15))), (b - y * .010, Vector((.0, -.12, -h['sag'] * 1.15)))]
            for p, (at, d) in zip(sp.bezier_points, e): p.handle_left_type = p.handle_right_type = 'FREE'; p.co = m(at); g = m(at + d); f = m(at - d * .3); (p.handle_left, p.handle_right) = (f, g) if at is e[0][0] else (g, f)
            o = bpy.data.objects.new(c.name, c); col.objects.link(o); o['stage'] = '00S'; c.materials.append(rub); bpy.context.view_layer.update(); rig.hang(o, body); bpy.context.view_layer.update()
            for i, par in enumerate((carrier[s], body)):
                k = rig.empty(f'{ax}_Hose_Hook_{s}{i}', Matrix.Translation(m(e[i][0])), par, col, .02, 'SPHERE'); w = o.modifiers.new(f'End {i}', 'HOOK'); w.object = k; w.matrix_inverse = k.matrix_world.inverted() @ o.matrix_world; w.vertex_indices_set([3 * i, 3 * i + 1, 3 * i + 2])
    # hard lines: four outlets of the pressure unit, one per wheel
    U = Vector((-.925, 0, .515)); f, r = Vector(HOSE['Front']['b']), Vector(HOSE['Rear']['b']); run = .186
    for s, q in (('L', -1), ('R', 1)):
        put(f'Brake_Line_Front_{s}', [tube([(U.x - .018, q * .026, U.z - .036), (U.x - .018, q * .026, .455), (U.x - .018, q * .34, .455), (f.x, q * .34, f.z), (f.x, q * (f.y - .024), f.z)], .0026)], steel, body, 1.2)
        put(f'Brake_Line_Rear_{s}', [tube([(U.x + .018, q * .012, U.z - .036), (U.x + .018, q * .012, .44), (U.x + .018, q * .30, .44), (U.x + .018, q * .30, run), (.96, q * .30, run), (r.x - .055, q * .336, run + .06), (r.x - .055, q * .336, r.z), (r.x, q * .340, r.z), (r.x, q * (r.y - .024), r.z)], .0026)], steel, body, 1.2)
    put('Brake_Pressure_Unit', [susp.bar((U.x - .045, -.055, U.z - .036), (U.x + .045, .055, U.z + .040), .004), susp.rod((U.x, .050, U.z), (U.x, .125, U.z), .034, 32, .003)], CAST, body)
    c = Vector((-.838, -.40, .52)); x = Vector((-1, 0, 0))
    put('Brake_Master_Cylinder', [susp.lathe(c, c + x, [(0, .052), (.004, .062), (.030, .062), (.040, .045), (.042, .022), (.150, .022), (.153, .018)], 40), susp.bar((c.x - .135, c.y - .010, c.z + .015), (c.x - .06, c.y + .010, c.z + .040), .002)], CAST, body)
    put('Brake_Reservoir', [susp.bar((c.x - .150, c.y - .030, c.z + .038), (c.x - .048, c.y + .030, c.z + .085), .007), susp.rod((c.x - .100, c.y, c.z + .08), (c.x - .100, c.y, c.z + .102), .019, 24, .002)], BLK, body)
    for i, d in enumerate((.065, .115)): put(f'Brake_Line_Master_{i}', [tube([(c.x - d, c.y + .020, c.z), (c.x - d, c.y + .075, c.z), (c.x - d, c.y + .075, U.z + .016 * (1 - 2 * i)), (U.x - .020 + .04 * (1 - i), -.054, U.z + .016 * (1 - 2 * i))], .0026)], steel, body, 1.2)
