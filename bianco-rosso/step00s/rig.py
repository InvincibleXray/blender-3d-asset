"""00S rig: makes the finished car move. Every control is a custom property on the empty `CAR_Control`:
drive (m travelled), steer (deg at the front wheels), door_L / door_R (deg), mirror_fold (deg), mirror_glass (deg),
heave (mm the body sinks), pitch (deg nose down), roll (deg), and the lamps 0-1: drl, tail, headlight, high_beam, brake (also dips the nose), ind_L, ind_R, hazard, reverse;
turn (deg: a steady bend, the car follows its arc as `drive` grows), engine_cover (deg), wiper (0-1 position), wiper_auto (1 = keeps wiping), window_L / window_R (0-1 down), bonnet (deg), engine_turns (crank revolutions), engine_auto (rev/s), engine_fire, cutaway (0/1).
Free paths: drive.py."""
import bpy, math, sys
import numpy as np
from mathutils import Matrix, Vector
import susp, lamps, extras, panels, brakes, engine

HINGE = (-0.98, -0.90, 0.50)          # door pivot, left side; clears the fender at every angle
DOOR_TILT = 9.0                       # hinge axis leans, so the door also rises as it opens
DOOR = ['Door_Panel', 'Door_Handle', 'Side_Glass', 'Waist_Seal', 'Door_Card', 'Door_Blade', 'Door_Strap', 'Speaker', 'Corner_Panel', 'Quarterlight_Bar', 'Door_Edge', 'Door_Jamb', 'Vent_Glass']
FOLD = ['Mirror_Shell', 'Mirror_Bezel', 'Mirror_Stalk_Upper', 'Mirror_Stalk_Joint']
FIXED = ['Mirror_Stalk', 'Mirror_Gasket']
STEERING = ['Wheel_Rim', 'Wheel_Hub', 'Wheel_Spoke_L', 'Wheel_Spoke_R', 'Wheel_Spoke_B', 'Wheel_Mark']
PROPS = {'drive': (0.0, -1000, 1000), 'steer': (0.0, -20, 20), 'turn': (0.0, -20, 20), 'engine_cover': (0.0, 0, 42), 'engine_turns': (0.0, -100000, 100000), 'engine_auto': (0.0, 0, 20), 'engine_fire': (1.0, 0, 1), 'cutaway': (0.0, 0, 1), 'wiper': (0.0, 0, 1), 'wiper_auto': (0.0, 0, 1), 'window_L': (0.0, 0, 1), 'window_R': (0.0, 0, 1), 'bonnet': (0.0, 0, 48), 'door_L': (0.0, 0, 62), 'door_R': (0.0, 0, 62),
         'mirror_fold': (0.0, 0, 70), 'mirror_glass': (0.0, -8, 8), 'heave': (0.0, -20, 25), 'pitch': (0.0, -1, 1), 'roll': (0.0, -1, 1), 'drl': (1.0, 0, 1), 'tail': (1.0, 0, 1),
         **{k: (0.0, 0, 1) for k in ('headlight', 'high_beam', 'brake', 'ind_L', 'ind_R', 'hazard', 'reverse')}}
BRAKE_DIP = .5                       # deg of nose dive at full brake
STEER_RATIO = 9.0

def verts(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh()
    v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); e.to_mesh_clear()
    M = np.array(o.matrix_world); return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]

def empty(name, M, parent, col, size=.12, kind='ARROWS'):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; e.empty_display_type = kind
    col.objects.link(e); e['stage'] = '00S'
    if parent: e.parent = parent; e.matrix_parent_inverse = parent.matrix_world.inverted()
    e.matrix_world = M; bpy.context.view_layer.update(); return e

def hang(o, parent):
    M = o.matrix_world.copy(); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted(); o.matrix_world = M

