"""00U cabin: live rev counter, steering wheel with stitches and emblem, start button under a flip cover, switches, seams.
CAR_Control: rpm 0-9000, gear 0 (N) - 7, speed km/h, cluster 0-1 (screens on), start_glow 0-1, start_press 0-1, start_cover (deg open), ambient 0-1."""
import bpy, bmesh, math, sys
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import susp, rig, parts, screens2 as S2
from susp import lathe, rod, bar
from parts import material, put, text, warp
A = Path(__file__).resolve().parent / 'assets'; PB = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def tree(names):
    P, F = [], []; dg = bpy.context.evaluated_depsgraph_get()
    for n in names: o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh(); k = len(P); P += [o.matrix_world @ v.co for v in me.vertices]; F += [[k + i for i in f.vertices] for f in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(P, F)
def frame(c, x, z):
    """Matrix with local x, z along the given directions, origin c."""
    z = Vector(z).normalized(); x = Vector(x); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(c); return M
def rounded(pts, r, n=6):
    """Polygon with round corners."""
    out = []; P = [Vector((*p, 0)) for p in pts]
    for i, p in enumerate(P):
        a, b = (P[i - 1] - p), (P[(i + 1) % len(P)] - p); la, lb = a.length, b.length; a.normalize(); b.normalize(); h = a.angle(b) / 2; t = min(r / math.tan(h), la * .49, lb * .49); q = t * math.tan(h); c = p + (a + b).normalized() * (q / math.sin(h)); u, v = p + a * t - c, p + b * t - c; w = u.angle(v)
        for k in range(n + 1): s = k / n; d = (u * math.sin((1 - s) * w) + v * math.sin(s * w)) / math.sin(w); out.append((c.x + d.x, c.y + d.y))
    return out
def plate(poly, h, b=.0012, seg=3, z0=0.):
    """Outline pushed up by h with a rounded upper edge."""
    P = np.array(poly); n = len(P); c = P.mean(0); area = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(n)); P = P if area > 0 else P[::-1]; t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([t[:, 1], -t[:, 0]], 1); V, F = [], []
    prof = [(0, z0), (0, z0 + h - b)] + [(b * (1 - math.cos(a)), z0 + h - b + b * math.sin(a)) for a in np.linspace(0, math.pi / 2, seg + 1)[1:]]
    for i, z in prof: V += [Vector((*(p - q * i), z)) for p, q in zip(P, nn)]
    for k in range(len(prof) - 1): F += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    return V, F + [tuple(reversed(range(n))), tuple(range((len(prof) - 1) * n, len(prof) * n))]
def place(part, M): return [M @ Vector(v) for v in part[0]], part[1]
def box2(w, h, r, c=(0, 0)): return [(x + c[0], y + c[1]) for x, y in rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r)]
def label(body, h, M, c=(0, 0), z=0., t=.0002, width=None): return warp(text(body, height=None if width else h, width=width, bevel=.004), lambda a, b, k: M @ Vector((c[0] + a, c[1] + b, z - .0002 + (t + .0002) * k)))
def seam(line, normals, pitch=.0052, gap=.0034, r=.00046, slant=.0008):
    """Two rows of thread along a line that lies on a surface."""
    P = [Vector(p) for p in line]; L = [0.]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    f = lambda s: (lambda k: (P[k].lerp(P[k + 1], (s - L[k]) / max(L[k + 1] - L[k], 1e-9)), (P[k + 1] - P[k]).normalized(), Vector(normals[k]).lerp(Vector(normals[k + 1]), (s - L[k]) / max(L[k + 1] - L[k], 1e-9)).normalized()))(min(int(np.searchsorted(L, s, 'right')) - 1, len(P) - 2)); out = []
    for i in range(int(L[-1] / pitch)):
        p, t, n = f((i + .5) * pitch); b = n.cross(t)
        for q in (-1, 1): c = p + b * q * gap / 2 + n * r * .35; e = t * pitch * .36 + b * q * slant; v, g = lathe(c - e, c + e, [(0, r * .3), (r, r), (2 * e.length - r, r), (2 * e.length, r * .3)], 6); out.append((v, g))
    return out

