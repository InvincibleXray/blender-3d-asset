"""Open the approved 00E scene, add only the rear axle (0A tyre guides, alloys, discs, calipers), save 00F.

Run:  blender -b step00e/scenes/bianco-rosso_00e.blend --python-exit-code 1 -P scene.py -- [--test]
--test renders low-sample previews into renders/ and never saves.
"""
from pathlib import Path
import sys, json, math
import bpy, bmesh
from mathutils import Vector, Matrix
from math import sin, cos, radians
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from config import *
out = root / 'renders'
test = '--test' in sys.argv
sc = bpy.context.scene
assert root.name == 'step00f' and Path(bpy.data.filepath).resolve() == PREVIOUS.resolve()
assert OUTPUT.resolve() != PREVIOUS.resolve() and OUTPUT.parent == root / 'scenes'
assert not any(o.get('stage') == STAGE for o in sc.objects), 'source already contains 00F parts'

sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'CUDA'
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type == 'CUDA'
if any(d.use for d in prefs.devices):
    sc.cycles.device = 'GPU'

def group(name, parent):
    g = bpy.data.collections.new(name)
    parent.children.link(g)
    return g
gear = group('00F  |  Rear wheels and brakes', sc.collection)
sides = {s: group('Running gear  |  ' + n, gear) for s, n in (('L', 'Left'), ('R', 'Right'))}

# ---------------------------------------------------------------- materials
mats = {}
def srgb(c):
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def material(key, name, color, rough, metal=0., coat=0., coat_rough=.06, aniso=0.):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    mats[key] = m
    n = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = (*color, 1.)
    m.diffuse_color = (*color, 1.)
    for k, v in (('Roughness', rough), ('Metallic', metal), ('Coat Weight', coat),
                 ('Coat Roughness', coat_rough), ('Anisotropic', aniso)):
        n.inputs[k].default_value = v
    return m, n
wheel, wn = material('Wheel', 'Alloy | dark graphite metallic', WHEEL_COLOR, .3, .9, coat=.25, coat_rough=.1)
# Thin machined ring on the front lip only (object space: origin at hub, axle along Y).
wt = wheel.node_tree
def node(kind, x, y, **ins):
    n = wt.nodes.new(kind); n.location = (x, y)
    for k, v in ins.items():
        setattr(n, k, v)
    return n
tc = node('ShaderNodeTexCoord', -1500, 0)
xyz = node('ShaderNodeSeparateXYZ', -1300, 0)
wt.links.new(tc.outputs['Object'], xyz.inputs[0])
def math(op, a, b, x, y):
    n = node('ShaderNodeMath', x, y, operation=op)
    for i, v in enumerate((a, b)):
        if isinstance(v, float):
            n.inputs[i].default_value = v
        else:
            wt.links.new(v, n.inputs[i])
    return n.outputs[0]
r2 = math('ADD', math('MULTIPLY', xyz.outputs['X'], xyz.outputs['X'], -1100, 120),
          math('MULTIPLY', xyz.outputs['Z'], xyz.outputs['Z'], -1100, -60), -900, 40)
ring = math('GREATER_THAN', r2, .2492 ** 2, -700, 40)
face = math('GREATER_THAN', math('ABSOLUTE', xyz.outputs['Y'], 0., -900, -160), .1128, -700, -160)
mask = math('MULTIPLY', ring, face, -500, -40)
mix = node('ShaderNodeMix', -300, 200, data_type='RGBA')
wt.links.new(mask, mix.inputs['Factor'])
mix.inputs['A'].default_value = (*WHEEL_COLOR, 1)
mix.inputs['B'].default_value = (.42, .44, .47, 1)
wt.links.new(mix.outputs['Result'], wn.inputs['Base Color'])
rmix = node('ShaderNodeMapRange', -300, -60)
wt.links.new(mask, rmix.inputs['Value'])
rmix.inputs['To Min'].default_value, rmix.inputs['To Max'].default_value = .3, .16
wt.links.new(rmix.outputs['Result'], wn.inputs['Roughness'])
material('Lug', 'Lug bolt | dark chrome', (.22, .23, .25), .14, 1.)
material('Cap', 'Centre cap | piano black', (.012, .012, .014), .12, .1, coat=1.)
material('Caliper', 'Caliper | Rosso #D70000 painted', srgb(CALIPER_RED), .36, 0., coat=.6, coat_rough=.14)
material('Pad', 'Brake pad | friction', (.035, .034, .033), .85)
material('Badge', 'Cap badge | brushed bronze', (.42, .33, .17), .32, 1.)
disc, dn = material('Disc', 'Rotor | carbon ceramic', (.12, .12, .125), .5, .25, aniso=.35)
# Fine speckle for the carbon-ceramic friction surface
nt = disc.node_tree
tex = nt.nodes.new('ShaderNodeTexNoise')
tex.inputs['Scale'].default_value = 1400.
tex.inputs['Detail'].default_value = 2.
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = .45
ramp.color_ramp.elements[0].color = (.075, .075, .08, 1)
ramp.color_ramp.elements[1].position = .62
ramp.color_ramp.elements[1].color = (.21, .21, .22, 1)
nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'], dn.inputs['Base Color'])
tex.location, ramp.location = (-700, 300), (-420, 300)

