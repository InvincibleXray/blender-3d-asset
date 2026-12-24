"""00U engine: hollow head slices with ports and trumpets, glass cylinders, a flame that starts at the plug, exhaust system, new covers and intake box.
CAR_Control: glass_engine 1 = block and covers turn into a faint outline and all ten cylinders are of glass; cutaway and engine_fire as before."""
import bpy, bmesh, math, sys
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector
import engine as E, susp, rig, parts, castings as C
from susp import lathe, rod, bar, helix
from parts import material, put, text, warp
A = Path(__file__).resolve().parent / 'assets'; X0, PITCH, STAG, ZC, DECK = E.X0, E.PITCH, E.STAG, E.ZC, E.DECK
XC = lambda q, i: X0 + PITCH * i - q * STAG                                      # q = -1 left bank, +1 right bank
NO = lambda q, i: i + 1 + (5 if q < 0 else 0)
def bankpt(q, x, v, w): return Vector((x, E.S2 * (w - v) * q, ZC + E.S2 * (v + w)))         # v towards the V, w up the cylinder
P = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def raw(name, f=None, flip=False):
    d = np.load(A / f'{name}.npz'); V, F = d['V'].astype(float), d['F']; V = V if f is None else f(V); F = F[:, ::-1] if flip else F
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); return me, d['V'].astype(float)
def centres(me, V): i = np.empty(len(me.polygons) * 4, int); me.polygons.foreach_get('vertices', i); return V[i.reshape(-1, 4)].mean(1)
def paint(me, k): me.polygons.foreach_set('material_index', np.asarray(k, int)); return me

def vis(o, hidden, *props, ctrl):
    """Hide an object by a rule; replaces older rules."""
    for k in ('hide_render', 'hide_viewport'): o.driver_remove(k); rig.drive(o, k, -1, hidden, ctrl, *props)

