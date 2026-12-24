"""00S cabin: live screens, quilted seats, pedals, mats, steering-wheel buttons and a soft cabin light."""
import bpy, math
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from rig import verts
from look import area, bsdf, put
ART = Path(__file__).resolve().parent / 'assets'

def new(name, v, f, mat, col, smooth=False, bevel=0.):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00S'
    if smooth: me.shade_smooth()
    if bevel: b = o.modifiers.new('Edge', 'BEVEL'); b.width = bevel; b.segments = 3
    return o

def box(name, c, X, Y, Z, size, mat, col, bevel=.002):
    c, X, Y, Z = map(Vector, (c, X, Y, Z)); s = [k / 2 for k in size]
    v = [c + X * (a * s[0]) + Y * (b * s[1]) + Z * (d * s[2]) for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return new(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, col, bevel=bevel)

def material(name, col=(0, 0, 0), **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; put(m, Base_Color=col, **k); return m

def screen(sc, name, png, col, power):
    v = verts(sc.objects[name]); c = (v.max(0) + v.min(0)) / 2; w, E = np.linalg.eigh(np.cov((v - v.mean(0)).T)); n = Vector(E[:, 0]); n = n if n.x + n.z > 0 else -n
    up = Vector((-.3, 0, 1)); up = (up - n * up.dot(n)).normalized(); right = up.cross(n)
    P = v - c; a, b, t = (np.abs(P @ np.array(k)).max() for k in (right, up, n)); a *= .93; b *= .9; o = Vector(c) + n * (t + .0006)
    q = new(name + '_Live', [o - right * a - up * b, o + right * a - up * b, o + right * a + up * b, o - right * a + up * b], [(0, 1, 2, 3)], None or material(name + ' | live', Roughness=.12), col)
    uv = q.data.uv_layers.new(name='UVMap')
    for l, p in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = p
    m = q.data.materials[0]; nt = m.node_tree; im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(ART / png)); im.image.pack()
    nt.links.new(im.outputs[0], bsdf(m).inputs['Emission Color']); put(m, Emission_Strength=power)

def quilt(sc):
    """Diamond pillows with red thread, projected along the pad's own face."""
    for part, axes in (('Seat_Cushion', 'XY'), ('Seat_Back', 'ZY')):
        m = bpy.data.materials['Cabin | charcoal suede'].copy(); m.name = f'Cabin | quilted {part}'; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
        tc, sp = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
        def op(k, a, b=None):
            x = N('ShaderNodeMath'); x.operation = k
            for i, s in enumerate((a, b)):
                if s is None: continue
                if isinstance(s, (int, float)): x.inputs[i].default_value = s
                else: L(s, x.inputs[i])
            return x.outputs[0]
        u, v = sp.outputs[axes[0]], sp.outputs[axes[1]]; K = 24.
        e = [op('PINGPONG', op('MULTIPLY', op(s, u, op('MULTIPLY', v, 1.35)), K), .5) for s in ('ADD', 'SUBTRACT')]      # 0 on a seam, .5 between seams
        d = op('MINIMUM', *e); pil = op('POWER', op('MULTIPLY', d, 2.), .45)
        bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .9; bu.inputs['Distance'].default_value = .006; L(pil, bu.inputs['Height']); b = bsdf(m)
        if b.inputs['Normal'].links: L(b.inputs['Normal'].links[0].from_socket, bu.inputs['Normal'])
        L(bu.outputs[0], b.inputs['Normal'])
        thread = op('LESS_THAN', d, .035); mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[6].default_value = (.045, .045, .048, 1); mix.inputs[7].default_value = (.36, .012, .012, 1)
        L(thread, mix.inputs[0]); L(mix.outputs[2], b.inputs['Base Color'])
        for s in 'LR': sc.objects[f'{part}_{s}'].material_slots[0].material = m

def build(sc):
    O = sc.objects; M = bpy.data.materials; col = bpy.data.collections.new('00S  |  Cabin detail'); sc.collection.children.link(col)
    screen(sc, 'Cluster_Screen', 'cluster.png', col, 1.6); screen(sc, 'Centre_Screen', 'centre.png', col, 1.4); quilt(sc)
    metal, red, dark = M['Satin aluminium'], M['Cabin | red leather'], M['Trim | gloss black']
    for n, y, w, h in (('Brake', -.40, .075, .070), ('Throttle', -.285, .050, .125)):                                      # pedals: plate, rubber bars, arm
        Z = Vector((.80, 0, .60)); X = Vector((0, 1, 0)); Y = Z.cross(X); c = Vector((-.735, y, .335))
        box(f'Pedal_{n}', c, X, Y, Z, (w, h, .006), metal, col)
        for i in range(4): box(f'Pedal_{n}_Bar{i}', c + Y * h * (i - 1.5) / 4.6 + Z * .004, X, Y, Z, (w * .8, h * .07, .004), M['Seal | EPDM rubber'], col, .001)
        a, b = c - Z * .012 - Y * h * .3, Vector((-.822, y, .56)); D = (b - a).normalized(); box(f'Pedal_{n}_Arm', (a + b) / 2, X, D, X.cross(D), (.014, (b - a).length, .010), M['Trim | satin black'], col)
    for s, y in (('L', -.40), ('R', .40)):                                                                                 # floor mats with a red border
        box(f'Mat_Edge_{s}', (-.53, y, .2065), (1, 0, 0), (0, 1, 0), (0, 0, 1), (.40, .44, .009), red, col, .003)
        box(f'Mat_{s}', (-.53, y, .2085), (1, 0, 0), (0, 1, 0), (0, 0, 1), (.385, .425, .009), M['Cabin | carpet'], col, .003)
    v = verts(O['Wheel_Rim']); c = Vector((v.max(0) + v.min(0)) / 2); n = Vector(np.linalg.eigh(np.cov((v - v.mean(0)).T))[1][:, 0]); n = n if n.x > 0 else -n
    y = Vector((0, 1, 0)); up = n.cross(y); up = up if up.z > 0 else -up
    P, F = [], []
    for k in ('Wheel_Hub', 'Wheel_Spoke_L', 'Wheel_Spoke_R'):
        e = O[k].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); q = len(P); P += [O[k].matrix_world @ p.co for p in me.vertices]; F += [[q + i for i in f.vertices] for f in me.polygons]; e.to_mesh_clear()
    T = BVHTree.FromPolygons(P, F); made = []
    for i, (a, b, r, mat) in enumerate(((-.072, .012, .009, red), (-.050, .012, .006, metal), (.050, .012, .006, metal), (.072, .012, .009, metal), (0, -.036, .010, red))):
        hit = T.ray_cast(c + y * a + up * b + n * .2, -n)[0]
        if hit is None: print('button', i, 'found no surface'); continue
        ring = [y * math.cos(t) + up * math.sin(t) for t in [2 * math.pi * k / 24 for k in range(24)]]
        V = [hit + q * r - n * .004 for q in ring] + [hit + q * r + n * .003 for q in ring] + [hit + q * r * .8 + n * .0042 for q in ring]
        o = new(f'Wheel_Button_{i}', V, [(j + k * 24, (j + 1) % 24 + k * 24, (j + 1) % 24 + k * 24 + 24, j + k * 24 + 24) for k in range(2) for j in range(24)] + [tuple(range(48, 72))], mat, col); made.append(o.name)
    area('Cabin light', (-.25, 0, 1.075), (-.35, 0, .3), (.42, .60), 9.0, col, (1, .95, .88))
    for s, q in (('L', -1), ('R', 1)): area(f'Footwell light {s}', (-.80, .40 * q, .60), (-.55, .40 * q, .2), (.25, .05), .7, col, (1, .25, .18))
    for o in col.objects:                                                    # lamps light the cabin but are never seen, directly or through glass
        if o.type == 'LIGHT': o.visible_camera = o.visible_glossy = o.visible_transmission = False
    return made