def glow_image(name, png, power, prop=None, cols=1):
    """Picture that shines; with `prop` the object's own value picks a column of the picture."""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = PB(m); b.inputs['Base Color'].default_value = (.004, .004, .005, 1); b.inputs['Roughness'].default_value = .09; im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(A / png), check_existing=True); im.image.pack(); im.extension = 'EXTEND'
    L.new(im.outputs[0], b.inputs['Emission Color']); on = N.new('ShaderNodeAttribute'); on.attribute_type = 'OBJECT'; on.attribute_name = 'on'; k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = power; L.new(on.outputs['Fac'], k.inputs[0]); L.new(k.outputs[0], b.inputs['Emission Strength'])
    if prop: uv, mp, at, s = [N.new('ShaderNode' + k) for k in ('TexCoord', 'CombineXYZ', 'Attribute', 'SeparateXYZ')]; at.attribute_type = 'OBJECT'; at.attribute_name = prop; L.new(uv.outputs['UV'], s.inputs[0]); a = N.new('ShaderNodeMath'); a.operation = 'ADD'; L.new(s.outputs[0], a.inputs[0]); L.new(at.outputs['Fac'], a.inputs[1]); d = N.new('ShaderNodeMath'); d.operation = 'DIVIDE'; L.new(a.outputs[0], d.inputs[0]); d.inputs[1].default_value = cols; L.new(d.outputs[0], mp.inputs[0]); L.new(s.outputs[1], mp.inputs[1]); L.new(mp.outputs[0], im.inputs[0])
    return m
