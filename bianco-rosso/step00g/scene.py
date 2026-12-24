"""Open the approved 00F scene, add only the windscreen, cowl, A-pillars, header and roof outline guides; save 00G.

Run:  blender -b step00f/scenes/bianco-rosso_00f.blend --python-exit-code 1 -P scene.py -- [--test]
--test renders low-sample previews into renders/ and never saves.
"""
from pathlib import Path
import sys, json
import bpy
from mathutils import Vector
from math import radians
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from config import *
out = root / 'renders'
test = '--test' in sys.argv
sc = bpy.context.scene
assert root.name == 'step00g' and Path(bpy.data.filepath).resolve() == PREVIOUS.resolve()
assert OUTPUT.resolve() != PREVIOUS.resolve() and OUTPUT.parent == root / 'scenes'
assert not any(o.get('stage') == STAGE for o in sc.objects), 'source already contains 00G parts'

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
cabin = group('00G  |  Windscreen, cowl and A-pillars', sc.collection)
guides = group('Roof outline  |  0H guides', cabin)
receivers = bpy.data.collections['Body key receivers']

# ---------------------------------------------------------------- materials
body = bpy.data.materials['Satin silver study.001']          # the approved 0B body paint
gauge = bpy.data.materials['Brushed rim gauge']               # the approved 0A guide finish
def material(name, color, rough, metal=0., coat=0.):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    n = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = (*color, 1.)
    m.diffuse_color = (*color, 1.)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    n.inputs['Coat Weight'].default_value = coat
    return m, n
seal_mat, _ = material('Seal | EPDM rubber', (.011, .011, .012), .5)
cowl_mat, cn = material('Cowl | satin black grained', (.012, .012, .013), .45)
cn.inputs['Specular IOR Level'].default_value = .15
nt = cowl_mat.node_tree
grain = nt.nodes.new('ShaderNodeTexNoise'); grain.location = (-600, -300)
grain.inputs['Scale'].default_value = 2600.
bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-300, -300)
bump.inputs['Strength'].default_value = .12
bump.inputs['Distance'].default_value = .0002
nt.links.new(grain.outputs['Fac'], bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'], cn.inputs['Normal'])

# Laminated tinted glass; a black ceramic frit band around the edge (UV = true u, v of the glass grid)
glass_mat, gn = material('Glass | tinted laminated', GLASS_TINT, .015)
gn.inputs['IOR'].default_value = 1.52
gn.inputs['Transmission Weight'].default_value = 1.
nt = glass_mat.node_tree
def node(kind, x, y, **kw):
    n = nt.nodes.new(kind); n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n
def op(kind, a, b, x, y):
    n = node('ShaderNodeMath', x, y, operation=kind)
    for i, v in enumerate((a, b)):
        if isinstance(v, float):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]
