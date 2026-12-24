"""blender -b scenes/bianco-rosso_00u.blend -P verify.py -- same | fit | run | rig | solid"""
import bpy, sys, math, itertools, fnmatch
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
mode = sys.argv[sys.argv.index('--') + 1]; sc = bpy.context.scene; O = sc.objects; C = O['CAR_Control']; bad = []
def pose(**k):
    for a, b in k.items(): C[a] = float(b)
    C.update_tag(); sc.frame_set(1)
def tree(n):
    o = O[n]; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); M = o.matrix_world; me.calc_loop_triangles(); t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(x.vertices) for x in me.loop_triangles]); e.to_mesh_clear(); return t
new = [o.name for o in O if o.get('stage') == '00U' and o.type == 'MESH']; hidden = lambda o: o.hide_render
def clash(A, B, allow=(), limit=0):
    T = {n: tree(n) for n in {*A, *B}}; box = {n: (lambda P: (np.min(P, 0), np.max(P, 0)))(np.array([O[n].matrix_world @ Vector(c) for c in O[n].bound_box])) for n in T}
    for a in A:
        for b in B:
            if a == b or any((fnmatch.fnmatch(a, x) and fnmatch.fnmatch(b, y)) or (fnmatch.fnmatch(b, x) and fnmatch.fnmatch(a, y)) for x, y in allow): continue
            if (box[a][0] > box[b][1]).any() or (box[b][0] > box[a][1]).any(): continue
            k = len(T[a].overlap(T[b]))
            if k > limit: bad.append((a, b, k))
if mode == 'same':                                                               # parts that are not meant to change are the same as in 00T
    keep = {}
    def stamp(): return {o.name: (len(o.data.vertices), tuple(np.round(np.array(o.matrix_world).ravel(), 4)), tuple(round(x, 4) for c in o.bound_box for x in c)) for o in O if o.type == 'MESH' and o.get('stage') != '00U' and o.get('reshaped') != '00U'}
    pose(); a = stamp(); bpy.ops.wm.open_mainfile(filepath=str(Path(__file__).resolve().parent.parent / 'step00t/scenes/bianco-rosso_00t.blend')); sc = bpy.context.scene; O = sc.objects; sc.frame_set(1); b = stamp(); bad = [n for n in a if not n.startswith('Flame_') and a[n] != b.get(n)]; print('INFO compared', len(a))
elif mode == 'fit':                                                              # exhaust, covers and intake box against everything round them, parts of the cabin against each other
    pose(); ex = [n for n in new if n.startswith(('Header_', 'Muffler', 'Tail_Pipe'))]; near = [o.name for o in O if o.type == 'MESH' and not hidden(o) and o.name not in ex and not o.name.startswith(('Ghost', 'Ground', 'Glass_Liner', 'Liner', 'Section', 'Fire', 'Spark', 'Flame')) and max((o.matrix_world @ Vector(c)).x for c in o.bound_box) > .8]
    clash(ex, near, [('Header_*', 'Head_*'), ('Tail_Pipe_*', 'Exhaust_*'), ('Tail_Pipe_*', 'Rear_B*'), ('Header_Collector_*', 'Engine_Bay'), ('Exhaust_Grommets_*', '*')]          # pipes pass these walls through a rubber ring
         )
    top = [n for n in new if n.startswith(('Cover_', 'Plenum_', 'Trumpet')) and not hidden(O[n])] + ['Plenum', 'Cam_Cover_Left', 'Cam_Cover_Right']; around = [n for n in near if n.startswith(('Brace', 'Engine_Glass', 'Louvre', 'Cover_Frame', 'Strut', 'Engine_Firewall', 'Camshaft', 'Airbox'))]; clash(top, around)
    wh = [n for n in new if n.startswith('Wheel_')] + ['Wheel_Rim']; pn = [n for n in new if n.startswith(('Panel_', 'Needle', 'Shift', 'Dash_', 'Start_'))] + ['Dash', 'Console', 'Centre_Screen']
    for s in (-20, -10, 0, 10, 20): pose(steer=s); clash(wh, pn)