# ---------------------------------------------------------------- import
meta = json.loads((root / 'assets/names.json').read_text())
before = set(bpy.data.objects)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.import_scene.gltf(filepath=str(root / 'assets/wheels.glb'))
imported = [o for o in bpy.data.objects if o not in before]
receivers = bpy.data.collections['Body key receivers']
# Rear tyres and blank rims come unchanged from the approved 0A stance (guides only).
guides = group('Rear tyres  |  00A guides', gear)
with bpy.data.libraries.load(str(GUIDES), link=False) as (src, dst):
    dst.objects = list(GUIDE_NAMES)
for o in dst.objects:
    assert o is not None and o.name in GUIDE_NAMES, o
    guides.objects.link(o)
    receivers.objects.link(o)
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials['Rubber gauge' if o.name.startswith('Tyre') else 'Brushed rim gauge'])
    o['stage'] = STAGE
    o['source'] = '00A guide / ' + o.name
new = {}
worlds = {ob.name: ob.matrix_world.copy() for ob in imported}
for ob in imported:
    if ob.name not in meta:
        assert ob.type != 'MESH', ob.name
        bpy.data.objects.remove(ob)
        continue
    m = meta[ob.name]
    for col in list(ob.users_collection):
        col.objects.unlink(ob)
    sides[m['side']].objects.link(ob)
    receivers.objects.link(ob)
    # The glTF importer may share one mesh between L and R through a node transform.
    # Give every part its own data, bake the transform (no object scale), origin at the hub.
    ob.parent = None
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    centre = Vector((AXLE_X * .001, (-1 if m['side'] == 'L' else 1) * TRACK_HALF * .001, CENTRE_Z * .001))
    ob.data.transform(Matrix.Translation(-centre) @ worlds[ob.name])
    ob.matrix_world = Matrix.Translation(centre)
    new[ob.name] = ob
assert len(new) == len(meta), sorted(new)
# Right side = exact mirror of the left (y -> -y about its own hub), normals re-oriented.
# The separately evaluated Sculta R solids stay the watertight cross-check in assets/sculta.log.
for name, ob in new.items():
    if meta[name]['side'] != 'R':
        continue
    old = ob.data
    data = new[name[:-1] + 'L'].data.copy()
    data.transform(Matrix.Diagonal((1, -1, 1, 1)))
    data.flip_normals()
    ob.data = data
    bpy.data.meshes.remove(old)
for name, ob in new.items():
    m = meta[name]
    mesh = ob.data
    mesh.name = ob.name
    mesh.materials.clear()
    mesh.materials.append(mats[m['material']])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.000003)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for fc in bm.faces:
        fc.smooth = True
    for e in bm.edges:
        e.smooth = e.calc_face_angle(0) < radians(32)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if m['bevel']:
        mod = ob.modifiers.new('Edge catchlight', 'BEVEL')
        mod.width = .001 * m['bevel']
        mod.segments = 2
        mod.limit_method = 'ANGLE'
        mod.angle_limit = radians(32)
        mod.harden_normals = True
        mod.use_clamp_overlap = True
    ob['stage'] = STAGE
    ob['source'] = ('Sculta / assets/wheels.sculta / ' + name) if m['side'] == 'L' else \
                   ('Mirror of ' + name[:-1] + 'L (Sculta ' + name + ' kept as watertight check)')
    ob['rotates_with_hub'] = m['rotating']
assert len(new) == len(meta), sorted(new)

# UVs for later texture work
bpy.ops.object.select_all(action='DESELECT')
for o in new.values():
    o.select_set(True)
bpy.context.view_layer.objects.active = next(iter(new.values()))
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=radians(60), island_margin=.002, scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')

