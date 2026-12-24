"""00S extras: opening engine cover with gas struts, sweeping wipers that follow the glass, seat belts, rear number plate."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import susp
from look import RED

PLATE = 'BIANCO'
COVER = ['Cover_Frame', 'Engine_Glass', 'Cover_Accent_L', 'Cover_Accent_R'] + [f'Louvre_{i}' for i in range(1, 7)]
HINGE = (.672, 0, 1.118)                              # front edge of the cover, on its outer skin: every point below it swings away from the roof
COVER_MAX = 42.
WIPE_KEYS, WIPE_FRAMES = 10, 36                       # shapes per sweep; one full wipe takes 1.5 s at 24 fps

def material(name, colour, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*colour, 1)
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m

def shared(name, colour, **k): return bpy.data.materials.get(name) or material(name, colour, **k)

def add(col, name, me, mat, angle=.6):
    me.name = name; me.materials.clear(); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=angle)
    o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = '00S'; return o
def pair(sc, col, name, parts, mat, angle=.6):
    a = susp.fuse(name + '_L', parts, sc); b = a.copy(); b.transform(Matrix.Scale(-1, 4, (0, 1, 0))); b.flip_normals(); add(col, name + '_L', a, mat, angle); add(col, name + '_R', b, mat, angle)

def webbing(pts, w=.046, t=.0018, n=40):
    """Belt strap: a flat band, its width along the car, through smooth points."""
    P = [Vector(p) for p in pts]; C = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for q in np.arange(n) / n: C.append(.5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q ** 3))
    C.append(P[-1]); V, F = [], []; X = Vector((1, 0, 0))
    for i, c in enumerate(C):
        d = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); u = (X - d * X.dot(d)).normalized(); m = d.cross(u)
        V += [c + u * a + m * b for a, b in ((-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2))]
    for i in range(len(C) - 1): F += [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for k in range(4)]
    return V, F + [(3, 2, 1, 0), tuple(4 * len(C) - 4 + k for k in range(4))]

def belts(sc, col):
    M = bpy.data.materials; BLK, SAT, ALU = M['Trim | satin black'], M['Cabin | satin graphite'], M['Satin aluminium']; web = material('Belt | red webbing', RED, Roughness=.75)
    V = lambda x, a, z: Vector((x, -a, z)); bar = lambda x0, x1, a0, a1, z0, z1, c=.002: susp.bar((x0, -a1, z0), (x1, -a0, z1), c)
    pair(sc, col, 'Belt_Strap', [webbing([V(.300, .672, .932), V(.300, .680, .75), V(.300, .690, .50), V(.298, .700, .245)])], web, 1.)                        # hanging run, unworn
    pair(sc, col, 'Belt_Feed', [webbing([V(.300, .678, .934), V(.330, .690, .87), V(.392, .700, .775)])], web, 1.)                                              # to the reel on the bulkhead
    pair(sc, col, 'Belt_Guide', [bar(.268, .332, .666, .684, .934, .948), susp.rod(V(.300, .675, .940), V(.300, .700, .955), .009), bar(.268, .275, .666, .684, .918, .940), bar(.325, .332, .666, .684, .918, .940)], BLK)
    pair(sc, col, 'Belt_Reel', [bar(.362, .420, .670, .730, .705, .775, .006)], SAT)
    pair(sc, col, 'Belt_Anchor', [bar(.270, .326, .692, .708, .2025, .250, .003), susp.rod(V(.298, .708, .222), V(.298, .714, .222), .008, 6)], BLK)
    pair(sc, col, 'Belt_Tongue', [bar(.272, .328, .6815, .6925, .560, .584, .002), bar(.285, .315, .6855, .6885, .584, .618, .001)], ALU)
    pair(sc, col, 'Belt_Buckle', [bar(.052, .088, .150, .172, .365, .445, .004), bar(.062, .078, .156, .166, .28, .37, .002)], BLK)
    pair(sc, col, 'Belt_Button', [bar(.057, .083, .154, .168, .4455, .449, .001)], M['Cabin | red leather'])

def plate(sc, col, tag='Plate', n=(.995, 0, .1), at=(2.2062, 0, .641)):
    """Number plate: embossed letters, a red band at each end, four screws. The rear one sits in its recess with two lamps."""
    n = Vector(n).normalized(); up = Vector((0, 0, 1)); up = (up - n * up.dot(n)).normalized(); side = up.cross(n)                                 # side = reading direction from behind
    W = Matrix((side, up, n)).transposed().to_4x4(); W.translation = Vector(at); w, h = .180, .047
    def put(name, parts, mat, angle=.6): me = susp.fuse(name, parts, sc); me.transform(W); return add(col, name, me, mat, angle)
    put(tag, [susp.bar((-w, -h, 0), (w, h, .0020), .0006)], shared('Plate | white', (.78, .78, .76), Roughness=.35, Coat_Weight=.4))
    rim = [((-w + .003, h - .0048), (w - .003, h - .003)), ((-w + .003, -h + .003), (w - .003, -h + .0048)), ((-w + .003, -h + .003), (-w + .0048, h - .003)), ((w - .0048, -h + .003), (w - .003, h - .003))]
    ink = shared('Plate | letters', (.012, .012, .013), Roughness=.4); put(tag + '_Rim', [susp.bar((*a, .0018), (*b, .0028), .0003) for a, b in rim], ink)
    put(tag + '_Bands', [susp.bar((q * (w - .020) - .0135, -h + .0065, .0018), (q * (w - .020) + .0135, h - .0065, .0026), .0003) for q in (-1, 1)], shared('Plate | red band', RED, Roughness=.35))
    c = bpy.data.curves.new('Plate_Text', 'FONT'); c.body = PLATE; c.font = bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf'); c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.size = .1; c.extrude = .0006; c.space_character = 1.12
    t = bpy.data.objects.new('_t', c); sc.collection.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bpy.data.curves.remove(c)
    v = np.array([q.co for q in me.vertices]); lo, hi = v.min(0), v.max(0); s = min(.066 / (hi[1] - lo[1]), .275 / (hi[0] - lo[0]))
    for q in me.vertices: q.co = ((q.co.x - (lo[0] + hi[0]) / 2) * s, (q.co.y - (lo[1] + hi[1]) / 2) * s, .0018 + (q.co.z - lo[2]) / (hi[2] - lo[2]) * .0016)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free(); me.transform(W); add(col, tag + '_Letters', me, ink, .5)
    put(tag + '_Screws', [susp.rod((a * .125, b * .0385, .0018), (a * .125, b * .0385, .0036), .0042, 20, .0006) for a in (-1, 1) for b in (-1, 1)], bpy.data.materials['Satin aluminium'])

def gas_strut(sc, rig, col, s, q, lo, hi, body, p, foot=-.012):
    """Gas strut from the body (lo) to a lid (hi, on pivot p); both halves keep pointing at each other."""
    M = bpy.data.materials; a = rig.empty(f'Strut_Low_{s}', Matrix.Translation(lo), body, col, .03, 'SPHERE'); b = rig.empty(f'Strut_High_{s}', Matrix.Translation(hi), p, col, .03, 'SPHERE'); L = (hi - lo).length; E = L * .771
    for name, start, target, par, prof, mat in ((f'Strut_Tube_{s}', lo, b, body, [(.004, .005), (.016, .0085), (E, .0085), (E + .004, .005)], 'Trim | satin black'), (f'Strut_Rod_{s}', hi, a, p, [(.004, .0034), (.005, .0038), (L - .03, .0038), (L - .029, .0034)], 'Polished reflector')):
        y = (target.matrix_world.translation - start).normalized(); x = Vector((0, 1, 0)); x = (x - y * x.dot(y)).normalized(); z = x.cross(y); W = Matrix((x, y, z)).transposed().to_4x4(); W.translation = start
        e = rig.empty(name + '_Aim', W, par, col, .04, 'SINGLE_ARROW'); c = e.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = 'TRACK_Y'; bpy.context.view_layer.update()
        o = add(col, name, susp.fuse(name, [susp.lathe(start, start + y, prof, 24), susp.ball(start, .0085, 20)], sc), M[mat]); bpy.context.view_layer.update(); rig.hang(o, e)
    for name, at, par, box in ((f'Strut_Foot_{s}', lo, body, ((-.014, .0095, foot), (.014, .036, .012))), (f'Strut_Lug_{s}', hi, p, ((-.012, -.005, .0095), (.012, .005, .030)))):
        u, v = Vector(box[0]), Vector(box[1]); u.y, v.y = sorted((q * u.y, q * v.y)); o = add(col, name, susp.mesh(name, [susp.bar(at + u, at + v, .002)]), M['Trim | satin black']); bpy.context.view_layer.update(); rig.hang(o, par)

def engine_cover(sc, rig, body, ctrl, col):
    O = sc.objects; p = rig.pivot('Engine_Cover_Hinge', Matrix.Translation(HINGE), body, col, 1)
    for n in COVER: rig.hang(O[n], p)
    rig.drive(p, 'rotation_euler', 1, '-radians(engine_cover)', ctrl, 'engine_cover')
    M = bpy.data.materials
    l = bpy.data.lights.new('Engine bay light', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .9, .12; l.color = (1, .96, .90); b = bpy.data.objects.new(l.name, l); col.objects.link(b); b['stage'] = '00S'
    b.location = (.74, 0, 1.06); b.rotation_euler = (Vector((1.35, 0, .70)) - b.location).to_track_quat('-Z', 'Y').to_euler(); b.visible_camera = b.visible_glossy = b.visible_transmission = False
    bpy.context.view_layer.update(); rig.hang(b, p); rig.drive(l, 'energy', -1, '70*min(1,engine_cover/12)', ctrl, 'engine_cover')                                 # comes on as the cover opens
    for s, q in (('L', -1), ('R', 1)): gas_strut(sc, rig, col, s, q, Vector((1.45, q * .532, .800)), Vector((.985, q * .517, .930)), body, p)

def wipers(sc, rig, body, ctrl, col):
    """Each wiper turns on its own spindle; shapes per angle keep the rubber on the curved glass, as the spring in the arm does."""
    O = sc.objects; g = O['Windscreen'].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = g.to_mesh(); W = O['Windscreen'].matrix_world
    T = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); g.to_mesh_clear(); info = {}
    u = f'max(wiper,wiper_auto*(0.5-0.5*cos(frame*{2 * math.pi / WIPE_FRAMES:.6f})))'
    for i in '01':
        v = rig.verts(O[f'Wiper_Pivot_{i}']); c = Vector((v.max(0) + v.min(0)) / 2); w, E = np.linalg.eigh(np.cov((v - v.mean(0)).T)); n = Vector(E[:, np.argmax(np.abs(E[2]))]).normalized(); n = n if n.z > 0 else -n
        def height(p):
            h = T.ray_cast(p + n * .3, -n)                                   # above the glass, along the spindle
            if h[0] is not None: return h[3] - .3
            q, m, *_ = T.find_nearest(p); m = m if m.dot(n) > 0 else -m; return (p - q).dot(m) / n.dot(m)                  # past the edge: the glass carried on as a plane
        over = lambda p: T.ray_cast(p + n * .3, -n)[0] is not None
        P = {k: [O[f'Wiper_{k}_{i}'].matrix_world @ x.co for x in O[f'Wiper_{k}_{i}'].data.vertices] for k in ('Arm', 'Beam', 'Rubber', 'Clip')}
        turn = lambda p, a: c + Matrix.Rotation(-math.radians(a), 3, n) @ (p - c)
        rest = {k: [height(p) for p in P[k]] for k in P}
        end = max(a for a in np.arange(20, 95, 1.) if all(over(turn(p, b)) for b in np.arange(4, a + 3.5, 1.) for p in P['Rubber'][::7]))
        end = min(end, 82.); clip = sum(P['Clip'], Vector()) / len(P['Clip']); reach = (clip - c).length
        fit = lambda q, h0, a: h0 - height(turn(q, a)); along = [min(1.1, (p - c).length / reach) for p in P['Arm']]
        K = {k: [] for k in P}
        for j in range(1, WIPE_KEYS + 1):
            a = end * j / WIPE_KEYS; tip = fit(clip, height(clip), a)
            bow = max([0.] + [(min(.005, h) - height(turn(p, a)) - tip * t) / (4 * t * (1 - t)) for p, t, h in zip(P['Arm'], along, rest['Arm']) if .25 < t < .88])                      # the arm clears the crown of the glass
            for k in P: K[k].append([tip * t + bow * 4 * t * max(0, 1 - t) for t in along] if k == 'Arm' else [tip if k == 'Clip' else fit(p, h, a) for p, h in zip(P[k], rest[k])])
        piv = rig.pivot(f'Wiper_Spindle_{i}', rig.frame(c, n), body, col, 2); rig.drive(piv, 'rotation_euler', 2, f'-{math.radians(end):.6f}*{u}', ctrl, 'wiper', 'wiper_auto')
        for k in P:
            o = O[f'Wiper_{k}_{i}']; rig.hang(o, piv); inv = o.matrix_world.to_3x3().inverted(); o.shape_key_add(name='Parked', from_mix=False)
            for j in range(1, WIPE_KEYS + 1):
                s = o.shape_key_add(name=f'Sweep {j}', from_mix=False)
                for x, p, d in zip(s.data, o.data.vertices, K[k][j - 1]): x.co = p.co + inv @ (n * d)
                rig.drive(o.data.shape_keys, f'key_blocks["{s.name}"].value', -1, f'max(0,1-abs({WIPE_KEYS}*{u}-{j}))', ctrl, 'wiper', 'wiper_auto')
        info[i] = dict(sweep=float(end), lift_mm=[round(1000 * max(map(abs, sum((K[k][j] for k in ('Rubber',)), [])))) for j in range(WIPE_KEYS)])
    print('INFO wipers', info); return info

def build(sc):
    col = bpy.data.collections.new('00S  |  Extras'); sc.collection.children.link(col); belts(sc, col); plate(sc, col)
    plate(sc, col, 'Front_Plate', (-1, 0, 0), (-2.2085, 0, .200))
    add(col, 'Front_Plate_Bracket', susp.fuse('b', [susp.bar((-2.2082, -.075, .168), (-2.2065, .075, .232), .0005), susp.bar((-2.2068, -.0105, .172), (-2.155, .0105, .228), .001)], sc), bpy.data.materials['Trim | satin black'])
    from lamps import lamp
    m = lamp('Plate lamp | white', (.5, .5, .48), (1., .95, .86)); o = [add(col, f'Plate_Lamp_{s}', susp.mesh('l', [susp.bar((2.2085, q * .075 - .016, .6975), (2.2165, q * .075 + .016, .7005), .0006)]), m) for s, q in (('L', -1), ('R', 1))]
    return col
def link(sc, rig, body, ctrl):
    col = bpy.data.collections['00S  |  Extras']; engine_cover(sc, rig, body, ctrl, col); wipers(sc, rig, body, ctrl, col)