# ---------- materials that need their own nodes
def ghost():
    m = bpy.data.materials.new('V10 | outline'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o, x, t, e, w, p = [N.new('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'Emission', 'LayerWeight', 'Math')]
    e.inputs[0].default_value = (.45, .72, 1, 1); e.inputs[1].default_value = .42; w.inputs[0].default_value = .12; p.operation = 'POWER'; p.inputs[1].default_value = 3.0; L.new(w.outputs['Facing'], p.inputs[0]); L.new(p.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m
def glass():
    """Thin clear tube: light passes straight through, edges and highlights remain."""
    m = bpy.data.materials.new('V10 | glass liner'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o, x, t, g, w, a = [N.new('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfGlossy', 'LayerWeight', 'Math')]
    t.inputs[0].default_value = (.985, .995, 1, 1); g.inputs['Roughness'].default_value = .03; g.inputs[0].default_value = (.95, .98, 1, 1); w.inputs[0].default_value = .30; a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .34; a.inputs[2].default_value = .012
    L.new(w.outputs['Fresnel'], a.inputs[0]); L.new(a.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m
def fire():
    """Gas in the cylinder. Reads from its object: burn 0-1 (flame ball grows from the plug), glow (brightness), air (blue fresh gas), crown (piston top in metres), swirl (moves the pattern)."""
    m = bpy.data.materials.new('V10 | burning gas'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    def n(k, **s): x = N.new('ShaderNode' + k); [setattr(x, a, b) for a, b in s.items()]; return x
    def M(op, a, b=None, c=None):
        x = n('Math', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        return x.outputs[0]
    at = lambda s: (lambda x: x.outputs['Fac'])(n('Attribute', attribute_type='OBJECT', attribute_name=s)); burn, glow, air, crown, swirl = [at(s) for s in ('burn', 'glow', 'air', 'crown', 'swirl')]
    tc = n('TexCoord'); s = n('SeparateXYZ'); L.new(tc.outputs['Object'], s.inputs[0]); x, y, z = s.outputs; d = M('SQRT', M('ADD', M('ADD', M('MULTIPLY', x, x), M('MULTIPLY', y, y)), M('POWER', M('SUBTRACT', z, .2275), 2.)))
    no = n('TexNoise', noise_dimensions='4D'); L.new(tc.outputs['Object'], no.inputs['Vector']); L.new(swirl, no.inputs['W']); no.inputs['Scale'].default_value = 48; no.inputs['Detail'].default_value = 5.; no.inputs['Roughness'].default_value = .62; no.inputs['Distortion'].default_value = .35; f = no.outputs[0]
    rf = M('MULTIPLY', M('POWER', burn, .62), .135); edge = M('SUBTRACT', M('ADD', rf, M('MULTIPLY', M('SUBTRACT', f, .5), M('MULTIPLY', rf, .75))), d); ball = M('SMOOTHSTEP', edge, 0., .006) if 0 else M('MINIMUM', M('MAXIMUM', M('DIVIDE', edge, .006), 0), 1); rr = M('SQRT', M('ADD', M('MULTIPLY', x, x), M('MULTIPLY', y, y))); wall = M('POWER', M('MINIMUM', M('MAXIMUM', M('DIVIDE', M('SUBTRACT', .0405, rr), .020), 0), 1), 1.4); core = M('ADD', .25, M('MULTIPLY', M('POWER', M('MAXIMUM', M('SUBTRACT', 1., M('DIVIDE', d, .050)), 0), 2.), 3.2)); above = M('MULTIPLY', M('GREATER_THAN', z, crown), wall)
    rim = M('SUBTRACT', 1., M('MINIMUM', M('DIVIDE', M('MAXIMUM', edge, 0), M('ADD', M('MULTIPLY', rf, .5), .004)), 1)); clump = M('POWER', M('MULTIPLY', f, 1.75), 5.)
    hot = n('ValToRGB'); L.new(M('ADD', M('MULTIPLY', clump, .45), M('MULTIPLY', M('SUBTRACT', 1., burn), .35)), hot.inputs[0]); r = hot.color_ramp; r.elements[0].position, r.elements[0].color = .0, (.55, .035, .002, 1); r.elements[1].position, r.elements[1].color = 1., (1, .60, .20, 1); e = r.elements.new(.45); e.color = (1, .19, .015, 1)
    k1 = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', ball, above), glow), M('MULTIPLY', core, M('ADD', M('MULTIPLY', clump, 105.), M('MULTIPLY', rim, 14.))))
    st = n('TexNoise', noise_dimensions='4D'); mp = n('Mapping'); L.new(tc.outputs['Object'], mp.inputs[0]); mp.inputs['Scale'].default_value = (1, 1, .16); L.new(mp.outputs[0], st.inputs['Vector']); L.new(swirl, st.inputs['W']); st.inputs['Scale'].default_value = 85; st.inputs['Detail'].default_value = 2; st.inputs['Distortion'].default_value = .5
    k2 = M('MULTIPLY', M('MULTIPLY', above, air), M('MULTIPLY', M('POWER', M('MULTIPLY', st.outputs[0], 1.6), 7.), 6.5))
    e1, e2, add, out = n('Emission'), n('Emission'), n('AddShader'), n('OutputMaterial'); L.new(hot.outputs[0], e1.inputs[0]); L.new(k1, e1.inputs[1]); e2.inputs[0].default_value = (.10, .42, 1, 1); L.new(k2, e2.inputs[1]); L.new(e1.outputs[0], add.inputs[0]); L.new(e2.outputs[0], add.inputs[1]); L.new(add.outputs[0], out.inputs['Volume']); m.cycles.volume_interpolation = 'LINEAR'; return m
def titanium():
    """Exhaust tube: heat colours by the vertex value `heat` (1 at the engine), a little uneven."""
    m = material('Exhaust | titanium heat', (.6, .6, .6), .24, 1., .05, 55.); N, L = m.node_tree.nodes, m.node_tree.links; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'heat'; no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 26; c = N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'], no.inputs['Vector'])
    s = N.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; L.new(no.outputs[0], s.inputs[0]); s.inputs[1].default_value = .16; L.new(a.outputs['Fac'], s.inputs[2]); r = N.new('ShaderNodeValToRGB'); L.new(s.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[0].color = .06, (.62, .60, .57, 1); e[1].position, e[1].color = 1., (.42, .27, .17, 1)
    for p, k in ((.26, (.84, .66, .36, 1)), (.42, (.74, .42, .24, 1)), (.55, (.50, .24, .48, 1)), (.68, (.22, .34, .74, 1)), (.84, (.30, .46, .66, 1))): e.new(p).color = k
    L.new(r.outputs[0], P(m).inputs['Base Color']); return m
def twill(name, tow=.0021, axes='XY'):
    """2 x 2 twill carbon under clear coat."""
    m = material(name, (.02, .02, .022), .34, 0., Coat_Weight=1., Coat_Roughness=.05); N, L = m.node_tree.nodes, m.node_tree.links; c, s = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ'); L.new(c.outputs['Object'], s.inputs[0])
    def M(op, a, b=None):
        x = N.new('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            elif v is not None: L.new(v, x.inputs[i])
        return x.outputs[0]
    u, v = [M('DIVIDE', s.outputs[k], tow) for k in axes]; over = M('LESS_THAN', M('FLOORED_MODULO', M('ADD', M('FLOOR', u), M('FLOOR', v)), 4.), 2.); fu, fv = [M('SINE', M('MULTIPLY', M('FRACT', k), math.pi)) for k in (u, v)]; h = M('ADD', M('MULTIPLY', over, fv), M('MULTIPLY', M('SUBTRACT', 1., over), fu)); k = M('MULTIPLY', h, M('ADD', .35, M('MULTIPLY', over, .65)))
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[6].default_value = (.006, .006, .007, 1); mix.inputs[7].default_value = (.040, .041, .046, 1); L.new(k, mix.inputs[0]); L.new(mix.outputs[2], P(m).inputs['Base Color']); q = N.new('ShaderNodeBump'); q.inputs['Distance'].default_value = .00025; q.inputs['Strength'].default_value = .4; L.new(h, q.inputs['Height']); L.new(q.outputs[0], P(m).inputs['Normal']); return m
def carbon(): return twill('Bay | carbon', .0036)
def foil():
    m = material('Bay | gold foil', (.86, .60, .22), .20, 1.); N, L = m.node_tree.nodes, m.node_tree.links; c, v, b = [N.new('ShaderNode' + k) for k in ('TexCoord', 'TexVoronoi', 'Bump')]; L.new(c.outputs['Object'], v.inputs['Vector']); v.inputs['Scale'].default_value = 17; b.inputs['Distance'].default_value = .0030; b.inputs['Strength'].default_value = .30; L.new(v.outputs[0], b.inputs['Height']); L.new(b.outputs[0], P(m).inputs['Normal']); return m

# ---------- tubes along a smooth line
def sweep(line, prof, n=28, closed=False):
    """line: rows x, y, z, r. prof: factor(s) of wall, e.g. outer only -> [0]; hollow -> [0, -wall]."""
    pts = [Vector(p[:3]) for p in line]; m = len(pts); T = [(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(m)]; u = T[0].orthogonal().normalized(); V, F, S = [], [], []
    frames = []
    for t in T: u = (u - t * u.dot(t)).normalized(); frames.append((u.copy(), t.cross(u)))
    seq = [(i, 0.) for i in range(m)] + ([(i, prof[1]) for i in reversed(range(m))] if len(prof) > 1 else [])
    for i, off in seq: a, b = frames[i]; r = line[i][3] + off; V += [pts[i] + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for k in range(n)]; S += [i / (m - 1)] * n
    R = len(seq); rings = R if len(prof) > 1 else R - 1
    for j in range(rings): a, b = j * n, (j + 1) % R * n; F += [(a + k, a + (k + 1) % n, b + (k + 1) % n, b + k) for k in range(n)]
    if len(prof) == 1: F += [tuple(reversed(range(n))), tuple(range((R - 1) * n, R * n))]
    return V, F, S
def tubes(name, items):
    """items: (line, prof, heat0, heat1) -> one mesh with the heat value."""
    V, F, H = [], [], []
    for line, prof, h0, h1, *n in items: v, f, s = sweep(line, prof, *n); k = len(V); V += v; F += [tuple(i + k for i in q) for q in f]; H += [h0 + (h1 - h0) * t for t in s]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); a = me.attributes.new('heat', 'FLOAT', 'POINT'); a.data.foreach_set('value', H); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def curve(pts, r, n=8): return C.path([tuple(p) for p in pts], [r] * len(pts) if isinstance(r, (int, float)) else r, n)

def trumpets(q):
    """Intake pipes from the head up into the intake box, with open bell mouths."""
    out = []
    for i in range(5):
        x = XC(q, i); a = bankpt(q, x, .0735, .2925); L = [a, a + Vector((0, -q * .000, .016)), Vector((x, q * .143, a.z + .034)), Vector((x, q * .118, .806)), Vector((x, q * .096, .812)), Vector((x, q * .086, .8135))]
        out.append((curve(L, [.0212, .0212, .0214, .0218, .0245, .0315], 9), [0, -.0022], 0, 0, 40)); out.append((np.array([[*(a + Vector((0, 0, s))), .0268] for s in (-.0004, .0012, .0048, .0060)]), [0, -.0085], 0, 0, 40))
    return out
def header(q):
    """Five pipes to one collector, catalyst, silencer and tail pipe. Returns [(name, items, material key)]."""
    slot = {0: (.470, .562), 1: (.425, .562), 2: (.380, .562), 3: (.447, .603), 4: (.402, .603)}; pipes, flanges, welds = [], [], []; r = .0190; xc = 1.545
    for i in range(5):
        x = XC(q, i); a = bankpt(q, x, -.0735, .2462); d = bankpt(q, 0, -1, -.40) - bankpt(q, 0, 0, 0); d.normalize(); y, z = slot[i]; b = a + d * .030
        last = Vector((xc, q * (.425 + (y - .425) * .62), .580 + (z - .580) * .75)); mid = [Vector((x + .062, q * y, z)), Vector((x + .10, q * y, z))]; far = [] if i == 4 else [Vector((xc - .075, q * y, z))]
        if i == 4: mid = [Vector((x + .055, q * y, z)), Vector((x + .085, q * (y + .004), z))]
        L = curve([a - d * .001, a + d * .012, Vector((x + .006, q * min(abs(b.y) + .012, y), max(b.z - .004, z + .004) if i > 2 else b.z)), Vector((x + .024, q * (y - .022), z + .008)), *mid, *far, last], r, 10)
        pipes.append((L, [0], 1.05, .46 - .02 * i, 28)); flanges.append((np.array([[*(a + d * s), .0232] for s in (-.0005, .0012, .0070, .0082)]), [0], .9, .9, 32))
        for k in (.30, .62): j = int(k * len(L)); t = (L[j + 1] - L[j - 1])[:3]; t = t / np.linalg.norm(t); welds.append((np.array([[*(L[j][:3] + t * s), r + e] for s, e in ((-.0024, 0), (-.0012, .0011), (.0012, .0011), (.0024, 0))]), [0], 1.0 - .5 * k, 1.0 - .5 * k, 28))
    c = lambda x, y, z: (x, q * y, z); body = [(curve([c(1.528, .425, .580), c(1.56, .424, .580), c(1.60, .420, .580), c(1.640, .416, .580)], [.052, .050, .036, .0315], 7), [0], .50, .42, 48)]
    body += [(curve([c(1.634, .416, .580), c(1.660, .415, .580), c(1.672, .414, .580), c(1.780, .406, .580), c(1.792, .405, .580), c(1.850, .3985, .580)], [.0315, .0320, .056, .056, .0320, .0315], 7), [0], .46, .30, 48)]
    can = [(np.array([[1.846 + t, q * (.399 - t * .13), .580, k] for t, k in ((0, .034), (.004, .064), (.010, .070), (.120, .070), (.126, .064), (.130, .034))]), [0], .12, .06, 56)]
    tail = [(curve([c(1.972, .383, .580), c(2.03, .374, .580), c(2.10, .3645, .580), c(2.142, .3625, .580)], [.040, .043, .046, .046], 7), [0, -.0022], .34, .18, 48)]
    return [('Header_Pipes', pipes + welds, 'ti'), ('Header_Flanges', flanges, 'steel'), ('Header_Collector', body, 'ti'), ('Muffler', can, 'can'), ('Tail_Pipe', tail, 'ti')]

def bolts(pts, d, r=.0046, h=.0045):
    """Hexagon bolts with washers standing on pts, axis d."""
    d = Vector(d).normalized(); return susp.mesh('b', [lathe(p - d * .002, p + d, [(0, r * 1.55), (.0030, r * 1.55), (.0033, r * 1.45)], 20) for p in pts] + [lathe(p, p + d, [(0, r), (h - .0006 + .0012, r), (h + .0012, r * .86)], 6) for p in pts])

def build(sc, col):
    import time; t0 = time.time(); tick = lambda s: print('INFO  ', s, round(time.time() - t0, 1), flush=True)
    O, D = sc.objects, bpy.data.materials; ctrl = O['CAR_Control']; body = O['CAR_Body']; ctrl['glass_engine'] = 0.; ctrl.id_properties_ui('glass_engine').update(min=0, max=1); ctrl.update_tag(); bpy.context.view_layer.update()
    M = dict(cast=material('V10 | sand cast alloy', (.56, .57, .58), .46, 1., .08, 40., .00022), port=material('V10 | ported alloy', (.70, .71, .72), .22, 1., .05), cut=material('V10 | red section paint', (.62, .012, .014), .45), box=material('V10 | intake casting', (.47, .48, .50), .36, 1., .035, 30., .00012),
             red=material('V10 | red crackle', (.42, .006, .008), .42, 0., .06, 80., .00045, Coat_Weight=.25, Coat_Roughness=.3), let=material('V10 | machined letters', (.86, .86, .87), .22, 1., .05), carbon_pipe=material('V10 | trumpet alloy', (.74, .75, .77), .16, 1., .04),
             ti=titanium(), can=material('Exhaust | brushed silencer', (.55, .55, .56), .33, 1., .08, 30.), steel=D['V10 | steel'], wire=material('V10 | loom sleeve', (.015, .015, .016), .62), gold=material('V10 | brass fitting', (.72, .50, .20), .28, 1.))
    G, GL, FI = ghost(), glass(), fire(); O_ = {}
    tick('head slices, liners, gas, spark')
    base, V = raw('section', lambda V: V / 1000); base = cut(base, [bar((-.040, -.12, .20), (-.0175, .12, .33), .0001), bar((-.030, -.0098, .19), (0, .0098, .34), .0001)])
    c = np.array([f.center for f in base.polygons]) * 1000; nx = np.array([f.normal for f in base.polygons]); ch, po, pl = C.voids(tuple(c.T)); near = np.minimum.reduce([ch, po, pl]); X_, V_ = c[:, 0], np.abs(c[:, 1]); k = (np.abs(X_ + 17.5) < .02) | ((np.abs(X_) < .02) & (V_ < 9.82)) | ((np.abs(V_ - 9.8) < .02) & (X_ > -17.52) & (X_ < .02)); paint(base, np.where(k, 2, np.where(np.abs(near) < .30, 1, 0)))
    other = base.copy(); other.transform(Matrix.Diagonal((1, -1, 1, 1))); other.flip_normals()
    for me in (base, other): parts.finish(me, [M['cast'], M['port'], M['cut']], .7)
    liner = susp.mesh('liner', [lathe((0, 0, .086), (0, 0, 1), [(0, .0424), (0, .0452), (.0012, .0460), (.1345, .0460), (.1358, .0452), (.1358, .0424)], 96, True)]); parts.finish(liner, GL, .5)
    ring = susp.mesh('ring', [lathe((0, 0, z), (0, 0, 1), [(0, .0424), (0, .0476), (.0008, .0484), (.0052, .0484), (.0060, .0476), (.0060, .0424)], 96, True) for z in (.2158,)]); parts.finish(ring, M['port'], .5)
    gas = susp.mesh('gas', [lathe((0, 0, .100), (0, 0, 1), [(0, .0412), (.1222, .0412), (.1316, .010), (.1322, .001)], 48)]); parts.finish(gas, FI); hook = susp.mesh('hook', [rod((0, 0, DECK + .0025), (0, 0, DECK + .0075), .0013, 12, .0002), bar((-.0016, -.0008, DECK + .0006), (.0060, .0008, DECK + .0014), .0002), bar((.0047, -.0008, DECK + .0010), (.0060, .0008, DECK + .0080), .0002)] + [lathe((0, 0, DECK + .0068 + .0012 * k), (0, 0, 1), [(0, .0040), (.0004, .0050), (.0008, .0040)], 24) for k in range(8)]); parts.finish(hook, M['steel'], .5)
    arc = susp.mesh('arc', [rod((0, 0, DECK + .0013), (0, 0, DECK + .0026), .0007, 10, .0002)]); am = material('V10 | spark', (.6, .8, 1), .5, Emission_Strength=900.); P(am).inputs['Emission Color'].default_value = (.55, .75, 1, 1); parts.finish(arc, am)
    T = (O['ENGINE'], 'theta')
    def child(name, me, par):
        o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00U'; o.parent = par; o.matrix_parent_inverse = Matrix.Identity(4); return o
    for q in (-1, 1):
        for i in range(5):
            n = NO(q, i); b = O[f'Cylinder_{n}']; f = E.fires(q, i); a = f'(theta-{f:.8f})'; s = f'({E.R}*cos{a}+sqrt({E.ROD ** 2:.6f}-({E.R}*sin{a})*({E.R}*sin{a})))'; d = f'fmod(theta-{f:.8f}+{4 * math.pi * 5000:.6f},{4 * math.pi:.8f})'
            for k, me in (('Section', base if q < 0 else other), ('Glass_Liner', liner), ('Liner_Ring', ring), ('Plug_Tip', hook)): o = child(f'{k}_{n}', me, b); vis(o, 'glass_engine<0.5' if k != 'Plug_Tip' else 'glass_engine<0.5 and cutaway<0.5', *(['glass_engine'] if k != 'Plug_Tip' else ['glass_engine', 'cutaway']), ctrl=ctrl)
            for k in ('Glass_Liner', 'Liner_Ring'): O[f'{k}_{n}'].visible_shadow = False
            g = child(f'Fire_{n}', gas, b); lk = f'pow(max(0,(cos(theta/2-{E.peak(q, i, 1 if q < 0 else -1):.8f})-{E.C0:.8f})/{1 - E.C0:.8f}),1.5)'
            for k in ('burn', 'glow', 'air', 'crown', 'swirl'): g[k] = 0.
            rig.drive(g, '["burn"]', -1, f'min(1,{d}/1.5)', ctrl, T); rig.drive(g, '["glow"]', -1, f'engine_fire*(1 if {d}<1.2 else max(0,1-({d}-1.2)/2.6))*(1 if {d}<4 else 0)', ctrl, T, 'engine_fire'); rig.drive(g, '["air"]', -1, f'engine_fire*{lk}', ctrl, T, 'engine_fire'); rig.drive(g, '["crown"]', -1, f'{s}+{E.CROWN}', ctrl, T); rig.drive(g, '["swirl"]', -1, f'{n}+fmod(theta,200)*0.42', ctrl, T)
            vis(g, f'(glass_engine<0.5 and cutaway<0.5) or engine_fire<0.01', 'glass_engine', 'cutaway', 'engine_fire', ctrl=ctrl); g.visible_shadow = False
            k = child(f'Spark_{n}', arc, b); vis(k, f'(glass_engine<0.5 and cutaway<0.5) or engine_fire<0.01 or ({d}>0.16 and {d}<{4 * math.pi - .10:.4f})', 'glass_engine', 'cutaway', 'engine_fire', T, ctrl=ctrl)
            l = bpy.data.lights.new(f'Fire_Light_{n}', 'POINT'); l.color = (1, .42, .12); l.shadow_soft_size = .012; o = child(f'Fire_Light_{n}', l, b); o.location = (0, 0, DECK - .006); o.visible_camera = o.visible_glossy = False; x = l.driver_add('energy').driver; x.type = 'SCRIPTED'
            for nm, own, pth in (('theta', O['ENGINE'], '["theta"]'), ('fire', ctrl, '["engine_fire"]'), ('gl', ctrl, '["glass_engine"]'), ('cu', ctrl, '["cutaway"]')): v = x.variables.new(); v.name = nm; v.targets[0].id = own; v.targets[0].data_path = pth
            x.expression = f'2.2*fire*(1 if gl+cu>0.5 else 0)*max(0,min(1,{d}/0.3)*(1-{d}/2.2))'
            fl = O[f'Flame_{n}']; [fl.driver_remove(k) for k in ('hide_render', 'hide_viewport')]; fl.hide_render = fl.hide_viewport = True                # the old flame disc
    tick('trumpets, exhaust')
    for q, s in ((-1, 'L'), (1, 'R')):
        o = put(f'Trumpets_{s}', tubes('t', trumpets(q)), M['carbon_pipe'], body, col, .6); vis(o, 'cutaway>0.5', 'cutaway', ctrl=ctrl); o = put(f'Trumpet_Seals_{s}', tubes('t', [(np.array([[*(b + (c - b) * k), r] for k, r in ((0, .0212), (.06, .0250), (.5, .0250), (.94, .0250), (1, .0212))]), [0], 0, 0, 36) for i in range(5) for a in [bankpt(q, XC(q, i), .0735, .2925)] for b, c in [(Vector((a.x, q * .1525, a.z + .020)), Vector((a.x, q * .1405, a.z + .036)))]]), M['wire'], body, col, .6); vis(o, 'cutaway>0.5', 'cutaway', ctrl=ctrl)
        for name, items, k in header(q): put(f'{name}_{s}', tubes('h', items), M[k], body, col, .7)
        band = susp.mesh('b', [lathe(Vector((x, q * y, .580)), Vector((x + 1, q * (y - .13), .580)), [(0, .0700), (0, .0722), (.010, .0722), (.010, .0700)], 56, True) for x, y in ((1.866, .3964), (1.948, .3857))]); put(f'Muffler_Bands_{s}', band, M['steel'], body, col)
        put(f'Exhaust_Grommets_{s}', susp.mesh('g', [lathe((x - .006, q * y, .580), (x + 1, q * y - sl * q, .580), [(0, r + .001), (0, r + .010), (.002, r + .012), (.010, r + .012), (.012, r + .010), (.012, r + .001)], 48, True) for x, y, r, sl in ((1.838, .400, .0320, .07), (2.118, .3638, .0465, .05))]), M['wire'], body, col, .6)
        for i in range(5): r = O[f'Runner_{i}_{s}']; [r.driver_remove(k) for k in ('hide_render', 'hide_viewport')]; r.hide_render = r.hide_viewport = True
    tick('covers and intake box')
    for q, side in ((-1, 'Left'), (1, 'Right')):
        def on(V, q=q): V = V / 1000; return np.stack([V[:, 0], E.S2 * (V[:, 2] - V[:, 1]) * q, ZC + E.S2 * (V[:, 1] + V[:, 2])], 1)
        for nm, key in ((f'Cam_Cover_{side}', 'cover'), *(((f'Cam_Cover_{side}_Cut', 'cover_cut'),) if q < 0 else ())):
            me, V = raw(key, on, flip=q > 0); c = centres(me, V)
            if key == 'cover_cut': paint(me, np.where((np.abs(c[:, 1]) < .25) | (np.abs(c[:, 0] - 850) < .25) | (np.abs(c[:, 0] - 1415) < .25), 1, 0))
            put(nm, me, [M['red'], M['cut']], body, col, .75)
        up = bankpt(q, 0, 0, 1) - bankpt(q, 0, 0, 0); g = np.linspace(-90, 0, 91); H = height(C.cover, np.full(91, 1132.5), g, 425., 400.)
        name = warp(dice(text('BIANCO ROSSO', width=.335), .002), lambda a, b, t: bankpt(q, 1.1325 - q * a, -.046 + b, (np.interp(-46 + b * 1000, g, H) - .8 + 2.6 * t) / 1000)); put(f'Cover_Name_{side}', name, M['let'], body, col)
        pts = [bankpt(q, .8525 + .093 * k, .0705 * e, .3722) for k in range(7) for e in (-1, 1)]; put(f'Cover_Bolts_{side}', bolts(pts, up), M['steel'], body, col, .5)
        loom = []; xs = [XC(q, i) for i in range(5)]; vl, wl = .0265, .4215                                                                          # wiring: one loom with a branch to every coil
        L = curve([bankpt(q, .848, vl + .004, .4130), bankpt(q, .872, vl, wl), *[bankpt(q, x + .050, vl + .001 * (-1) ** i, wl) for i, x in enumerate(xs[:4])], bankpt(q, 1.392, vl, wl), bankpt(q, 1.432, vl + .012, .405), bankpt(q, 1.462, .060, .372)], .0052, 14); rib = L.copy(); rib[1::2, 3] -= .0008; loom.append((rib, [0], 0, 0, 14))
        for x in xs: loom.append((curve([bankpt(q, x + .024, vl - .001, wl), bankpt(q, x + .018, vl - .006, wl + .006), bankpt(q, x + .008, vl - .013, wl + .013), bankpt(q, x + .003, .0060, .4345)], .0026, 7), [0], 0, 0, 10))
        put(f'Cover_Loom_{side}', tubes('l', loom), M['wire'], body, col)
        clips = susp.mesh('c', [move_bar(q, x + .050) for x in xs[:4]]); put(f'Cover_Clips_{side}', clips, M['steel'], body, col)
    me, V = raw('plenum', lambda V: V / 1000); put('Plenum', me, M['box'], body, col, .7)
    gy = np.linspace(-80, 80, 81); HP = {x: height(C.plenum, np.full(81, float(x)), gy, 890., 760.) for x in (958, 1312)}; hp = lambda x, y: float(np.interp(y * 1000, gy, HP[x])) / 1000
    z0 = float(HP[1312][10:71].max()) / 1000 + .0012; put('Plenum_Plate', susp.mesh('p', [bar((1.286, -.066, z0 - .012), (1.338, .066, z0 + .0022), .0010)]), D['Trim | gloss black'], body, col, .5)
    v10 = warp(text('V10', height=.036, spacing=1.12), lambda a, b, t: Vector((1.312 - b, a, z0 + .0018 + .0036 * t))); put('Plenum_V10', v10, M['let'], body, col)
    put('Plenum_Plate_Bolts', bolts([Vector((1.312 + a, b, z0 + .0022)) for a in (-.0195, .0195) for b in (-.0590, .0590)], (0, 0, 1), .0024, .0022), M['steel'], body, col, .5)
    pts = [Vector((.872 + .083 * k, .134 * e, .797)) for k in range(7) for e in (-1, 1)]; put('Plenum_Bolts', bolts(pts, (0, 0, 1), .0040, .004), M['steel'], body, col, .5)
    cen = O['CAP_none'] if 'CAP_none' in O else None
    src = [n for n in ('Cap_Field_FrontL', 'Cap_Wolf_FrontL', 'Cap_Eyes_FrontL', 'Cap_Rim_FrontL') if n in O]; Q = np.concatenate([np.array([O[n].matrix_world @ v.co for v in O[n].data.vertices]) for n in src]); lo, hi = Q.min(0), Q.max(0); mid = Vector(((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)); k = .070 / (hi[2] - lo[2]); zt = float(HP[958][20:61].max()) / 1000 + .0030                # emblem on the intake box: the shield of the wheel cap, larger
    plate = susp.mesh('d', [lathe((.958, 0, zt - .014), (.958, 0, 9), [(0, .047), (.0125, .047), (.0140, .0455)], 64)]); put('Plenum_Medal', plate, M['let'], body, col, .5)
    for n in src: me = O[n].data.copy(); W = O[n].matrix_world; me.transform(Matrix(((0, 0, -1, .958), (1, 0, 0, 0), (0, -1, 0, zt), (0, 0, 0, 1))) @ Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation(-Vector((mid.x, hi[1], mid.z))) @ W); put('Plenum_' + n.split('_')[1], me, list(O[n].data.materials), body, col)
    tick('outline copies and what each view hides')
    for n in ('Engine_Block_V10', 'Cam_Cover_Left', 'Cam_Cover_Right'):
        o = bpy.data.objects.new('Ghost_' + n, O[n].data.copy()); o.data.materials.clear(); o.data.materials.append(G); [setattr(f, 'material_index', 0) for f in o.data.polygons]; col.objects.link(o); o['stage'] = '00U'; o.matrix_world = O[n].matrix_world; rig.hang(o, body); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; vis(o, 'glass_engine<0.5', 'glass_engine', ctrl=ctrl)
    both = ['Engine_Block_V10', 'Head_Left', 'Cam_Cover_Left']; two = ('glass_engine', 'cutaway')
    for n in both: vis(O[n], 'cutaway>0.5 or glass_engine>0.5', *two, ctrl=ctrl); vis(O[n + '_Cut'], 'cutaway<0.5 or glass_engine>0.5', *two, ctrl=ctrl)
    for n in ('Head_Right', 'Cam_Cover_Right', 'Timing_Case', 'Coils_Right', 'Oil_Filler', 'Cover_Name_Right', 'Cover_Bolts_Right', 'Cover_Loom_Right', 'Cover_Clips_Right'): vis(O[n], 'glass_engine>0.5', 'glass_engine', ctrl=ctrl)
    for n in ['Plenum', 'Plenum_V10', 'Plenum_Plate', 'Plenum_Plate_Bolts', 'Plenum_Bolts', 'Plenum_Medal', *['Plenum_' + n.split('_')[1] for n in src], 'Throttle_L', 'Throttle_R', 'Coils_Left', 'Cover_Name_Left', 'Cover_Bolts_Left', 'Cover_Loom_Left', 'Cover_Clips_Left']: vis(O[n], 'cutaway>0.5 or glass_engine>0.5', *two, ctrl=ctrl)
    tick('engine bay')
    CB = twill('Bay | brace carbon', .0026); hub = Vector((1.1615, 0, .8965))
    for ax, x0, z0, y0 in (('Front', .781, .932, .474), ('Rear', 1.561, .809, .478)):
        for q, s in ((-1, 'L'), (1, 'R')):
            a, b = Vector((x0, q * y0, z0)), hub + Vector(((-.030 if ax == 'Front' else .030), q * .034, 0)); d = (b - a).normalized(); L = (b - a).length; n = f'Brace_{ax}_{s}'; put(n, susp.mesh('t', [lathe(a + d * .040, b, [(0, .0095), (.004, .0112), (L - .066, .0112), (L - .062, .0095)], 32)]), CB, body, col)
            put(f'Brace_Ends_{ax}_{s}', susp.mesh('t', [lathe(a + d * .010, b, [(0, .0070), (.004, .0085), (.028, .0090), (.036, .0126), (.050, .0126), (.052, .0114)], 28), lathe(b - d * .036, b, [(0, .0114), (.002, .0126), (.014, .0126), (.022, .0090), (.036, .0085)], 28)]), M['let'], body, col, .5)
    hose = [(curve([(.72, q * .300, .640), (.80, q * .352, .640), (1.00, q * .500, .700), (1.30, q * .515, .705), (1.60, q * .500, .690), (1.76, q * .47, .640)], .0135, 14), [0], 0, 0, 24) for q in (-1, 1)] + [(curve([(.70, q * .180, .925), (.80, q * .215, .905), (.98, q * .245, .880), (1.10, q * .240, .872)], .0065, 12), [0], 0, 0, 16) for q in ()]; put('Bay_Hoses', tubes('h', hose), M['wire'], body, col)
    clamp = []
    for L, *_ in hose:
        for k in (.22, .5, .78): i = int(len(L) * k); t_ = Vector(L[i + 1][:3] - L[i - 1][:3]).normalized(); p_ = Vector(L[i][:3]); clamp.append(lathe(p_ - t_ * .005, p_ + t_, [(0, .0138), (0, .0152), (.010, .0152), (.010, .0138)], 28, True))
    put('Bay_Clamps', susp.mesh('c', clamp), M['steel'], body, col, .5)
    for s in 'LR': o = O[f'Airbox_{s}']; o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(carbon())
    for n, m in (('Engine_Bay', carbon()), ('Engine_Firewall', foil())): O[n].data = O[n].data.copy(); O[n].data.materials.clear(); O[n].data.materials.append(m)
def cut(me, solids):
    """Clean straight cuts, one after the other."""
    sc = parts.bench()
    for s in solids:
        a, b = bpy.data.objects.new('_a', me), bpy.data.objects.new('_b', susp.mesh('_b', [s])); [sc.collection.objects.link(o) for o in (a, b)]; m = a.modifiers.new('c', 'BOOLEAN'); m.operation, m.solver, m.object = 'DIFFERENCE', 'MANIFOLD', b; n = parts.worked(a); assert len(n.polygons) > 100, 'cut failed'; [bpy.data.objects.remove(o) for o in (a, b)]; me = n
    return me
def dice(me, step, axis=1):
    """Extra rows of points so that flat letters can follow a curved surface."""
    bm = bmesh.new(); bm.from_mesh(me); lo, hi = [f(v.co[axis] for v in bm.verts) for f in (min, max)]; n = Vector((0, 0, 0)); n[axis] = 1
    for x in np.arange(lo + step, hi, step): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=n * float(x), plane_no=n)
    bm.to_mesh(me); bm.free(); return me
def height(f, x, v, hi, lo):
    """Top surface of a casting above the points (x, v), millimetres."""
    hi, lo = np.full(len(x), hi), np.full(len(x), lo)
    for _ in range(18): m = (hi + lo) / 2; s = f(x, v, m) < 0; lo = np.where(s, m, lo); hi = np.where(s, hi, m)
    return hi
def move_bar(q, x):
    v, f = bar((x - .004, .0185, .4135), (x + .004, .0345, .4285), .0015); return [bankpt(q, *p) for p in v], f
