"""Open the 00Q scene, add the corrected panels, hide the ones they replace; save 00R.
Run: blender -b step00q/scenes/bianco-rosso_00q.blend --python-exit-code 1 -P scene.py -- [--test | --save-only]
Development of one module: ... -- --only=<name>   saves work/<name>.blend (never the stage file) and stops."""
from pathlib import Path
import sys, json
import bpy
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import *
from common import kit
import parts, seams
only = next((a.split('=')[1] for a in sys.argv if a.startswith('--only=')), None)
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00r')
P = json.loads((root / f'assets/{only or "parts"}.json').read_text())
top = kit.group('00R  |  Surface corrections')
new, old = [], []
for name, m in parts.load([only] if only else None).items():
    a, b = m.add(sc, P, kit.group(f'00R {name}', top), kit)
    new += a; old += b
for n in old:
    o = sc.objects[n]; o.hide_render = True; o.hide_set(True); o['replaced_by'] = STAGE
for c in bpy.data.collections:                              # the side strip lamp drew a ragged patch on the small quarter glass
    if c.name.startswith('Light link  |  side glass'):
        for o in [o for o in c.objects if o.name.startswith(('Quarter', 'Rear_Side_Glass'))]: c.objects.unlink(o)
if 'Door_Panel_L' in sc.objects and 'Front_Fender_L' in sc.objects: print('SEAMS min/max/moved mm', seams.even_seams(sc))
print('DARK RETURNS', seams.dark_returns(sc)); seams.quiet_glass(sc)
assert all(o.get('stage') == STAGE for o in new)
top['replaced'] = old
bpy.context.view_layer.update()
if only:
    bpy.ops.wm.save_as_mainfile(filepath=str(root / f'work/{only}.blend')); print('WORK SAVED', flush=True); sys.exit(0)
hero = sc.objects['CAM_FrontFull']
SHOTS = [('00r', 'CAM_FrontFull', HERO_RES), ('detail', 'CAM_MirrorDetail', DETAIL_RES), ('roof', 'CAM_CabinSide', DETAIL_RES), ('tyre', 'CAM_TyreDetail', DETAIL_RES),
         ('rear', 'CAM_RearFull', HERO_RES), ('cabin', 'CAM_CabinClose', DETAIL_RES),
         ('profile', 'CAM_ProfileFull' if 'CAM_ProfileFull' in sc.objects else 'CAM_Side', (1680, 670))]
if '--test' not in sys.argv:
    kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00r.png')
    for n, c, r in SHOTS: kit.render(sc.objects[c], root / f'renders/{n}.png', *r, SAMPLES)
else:
    for n, c, r in SHOTS[:4]: kit.render(sc.objects[c], root / f'renders/test_{n}.png', r[0] // 2, r[1] // 2, 12)
