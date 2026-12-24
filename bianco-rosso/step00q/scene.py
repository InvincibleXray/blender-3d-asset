"""Open the 00P scene, add a simple cabin and engine bay; save 00Q.

Run:  blender -b step00p/scenes/bianco-rosso_00p.blend --python-exit-code 1 -P scene.py -- [--test]
"""
from pathlib import Path
import sys, json
import bpy
from mathutils import Vector
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
sys.path.append(str(root.parent))
from config import *
from common import kit
out = root / 'renders'
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00q')
P = json.loads((root / 'assets/parts.json').read_text())
G, C, F = P['grids'], P['curves'], P['extra']['lofts']
top = kit.group('00Q  |  Cabin and engine bay')
cabin, engine = kit.group('Cabin', top), kit.group('Engine bay', top)
B = bpy.data.materials
jamb, gloss, alu = B['Jamb | shadow black'], B['Trim | gloss black'], B['Satin aluminium']
M = lambda n, c, r, **k: kit.material(n, c, r, **k)[0]
leather = M('Cabin | black leather', (.022, .022, .024), .46, spec=.4)
suede = M('Cabin | charcoal suede', (.045, .045, .048), .92, spec=.2)
carpet = M('Cabin | carpet', (.014, .014, .015), .95, spec=.1)
red = M('Cabin | red leather', (.42, .006, .006), .48, spec=.4)
trim = M('Cabin | satin graphite', (.07, .07, .075), .34, metal=.8)
screen, sn = kit.material('Cabin | display glass', (.006, .007, .009), .08, coat=.5)
cover = M('Engine | wrinkle black', (.025, .025, .027), .55, spec=.45)
cam = M('Engine | dark red cover', (.17, .005, .004), .42, coat=.15)
cast = M('Engine | cast aluminium', (.20, .205, .21), .48, metal=1.)
rubber = M('Engine | hose rubber', (.015, .015, .016), .6)
# a light grain on the soft parts, so large dark areas do not look like flat plastic
def grain(m, scale, strength, dist=.0004):
    nt = m.node_tree; n = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 3; t.location = (-700, -300)
    c = nt.nodes.new('ShaderNodeTexCoord'); c.location = (-900, -300); nt.links.new(c.outputs['Object'], t.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist; b.location = (-450, -300)
    nt.links.new(t.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], n.inputs['Normal'])
grain(leather, 900, .25); grain(suede, 2200, .5); grain(carpet, 1500, .8, .001); grain(cover, 1400, .5)

LOOK = [  # name start -> material, collection, subdivision, hard-edge angle
    ('Seat_Cushion', suede, 1, None), ('Seat_Back', suede, 1, None), ('Seat_Tab', red, 1, None), ('Seat_', leather, 1, None),
    ('Dash_Blade', red, 1, None), ('Vent_Ring', trim, 0, 35), ('Vent_', gloss, 0, 35), ('Defroster', gloss, 0, 35), ('Cluster_Hood', leather, 1, None), ('Cluster_Screen', screen, 0, 35),
    ('Console', leather, 1, None), ('Centre_Screen', screen, 0, 35), ('Switch_', gloss, 0, 35), ('Start_Cover', red, 0, 35), ('Armrest', suede, 1, None),
    ('Wheel_Rim', suede, 1, None), ('Wheel_Hub', leather, 1, None), ('Wheel_Spoke', trim, 1, None), ('Wheel_Mark', red, 0, 35), ('Wheel_Column', gloss, 1, None), ('Paddle', trim, 0, 35),
    ('Door_Blade', red, 1, None), ('Door_Strap', red, 1, None), ('Speaker', trim, 0, 35), ('Cabin_Mirror_Glass', screen, 0, 35), ('Cabin_Mirror', gloss, 0, 45)]
