"""Open the 00O scene, add mirrors, wipers, window trim, nose badge and treaded tyres; save 00P.

Run:  blender -b step00o/scenes/bianco-rosso_00o.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00p')
P = json.loads((root / 'assets/parts.json').read_text())
G, C, F = P['grids'], P['curves'], P['extra']['lofts']
coll = kit.group('00P  |  Mirrors, wipers, trim and tyres')
B = bpy.data.materials
body, gloss, seal, jamb = B['Satin silver study.001'], B['Trim | gloss black'], B['Seal | EPDM rubber'], B['Jamb | shadow black']
glass, _ = kit.material('Mirror glass', (.62, .66, .70), .03, metal=1.)
blade, _ = kit.material('Wiper | satin black', (.010, .010, .011), .6, spec=.3)
satin, _ = kit.material('Trim | satin black', (.009, .009, .010), .6, spec=.18)
rim, _ = kit.material('Badge | brushed gold', (.62, .42, .13), .28, metal=1.)
# tyre rubber: glossier sidewall, dry scuffed tread (by radius is not needed: the tread faces get their own slot)
rubber, _ = kit.material('Tyre | sidewall rubber', (.017, .017, .018), .5, spec=.35)
tread, _ = kit.material('Tyre | tread rubber', (.026, .026, .027), .82, spec=.25)
for s in 'LR':
    f = F
    kit.loft(f'Mirror_Head_{s}', f[f'Mirror_Head_{s}'], body, coll, STAGE, 2)
    kit.loft(f'Mirror_Bezel_{s}', f[f'Mirror_Bezel_{s}'], gloss, coll, STAGE, 0, 35)
    kit.loft(f'Mirror_Glass_{s}', f[f'Mirror_Glass_{s}'], glass, coll, STAGE, 0, 30)
    kit.loft(f'Mirror_Arm_{s}', f[f'Mirror_Arm_{s}'], body, coll, STAGE, 0, 50)
    kit.loft(f'Mirror_Arm_Upper_{s}', f[f'Mirror_Arm_Upper_{s}'], body, coll, STAGE, 0, 50)
    kit.loft(f'Mirror_Arm_Joint_{s}', f[f'Mirror_Arm_Joint_{s}'], jamb, coll, STAGE, 0, 50)
    kit.loft(f'Mirror_Gasket_{s}', f[f'Mirror_Gasket_{s}'], seal, coll, STAGE, 0, 50)
    for n, t, m in (('Corner_Cap', 1., satin), ('Front_Liner', 2.5, jamb), ('Front_Liner_Wall', 2., jamb)):
        o = kit.skin(f'{n}_{s}', G[f'{n}_{s}'], m, t, coll, STAGE, bevel=False, extra=[G[f'Corner_Cap_Rear_{s}']] if n == 'Corner_Cap' else ())
        o.modifiers['Inward return'].use_even_offset = False; kit.flip_outward(o)
    kit.loft(f'Quarterlight_Bar_{s}', F[f'Quarterlight_Bar_{s}'], satin, coll, STAGE, 0, 40)
    b = sc.objects[f'B_Pillar_Trim_{s}']                     # material only: the gloss trim flashed white in the hero view
    b.data.materials[0] = satin
    kit.tube(f'Waist_Seal_{s}', C[f'Waist_Seal_{s}'], seal, coll, STAGE)
for i in range(len(WIPERS)):
    for k in ('Rubber', 'Beam', 'Arm', 'Pivot', 'Clip'):
        kit.loft(f'Wiper_{k}_{i}', F[f'Wiper_{k}_{i}'], seal if k == 'Rubber' else blade, coll, STAGE, 0, 40)
kit.loft('Badge_Rim', F['Badge_Rim'], rim, coll, STAGE, 0, 40)
kit.loft('Badge_Field', F['Badge_Field'], gloss, coll, STAGE, 0, 40)
# tyres replace the plain 00A gauges: same hubs, same light links; the gauges stay in the file, hidden
for k, (st, _, r, h, _n) in TYRES.items():
    for s in 'LR':
        old = sc.objects[f'Tyre_{k}{s}']
        o = kit.loft(f'Tyre_{k}_{s}', F[f'Tyre_{k}_{s}'], rubber, coll, STAGE, 0, 24, receivers=False)
        o.data.materials.append(tread)
        c = Vector(((st - 2260) / 1000, 0, r / 1000))
        for p in o.data.polygons:
            if Vector((p.center.x - c.x, p.center.z - c.z)).length * 1000 > r - 9.: p.material_index = 1
        for g in bpy.data.collections:
            if old.name in g.objects and not g.name.startswith('00') and o.name not in g.objects: g.objects.link(o)
        if old.parent:
            o.parent = old.parent; o.matrix_parent_inverse = old.parent.matrix_world.inverted()
        old.hide_render = True; old.hide_set(True)

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_FrontFull', Vector((-5.9, sgn * 3.6, 1.35)), (-.30, sgn * .05, .55), 60, *HERO_RES, STAGE)
detail = kit.camera('CAM_MirrorDetail', Vector((-2.35, sgn * 2.25, 1.28)), (-.66, sgn * .90, .80), 62, *DETAIL_RES, STAGE)
tyre = kit.camera('CAM_TyreDetail', Vector((-2.75, sgn * 2.05, .52)), (-1.25, sgn * .86, .36), 62, *DETAIL_RES, STAGE)
rear = kit.camera('CAM_MirrorRear', Vector((1.1, sgn * 2.0, 1.25)), (-.50, sgn * .97, .83), 85, *DETAIL_RES, STAGE)
front, profile = sc.objects['CAM_FrontView'], sc.objects['CAM_Side']
sc['Step'] = '00P | Mirrors, wipers, window trim, nose shield, treaded tyres'
if '--test' in sys.argv:
    kit.render(hero, out / 'test.png', 1280, 768, 12)
    kit.render(detail, out / 'test_detail.png', 1280, 720, 12)
    kit.render(tyre, out / 'test_rear.png', 1280, 720, 12)
    kit.render(rear, out / 'test_profile.png', 1280, 720, 12)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00p.png')
kit.render(hero, out / '00p.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 36)
kit.render(tyre, out / 'tyre.png', *DETAIL_RES, 36)
kit.render(rear, out / 'mirror_rear.png', *DETAIL_RES, 32)
kit.render(front, out / 'front.png', *HERO_RES, 24)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
