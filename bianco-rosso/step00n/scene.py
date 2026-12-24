"""Open the 00M scene, add only the tail lights (light guides, lamp honeycomb, smoked lenses); save 00N.

Run:  blender -b step00m/scenes/bianco-rosso_00m.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00n')
data = json.loads((root / 'assets/parts.json').read_text())
G = data['grids']
coll = kit.group('00N  |  Tail lights')
cell_m = bpy.data.materials['Rear mesh | satin black']
guide, n = kit.material('Tail light guide | red', (.35, .004, .002), .25)
n.inputs['Emission Color'].default_value = (*RED_EMIT, 1.)
n.inputs['Emission Strength'].default_value = RED_POWER
ledge, _ = kit.material('Tail reflector | deep red', (.16, .004, .004), .22, coat=.6)
lens, n = kit.material('Tail lens | smoked red', LENS_TINT, .06, spec=.18)
n.inputs['IOR'].default_value = 1.49
n.inputs['Transmission Weight'].default_value = 1.
n.inputs['Alpha'].default_value = LENS_ALPHA                 # thin cover: keep the guides crisp behind it
for s in 'LR':
    for k in ('Bar', 'Fork1', 'Fork2', 'Fork3', 'Fork4'):
        kit.skin(f'Guide_{k}_{s}', G[f'Guide_{k}_{s}'], guide, 1.2, coll, STAGE, bevel=False, receivers=False, subdiv=1)
    for k in range(5):
        kit.skin(f'Reflector_{k}_{s}', G[f'Guide_Ledge{k}_{s}'], ledge, .4, coll, STAGE, bevel=False, subdiv=1)
    o = kit.skin(f'Lens_{s}', G[f'Lens_{s}'], lens, LENS_T, coll, STAGE, bevel=False)
    o.visible_shadow = False
    verts, faces, look = [], [], {}
    def vid(p):
        k = tuple(round(c, 5) for c in p)
        if k not in look: look[k] = len(verts); verts.append(p)
        return look[k]
    for outer, inner in data['extra'][f'cells_{s}']:
        a, b = [vid(p) for p in outer], [vid(p) for p in inner]
        for k in range(6): faces.append((a[k], a[k - 1], b[k - 1], b[k]))
    me = bpy.data.meshes.new(f'Lamp_Honeycomb_{s}'); me.from_pydata(verts, [], faces); me.update()
    if sum(p.normal.x * p.area for p in me.polygons) < 0: me.flip_normals()
    me.materials.append(cell_m)
    uv = me.uv_layers.new(name='Elevation')
    for p in me.polygons:
        for k in p.loop_indices:
            v = me.vertices[me.loops[k].vertex_index].co; uv.data[k].uv = (v.y, v.z)
    o = bpy.data.objects.new(me.name, me); coll.objects.link(o); o['stage'] = STAGE
    bpy.data.collections['Body key receivers'].objects.link(o)
    m = o.modifiers.new('Cell depth', 'SOLIDIFY'); m.thickness = MESH_T / 1000; m.offset = -1

# the lamp covers must not mirror the studio panels: same exclude set as the windscreen
for k in ('Rear key', 'Rear strip'):
    sc.objects[k].light_linking.receiver_collection = bpy.data.collections['Light link  |  exclude windscreen']
kit.exclude_from_studio([sc.objects['Lens_L'], sc.objects['Lens_R']])

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Tail34', Vector((5.3, sgn * 2.7, 1.12)), (1.6, sgn * .22, .66), 62, *HERO_RES, STAGE)
detail = kit.camera('CAM_LampDetail', Vector((3.7, sgn * 1.75, .98)), (2.03, sgn * .64, .765), 70, *DETAIL_RES, STAGE)
rear = sc.objects['CAM_RearView']
sc['Step'] = '00N | Tail lights'
if '--test' in sys.argv:
    kit.render(hero, out / 'test.png', 1280, 768, 14)
    kit.render(detail, out / 'test_detail.png', 1280, 720, 20)
    kit.render(rear, out / 'test_rear.png', 1280, 768, 12)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00n.png')
kit.render(hero, out / '00n.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 40)
kit.render(rear, out / 'rear.png', *HERO_RES, SAMPLES)