uv = node('ShaderNodeUVMap', -1500, 0, uv_map='Glass layout')
xy = node('ShaderNodeSeparateXYZ', -1300, 0)
nt.links.new(uv.outputs['UV'], xy.inputs[0])
# distance (mm) inside the solid black band on each edge, then a 14 mm halftone dot fade
L, H = 1010., 670.
d_lo = op('SUBTRACT', op('MULTIPLY', xy.outputs['X'], L, -1100, 200), FRIT[0], -950, 200)
d_hi = op('SUBTRACT', op('MULTIPLY', op('SUBTRACT', 1., xy.outputs['X'], -1100, 80), L, -950, 80), FRIT[1], -800, 80)
d_sd = op('SUBTRACT', op('MULTIPLY', op('SUBTRACT', 1., op('ABSOLUTE', op('SUBTRACT', op('MULTIPLY', xy.outputs['Y'], 2., -1250, -100), 1., -1100, -100), 0., -950, -100), -800, -100), H, -650, -100), FRIT[2], -500, -100)
m = op('MINIMUM', op('MINIMUM', d_lo, d_hi, -650, 150), d_sd, -350, 100)
solid = op('LESS_THAN', m, 0., -200, 200)
t = node('ShaderNodeClamp', -200, 60)
nt.links.new(op('DIVIDE', m, FRIT[3], -350, 0), t.inputs['Value'])
tco = node('ShaderNodeTexCoord', -700, -400)
vor = node('ShaderNodeTexVoronoi', -500, -400)
vor.inputs['Scale'].default_value = 260.
nt.links.new(tco.outputs['Object'], vor.inputs['Vector'])
radius = op('MULTIPLY', op('SUBTRACT', 1., t.outputs['Result'], -50, -100), .46, 100, -100)
dots = op('LESS_THAN', vor.outputs['Distance'], radius, 250, -200)
frit = op('MAXIMUM', solid, dots, 400, 0)
nt.links.new(op('SUBTRACT', 1., frit, 550, 0), gn.inputs['Transmission Weight'])
col = node('ShaderNodeMix', -200, 300, data_type='RGBA')
nt.links.new(frit, col.inputs['Factor'])
col.inputs['A'].default_value = (*GLASS_TINT, 1)
col.inputs['B'].default_value = (.006, .006, .007, 1)
nt.links.new(col.outputs['Result'], gn.inputs['Base Color'])
# Soft studio-sky gradient in the reflection direction (no hard light edges), stronger at grazing angles.
refl = node('ShaderNodeSeparateXYZ', -200, -500)
nt.links.new(tco.outputs['Reflection'], refl.inputs[0])
sky = node('ShaderNodeMapRange', 0, -500)
nt.links.new(refl.outputs['Z'], sky.inputs['Value'])
sky.inputs['From Min'].default_value, sky.inputs['From Max'].default_value = SKY_RANGE
sky.interpolation_type = 'SMOOTHSTEP'
fres = node('ShaderNodeLayerWeight', 0, -700)
fres.inputs['Blend'].default_value = .35
amount = op('MULTIPLY', op('MULTIPLY', sky.outputs['Result'], op('ADD', fres.outputs['Fresnel'], .25, 150, -700), 200, -600), SKY_GLOW, 350, -600)
gn.inputs['Emission Color'].default_value = (*SKY_TINT, 1)
nt.links.new(amount, gn.inputs['Emission Strength'])

# ---------------------------------------------------------------- quad skins (0B method)
data = json.loads((root / 'assets/grids.json').read_text())
new = {}
def skin(name, rows, mat, thick, uvs=None, bevel=True):
    m, n = len(rows), len(rows[0])
    verts = [Vector(p) for r in rows for p in r]
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(m - 1) for j in range(n - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    # outer surface faces up (Solidify then goes inward, as on the bonnet)
    up = sum(p.normal.z * p.area for p in mesh.polygons)
    if up < 0:
        mesh.flip_normals()
    mesh.materials.append(mat)
    layer = mesh.uv_layers.new(name='Glass layout' if uvs else 'Panel layout')
    for p in mesh.polygons:
        p.use_smooth = True
        for k in p.loop_indices:
            i, j = divmod(mesh.loops[k].vertex_index, n)
            layer.data[k].uv = uvs(i, j) if uvs else (i / (m - 1), j / (n - 1))
    o = bpy.data.objects.new(name, mesh)
    cabin.objects.link(o)
    if mat is not glass_mat:      # glass keeps only world reflections: the key softbox would grey it out
        receivers.objects.link(o)
    sub = o.modifiers.new('Continuous surface', 'SUBSURF')
    sub.levels = sub.render_levels = SUBDIV
    sub.boundary_smooth = 'PRESERVE_CORNERS'
    th = o.modifiers.new('Inward return', 'SOLIDIFY')
    th.thickness = thick / 1000
    th.offset = -1
    th.use_even_offset = True
    if bevel:
        be = o.modifiers.new('Rolled edges', 'BEVEL')
        be.width = .00016
        be.segments = 3
        be.angle_limit = radians(48)
        be.harden_normals = True
    o['stage'] = STAGE
    o['source'] = 'step00g/geometry.py grid / editable quad skin (Sculta sheet = watertight check)'
    new[name] = o
    return o
U, V = data['u'], data['v']
skin('Windscreen', data['grids']['Windscreen'], glass_mat, GLASS_T, uvs=lambda i, j: (U[i], (V[j] + 1) / 2), bevel=False)
skin('Greenhouse_Frame', data['grids']['Greenhouse_Frame'], body, PANEL_T)
skin('Cowl', data['grids']['Cowl'], cowl_mat, PANEL_T)

# ---------------------------------------------------------------- seal and roof guides as editable curves
def tube(name, spec, r, mat, coll):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r / 1000
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    pts = spec['points']
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1.)
    sp.use_cyclic_u = spec['closed']
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    receivers.objects.link(o)
    o['stage'] = STAGE
    new[name] = o
    return o
