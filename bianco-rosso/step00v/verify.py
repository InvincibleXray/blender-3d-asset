"""blender -b scenes/bianco-rosso_00v.blend -P verify.py -- same | fit | move | solid"""
import bpy, sys, itertools, fnmatch
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root = Path(__file__).resolve().parent; mode = sys.argv[sys.argv.index('--') + 1]; sc = bpy.context.scene; O = sc.objects; C = O['CAR_Control']; bad = []
def pose(**k):
    for a, b in k.items(): C[a] = float(b)
    C.update_tag(); sc.frame_set(1)
def tree(n):
    o = O[n]; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); M = o.matrix_world; me.calc_loop_triangles(); t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(x.vertices) for x in me.loop_triangles]); e.to_mesh_clear(); return t
new = [o.name for o in O if o.get('stage') == '00V' and o.type == 'MESH']; mv = [n for n in new if 'Mount' in n or 'Arm' in n]
def box(n): P = np.array([O[n].matrix_world @ Vector(c) for c in O[n].bound_box]); return P.min(0), P.max(0)
T = {}
def clash(A, B, allow, tag=''):
    bx = {n: box(n) for n in {*A, *B}}
    for a in A:
        for b in B:
            if (bx[a][0] > bx[b][1]).any() or (bx[b][0] > bx[a][1]).any() or any(fnmatch.fnmatch(a, x) and fnmatch.fnmatch(b, y) for x, y in allow): continue
            for n in (a, b): T.setdefault(n, tree(n)) if n not in T else 0
            k = len(T[a].overlap(T[b]))
            if k: bad.append((tag, a, b, k))
def cars(): return [o.name for o in O if o.type == 'MESH' and not o.hide_render and o.get('stage') != '00V' and max(o.matrix_world.translation.length, 0) < 4 and not o.name.startswith(('Ghost', 'Ground', 'Glass_', 'Liner', 'Section', 'Fire', 'Spark', 'Flame', 'Set_')) and 'card' not in o.name and 'strip' not in o.name]
# parts that are bolted or pushed into each other on purpose
SEAT = [('Chassis_Front_Tower_*', 'Front_Subframe'), ('Chassis_Front_Rail_*', 'Front_Subframe'), ('Chassis_Front_Rail_*', 'Front_Hose_Bracket_*'), ('Chassis_Front_Tower_*', 'Front_Hose_Bracket_*'), ('Chassis_Bay_Tower_Rear_*', 'Rear_Subframe'), ('Chassis_Bay_Tower_*', 'Brace_Foot_*'), ('Chassis_Bay_Tower_*', 'Brace_Ends_*'), ('Engine_Rail*', 'Rear_Subframe'), ('Chassis_Lower_Rail_*', 'Rear_Subframe'), ('Chassis_X_Brace', 'Rear_Subframe'), ('Chassis_Sill_Node_*', 'Cabin_Floor'), ('Chassis_Sill_Node_*', 'A_Post_*'),
        ('Engine_Arm*', 'Engine_Block_V10*'), ('Chassis_Gearbox_Arm*', 'Gearbox*'), ('Chassis_Torque_Link_Pad*', 'Timing_Case'), ('Chassis_Propshaft*', 'Firewall'), ('Chassis_Propshaft*', 'Cabin_Bulkhead'), ('Chassis_Propshaft*', 'Console'), ('Chassis_Propshaft_Joints', 'Front_Differential'), ('Chassis_Propshaft_Joints', 'Gearbox*')]
if mode == 'same':
    names = [o.name for o in O if o.type == 'MESH' and o.get('stage') != '00V' and o.get('reshaped') != '00V']; stamp = lambda: {n: (len(O[n].data.vertices), tuple(np.round(np.array(O[n].matrix_world).ravel(), 4)), tuple(round(x, 4) for c in O[n].bound_box for x in c)) for n in names if n in O}
    pose(); a = stamp(); bpy.ops.wm.open_mainfile(filepath=str(root.parent / 'step00u/scenes/bianco-rosso_00u.blend')); sc = bpy.context.scene; O = sc.objects; sc.frame_set(1); b = stamp(); bad = [n for n in names if a[n] != b.get(n)]; gone = [o.name for o in O if o.type == 'MESH' and o.name not in a and o.name != 'Engine_Bay']; bad += [('missing', g) for g in gone]; print('INFO compared', len(a))
elif mode == 'fit': pose(); clash(new, cars(), SEAT)
elif mode == 'move':
    mov = [n for n in cars() if any(fnmatch.fnmatch(n, p) for p in ('Front_Arm*', 'Rear_Arm*', '*_Upright*', '*_Damper*', '*_Spring_*', '*_Shaft*', '*_Link_*', 'Steering*', '*Hose*', 'Door_*', 'Side_Glass*', 'Tyre*', 'Alloy*', 'Caliper*', 'Disc*', 'Bonnet*', 'Cover_Frame', 'Brake_Line*'))]
    for tag, k in (('bump', dict(heave=-28)), ('droop', dict(heave=28)), ('left', dict(heave=0, steer=20)), ('right', dict(steer=-20, roll=2)), ('open', dict(steer=0, roll=0, door_L=60, door_R=60, bonnet=60, engine_cover=60))): 
        pose(**k); [T.pop(n, None) for n in list(T)] ; clash(new, mov, SEAT, tag); print('INFO', tag, len(mov))
elif mode == 'solid':
    import bmesh
    for n in new + ['Engine_Bay']:
        bm = bmesh.new(); bm.from_mesh(O[n].data); k = sum(not e.is_manifold for e in bm.edges); z = sum(f.calc_area() < 1e-13 for f in bm.faces); v = bm.calc_volume(signed=True) if not k else 1; bm.free()
        if k or v < 0 or z: bad.append((n, 'open edges', k, 'zero faces', z, 'volume', v))
    print('INFO checked', len(new))
bad = sorted(set(map(str, bad))); print('RESULT', mode, 'PASS' if not bad else f'FAIL {len(bad)}'); [print('  BAD', b) for b in bad[:32]]; sys.exit(bool(bad))
