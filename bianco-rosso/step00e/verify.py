"""Verify the saved 00E scene in a fresh Blender 5.3 process.

blender -b scenes/bianco-rosso_00e.blend --python-exit-code 1 -P verify.py
Checks: 00D untouched, saved settings, scene audit, qa_check on each wheel assembly, interference
through one spoke-pair interval, ground contact and left/right mirror symmetry.
"""
import bpy, sys, json, hashlib
from math import radians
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
sc = bpy.context.scene
report = {}
fail = []
def need(ok, msg):
    if not ok:
        fail.append(msg)
        print('FAIL', msg, flush=True)

# ---- saved file settings
need(Path(bpy.data.filepath).resolve() == OUTPUT.resolve(), 'wrong file')
need(sc.camera.name == 'CAM_ThreeQuarter', 'active camera')
need((sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage) == (*HERO_RES, 100), 'resolution')
need(Path(bpy.path.abspath(sc.render.filepath)).resolve() == (root / 'renders/00e.png').resolve(), 'render path')
need(sc.unit_settings.system == 'METRIC' and abs(sc.unit_settings.scale_length - 1) < 1e-9, 'units')
need(all(not o.library and not (o.data and o.data.library) for o in sc.objects), 'linked data')
missing = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file
           and not Path(bpy.path.abspath(i.filepath)).exists()]
need(not missing, f'missing images {missing}')
audit = scene_audit.run()
(root / 'renders/audit.json').write_text(json.dumps(audit, indent=2, default=str))
need(audit['ok'], 'scene audit')
report['source_sha256'] = hashlib.sha256(PREVIOUS.read_bytes()).hexdigest().upper()

# ---- every 00D object unchanged (except the two declared hidden gauges)
meta = json.loads((root / 'assets/names.json').read_text())
new_names = set(meta) | {f'{t}_Front{s}' for t in ('Hub', 'Knuckle') for s in 'LR'} \
            | {'Wheel strip L', 'Wheel strip R', 'CAM_WheelDetail', 'CAM_WheelSide'}
with bpy.data.libraries.load(str(PREVIOUS), link=False) as (src, dst):
    src_names = list(src.objects)
    dst.objects = list(src.objects)
tmp = bpy.data.collections.new('_baseline')
sc.collection.children.link(tmp)
pairs = [(n, o) for n, o in zip(src_names, dst.objects) if o is not None]
base = [o for _, o in pairs]
for o in base:
    tmp.objects.link(o)
bpy.context.view_layer.update()
changed = []
names = []
for name, ref in pairs:
    names.append(name)
    ob = sc.objects.get(name)
    if ob is None or ob is ref:
        changed.append(name + ' missing'); continue
    if ob.type != ref.type or ob.matrix_world != ref.matrix_world:
        changed.append(name + ' moved'); continue
    if ob.type == 'MESH':
        if len(ob.data.vertices) != len(ref.data.vertices) or any(a.co != b.co for a, b in zip(ob.data.vertices, ref.data.vertices)):
            changed.append(name + ' vertices')
        if [m.type for m in ob.modifiers] != [m.type for m in ref.modifiers]:
            changed.append(name + ' modifiers')
        expect_hidden = name.startswith('Rim_Front') or ref.hide_render
        if ob.hide_render != expect_hidden:
            changed.append(name + ' visibility')
for o in base:
    bpy.data.objects.remove(o)
bpy.data.collections.remove(tmp)
bpy.context.view_layer.update()
extra = sorted(set(o.name for o in sc.objects) - set(names) - new_names)
need(not changed, f'00D changed: {changed}')
need(not extra, f'undeclared objects: {extra}')
need(all(sc.objects['Rim_Front' + s].hide_get() and sc.objects['Rim_Front' + s].hide_render for s in 'LR'), 'gauges visible')
need(all(not sc.objects['Tyre_Front' + s].hide_render for s in 'LR'), 'tyres hidden')
report['previous_objects'] = len(names)
report['approved_geometry_unchanged'] = not changed
print('00D objects compared:', len(names), 'changed:', changed, flush=True)

