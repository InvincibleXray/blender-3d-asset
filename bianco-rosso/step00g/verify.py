"""Verify the saved 00G scene in a fresh Blender 5.3 process.

blender -b scenes/bianco-rosso_00g.blend --python-exit-code 1 -P verify.py
Checks: 00F untouched, saved settings, scene audit, qa_check per new panel, no interference with
the 0B bonnet/fenders or between the new parts, gaps, left/right mirror symmetry, profile fit.
"""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
sys.path[:0] = ['C:/Users/A/AgentSkillsLibrary/blender/blender-asset-qa/scripts',
                'C:/Users/A/AgentSkillsLibrary/blender/blender-scene-setup/scripts']
import qa_check, scene_audit
from config import *
import geometry
sc = bpy.context.scene
report, fail = {}, []
def need(ok, msg):
    if not ok:
        fail.append(msg)
        print('FAIL', msg, flush=True)

need(Path(bpy.data.filepath).resolve() == OUTPUT.resolve(), 'wrong file')
need(sc.camera.name == 'CAM_Cabin34', 'active camera')
need((sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage) == (*HERO_RES, 100), 'resolution')
need(Path(bpy.path.abspath(sc.render.filepath)).resolve() == (root / 'renders/00g.png').resolve(), 'render path')
need(sc.unit_settings.system == 'METRIC' and abs(sc.unit_settings.scale_length - 1) < 1e-9, 'units')
need(all(not o.library and not (o.data and o.data.library) for o in sc.objects), 'linked data')
audit = scene_audit.run()
(root / 'renders/audit.json').write_text(json.dumps(audit, indent=2, default=str))
need(audit['ok'], 'scene audit')
report['source_sha256'] = hashlib.sha256(PREVIOUS.read_bytes()).hexdigest().upper()

# ---- every 00F object unchanged (three studio lights only gain a windscreen-exclude receiver set)
NEW = ['Windscreen', 'Greenhouse_Frame', 'Cowl', 'Windscreen_Seal', 'Pillar_Foot_Seal_L', 'Pillar_Foot_Seal_R', 'Roof_Outline_Guide', 'Roof_Crown_Guide']
with bpy.data.libraries.load(str(PREVIOUS), link=False) as (src, dst):
    src_names = list(src.objects)
    dst.objects = list(src.objects)
tmp = bpy.data.collections.new('_baseline')
sc.collection.children.link(tmp)
pairs = [(n, o) for n, o in zip(src_names, dst.objects) if o is not None]
for _, o in pairs:
    tmp.objects.link(o)
bpy.context.view_layer.update()
changed = []
for name, ref in pairs:
    ob = sc.objects.get(name)
    if ob is None or ob is ref:
        changed.append(name + ' missing'); continue
    if ob.type != ref.type or ob.matrix_world != ref.matrix_world or ob.hide_render != ref.hide_render:
        changed.append(name + ' moved/visibility'); continue
    if ob.type == 'MESH':
        if len(ob.data.vertices) != len(ref.data.vertices) or any(a.co != b.co for a, b in zip(ob.data.vertices, ref.data.vertices)):
            changed.append(name + ' vertices')
        if [m.type for m in ob.modifiers] != [m.type for m in ref.modifiers]:
            changed.append(name + ' modifiers')
    if ob.type == 'LIGHT':
        rc = ob.light_linking.receiver_collection
        if name in GLASS_EXCLUDE:
            ok = ref.light_linking.receiver_collection is None and rc and list(rc.objects) == [sc.objects['Windscreen']] \
                 and rc.collection_objects[0].light_linking.link_state == 'EXCLUDE'
        else:
            ok = (rc.name if rc else None) == (ref.light_linking.receiver_collection.name.rsplit('.', 1)[0] if ref.light_linking.receiver_collection else None)
        if not ok:
            changed.append(name + ' light linking')
for _, o in pairs:
    bpy.data.objects.remove(o)
bpy.data.collections.remove(tmp)
report['previous_objects'] = len(pairs)
report['approved_geometry_unchanged'] = not changed
need(not changed, f'00F changed: {changed}')
print('00F objects compared:', len(pairs), 'changed:', changed, flush=True)
extra = sorted(o.name for o in sc.objects if o.name not in set(src_names) | set(NEW) | {'Windscreen strip', 'CAM_Cabin34', 'CAM_PillarDetail', 'CAM_FrontView'})
need(not extra, f'undeclared objects {extra}')