# Rotating hub and fixed knuckle pivots (wheel can be turned without moving the caliper)
for s, sign in (('L', -1), ('R', 1)):
    centre = Vector((AXLE_X * .001, sign * TRACK_HALF * .001, CENTRE_Z * .001))
    for tag, rot in (('Hub', True), ('Knuckle', False)):
        e = bpy.data.objects.new(f'{tag}_{AXLE}{s}', None)
        e.empty_display_type = 'ARROWS' if rot else 'PLAIN_AXES'
        e.empty_display_size = .12
        e.location = centre
        e['stage'] = STAGE
        sides[s].objects.link(e)
        bpy.context.view_layer.update()
        for o in new.values():
            if o.name.endswith(s) and meta[o.name]['rotating'] == rot:
                mw = o.matrix_world.copy()
                o.parent = e
                o.matrix_parent_inverse = e.matrix_world.inverted()
                assert (o.matrix_world.translation - mw.translation).length < 1e-9
    # Old blank gauges are kept for rollback but hidden; tyres stay.
    g = sc.objects['Rim_' + AXLE + s]
    g.hide_set(True)
    g.hide_render = True
bpy.data.orphans_purge(do_recursive=True)

# ---------------------------------------------------------------- cameras
hub = sc.objects['Hub_' + AXLE + 'L'].location.copy()
sgn = -1
def camera(tag, loc, aim, lens, w, h, ortho=0.):
    c = bpy.data.objects.new(tag, bpy.data.cameras.new(tag))
    bpy.data.collections['CAM_Rig'].objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(aim) - c.location).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.sensor_fit = 'HORIZONTAL'
    if ortho:
        c.data.type = 'ORTHO'
        c.data.ortho_scale = ortho
    c['res'] = (w, h)
    return c
hero = sc.objects['CAM_ThreeQuarter']
stance = camera('CAM_Stance', Vector((-5.2, -5.6, 2.9)), (0.15, 0, .25), 46, *HERO_RES)
detail = camera('CAM_RearWheelDetail', hub + Vector((-1.25, sgn * 1.95, .32)), hub + Vector((.03, sgn * .03, .02)), 62, *DETAIL_RES)
side = camera('CAM_RearWheelSide', hub + Vector((.16, sgn * 3.1, .06)), hub + Vector((0, 0, .015)), 105, *SIDE_RES)
# Same orthographic profile as the approved 0A study (press-photo comparison), and a plan view.
profile = camera('CAM_Side', Vector((0, -9, .56)), (0, 0, .56), 50, *PROFILE_RES, ortho=5.42)
top = camera('CAM_Top', Vector((.09, 0, 8)), (.09, 0, 0), 50, *TOP_RES, ortho=5.3)
top.rotation_euler = (0, 0, 0)

# One narrow strip per wheel, linked only to the running gear, to read spoke facets and the lip.
for s, sign in (('L', -1), ('R', 1)):
    c = sc.objects['Hub_' + AXLE + s].location
    data = bpy.data.lights.new('Rear wheel strip ' + s, 'AREA')
    lamp = bpy.data.objects.new('Rear wheel strip ' + s, data)
    bpy.data.collections['Studio'].objects.link(lamp)
    lamp.location = c + Vector((-1.05, sign * 1.55, 1.25))
    lamp.rotation_euler = (c - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    data.shape = 'RECTANGLE'
    data.size, data.size_y = 1.9, .07
    data.energy = 55.
    data.color = (.9, .95, 1.)
    lamp.light_linking.receiver_collection = gear
    lamp['stage'] = STAGE

def render(cam, name, w, h, samples):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = str(out / (name + '.png'))
    bpy.ops.render.render(write_still=True)

sc['Step'] = '00F | Rear axle: 305/30 R20 tyres, 11J alloys, carbon-ceramic discs, red calipers'
if test:
    render(stance, 'test', 960, 576, 8)
    render(detail, 'test_detail', 960, 540, 12)
    render(profile, 'test_profile', 1120, 447, 8)
    sys.exit(0)
# Save with the four-wheel stance view active, then render the review set.
sc.camera = stance
sc.render.resolution_x, sc.render.resolution_y = HERO_RES
sc.render.resolution_percentage = 100
sc.cycles.samples = SAMPLES
sc.render.filepath = '//../renders/00f.png'
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
render(stance, '00f', *HERO_RES, SAMPLES)
render(detail, 'detail', *DETAIL_RES, DETAIL_SAMPLES)
render(side, 'side', *SIDE_RES, 36)
render(profile, 'profile', *PROFILE_RES, 20)
render(top, 'top', *TOP_RES, 16)
render(hero, 'front34', *HERO_RES, 20)