# ---- geometry helpers on evaluated surfaces
dg = bpy.context.evaluated_depsgraph_get()
def local(ob):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        return [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
    finally:
        ev.to_mesh_clear()
cache = {}
def tree(ob):
    if ob.name not in cache:
        cache[ob.name] = local(ob)
    co, polys = cache[ob.name]
    mw = ob.matrix_world
    pts = [mw @ c for c in co]
    return BVHTree.FromPolygons(pts, polys), pts
def overlap(a, b):
    return len(tree(a)[0].overlap(tree(b)[0]))
def gap(a, b, step=3):
    ta, pa = tree(a)
    tb, pb = tree(b)
    d = min(tb.find_nearest(p)[3] for p in pa[::step])
    return min(d, min(ta.find_nearest(p)[3] for p in pb[::step])) * 1000

body = [o for o in sc.objects if o.type == 'MESH' and o.get('stage') != STAGE and not o.hide_render
        and not o.name.startswith(('Tyre_', 'Rim_', 'Ground', 'Pocket_', 'Cover_'))]
sides = {}
for s in 'LR':
    P = {n[:-len('_Front' + s)]: sc.objects[n] for n in meta if n.endswith('Front' + s)}
    # QA per rigid assembly: the rotating wheel (rim, bolts, cap, disc) and the fixed knuckle side.
    q = dict(errors=[], warnings=[])
    for tag, keys in (('hub', ('Wheel', 'Lugs', 'Cap', 'Badge', 'Disc')), ('knuckle', ('Caliper', 'Pads'))):
        r = qa_check.run(objects=[P[k].name for k in keys], profile='render', eps=.0001, tol=.002)
        (root / f'renders/qa_{s}_{tag}.json').write_text(json.dumps(r, indent=2, default=str))
        q['errors'] += r['errors']; q['warnings'] += r['warnings']
    print('QA', s, q['errors'], q['warnings'][:8], flush=True)
    clashes = {}
    def check(a, b):
        n = overlap(a, b)
        if n:
            clashes[a.name + ' / ' + b.name] = n
    for a, b in [('Wheel', 'Disc'), ('Wheel', 'Caliper'), ('Wheel', 'Pads'), ('Disc', 'Caliper'), ('Disc', 'Pads'),
                 ('Caliper', 'Pads'), ('Lugs', 'Disc'), ('Lugs', 'Caliper'), ('Cap', 'Caliper')]:
        check(P[a], P[b])
    tyre = sc.objects['Tyre_Front' + s]
    for k in ('Wheel', 'Disc', 'Caliper', 'Pads'):
        check(tyre, P[k])
    for o in body:
        check(tyre, o)
        for k in ('Wheel', 'Caliper'):
            check(P[k], o)
    # Turn the hub through one spoke-pair interval; the knuckle parts stay put.
    hub = sc.objects['Hub_Front' + s]
    sweep = []
    for deg in range(0, int(360 / SPOKE_PAIRS) + 1, 6):
        hub.rotation_euler.y = radians(deg)
        bpy.context.view_layer.update()
        hits = sum(overlap(P[a], P[b]) for a in ('Wheel', 'Disc', 'Lugs') for b in ('Caliper', 'Pads'))
        sweep.append(dict(deg=deg, hits=hits, spoke_to_caliper_mm=round(gap(P['Wheel'], P['Caliper']), 2)))
    hub.rotation_euler.y = 0
    bpy.context.view_layer.update()
    for h in sweep:
        if h['hits']:
            clashes[f'sweep {h["deg"]} deg'] = h['hits']
    tz = min(p.z for p in tree(tyre)[1]) * 1000
    wz = min(p.z for p in tree(P['Wheel'])[1]) * 1000
    sides[s] = dict(qa_errors=q['errors'], warnings=q['warnings'], clashes=clashes,
                    min_spoke_to_caliper_mm=min(h['spoke_to_caliper_mm'] for h in sweep),
                    disc_to_caliper_mm=round(gap(P['Disc'], P['Caliper']), 2),
                    disc_to_pads_mm=round(gap(P['Disc'], P['Pads']), 2),
                    disc_to_wheel_mm=round(gap(P['Disc'], P['Wheel']), 2),
                    wheel_to_tyre_mm=round(gap(P['Wheel'], tyre), 2),
                    tyre_bottom_z_mm=round(tz, 3), wheel_bottom_z_mm=round(wz, 2), sweep=sweep)
    need(not q['errors'], f'{s} qa errors')
    need(not clashes, f'{s} clashes {clashes}')
    need(abs(tz) < .5, f'{s} tyre not on ground')
    need(sides[s]['min_spoke_to_caliper_mm'] > 4, f'{s} spoke clearance')

# ---- mirror symmetry of the new parts (base meshes, world space)
errors = []
for n in meta:
    if not n.endswith('L'):
        continue
    L, R = sc.objects[n], sc.objects[n[:-1] + 'R']
    need(len(L.data.vertices) == len(R.data.vertices), f'{n} vertex count differs from R')
    kd = KDTree(len(R.data.vertices))
    for i, v in enumerate(R.data.vertices):
        kd.insert(R.matrix_world @ v.co, i)
    kd.balance()
    errors.append(max(kd.find((L.matrix_world @ v.co) * Vector((1, -1, 1)))[2] for v in L.data.vertices) * 1000)
report['symmetry_error_mm'] = max(errors)
need(max(errors) < .01, 'symmetry')
report.update(sides=sides, qa_pass=not fail, failures=fail)
(root / 'renders/qa.json').write_text(json.dumps(report, indent=2, default=str))
print(json.dumps({k: v for k, v in report.items() if k != 'sides'}, default=str), flush=True)
for s in 'LR':
    d = sides[s]
    print(s, {k: v for k, v in d.items() if k not in ('sweep', 'warnings')}, flush=True)
assert not fail, fail
print('PASS | 00E front wheels, discs and calipers verified; 00D untouched.')
