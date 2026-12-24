"""Open the approved 00I scene, add only the sills, side intakes and red sill accents; save 00J.

Run:  blender -b step00i/scenes/bianco-rosso_00i.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00j')
data = json.loads((root / 'assets/parts.json').read_text())

coll = kit.group('00J  |  Sills, side intakes and red accents')
gloss = bpy.data.materials['Trim | gloss black']
recess, _ = kit.material('Recess | matte black', (.006, .006, .007), .62, spec=.2)
red, _ = kit.material('Accent | gloss red', RED, .18, coat=.7)
body = bpy.data.materials['Satin silver study.001']
mats = {'Sill_Wedge': (gloss, 2.5, False), 'Sill_Accent': (red, ACCENT_T, False), 'Sill_Rail': (body, PANEL_T, True),
        'Intake_Duct': (recess, 2.5, False)}
new = {}
for side in 'LR':
    for k, (m, t, bev) in mats.items():
        n = f'{k}_{side}'
        new[n] = kit.skin(n, data['grids'][n], m, t, coll, STAGE, bevel=bev)
        kit.flip_outward(new[n])
        if k == 'Sill_Accent':                               # plain offset: no mitre spikes inside the accent's acute corners
            for mod in new[n].modifiers:
                if mod.type == 'SOLIDIFY':
                    mod.use_even_offset, mod.thickness = False, .0008

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Sill34', Vector((-.2, sgn * 5.2, 1.25)), (.2, sgn * .4, .38), 40, *HERO_RES, STAGE)
detail = kit.camera('CAM_IntakeDetail', Vector((1.35, sgn * 2.05, .62)), (.72, sgn * .86, .29), 40, *DETAIL_RES, STAGE)
front = sc.objects['CAM_Door34']
profile = sc.objects['CAM_Side']

sc['Step'] = '00J | Sill rails, side intakes, red sill accents'
if test:
    kit.render(hero, out / 'test.png', 960, 576, 10)
    kit.render(detail, out / 'test_detail.png', 960, 540, 12)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00j.png')
kit.render(hero, out / '00j.png', *HERO_RES, SAMPLES)
kit.render(front, out / 'front34.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 40)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
