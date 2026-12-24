"""00V: puts the frame of frame.py into the car: aluminium space frame, cast nodes, carbon ring and tunnel, engine mounts, propshaft, tank."""
import bpy, bmesh, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
import parts, susp, engine2 as E2
from parts import material, put
R = Path(__file__).resolve().parent
def mesh(name, D, mirror):
    V, F, K = D[f'{name}|V'].astype(float), D[f'{name}|F'], D[f'{name}|K']; F = np.split(F, np.cumsum(K)[:-1])
    if mirror: V = V * [1, -1, 1]; F = [f[::-1] for f in F]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [f.tolist() for f in F]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def oval(x, z, a0, a1, L=.040, H=.030, axis='y'):
    """Slot cutter through a rail, long side along the car."""
    n = 14; o = [(x + s * (L - H) / 2 + H / 2 * math.cos(t), z + H / 2 * math.sin(t)) for s, b in ((1, -90), (-1, 90)) for t in [math.radians(b + 180 * i / n) for i in range(n + 1)]]; m = len(o)
    V = [Vector((x_, a, z_)) for a in (a0, a1) for x_, z_ in o]; return V, [tuple(reversed(range(m))), tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
def build(sc, col):
    D = np.load(R / 'work/frame.npz'); J = json.load(open(R / 'work/frame.json')); body = sc.objects['CAR_Body']; old = bpy.data.materials
    M = dict(extrusion=material('Frame | extruded aluminium', (.80, .81, .82), .30, 1., .07, 38., .00003), casting=material('Frame | cast aluminium', (.62, .63, .645), .44, 1., .08, 55., .00020), carbon=E2.twill('Frame | carbon', .0045, 'YZ'), tunnel=E2.twill('Frame | carbon tunnel', .0045, 'XY'), steel=old['V10 | steel'], rubber=material('Frame | mount rubber', (.014, .014, .015), .58, 0., .06, 90., .00008), dark=material('Frame | tank polymer', (.016, .016, .018), .42, 0., .06, 45., .00012), bolt=material('Frame | plated bolt', (.72, .66, .50), .26, 1., .05, 80.))
    slots = {'Engine_Rail': [oval(x, .454, .30, .45) for x in (1.030, 1.085, 1.140)], 'Upper_Rail_Rear': [oval(x, .778, .50, .70, .052, .032) for x in np.arange(.88, 1.48, .082)] + [oval(x, .778, .50, .70, .052, .032) for x in (1.655, 1.737)], 'Engine_Rail_Rear': [oval(1.665, .454, .30, .45)], 'Ring_Node_Top': []}
    made = []
    for n, (mat, side) in J.items():
        for s in ('_L', '_R') if side else ('',):
            me = mesh(n, D, s == '_R'); k = -1 if s == '_L' else 1; c = slots.get(n)
            if c: me = E2.cut(me, [([Vector((v.x, v.y * k, v.z)) for v in V], F if k > 0 else [f[::-1] for f in F]) for V, F in c])
            made.append(put(('Engine_' + n[7:] if n.startswith('Engine_') else 'Chassis_' + n) + s, me, M['tunnel'] if n in ('Tunnel', 'Propshaft') else M[mat], body, col, .55))
    b = sc.objects['Engine_Bay']; me = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(b.matrix_world); mats = list(b.data.materials); bm = bmesh.new(); bm.from_mesh(me); print('INFO bay: open edges', sum(not e.is_manifold for e in bm.edges), 'modifiers', [m.type for m in b.modifiers]); bm.free()        # the bay floor was a plain sheet that hid everything below it
    me = E2.cut(me, [susp.bar((.700, -.532, .47), (1.815, .532, .5445), .010)]); put('Engine_Bay', me, mats, body, col, .6); return made
