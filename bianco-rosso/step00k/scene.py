"""Open the approved 00J scene, add only the rear quarters, arch liners and seam backing; save 00K.

Run:  blender -b step00j/scenes/bianco-rosso_00j.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00k')
data = json.loads((root / 'assets/parts.json').read_text())
coll = kit.group('00K  |  Rear quarters and arches')
body = bpy.data.materials['Satin silver study.001']
recess = bpy.data.materials['Recess | matte black']
jamb = bpy.data.materials['Jamb | shadow black']
trim = bpy.data.objects['B_Pillar_Trim_L'].data.materials[0]
new = {}
for side in 'LR':
    G = lambda k: data['grids'][f'{k}_{side}']
    n = f'Quarter_{side}'
    new[n] = kit.skin(n, G('Quarter'), body, PANEL_T, coll, STAGE, bevel=False, extra=[G('Quarter_Shoulder'), G('Quarter_Turn'), G('Quarter_Turn_Low')])
    new[n].modifiers['Inward return'].use_even_offset = False  # no mitre spikes where the turned edge meets the panel
    for k, m, t in (('Arch_Liner', jamb, 3.), ('Arch_Wall', jamb, 2.), ('Pillar_Filler', trim, 1.5), ('Quarter_Seam', body, 1.2), ('Quarter_Jamb', jamb, 1.5)):
        n = f'{k}_{side}'
        new[n] = kit.skin(n, G(k), m, t, coll, STAGE, bevel=False, receivers=k == 'Quarter_Seam')
        if k in ('Arch_Wall', 'Pillar_Filler'): kit.flip_outward(new[n])

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Quarter34', Vector((5.2, sgn * 4.4, 1.7)), (.75, sgn * .25, .52), 50, *HERO_RES, STAGE)
detail = kit.camera('CAM_QuarterDetail', Vector((2.1, sgn * 3.5, 1.35)), (1.0, sgn * .85, .6), 42, *DETAIL_RES, STAGE)
front, profile, top = sc.objects['CAM_Door34'], sc.objects['CAM_Side'], sc.objects['CAM_Top']
sc['Step'] = '00K | Rear quarter panels, arches and shoulder'
if test:
    kit.render(detail, out / 'test_detail.png', 1440, 810, 12)
    if '--one' in sys.argv: sys.exit(0)
    kit.render(hero, out / 'test.png', 960, 576, 10)
    kit.render(profile, out / 'test_profile.png', 1120, 447, 8)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00k.png')
kit.render(hero, out / '00k.png', *HERO_RES, SAMPLES)
kit.render(front, out / 'front34.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 32)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
kit.render(top, out / 'top.png', *TOP_RES, 20)