for k in ('Windscreen_Seal', 'Pillar_Foot_Seal_L', 'Pillar_Foot_Seal_R'):
    tube(k, data['curves'][k], SEAL_R, seal_mat, cabin)
for k in ('Roof_Outline_Guide', 'Roof_Crown_Guide'):
    tube(k, data['curves'][k], GUIDE_R, gauge, guides)['source'] = 'Guide for 0H roof skin; hide when the skin is built'

# ---------------------------------------------------------------- glass lighting
# The unlinked studio lights would mirror as large grey panels on the glass. Each one now excludes
# only the windscreen (an exclude-only receiver set leaves every other object lit exactly as before).
glass = new['Windscreen']
shade = bpy.data.collections.new('Light link  |  exclude windscreen')
shade.objects.link(glass)
shade.collection_objects[0].light_linking.link_state = 'EXCLUDE'   # its only member
for k in GLASS_EXCLUDE:
    lamp = sc.objects[k]
    assert lamp.light_linking.receiver_collection is None, k
    lamp.light_linking.receiver_collection = shade
# One slim strip gives the glass a clean studio reflection line.
lit = bpy.data.collections.new('Light link  |  windscreen only')
lit.objects.link(glass)
data_l = bpy.data.lights.new('Windscreen strip', 'AREA')
lamp = bpy.data.objects.new('Windscreen strip', data_l)
bpy.data.collections['Studio'].objects.link(lamp)
lamp.location = Vector(STRIP_LOC)
lamp.rotation_euler = (Vector(STRIP_AIM) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
data_l.shape = 'RECTANGLE'
data_l.size, data_l.size_y = STRIP_SIZE
data_l.energy = STRIP_POWER
lamp.light_linking.receiver_collection = lit
lamp['stage'] = STAGE

# ---------------------------------------------------------------- cameras
def camera(tag, loc, aim, lens, w, h):
    c = bpy.data.objects.new(tag, bpy.data.cameras.new(tag))
    bpy.data.collections['CAM_Rig'].objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(aim) - c.location).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.sensor_fit = 'HORIZONTAL'
    c['res'] = (w, h)
    c['stage'] = STAGE
    return c
sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
# Front three-quarter from the sheet's side, high enough to read the glass, pillars and header
hero = camera('CAM_Cabin34', Vector((-5.0, sgn * 3.75, 2.55)), (-.55, 0, .62), 50, *HERO_RES)
foot = Vector(((1160 - MID) / 1000, sgn * .77, .80))
detail = camera('CAM_PillarDetail', foot + Vector((-.78, sgn * .72, .5)), foot + Vector((.3, -sgn * .3, -.01)), 42, *DETAIL_RES)
front = camera('CAM_FrontView', Vector((-9.6, 0, .82)), (0, 0, .6), 85, *FRONT_RES)
profile, top = sc.objects['CAM_Side'], sc.objects['CAM_Top']

def render(cam, name, w, h, samples):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = str(out / (name + '.png'))
    bpy.ops.render.render(write_still=True)

sc['Step'] = '00G | Windscreen, cowl, A-pillars, header and roof outline guides'
if test:
    render(hero, 'test', 960, 576, 10)
    render(detail, 'test_detail', 960, 540, 14)
    render(profile, 'test_profile', 1120, 447, 8)
    render(front, 'test_front', 800, 467, 10)
    sys.exit(0)
sc.camera = hero
sc.render.resolution_x, sc.render.resolution_y = HERO_RES
sc.render.resolution_percentage = 100
sc.cycles.samples = SAMPLES
sc.render.filepath = '//../renders/00g.png'
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
render(hero, '00g', *HERO_RES, SAMPLES)
render(detail, 'detail', *DETAIL_RES, 44)
render(profile, 'profile', *PROFILE_RES, 20)
render(top, 'top', *TOP_RES, 16)
render(front, 'front', *FRONT_RES, 24)
