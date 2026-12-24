"""00S lamps that work: day lights, headlights, indicators with hazard, brake, tail and reverse. All are driven from `CAR_Control`."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
AMBER, WHITE, RED = (1., .17, .0), (.865, .953, 1.), (1., .008, .003)
FLASH = 8                                                                    # frames on, then the same off: 1.5 flashes a second at 24 fps

def ribbon(sc, name, xs, z0, z1, mat, col, lift=.0012, back=.004):
    """Slim lamp laid on whatever the tail shows between two heights: found with rays from behind."""
    dg = bpy.context.evaluated_depsgraph_get(); G = []
    for z in np.linspace(z0, z1, 4):
        G.append([])
        for y in xs:
            ok, p, n, *_ = sc.ray_cast(dg, Vector((3, y, z)), Vector((-1, 0, 0))); assert ok; G[-1].append((p, n))
    N, m = len(xs), 4; V = [p + n * lift for r in G for p, n in r] + [p - n * back for r in G for p, n in r]; F = []
    for i in range(m - 1):
        for j in range(N - 1): a = i * N + j; q = (a, a + 1, a + N + 1, a + N); F += [q, tuple(t + m * N for t in reversed(q))]
    edge = [j for j in range(N)] + [i * N + N - 1 for i in range(1, m)] + [(m - 1) * N + j for j in range(N - 2, -1, -1)] + [i * N for i in range(m - 2, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]): F.append((b, a, a + m * N, b + m * N))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=.7)
    o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00S'; return o

def lamp(name, base, glow):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = .22; b.inputs['Coat Weight'].default_value = .6; b.inputs['Emission Color'].default_value = (*glow, 1); return m

def own(o, name):
    m = o.data.materials[0].copy(); m.name = name; o.data.materials[0] = m; return m

def build(sc):
    O, M = sc.objects, bpy.data.materials; col = bpy.data.collections.new('00S  |  Lamps'); sc.collection.children.link(col)
    ribbon(sc, 'Brake_High', np.linspace(-.17, .17, 35), .803, .813, lamp('Brake lamp | high level', (.10, .002, .002), RED), col)
    ribbon(sc, 'Reverse_Lamp', np.linspace(-.085, .085, 19), .393, .405, lamp('Reverse lamp | white', (.42, .44, .46), (.93, .97, 1.)), col)
    for s, q in (('L', -1), ('R', 1)):
        own(O[f'LightD_{s}'], f'DRL | outer {s}'); t = own(O[f'Guide_Fork1_{s}'], f'Tail light guide | outer {s}'); O[f'Guide_Fork2_{s}'].data.materials[0] = t
        for k in ('Main', 'High'):
            if s == 'L': own(O[f'{k}Pupil_L'], f'Projector | {k}'); own(O[f'{k}Lens_L'], f'Projector lens | {k}')
            else: O[f'{k}Pupil_R'].data.materials[0] = O[f'{k}Pupil_L'].data.materials[0]; O[f'{k}Lens_R'].data.materials[0] = O[f'{k}Lens_L'].data.materials[0]
            p = np.mean([O[f'{k}Lens_{s}'].matrix_world @ v.co for v in O[f'{k}Lens_{s}'].data.vertices], 0)
            l = bpy.data.lights.new(f'Beam {k} {s}', 'SPOT'); l.spot_size = math.radians(52 if k == 'Main' else 24); l.spot_blend = .75; l.shadow_soft_size = .03; l.color = (.90, .95, 1.)
            b = bpy.data.objects.new(l.name, l); col.objects.link(b); b['stage'] = '00S'; b.location = (-2.30, p[1] * 1.02, p[2] + .02)      # just ahead of the nose, so the car never blocks its own beam
            aim = Vector((-6.2, p[1] * 1.12, 0)) if k == 'Main' else Vector((-14, p[1] * 1.1, .25))
            b.rotation_euler = (aim - b.location).to_track_quat('-Z', 'Y').to_euler(); b.visible_camera = b.visible_glossy = False
    return col

def link(sc, rig, ctrl):
    M = bpy.data.materials
    def glow(name, expr, *props, green=None, blue=None):
        nt = M[name].node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for k in ('Emission Color', 'Emission Strength'):
            for l in list(b.inputs[k].links): nt.links.remove(l)
        if name.startswith('Projector'): b.inputs['Emission Color'].default_value = (*WHITE, 1)
        path = lambda k: f'nodes["{b.name}"].inputs["{k}"].default_value'
        rig.drive(nt, path('Emission Strength'), -1, expr, ctrl, *props)
        for i, e in ((1, green), (2, blue)):
            if e: rig.drive(nt, path('Emission Color'), i, e, ctrl, *[p for p in props if p in e])
    glow('DRL | opal white', '3.1*drl', 'drl'); glow('Tail light guide | red', '2.3*tail+3.4*brake', 'tail', 'brake')
    for s in 'LR':
        i = f'max(ind_{s},hazard)'; f = f'(1 if fmod(frame,{2 * FLASH})<{FLASH} else 0)'; P = (f'ind_{s}', 'hazard')
        glow(f'DRL | outer {s}', f'3.2*{i}*{f} if {i}>0 else 3.1*drl', *P, 'drl', green=f'{AMBER[1]} if {i}>0 else {WHITE[1]}', blue=f'{AMBER[2]} if {i}>0 else {WHITE[2]}')
        glow(f'Tail light guide | outer {s}', f'3.6*{i}*{f} if {i}>0 else 2.3*tail+3.4*brake', *P, 'tail', 'brake', green=f'{AMBER[1] * 1.7:.3f} if {i}>0 else {RED[1]}')
    glow('Plate lamp | white', '4*tail', 'tail'); glow('Brake lamp | high level', '5.5*brake', 'brake'); glow('Reverse lamp | white', '7*reverse', 'reverse')
    for k, p, e, w in (('Main', 'headlight', 40, 900), ('High', 'high_beam', 40, 1600)):
        glow(f'Projector | {k}', f'{e}*{p}', p); glow(f'Projector lens | {k}', f'2.5*{p}', p)
        for s in 'LR': rig.drive(bpy.data.lights[f'Beam {k} {s}'], 'energy', -1, f'{w}*{p}', ctrl, p)
