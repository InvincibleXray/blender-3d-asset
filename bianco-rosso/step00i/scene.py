"""Open the approved 00H scene, add only the door skins and flush door releases; save 00I.

Run:  blender -b step00h/scenes/bianco-rosso_00h.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00i')
data = json.loads((root / 'assets/parts.json').read_text())

coll = kit.group('00I  |  Doors and shut lines')
body = bpy.data.materials['Satin silver study.001']
trim = bpy.data.materials['Trim | gloss black']
jamb, _ = kit.material('Jamb | shadow black', (.004, .004, .005), .7, spec=.1)
new = {}
for side in 'LR':
    n = f'Door_{side}'
    new[n] = kit.skin(n, data['grids'][n], body, PANEL_T, coll, STAGE, extra=[data['grids'][f'Door_Tongue_{side}']])   # tongue welded on
    kit.flip_outward(new[n])
    n = f'Door_Jamb_{side}'
    new[n] = kit.skin(n, data['grids'][n], jamb, 1.5, coll, STAGE, bevel=False, receivers=False)
    n = f'Door_Handle_{side}'
    new[n] = kit.tube(n, data['curves'][n], trim, coll, STAGE)

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Door34', Vector((-4.6, sgn * 4.6, 2.5)), (.05, sgn * .2, .5), 46, *HERO_RES, STAGE)
detail = kit.camera('CAM_DoorShut', Vector((-.55, sgn * 2.1, .95)), (-.75, sgn * .9, .55), 40, *DETAIL_RES, STAGE)
handle = kit.camera('CAM_DoorRelease', Vector((.75, sgn * 2.15, 1.05)), (.4, sgn * .9, .62), 45, *DETAIL_RES, STAGE)
rear = sc.objects['CAM_Rear34']
profile, top = sc.objects['CAM_Side'], sc.objects['CAM_Top']

sc['Step'] = '00I | Door skins, shut lines and flush door releases'
if test:
    kit.render(hero, out / 'test.png', 960, 576, 10)
    kit.render(detail, out / 'test_detail.png', 960, 540, 12)
    kit.render(profile, out / 'test_profile.png', 1120, 447, 8)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00i.png')
kit.render(hero, out / '00i.png', *HERO_RES, SAMPLES)
kit.render(rear, out / 'rear34.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 40)
kit.render(handle, out / 'release.png', *DETAIL_RES, 40)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
kit.render(top, out / 'top.png', *TOP_RES, 16)