def quad(name, M, x0, y0, x1, y1, z, mat, parent, col):
    me = bpy.data.meshes.new(name); me.from_pydata([M @ Vector((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap'); [setattr(l, 'uv', p) for l, p in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1)))]; return put(name, me, mat, parent, col)

def build(sc, col):
    O, D = sc.objects, bpy.data.materials; ctrl, body, st = O['CAR_Control'], O['CAR_Body'], O['Steering_Pivot']
    for k, (v, a, b) in dict(rpm=(1050., 0, 9000), gear=(0., 0, 7), speed=(0., 0, 350), cluster=(1., 0, 1), start_glow=(.6, 0, 1), start_press=(0., 0, 1), start_cover=(0., 0, 110), ambient=(.6, 0, 1)).items(): ctrl[k] = v; ctrl.id_properties_ui(k).update(min=a, max=b)
    ctrl.update_tag(); bpy.context.view_layer.update(); live = lambda o, prop, expr, *p: (o.__setitem__(prop, 0.), rig.drive(o, f'["{prop}"]', -1, expr, ctrl, *p))
    # ----- materials
    def leather(name, c, rough, bump, scale):
        m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = PB(m); b.inputs['Base Color'].default_value = (*c, 1); t, v, n, h, q, r = [N.new('ShaderNode' + k) for k in ('TexCoord', 'TexVoronoi', 'TexNoise', 'Math', 'Bump', 'MapRange')]; v.feature = 'DISTANCE_TO_EDGE'
        for x, s in ((v, scale), (n, scale * .12)): L.new(t.outputs['Object'], x.inputs['Vector']); x.inputs['Scale'].default_value = s
        h.operation = 'MINIMUM'; h.inputs[1].default_value = .22; L.new(v.outputs['Distance'], h.inputs[0]); L.new(h.outputs[0], q.inputs['Height']); q.inputs['Distance'].default_value = bump; q.inputs['Strength'].default_value = .5; L.new(q.outputs[0], b.inputs['Normal']); L.new(n.outputs[0], r.inputs[0]); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value, r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .3, .7, rough - .07, rough + .07; L.new(r.outputs[0], b.inputs['Roughness']); m.diffuse_color = (*c, 1); return m
    LE, SU, GR = leather('Cabin | nappa black', (.014, .014, .015), .40, .0006, 1000), D['Cabin | charcoal suede'], leather('Cabin | grip leather', (.018, .018, .019), .46, .0007, 1100)
    b = PB(SU); [b.inputs['Base Color'].links and SU.node_tree.links.remove(l) for l in list(b.inputs['Base Color'].links)]; b.inputs['Base Color'].default_value = (.020, .020, .022, 1); b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Roughness'].default_value = .45
    TH, AL, DK, RD = material('Cabin | red thread', (.62, .02, .018), .55), material('Cabin | milled aluminium', (.72, .73, .75), .24, 1., .04, 90.), material('Cabin | anodised black', (.030, .031, .034), .34, 1., .04, 90.), material('Cabin | red anodised', (.50, .010, .012), .26, 1., .03)
    import engine2; CA = engine2.twill('Cabin | carbon', .0013, 'YX')
    def lit(name, c, power, prop):                                            # lamp whose brightness is a control
        m = material(name, tuple(x * .25 for x in c), .3); PB(m).inputs['Emission Color'].default_value = (*c, 1); x = m.node_tree.driver_add(f'nodes["{PB(m).name}"].inputs["Emission Strength"].default_value').driver; x.type = 'SCRIPTED'; v = x.variables.new(); v.name = 'p'; v.targets[0].id = ctrl; v.targets[0].data_path = f'["{prop}"]'; x.expression = f'{power}*p'; return m
    IC, SG, AM = lit('Cabin | icon light', (.85, .92, 1), 1.3, 'cluster'), lit('Cabin | start light', (1, .015, .01), 4.5, 'start_glow'), lit('Cabin | ambient line', (1, .012, .010), 2.0, 'ambient')
    for n in [o.name for o in sc.objects if o.type == 'MESH']:
        for s in O[n].material_slots:
            if s.material and s.material.name == 'Cabin | black leather' and not n.startswith('Seat'): s.material = LE
    for s in 'LR': O[f'Dash_Blade_{s}'].material_slots[0].material = AM
    # ----- steering wheel
    v = rig.verts(O['Wheel_Rim']); c = Vector((v.max(0) + v.min(0)) / 2); n = Vector(np.linalg.eigh(np.cov((v - v.mean(0)).T))[1][:, 0]); n = n if n.x > 0 else -n; W = frame(c, (0, 1, 0), n); T = tree(['Wheel_Rim'])
    ro = O['Wheel_Rim']; ro.data = ro.data.copy(); ro.data.materials.clear(); [ro.data.materials.append(m) for m in (LE, GR)]; inv = W.inverted() @ ro.matrix_world
    for f in ro.data.polygons: p = inv @ f.center; a = math.degrees(math.atan2(p.y, abs(p.x))); f.material_index = 1 if -34 < a < 38 else 0
    pts, nor = [], []
    for a in np.linspace(0, 2 * math.pi, 241):
        d = (W.to_3x3() @ Vector((math.cos(a), math.sin(a), 0))); h = T.ray_cast(c + W.to_3x3().col[2] * .004, d); pts.append(h[0]); nor.append(-d)
    put('Wheel_Stitches', susp.mesh('s', seam(pts, nor, .0050, .0038, .00050)), TH, st, col)
    bands = []
    for a in (38, 142, 214, 326):                                             # thin metal rings where the two leathers meet
        k = math.radians(a); d = W.to_3x3() @ Vector((math.cos(k), math.sin(k), 0)); h0 = T.ray_cast(c, d)[0]; h1 = T.ray_cast(c + d * .4, -d)[0]; m = (h0 + h1) / 2; t = W.to_3x3() @ Vector((-math.sin(k), math.cos(k), 0)); up = W.to_3x3().col[2]; z = T.ray_cast(m + up * .1, -up)[0]; r = max((h1 - h0).length / 2, (z - m).dot(up)) ; bands.append(lathe(m - t * .0012, m + t, [(0, r - .002), (0, r + .0002), (.0004, r + .0007), (.0020, r + .0007), (.0024, r + .0002), (.0024, r - .002)], 40, True))
    put('Wheel_Bands', susp.mesh('b', bands), AL, st, col)
    for o in ('Wheel_Hub', *[f'Wheel_Button_{i}' for i in range(5)], 'Wheel_Spoke_L', 'Wheel_Spoke_R', 'Wheel_Spoke_B'): O[o].hide_render = O[o].hide_viewport = True
    zf = max((W.inverted() @ (O['Wheel_Hub'].matrix_world @ v.co)).z for v in O['Wheel_Hub'].data.vertices) - .004                                            # front of the old boss
    hub = rounded([(-.062, .024), (-.040, .046), (.040, .046), (.062, .024), (.050, -.030), (.022, -.052), (-.022, -.052), (-.050, -.030)], .012); k = lambda s: [(x * s, y * s) for x, y in hub]
    put('Wheel_Boss', susp.mesh('h', [place(plate(k(1.0), .044, .006, 6, zf - .044), W)]), LE, st, col); put('Wheel_Boss_Rim', susp.mesh('h', [place(plate(k(1.045), .030, .0015, 3, zf - .044), W)]), AL, st, col)
    inner = [W @ Vector((x * .84, y * .84, zf + .0001)) for x, y in hub]; put('Wheel_Boss_Stitch', susp.mesh('s', seam(inner + inner[:1], [n] * (len(inner) + 1), .0042, .0024, .00040)), TH, st, col)
    src = [x for x in ('Cap_Field_FrontL', 'Cap_Wolf_FrontL', 'Cap_Eyes_FrontL', 'Cap_Rim_FrontL') if x in O]; Q = np.concatenate([np.array([O[x].matrix_world @ v.co for v in O[x].data.vertices]) for x in src]); lo, hi = Q.min(0), Q.max(0); s = .046 / (hi[2] - lo[2]); E = W @ Matrix.Translation((0, .001, zf - .0005)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -hi[1], -(lo[2] + hi[2]) / 2))
    for x in src: me = O[x].data.copy(); me.transform(E @ O[x].matrix_world); put('Wheel_Emblem_' + x.split('_')[1], me, list(O[x].data.materials), st, col)
    arms, inlay, pods, knobs, icons, red, roll = [], [], [], [], [], [], []
    for q in (-1, 1):
        r_in = (T.ray_cast(c, W.to_3x3() @ Vector((q, .06, 0)))[0] - c).length + .010; arm = rounded([(q * .046, .030), (q * .098, .020), (q * r_in, .021), (q * r_in, -.009), (q * .096, -.020), (q * .044, -.024)], .006); arms.append(place(plate(arm, .012, .002, 4, zf - .026), W)); inlay.append(place(plate(rounded([(q * .118, .0165), (q * (r_in - .012), .0165), (q * (r_in - .012), -.0045), (q * .116, -.0135)], .004), .0016, .0006, 2, zf - .0142), W))
        pod = rounded([(q * .064, .025), (q * .110, .019), (q * .110, -.017), (q * .058, -.026)], .006); pods.append(place(plate(pod, .010, .0016, 4, zf - .016), W)); top = zf - .006
        for i, (x, y, t) in enumerate(((.075, .0125, '+' if q > 0 else 'II'), (.096, .0105, '>' if q > 0 else '<'), (.075, -.0125, '-' if q > 0 else 'O'), (.096, -.0095, 'SET' if q > 0 else 'RES'))): knobs.append(place(plate(box2(.0165, .0125, .003, (q * x, y)), .0026, .0009, 3, top), W)); icons.append(label(t, .0040 if len(t) == 1 else .0027, W, (q * x, y), top + .0026, width=.0040 if t == '-' else None))
        roll += [place(p, W) for p in [lathe((q * .0855 - .008, .0005, top + .0002), (q * .0855 + 1, .0005, top + .0002), [(0, .0030), (.0006, .0040), (.0154, .0040), (.016, .0030)], 22)]]
    b0 = (T.ray_cast(c, W.to_3x3() @ Vector((0, -1, 0)))[0] - c).length + .008; arms.append(place(plate(rounded([(-.026, -.044), (.026, -.044), (.017, -b0), (-.017, -b0)], .005), .012, .002, 4, zf - .030), W)); inlay.append(place(plate(rounded([(-.010, -.092), (.010, -.092), (.0085, -b0 + .012), (-.0085, -b0 + .012)], .003), .0014, .0006, 2, zf - .0182), W))
    y = -.0725; red.append(place(plate(rounded([(-.0165, y + .0105), (.0165, y + .0105), (.0135, y - .0095), (-.0135, y - .0095)], .003), .0085, .0018, 4, zf - .0185), W)); icons.append(label('MODO', .0042, W, (0, y), zf - .0100))
    J = lambda ms: parts_join(ms)
    for nm, g, m in (('Wheel_Arms', arms, DK), ('Wheel_Inlay', inlay, AL), ('Wheel_Pods', pods, D['Trim | gloss black']), ('Wheel_Knobs', knobs, DK), ('Wheel_Mode', red, RD), ('Wheel_Rollers', roll, AL)): put(nm, susp.mesh(nm, g), m, st, col, .5)
    put('Wheel_Icons', J(icons), IC, st, col)
    # ----- instrument panel: larger screen under a stitched hood
    for o in ('Cluster_Screen', 'Cluster_Screen_Live', 'Cluster_Hood'): O[o].hide_render = O[o].hide_viewport = True
    w, h = .280, .1037; F = frame((-.672, -.372, .822), (0, 1, 0), (.965, 0, .262)); sx = lambda px: (px / S2.W0 - .5) * w; sy = lambda py: (.5 - py / S2.H0) * h
    put('Panel_Body', susp.mesh('p', [place(plate(box2(w + .014, h + .012, .010), .012, .002, 4, -.0135), F)]), D['Trim | gloss black'], body, col, .5)
    def scr(o): live(o, 'on', 'cluster', 'cluster'); return o
    scr(quad('Panel_Live', F, -w / 2, -h / 2, w / 2, h / 2, .0000, glow_image('Panel | live', 'panel.png', 2.4), body, col))
    DI, GE = glow_image('Panel | digits', 'digits.png', 2.6, 'd', 11), glow_image('Panel | gears', 'gears.png', 3.0, 'd', 8)
    for i, e in enumerate(('10 if speed<100 else floor(speed/100)', '10 if speed<10 else floor(fmod(speed,100)/10)', 'floor(fmod(speed+0.001,10))')):
        x = S2.C[0] - 720 + (i - 1) * 165; o = scr(quad(f'Panel_Speed_{i}', F, sx(x - 80), sy(500), sx(x + 80), sy(232), .0003, DI, body, col)); live(o, 'd', e, 'speed')
    o = scr(quad('Panel_Gear', F, sx(S2.C[0] - 118), sy(S2.C[1] + 135), sx(S2.C[0] + 118), sy(S2.C[1] - 150), .0003, GE, body, col)); live(o, 'd', 'floor(gear+0.5)', 'gear')
    cx, cy = sx(S2.C[0]), sy(S2.C[1]); k = w / S2.W0; R = S2.R * k; hand = rig.pivot('Needle_Pivot', F @ Matrix.Translation((cx, cy, .0008)), body, col, 0); NE = material('Panel | needle', (.8, .02, .01), .4); PB(NE).inputs['Emission Color'].default_value = (1, .05, .03, 1); PB(NE).inputs['Emission Strength'].default_value = 3.
    a0 = math.radians(S2.A0); H = F @ Matrix.Translation((cx, cy, .0008)) @ Matrix.Rotation(a0, 4, 'Z'); put('Needle', susp.mesh('n', [place(([Vector(p) for p in ((R * .56, -.0010, 0), (R * .98, -.0004, 0), (R * .98, .0004, 0), (R * .56, .0010, 0), (R * .56, -.0006, .0010), (R * .98, -.0002, .0006), (R * .98, .0002, .0006), (R * .56, .0006, .0010))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), H)]), NE, hand, col)
    rig.drive(hand, 'rotation_euler', 2, f'-radians({S2.SPAN})*min(9000,max(0,rpm))/9000', ctrl, 'rpm')
    V, Fa, U = [], [], []                                                      # red light band that follows the needle
    for i in range(121): a = a0 - math.radians(S2.SPAN) * i / 120; V += [F @ Vector((cx + r * math.cos(a), cy + r * math.sin(a), .00035)) for r in (R * 1.012, R * 1.062)]; U += [i / 120] * 2
    Fa = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(120)]; me = bpy.data.meshes.new('trail'); me.from_pydata(V, [], Fa); at = me.attributes.new('t', 'FLOAT', 'POINT'); at.data.foreach_set('value', U); TR = bpy.data.materials.new('Panel | rev band'); TR.use_nodes = True; N, L = TR.node_tree.nodes, TR.node_tree.links; b = PB(TR); b.inputs['Base Color'].default_value = (.004, .004, .005, 1); b.inputs['Emission Color'].default_value = (1, .04, .02, 1); a1, a2, lt, mu = [N.new('ShaderNode' + k) for k in ('Attribute', 'Attribute', 'Math', 'Math')]; a1.attribute_name = 't'; a2.attribute_type = 'OBJECT'; a2.attribute_name = 'on'; lt.operation = 'LESS_THAN'; mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 2.; L.new(a1.outputs['Fac'], lt.inputs[0]); L.new(a2.outputs['Fac'], lt.inputs[1]); L.new(lt.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], b.inputs['Emission Strength']); o = put('Panel_Trail', me, TR, body, col); live(o, 'on', 'cluster*rpm/9000', 'cluster', 'rpm')
    for i in range(12):                                                        # shift lights
        c3 = (.05, 1, .12) if i < 5 else (1, .42, .02) if i < 9 else (.10, .22, 1); m = bpy.data.materials.new(f'Shift light {i}'); m.use_nodes = True; b = PB(m); b.inputs['Base Color'].default_value = (*[x * .06 for x in c3], 1); b.inputs['Emission Color'].default_value = (*c3, 1); x = m.node_tree.driver_add(f'nodes["{b.name}"].inputs["Emission Strength"].default_value').driver; x.type = 'SCRIPTED'
        for nm in ('rpm', 'cluster'): y = x.variables.new(); y.name = nm; y.targets[0].id = ctrl; y.targets[0].data_path = f'["{nm}"]'
        x.expression = f'cluster*(5 if rpm>{5200 + i * 280} else 0.02)'; put(f'Shift_Light_{i}', susp.mesh('l', [place(plate(box2(.0135, .0044, .0016, ((i - 5.5) * .0185, h / 2 + .0115)), .0022, .0008, 3, -.003), F)]), m, body, col, .5)
    hood = []; prof = [(-.004, .0), (.026, .0042), (.050, .0030)]              # visor: an arch over the screen, thick and rounded
    out = rounded([(-w / 2 - .030, -h / 2 - .012), (-w / 2 - .024, h / 2 + .010), (-w / 2 + .030, h / 2 + .027), (w / 2 - .030, h / 2 + .027), (w / 2 + .024, h / 2 + .010), (w / 2 + .030, -h / 2 - .012)], .016, 10); inn = [(x * (1 - .010 / abs(x) if abs(x) > .02 else 1), y - .0085 if y > 0 else y) for x, y in out]
    m_ = len(out); V, Fa = [], []; ring = [(out, -.085, 1.), (out, .030, 1.), (out, .0345, .994), (inn, .0345, 1.004), (inn, .030, 1.), (inn, -.012, 1.)]
    for P_, z, s in ring: V += [F @ Vector((x * s, y * s, z)) for x, y in P_]
    for a in range(len(ring) - 1): Fa += [(a * m_ + i, a * m_ + i + 1, (a + 1) * m_ + i + 1, (a + 1) * m_ + i) for i in range(m_ - 1)]
    put('Panel_Hood', susp.mesh('h', [(V, Fa)]), LE, body, col, .9); line = [F @ Vector((x * 1.0004, y + .0002, .022)) for x, y in out if y > -.02]; nr = [(F.to_3x3() @ Vector((x * .35, max(y, .02), 0))).normalized() for x, y in out if y > -.02]; put('Panel_Hood_Stitch', susp.mesh('s', seam(line, nr, .0050, .0034, .00048)), TH, body, col)
    # ----- start button under a red flip cover, switches
    pv = rig.verts(O['Switch_Panel']); wv, EV = np.linalg.eigh(np.cov((pv - pv.mean(0)).T)); nz = Vector(EV[:, 0]); nz = nz if nz.z > 0 else -nz; pc = Vector((pv.max(0) + pv.min(0)) / 2); K = frame(pc, (0, 1, 0), nz); zt = max((K.inverted() @ Vector(p)).z for p in pv)
    for o in [f'Switch_{i}_{s}' for i in range(3) for s in 'LR'] + ['Start_Cover']: O[o].hide_render = O[o].hide_viewport = True
    put('Start_Panel', susp.mesh('p', [place(plate(rounded([(-.092, .036), (.092, .036), (.084, -.040), (-.084, -.040)], .008), .006, .0014, 3, zt - .0045), K)]), CA, body, col, .5); z = zt + .0015
    put('Start_Bezel', susp.mesh('p', [place(lathe((0, 0, z - .001), (0, 0, 1), [(0, .0150), (.0052, .0200), (.0064, .0193), (.0064, .0176), (.0010, .0160)], 64, False), K)]), AL, body, col, .5)
    btn = rig.pivot('Start_Button_Pivot', K @ Matrix.Translation((0, 0, z)), body, col, 0); rig.drive(btn, 'location', 2, '-0.0024*start_press', ctrl, 'start_press')
    put('Start_Button', susp.mesh('p', [place(lathe((0, 0, z + .0010), (0, 0, 1), [(0, .0146), (.0068, .0146), (.0082, .0136), (.0082, .0129), (.0076, .0122), (.0072, .002)], 64), K)]), RD, btn, col, .5)
    put('Start_Ring', susp.mesh('p', [place(lathe((0, 0, z + .0014), (0, 0, 1), [(0, .0149), (.0046, .0149), (.0046, .0172), (0, .0165)], 64, True), K)]), SG, body, col, .5); put('Start_Text', J([label(t, None, K, (0, y), z + .0084, .0003, width=wd) for t, y, wd in (('START', .0030, .0150), ('ENGINE', -.0026, .0112), ('STOP', -.0068, .0070))]), IC, btn, col)
    hinge = rig.pivot('Start_Cover_Pivot', K @ Matrix.Translation((0, .0275, z + .004)), body, col, 0); rig.drive(hinge, 'rotation_euler', 0, 'radians(start_cover)', ctrl, 'start_cover')
    fr = [(-.0245, -.0245, .004), (.0245, -.0245, .004)]; cov = [place(bar((-.0250, -.0250, z + .0125), (-.0190, .0290, z + .0165), .0012), K), place(bar((.0190, -.0250, z + .0125), (.0250, .0290, z + .0165), .0012), K), place(bar((-.0250, -.0285, z + .0125), (.0250, -.0195, z + .0165), .0012), K), place(bar((-.0250, .0195, z + .0125), (.0250, .0260, z + .0165), .0012), K), place(bar((-.0250, -.0285, z + .0008), (.0250, -.0255, z + .0150), .0010), K), place(rod((-.0255, .0275, z + .0040), (.0255, .0275, z + .0040), .0028, 20), K), place(bar((-.0250, .0245, z + .0030), (-.0190, .0300, z + .0150), .0010), K), place(bar((.0190, .0245, z + .0030), (.0250, .0300, z + .0150), .0010), K)]
    put('Start_Guard', susp.mesh('g', cov), RD, hinge, col, .5); tog, base, icons = [], [], []
    for q in (-1, 1):
        for i, t in enumerate(('ESC', 'LIFT') if q < 0 else ('FAN', 'AUX')):
            x = q * (.0435 + .0225 * i); base.append(place(lathe((x, .004, z - .001), (x, .004, 1), [(0, .0070), (.0026, .0070), (.0032, .0062), (.0046, .0048)], 6), K)); d = Vector((0, .42 if (i + (q > 0)) % 2 else -.42, 1)).normalized(); p = Vector((x, .004, z + .003)); tog.append(place(lathe(p, p + d, [(0, .0020), (.010, .0026), (.0150, .0032), (.0170, .0028), (.0178, .0014)], 20), K)); icons.append(label(t, .0027, K, (x, -.0145), z + .0001))
    put('Start_Toggles', susp.mesh('t', tog), AL, body, col, .5); put('Start_Toggle_Nuts', susp.mesh('t', base), DK, body, col, .5); put('Start_Icons', J(icons), IC, body, col)
    # ----- seams on dash and console, name on the passenger side
    TD = tree(['Dash']); out_ = []
    for x0 in (-.735,):
        P_, N_ = [], []
        for y in np.linspace(-.70, .70, 141):
            h_ = TD.ray_cast(Vector((x0, y, 1.0)), Vector((0, 0, -1)))
            if h_[0] and not -.545 < y < -.20: P_.append(h_[0]); N_.append(h_[1] if h_[1].z > 0 else -h_[1])
            elif len(P_) > 3: out_ += seam(P_, N_); P_, N_ = [], []
        if len(P_) > 3: out_ += seam(P_, N_)
    TC = tree(['Console'])
    for q in (-1, 1):
        P_, N_ = [], []
        for x in np.linspace(-.38, .20, 60):
            h_ = TC.ray_cast(Vector((x, q * .088, 1.0)), Vector((0, 0, -1)))
            if h_[0]: P_.append(h_[0]); N_.append(h_[1] if h_[1].z > 0 else -h_[1])
        if len(P_) > 3: out_ += seam(P_, N_)
    put('Cabin_Stitches', susp.mesh('s', out_), TH, body, col); hits = {}
    def face(y, z_): return TD.ray_cast(Vector((-.3, y, z_)), Vector((-1, 0, 0)))[0]
    p0, p1 = face(.45, .728), face(.45, .742)
    if p0 and p1:
        up = (p1 - p0).normalized(); nrm = Vector((0, 1, 0)).cross(up).normalized(); nrm = nrm if nrm.x > 0 else -nrm; Z = frame(face(.45, .735), (0, 1, 0), nrm); put('Dash_Strip', susp.mesh('d', [place(plate(rounded([(-.150, .013), (.150, .013), (.158, -.013), (-.158, -.013)], .004), .004, .0010, 3, -.0014), Z)]), CA, body, col, .5); put('Dash_Name', label('BIANCO ROSSO', None, Z, (0, 0), .0026, .0012, width=.170), AL, body, col)
def parts_join(ms):
    bm = bmesh.new()
    for m in ms: bm.from_mesh(m)
    r = bpy.data.meshes.new('j'); bm.to_mesh(r); bm.free(); return r