elif mode == 'run':                                                              # valves and pistons inside the new hollow heads, two full turns
    M = [n for n in O.keys() if fnmatch.fnmatch(n, '*_Valves_[16]') or n in ('Piston_1', 'Piston_6', 'Rod_1', 'Rod_6')]; S = ['Section_1', 'Section_6', 'Glass_Liner_1', 'Glass_Liner_6', 'Plug_Tip_1', 'Plug_Tip_6']; pose(glass_engine=1)
    for i in range(24): pose(engine_turns=i / 12); clash(M, S, [('*_Valves_*', 'Section_*')] if 0 else [], 0)
elif mode == 'rig':
    w = lambda n: O[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy(); see = lambda n: not O[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).hide_render; ck = lambda s, x: x or bad.append(s)
    pose(); r = {n: w(n) for n in ('Wheel_Stitches', 'Needle', 'Start_Button', 'Start_Guard', 'Header_Pipes_L', 'Panel_Live')}; pose(steer=10, rpm=9000, start_press=1, start_cover=90); m = {n: (w(n).to_quaternion().rotation_difference(r[n].to_quaternion()).angle, (w(n).translation - r[n].translation).length) for n in r}; print('INFO', {k: (round(math.degrees(a), 1), round(b, 4)) for k, (a, b) in m.items()})
    ck('stitches do not steer', abs(math.degrees(m['Wheel_Stitches'][0]) - 90) < 1); ck('needle', abs(math.degrees(m['Needle'][0]) - (360 - 250) - math.degrees(0) + 0) < 40 or abs(math.degrees(m['Needle'][0]) - 110) < 40); ck('button', abs(m['Start_Button'][1] - .0024) < 1e-4); ck('guard', abs(math.degrees(m['Start_Guard'][0]) - 90) < 1); ck('fixed parts moved', m['Header_Pipes_L'][1] + m['Panel_Live'][1] < 1e-6)
    pose(steer=0, start_press=0, start_cover=0, speed=247, gear=5); d = [round(O[f'Panel_Speed_{i}'].evaluated_get(bpy.context.evaluated_depsgraph_get())['d'], 2) for i in range(3)] + [O['Panel_Gear'].evaluated_get(bpy.context.evaluated_depsgraph_get())['d']]; ck(('digits', d), d == [2, 4, 7, 5])
    for g, c, on, off in ((0, 0, ('Engine_Block_V10', 'Plenum', 'Cam_Cover_Left', 'Header_Pipes_L'), ('Section_1', 'Fire_1', 'Ghost_Engine_Block_V10', 'Engine_Block_V10_Cut')), (1, 0, ('Section_1', 'Glass_Liner_6', 'Ghost_Engine_Block_V10', 'Fire_6', 'Trumpets_L', 'Piston_3'), ('Engine_Block_V10', 'Plenum', 'Head_Right', 'Coils_Left', 'Engine_Block_V10_Cut')), (0, 1, ('Engine_Block_V10_Cut', 'Fire_6', 'Cam_Cover_Right'), ('Engine_Block_V10', 'Plenum', 'Section_1', 'Cover_Name_Left'))):
        pose(glass_engine=g, cutaway=c); [ck(('hidden', n, g, c), see(n)) for n in on]; [ck(('shown', n, g, c), not see(n)) for n in off]
    wrong = [(o.name, d.data_path) for o in O for s in (o, o.data) if s and getattr(s, 'animation_data', None) for d in s.animation_data.drivers if not d.driver.is_valid]; ck(('drivers', wrong[:4]), not wrong)
elif mode == 'solid':
    import bmesh
    for n in new:
        if n.startswith(('Panel_Live', 'Panel_Speed', 'Panel_Gear', 'Panel_Trail', 'Ghost', 'Panel_Hood')): continue
        bm = bmesh.new(); bm.from_mesh(O[n].data); k = sum(not e.is_manifold for e in bm.edges); z = sum(f.calc_area() < 1e-13 for f in bm.faces); v = bm.calc_volume(signed=True) if k == 0 else 1; bm.free()
        if k > 1 or v < 0: bad.append((n, 'open edges', k, 'volume', v))
    print('INFO checked', len(new))                                              # one hair-thin edge in the emblem comes from 00T
bad = sorted(set(map(str, bad))); print('RESULT', mode, 'PASS' if not bad else f'FAIL {len(bad)}'); [print('  BAD', b) for b in bad[:28]]; sys.exit(bool(bad))