MOTOR = [('Plenum', cover, 1, None), ('Engine_Block', cast, 1, None), ('Cam_Cover', cam, 1, None), ('Runner', cast, 0, 45), ('Coil', gloss, 0, 35), ('Throttle', cast, 0, 35),
         ('Airbox', cover, 1, None), ('Intake_Hose', rubber, 1, None), ('Brace_Foot', alu, 0, 35), ('Brace_Hub', alu, 0, 35), ('Brace', cover, 0, 35), ('Oil_Cap', gloss, 0, 35)]
new = []
for n, spec in F.items():
    for coll, table in ((cabin, LOOK), (engine, MOTOR)):
        hit = next((t for t in table if n.startswith(t[0])), None)
        if hit: break
    new.append(kit.loft(n, spec, hit[1], coll, STAGE, hit[2], hit[3], receivers=False))
for n, m, coll in (('Door_Card_L', leather, cabin), ('Door_Card_R', leather, cabin), ('Cabin_Floor', carpet, cabin), ('Firewall', carpet, cabin), ('Cabin_Bulkhead', suede, cabin),
                   ('Dash', leather, cabin), ('Engine_Bay', jamb, engine), ('Engine_Firewall', jamb, engine)):
    o = kit.skin(n, G[n], m, 3. if n in ('Dash', 'Cabin_Floor') else 2.5, coll, STAGE, bevel=False, receivers=False, subdiv=1)
    o.modifiers['Inward return'].use_even_offset = False
    new.append(o)
def face(n, d):
    me = bpy.data.objects[n].data
    if sum(p.normal.dot(Vector(d)) * p.area for p in me.polygons) < 0: me.flip_normals()
for n, d in (('Door_Card_L', (0, 1, 0)), ('Door_Card_R', (0, -1, 0)), ('Firewall', (1, 0, 0)), ('Cabin_Bulkhead', (-1, 0, .3)), ('Dash', (0, 0, 1)), ('Engine_Firewall', (1, 0, 0)), ('Engine_Bay', (0, 0, 1))): face(n, d)
for n in C: new.append(kit.tube(n, C[n], red, cabin, STAGE, receivers=False))

# the inner faces of the painted panels are dark, as under a real headliner (material only, shapes untouched)
for n in ['Roof_Skin', 'Greenhouse_Frame', 'Deck'] + [f'{k}_{s}' for s in 'LR' for k in ('Door', 'Quarter', 'Fender')]:
    o = sc.objects[n]
    if len(o.material_slots) == 1 and (th := next((m for m in o.modifiers if m.type == 'SOLIDIFY'), None)):
        o.data.materials.append(jamb); th.material_offset = 1; th.material_offset_rim = 0
        o['inner_face'] = 'dark lining (00Q)'
# clearer glass: the tint applies at each of the two faces, so the pane passes about tint squared
def glass(name, tint, glow):
    nt = B[name].node_tree; bsdf = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    k = bsdf.inputs['Base Color']
    if k.links: k = next(i for i in k.links[0].from_node.inputs if i.identifier.startswith('A_Color') or i.name == 'A' and i.type == 'RGBA')
    k.default_value = (*tint, 1.)
    e = bsdf.inputs['Emission Strength'].links[0].from_node                 # last multiply of the soft sky reflection
    for i in e.inputs:
        if i.type == 'VALUE' and not i.links: i.default_value *= glow; break
glass('Glass | tinted laminated', WINDSCREEN_TINT, .2)
glass('Glass | side tinted', SIDE_TINT, .25)
nt = B['Glass | tinted laminated'].node_tree                                 # clean black border instead of the coarse dots
m = next(x for x in nt.nodes if x.type == 'MATH' and x.operation == 'MAXIMUM' and any(l.to_node.type == 'MIX' for l in x.outputs[0].links))
for x in nt.nodes:                                                           # soft inner corners of the border
    if x.type == 'MATH' and x.operation == 'MINIMUM' and x is not m: x.operation = 'SMOOTH_MIN'; x.inputs[2].default_value = 34.