# ---- evaluated geometry
dg = bpy.context.evaluated_depsgraph_get()
def world(o):
    ev = o.evaluated_get(dg)
    m = ev.to_mesh()
    vs = [o.matrix_world @ v.co for v in m.vertices]
    fs = [tuple(p.vertices) for p in m.polygons]
    ev.to_mesh_clear()
    return vs, fs
geo = {n: world(sc.objects[n]) for n in NEW + ['Bonnet', 'Fender_L', 'Fender_R']}
bvh = {n: BVHTree.FromPolygons(*geo[n], epsilon=0.0) for n in geo}
def gap(a, b):
    """Smallest distance from the vertices of a to the surface of b, in mm."""
    return round(min((bvh[b].find_nearest(v)[3] for v in geo[a][0]), default=9e9) * 1000, 2)
pairs = [('Windscreen', 'Windscreen_Seal'), ('Windscreen', 'Greenhouse_Frame'), ('Windscreen', 'Cowl'),
         ('Windscreen_Seal', 'Greenhouse_Frame'), ('Windscreen_Seal', 'Cowl'), ('Greenhouse_Frame', 'Cowl'),
         ('Cowl', 'Bonnet'), ('Cowl', 'Fender_L'), ('Cowl', 'Fender_R'),
         ('Greenhouse_Frame', 'Fender_L'), ('Greenhouse_Frame', 'Fender_R'), ('Greenhouse_Frame', 'Bonnet'),
         ('Windscreen', 'Bonnet'), ('Pillar_Foot_Seal_L', 'Greenhouse_Frame'), ('Pillar_Foot_Seal_R', 'Greenhouse_Frame'),
         ('Pillar_Foot_Seal_L', 'Cowl'), ('Pillar_Foot_Seal_R', 'Cowl'), ('Pillar_Foot_Seal_L', 'Fender_L'), ('Pillar_Foot_Seal_R', 'Fender_R')]
clash, gaps = {}, {}
for a, b in pairs:
    hits = bvh[a].overlap(bvh[b])
    if hits:
        clash[f'{a}/{b}'] = len(hits)
    gaps[f'{a}/{b}'] = min(gap(a, b), gap(b, a))
report['clashes'], report['gaps_mm'] = clash, gaps
need(not clash, f'clashes {clash}')
print('GAPS', gaps, flush=True)

# ---- qa per panel (meshes); curves are checked through their evaluated mesh above
qa = {}
for n in ('Windscreen', 'Greenhouse_Frame', 'Cowl'):
    r = qa_check.run([n], profile='render', eps=.0001, tol=.002)
    (root / f'renders/qa_{n}.json').write_text(json.dumps(r, indent=2, default=str))
    qa[n] = r.get('errors', [])
    print('QA', n, r.get('errors'), r.get('warnings'), flush=True)
report['qa_errors'] = qa
need(not any(qa.values()), 'qa errors')

# ---- mirror symmetry about y = 0
sym = {}
for n in NEW:
    if n.endswith('_R'):
        continue
    vs = geo[n][0]
    other = geo[n[:-1] + 'R'][0] if n.endswith('_L') else vs      # L/R pairs mirror each other
    kd = KDTree(len(other))
    for i, v in enumerate(other):
        kd.insert(v, i)
    kd.balance()
    sym[n] = round(max(kd.find(Vector((v.x, -v.y, v.z)))[2] for v in vs) * 1000, 3)
report['symmetry_mm'] = sym
need(max(sym.values()) < .05, f'symmetry {sym}')

# ---- centreline profile vs the press photograph silhouette (glass + header region only)
press = [(1203, 882), (1348, 944), (1494, 999), (1640, 1054), (1786, 1101), (1932, 1141)]
frame_top = [v for v in geo['Greenhouse_Frame'][0] + geo['Windscreen'][0] if abs(v.y) < .02]
dev = {}
for s, zp in press:
    x = (s - MID) / 1000
    near = [v.z for v in frame_top if abs(v.x - x) < .012]
    dev[s] = round(max(near) * 1000 - zp, 1) if near else None
report['profile_dev_mm'] = dev
need(all(d is not None and abs(d) < 15 for d in dev.values()), f'profile {dev}')
print('PROFILE', dev, flush=True)

report['qa_pass'] = not fail
(root / 'renders/qa.json').write_text(json.dumps(report, indent=2, default=str))
print(json.dumps(report, default=str), flush=True)
if fail:
    raise SystemExit('FAIL: ' + '; '.join(fail))
print('PASS | 00G windscreen, cowl, A-pillars and roof outline verified; 00F untouched.')
