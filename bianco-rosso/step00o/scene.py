"""Open the 00N scene, add only the diffuser, corner vents, exhaust pipes and undertray; save 00O.

Run:  blender -b step00n/scenes/bianco-rosso_00n.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00o')
G = json.loads((root / 'assets/parts.json').read_text())['grids']
coll = kit.group('00O  |  Diffuser, exhaust and undertray')
B = bpy.data.materials
red, gloss, jamb, chrome = B['Accent | gloss red'], B['Cover | gloss black'], B['Jamb | shadow black'], B['Bezel | dark chrome']
dark, _ = kit.material('Diffuser | satin black', (.022, .022, .024), .34, coat=.25)
tray_m, _ = kit.material('Undertray | matte black', (.012, .012, .013), .7)
inner, _ = kit.material('Exhaust | heat-tinted steel', (.16, .145, .13), .34, metal=1.)
add = lambda n, g, m, t, extra=(), **kw: kit.skin(n, G[g], m, t, coll, STAGE, bevel=False, extra=[G[e] for e in extra], **kw)
def plain(o):
    o.modifiers['Inward return'].use_even_offset = False; return o
add('Diffuser_Floor', 'Tunnel', dark, 3.)
plain(add('Diffuser_Surround', 'Rim_R', dark, 3., ('Rim_L',)))
add('Diffuser_Slot', 'Slot', gloss, 2.)
add('Undertray', 'Tray', tray_m, 3., receivers=False)
add('Rear_Bulkhead', 'Shield', jamb, 2., receivers=False)
add('Lamp_Upstand', 'Upstand', jamb, 2., receivers=False)
for q in 'LR':
    add('Corner_Closeout_' + q, 'Close_A_' + q, jamb, 2., receivers=False)
    add('Undertray_Fence_' + q, 'Close_B_' + q, jamb, 2., receivers=False)
add('Strake_Centre', 'Strake0_R', dark, STRAKE_T, offset=0)
for s in 'LR':
    plain(add(f'Diffuser_Line_{s}', f'Red_{s}', red, .7))
    plain(add(f'Corner_Vent_{s}', f'Vent_{s}', dark, 3.))
    for i in (1, 2):
        add(f'Strake_{i}_{s}', f'Strake{i}_{s}', dark, STRAKE_T, offset=0)
        add(f'Strake_Edge_{i}_{s}', f'Edge{i}_{s}', red, 1.2)
    add(f'Exhaust_Pipe_{s}', f'Pipe_{s}', inner, 1.5, (f'Pipe_Low_{s}',))
    add(f'Exhaust_Baffle_{s}', f'Baffle_{s}', jamb, 2., receivers=False)
# every open sheet must show its outside to the viewer
def face(o, d):
    me = o.data
    if sum(p.normal.dot(Vector(d)) * p.area for p in me.polygons) < 0: me.flip_normals()
for o in coll.objects:
    if o.type == 'MESH' and not o.name.startswith('Strake_') or 'Edge' in o.name: face(o, (0, 0, -1) if o.name == 'Undertray' else (1, 0, 0))

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_RearFull', Vector((5.9, sgn * 3.0, 1.05)), (1.25, sgn * .16, .56), 55, *HERO_RES, STAGE)
detail = kit.camera('CAM_DiffuserDetail', Vector((4.6, sgn * 1.75, .52)), (2.05, sgn * .38, .36), 52, *DETAIL_RES, STAGE)
low = kit.camera('CAM_Under', Vector((5.2, sgn * 1.3, .14)), (1.6, 0., .30), 42, *HERO_RES, STAGE)
rear, profile = sc.objects['CAM_RearView'], sc.objects['CAM_Side']
sc['Step'] = '00O | Diffuser, corner vents, exhaust pipes, undertray'
if '--test' in sys.argv:
    kit.render(hero, out / 'test.png', 1280, 768, 12)
    kit.render(detail, out / 'test_detail.png', 1280, 720, 12)
    kit.render(rear, out / 'test_rear.png', 1280, 768, 12)
    kit.render(profile, out / 'test_profile.png', 1120, 447, 8)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00o.png')
kit.render(hero, out / '00o.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 36)
kit.render(rear, out / 'rear.png', *HERO_RES, SAMPLES)
kit.render(low, out / 'under.png', *HERO_RES, 20)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