nt.links.remove(m.inputs[1].links[0]); m.inputs[1].default_value = 0.
eg = next(x for x in B['Engine glass | smoked'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
eg.inputs['Base Color'].default_value = (*ENGINE_TINT, 1.); eg.inputs['Transmission Weight'].default_value = 1.; eg.inputs['Roughness'].default_value = .04
sc.cycles.transmission_bounces = max(sc.cycles.transmission_bounces, 10); sc.cycles.max_bounces = max(sc.cycles.max_bounces, 12)
strip = sc.objects['Windscreen strip'].data                                  # the hard white stripe becomes a broad soft sheen
strip.size_y, strip.energy = STRIP_SOFT
# soft fill lights that only reach the new parts
for name, coll, loc, aim, size, watt in (('Cabin fill', cabin, (-.45, 0, 1.9), (-.1, 0, .5), 1.5, CABIN_LIGHT), ('Engine fill', engine, (1.35, 0, 1.9), (1.2, 0, .7), 1.1, ENGINE_LIGHT)):
    ld = bpy.data.lights.new(name, 'AREA'); lamp = bpy.data.objects.new(name, ld)
    bpy.data.collections['Studio'].objects.link(lamp)
    ld.shape, ld.size, ld.energy = 'DISK', size, watt
    lamp.location = loc; lamp.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    lit = bpy.data.collections.new(f'Light link  |  {name}')
    block = bpy.data.collections.new(f'Shadow link  |  {name}')     # glass, roof and louvres do not shade this fill
    for o in coll.objects: lit.objects.link(o); block.objects.link(o)
    lamp.light_linking.receiver_collection = lit; lamp.light_linking.blocker_collection = block
    lamp['stage'] = STAGE

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = sc.objects['CAM_FrontFull']
close = kit.camera('CAM_CabinClose', Vector((-2.9, sgn * 2.1, 2.05)), (-.42, sgn * .12, .80), 66, *DETAIL_RES, STAGE)
side = kit.camera('CAM_CabinSide', Vector((-1.15, sgn * 2.75, 1.50)), (.02, sgn * .25, .80), 62, *DETAIL_RES, STAGE)
bay = kit.camera('CAM_EngineBay', Vector((3.55, sgn * 1.15, 2.35)), (1.22, 0, .86), 60, *DETAIL_RES, STAGE)
open_ = kit.camera('CAM_Open', Vector((-1.9, sgn * 1.35, 2.45)), (.02, 0, .60), 46, *DETAIL_RES, STAGE)
GLASS = ['Windscreen', 'Roof_Skin', 'Greenhouse_Frame', 'Windscreen_Seal', 'Engine_Glass'] + [f'Louvre_{k}' for k in range(1, 7)] + ['Cover_Frame'] + [f'{k}_{s}' for s in 'LR' for k in ('Door_Glass', 'Quarter_Glass', 'Window_Seal', 'Quarter_Seal', 'B_Pillar_Trim', 'Quarterlight_Bar', 'Cover_Accent')]
def opened(cam_, path, w, h, n):
    """Inspection view with roof, glass and louvres switched off; never saved."""
    for g in GLASS: sc.objects[g].hide_render = True
    kit.render(cam_, path, w, h, n)
    for g in GLASS: sc.objects[g].hide_render = False
sc['Step'] = '00Q | Simple cabin and engine bay'
if '--test' in sys.argv:
    kit.render(close, out / 'test.png', 1280, 720, 16)
    kit.render(side, out / 'test_detail.png', 1280, 720, 16)
    opened(open_, out / 'test_rear.png', 1280, 720, 16)
    opened(bay, out / 'test_profile.png', 1280, 720, 16)
    kit.render(bay, out / 'test_bay.png', 1280, 720, 12)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00q.png')
kit.render(hero, out / '00q.png', *HERO_RES, 40)
kit.render(close, out / 'cabin.png', *DETAIL_RES, 48)
kit.render(side, out / 'cabin_side.png', *DETAIL_RES, 48)
kit.render(bay, out / 'engine.png', *DETAIL_RES, 48)
opened(open_, out / 'open_cabin.png', *DETAIL_RES, 40)
opened(bay, out / 'open_engine.png', *DETAIL_RES, 40)