def pivot(name, M, parent, col, axis):
    """Two empties: a fixed one that holds the frame and a moving one whose local rotation starts at zero."""
    base = empty(name + '_Base', M, parent, col, .05, 'PLAIN_AXES')
    e = bpy.data.objects.new(name, None); e.empty_display_size = .12; e.empty_display_type = 'SINGLE_ARROW'; e['stage'] = '00S'
    col.objects.link(e); e.parent = base; e.rotation_mode = 'XYZ'; bpy.context.view_layer.update(); return e

def drive(o, path, index, expr, ctrl, *props):
    d = o.driver_add(path, index).driver; d.type = 'SCRIPTED'
    for p in props:
        own, p = p if isinstance(p, tuple) else (ctrl, p)                     # (object, property) or just a property of CAR_Control
        v = d.variables.new(); v.name = p; v.targets[0].id = own; v.targets[0].data_path = f'["{p}"]'
    d.expression = expr

def frame(origin, z, x=(1, 0, 0)):
    z = Vector(z).normalized(); y = z.cross(Vector(x)).normalized(); x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = origin; return M

def build(sc):
    O = sc.objects; col = bpy.data.collections.new('00S  |  Rig'); sc.collection.children.link(col)
    car = [o for o in O if (o.type in ('MESH', 'CURVE', 'EMPTY') or (o.type == 'LIGHT' and o.get('stage') == '00S')) and o.name != 'Ground' and o.parent is None]
    ctrl = empty('CAR_Control', Matrix.Translation((-2.6, 0, .02)), None, col, .35, 'CIRCLE')
    for k, (v, a, b) in PROPS.items():
        ctrl[k] = v; ctrl.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b)
    root = empty('CAR_Root', Matrix.Identity(4), None, col, 1.0, 'PLAIN_AXES')
    body = pivot('CAR_Body', Matrix.Translation((0, 0, .30)), root, col, 1)                                      # everything sprung; the wheels hang on the root
    for o in car: hang(o, body)
    drive(body, 'location', 2, '-heave/1000', ctrl, 'heave'); drive(body, 'rotation_euler', 1, f'-radians(pitch+{BRAKE_DIP}*brake)', ctrl, 'pitch', 'brake'); drive(body, 'rotation_euler', 0, 'radians(roll)', ctrl, 'roll')
    from drive import L, REAR, TRACK_F, TRACK_R, KEYS
    path = empty('CAR_Path', Matrix.Translation((0, 0, .02)), None, col, .2, 'PLAIN_AXES')                             # working values: bend, heading, baked route
    for k in ('kappa', 'tn', 'baked', *KEYS): path[k] = 0.0
    P = lambda *n: [(path, k) for k in n]
    drive(path, '["kappa"]', -1, f'tan(radians(turn))/{L}', ctrl, 'turn'); drive(path, '["tn"]', -1, 'tan(radians(steer+turn))', ctrl, 'steer', 'turn')
    psi, arc = '(kappa*drive)', 'abs(kappa)>0.00001'
    drive(root, 'location', 0, f'px if baked>0.5 else ({REAR}-sin{psi}/kappa-{REAR}*cos{psi} if {arc} else -drive)', ctrl, 'drive', *P('px', 'baked', 'kappa'))
    drive(root, 'location', 1, f'py if baked>0.5 else ((cos{psi}-1)/kappa-{REAR}*sin{psi} if {arc} else 0)', ctrl, 'drive', *P('py', 'baked', 'kappa'))
    drive(root, 'rotation_euler', 2, 'ph if baked>0.5 else kappa*drive', ctrl, 'drive', *P('ph', 'baked', 'kappa'))
    def rolled(ax, s, sy):                                                    # metres this wheel has rolled: the outer ones go further
        w = f'(1+{sy * (TRACK_F if ax == "Front" else TRACK_R)}*kappa)'; e = f'sqrt({w}*{w}+{L * L:.4f}*kappa*kappa)' if ax == 'Front' else w
        k = f'roll_{ax[0]}{s}'; return f'({k} if baked>0.5 else drive*{e})', ['drive', *P(k, 'baked', 'kappa')]
    rad = {}
    for s, sy in (('L', -1), ('R', 1)):
        for ax in ('Front', 'Rear'):                                          # wheels: tyre joins the hub, hub spins, front knuckle steers
            hub, tyre, kn = O[f'Hub_{ax}{s}'], O[f'Tyre_{ax}_{s}'], O[f'Knuckle_{ax}{s}']
            hang(tyre, hub); v = verts(tyre); rad[ax] = (v[:, 2].max() - v[:, 2].min()) / 2
            c = hub.matrix_world.translation.copy()
            up = pivot(f'Steer_{ax}{s}', Matrix.Translation((c.x, sy * susp.KING[ax], c.z)), root, col, 2) if ax == 'Front' else root
            hang(kn, up)
            sp = pivot(f'Spin_{ax}{s}', Matrix.Translation(c), up, col, 1); hang(hub, sp)
            e, V = rolled(ax, s, sy); drive(sp, 'rotation_euler', 1, f'-{e}/{rad[ax]:.5f}', ctrl, *V)
            if ax == 'Front': drive(up, 'rotation_euler', 2, f'atan(tn/(1+{sy * susp.KING[ax] / L:.5f}*tn))', ctrl, *P('tn'))          # inner wheel turns more
        t = math.radians(DOOR_TILT)
        door = pivot(f'Door_Hinge_{s}', frame((HINGE[0], -sy * HINGE[1], HINGE[2]), (math.sin(t), 0, math.cos(t))), body, col, 2)
        for n in DOOR + FIXED: hang(O[f'{n}_{s}'], door)
        drive(door, 'rotation_euler', 2, f'{sy}*radians(door_{s})', ctrl, f'door_{s}')
        jamb = O[f'Door_Jamb_{s}']                                            # shadow strip behind the shut line: only needed with the door closed
        for p in ('hide_render', 'hide_viewport'): drive(jamb, p, -1, f'door_{s} > 0.4', ctrl, f'door_{s}')
        j = verts(O[f'Mirror_Stalk_Joint_{s}']); jc = (j.max(0) + j.min(0)) / 2
        fold = pivot(f'Mirror_Fold_{s}', Matrix.Translation(jc), door, col, 2)
        for n in FOLD: hang(O[f'{n}_{s}'], fold)
        drive(fold, 'rotation_euler', 2, f'{-sy}*radians(mirror_fold)', ctrl, 'mirror_fold')
        g = verts(O[f'Mirror_Glass_{s}'])
        gl = pivot(f'Mirror_Tilt_{s}', Matrix.Translation(g.mean(0)), fold, col, 2); hang(O[f'Mirror_Glass_{s}'], gl)
        drive(gl, 'rotation_euler', 2, f'{sy}*radians(mirror_glass)', ctrl, 'mirror_glass')
    v = verts(O['Wheel_Rim']); c = v.mean(0); w, E = np.linalg.eigh(np.cov((v - c).T)); n = E[:, 0] * (1 if E[0, 0] > 0 else -1)
    st = pivot('Steering_Pivot', frame((v.max(0) + v.min(0)) / 2, n), body, col, 2)
    for x in STEERING: hang(O[x], st)
    drive(st, 'rotation_euler', 2, f'radians(steer+turn)*{STEER_RATIO}', ctrl, 'steer', 'turn')
    susp.build(sc, sys.modules[__name__], root, body, ctrl, rad, rolled); extras.link(sc, sys.modules[__name__], body, ctrl); panels.link(sc, sys.modules[__name__], body, ctrl); brakes.build(sc, sys.modules[__name__], body, ctrl); engine.link(sc, sys.modules[__name__], body, ctrl); lamps.link(sc, sys.modules[__name__], ctrl)
    bpy.context.view_layer.update()
    return ctrl, dict(radius=rad, steering_axis=n.round(3).tolist())

def pose(ctrl, **k):
    for a, b in k.items(): ctrl[a] = float(b)
    ctrl.update_tag(); bpy.context.view_layer.update()
