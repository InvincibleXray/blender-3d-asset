"""Open the approved 00K scene, add only the engine deck, cover frame, louvres, engine glass and red strips; save 00L.

Run:  blender -b step00k/scenes/bianco-rosso_00k.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00l')
G = json.loads((root / 'assets/parts.json').read_text())['grids']
coll = kit.group('00L  |  Engine deck and cover')
B = bpy.data.materials
body, jamb = B['Satin silver study.001'], B['Jamb | shadow black']
red = B['Accent | gloss red']
gloss, _ = kit.material('Cover | gloss black', (.010, .010, .011), .22, coat=.6)
gloss.use_fake_user = True                                   # first used by 00M
frame_m, _ = kit.material('Cover frame | satin black', (.009, .009, .010), .48, coat=.08)
blade, _ = kit.material('Louvre | satin black', (.007, .007, .008), .36, coat=.12)
glass, n = kit.material('Engine glass | smoked', (.010, .011, .012), .24, coat=.0, spec=.2)
new = {}
new['Deck'] = kit.skin('Deck', G['Deck'], body, PANEL_T, coll, STAGE, bevel=False, extra=[G['Deck_Tail']])
new['Cover_Frame'] = kit.skin('Cover_Frame', G['Cover_Frame_L'], frame_m, 3., coll, STAGE, bevel=False, extra=[G['Cover_Frame_R']])
for i in range(len(LOUVRES)):
    k = f'Louvre_{i + 1}'
    new[k] = kit.skin(k, G[k], blade, 2.5, coll, STAGE, bevel=False)
new['Engine_Glass'] = kit.skin('Engine_Glass', G['Engine_Glass'], glass, 4., coll, STAGE, bevel=False)
for s in 'LR':
    new['Cover_Accent_' + s] = kit.skin('Cover_Accent_' + s, G['Cover_Accent_' + s], red, 1.5, coll, STAGE, bevel=False)
    new['Deck_Seam_' + s] = kit.skin('Deck_Seam_' + s, G['Deck_Seam_' + s], jamb, 1.5, coll, STAGE, bevel=False, receivers=False)

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Deck34', Vector((4.9, sgn * 3.1, 2.5)), (.95, sgn * .1, .72), 50, *HERO_RES, STAGE)
detail = kit.camera('CAM_DeckDetail', Vector((3.5, sgn * 1.5, 2.3)), (1.25, 0., .96), 48, *DETAIL_RES, STAGE)
low = kit.camera('CAM_RearLow', Vector((6.6, 0., 1.25)), (1.6, 0., .72), 60, *HERO_RES, STAGE)
profile, top = sc.objects['CAM_Side'], sc.objects['CAM_Top']
sc['Step'] = '00L | Engine deck, louvred cover, ducktail trailing edge'
if '--test' in sys.argv:
    kit.render(hero, out / 'test.png', 1280, 768, 10)
    kit.render(detail, out / 'test_detail.png', 1280, 720, 10)
    kit.render(low, out / 'test_low.png', 960, 576, 8)
    kit.render(profile, out / 'test_profile.png', 1120, 447, 8)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00l.png')
kit.render(hero, out / '00l.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 32)
kit.render(low, out / 'rear.png', *HERO_RES, SAMPLES)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
kit.render(top, out / 'top.png', *TOP_RES, 20)
