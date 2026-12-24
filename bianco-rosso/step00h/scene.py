"""Open the approved 00G scene, add only the roof skin, side glass, B-pillar trim, window seals and rear pillars; save 00H.

Run:  blender -b step00g/scenes/bianco-rosso_00g.blend --python-exit-code 1 -P scene.py -- [--test]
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
test = '--test' in sys.argv
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00h')
data = json.loads((root / 'assets/parts.json').read_text())

coll = kit.group('00H  |  Roof, side glass and rear pillars')
body = bpy.data.materials['Satin silver study.001']
seal = bpy.data.materials['Seal | EPDM rubber']
glass, _ = kit.glass_material('Glass | side tinted', SIDE_TINT, glow=.12, rng=(-.25, .75))
trim, tn = kit.material('Trim | gloss black', TRIM_COLOR, .32, coat=.25, spec=.35)

new = {}
grids = data['grids']
# Roof and both sails are one welded panel, so the roofline runs on into the buttresses without a seam.
new['Roof_Skin'] = kit.skin('Roof_Skin', grids['Roof_Skin'], body, PANEL_T, coll, STAGE, extra=(grids['Sail_L'], grids['Sail_R'], grids['Roof_Rear_Return']),
                              bevel=False)   # folds are rounded by the control cage; a bevel would overlap at the flange corners
for side in 'LR':
    for k in ('Door_Glass', 'Quarter_Glass'):
        n = f'{k}_{side}'
        new[n] = kit.skin(n, grids[n], glass, GLASS_T, coll, STAGE, bevel=False, receivers=False, offset=0)
    n = f'B_Pillar_Trim_{side}'
    new[n] = kit.skin(n, grids[n], trim, 2., coll, STAGE, offset=0)
    for k in ('Window_Seal', 'Quarter_Seal'):
        n = f'{k}_{side}'
        new[n] = kit.tube(n, data['curves'][n], seal, coll, STAGE)
for n in [k for k in new if 'Glass' in k or 'Pillar_Trim' in k]:
    kit.flip_outward(new[n])
kit.exclude_from_studio([new[k] for k in new if 'Glass' in k])
# One long strip per side, linked to the side glass only: its reflection shows the glass bow.
for side, sy in (('L', -1), ('R', 1)):
    lit = bpy.data.collections.new(f'Light link  |  side glass {side}')
    for k in ('Door_Glass', 'Quarter_Glass'):
        lit.objects.link(new[f'{k}_{side}'])
    ld = bpy.data.lights.new(f'Side glass strip {side}', 'AREA')
    lamp = bpy.data.objects.new(f'Side glass strip {side}', ld)
    bpy.data.collections['Studio'].objects.link(lamp)
    lamp.location = Vector((.35, sy * 3.1, 2.35))
    lamp.rotation_euler = (Vector((.35, sy * .7, .95)) - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    ld.shape, ld.size, ld.size_y, ld.energy = 'RECTANGLE', 6.5, 1.1, 14.   # broad and soft: shows the bow without rippling
    lamp.light_linking.receiver_collection = lit
    lamp['stage'] = STAGE

# The 0G roof outline guides did their job: the skin now carries that edge.
for k in ('Roof_Outline_Guide', 'Roof_Crown_Guide'):
    sc.objects[k].hide_render = sc.objects[k].hide_viewport = True

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Rear34', Vector((5.3, -sgn * 5.0, 2.9)), (.05, 0, .55), 50, *HERO_RES, STAGE)
detail = kit.camera('CAM_SailDetail', Vector((1.75, -sgn * 2.3, 1.8)), (.55, -sgn * .62, .97), 45, *DETAIL_RES, STAGE)
front = sc.objects['CAM_Cabin34']
profile, top = sc.objects['CAM_Side'], sc.objects['CAM_Top']

sc['Step'] = '00H | Roof skin, side glass, B-pillar trim, seals and rear pillars'
if test:
    kit.render(hero, out / 'test.png', 960, 576, 10)
    kit.render(front, out / 'test_front.png', 960, 576, 10)
    kit.render(detail, out / 'test_detail.png', 960, 540, 12)
    kit.render(profile, out / 'test_profile.png', 1120, 447, 8)
    kit.render(top, out / 'test_top.png', 933, 507, 8)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00h.png')
kit.render(hero, out / '00h.png', *HERO_RES, SAMPLES)
kit.render(front, out / 'front34.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 40)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
kit.render(top, out / 'top.png', *TOP_RES, 16)
