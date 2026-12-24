"""Open the approved 00L scene, add only the rear fascia (bumper corners, lamp band, grille frame and mesh, plate recess, bezels); save 00M.

Run:  blender -b step00l/scenes/bianco-rosso_00l.blend --python-exit-code 1 -P scene.py -- [--test]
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
sc = kit.open_stage(root, PREVIOUS, OUTPUT, STAGE, 'step00m')
data = json.loads((root / 'assets/parts.json').read_text())
G = data['grids']
coll = kit.group('00M  |  Rear fascia')
B = bpy.data.materials
body, jamb, gloss, blade = B['Satin silver study.001'], B['Jamb | shadow black'], B['Cover | gloss black'], B['Louvre | satin black']
mesh_m, _ = kit.material('Rear mesh | satin black', (.022, .022, .024), .42, metal=.3)
bez, _ = kit.material('Bezel | dark chrome', (.20, .20, .21), .20, metal=1.)
add = lambda n, g, m, t, extra=(), rec=True: kit.skin(n, G[g], m, t, coll, STAGE, bevel=False, extra=[G[e] for e in extra], receivers=rec)
for s in 'LR':
    o = add(f'Bumper_{s}', f'Bumper_{s}', body, PANEL_T, (f'Bumper_Turn_{s}',))
    o.modifiers['Inward return'].use_even_offset = False
    add(f'Exhaust_Bezel_{s}', f'Exhaust_Bezel_{s}', bez, 2.5, (f'Exhaust_Bezel_Low_{s}',))
add('Tail_Band', 'Tail_Band', gloss, 3.)
add('Rear_Frame', 'Rear_Frame_R', gloss, 3., ('Rear_Frame_L',))
add('Rear_Back', 'Rear_Back', jamb, 2., (), False)
plate_m, _ = kit.material('Plate recess | matte black', (.010, .010, .011), .58, spec=.3)
add('Plate_Recess', 'Plate_Recess', plate_m, 3.)
# honeycomb: joined hexagonal rings, solidified. The bezels pinch the grille, so the cells outside them are their own parts
def honeycomb(name, cells):
    verts, faces, look = [], [], {}
    def vid(p):
        k = tuple(round(c, 5) for c in p)
        if k not in look:
            look[k] = len(verts); verts.append(p)
        return look[k]
    for outer, inner in cells:
        o, i = [vid(p) for p in outer], [vid(p) for p in inner]
        for k in range(6):
            faces.append((o[k], o[k - 1], i[k - 1], i[k]))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if sum(p.normal.x * p.area for p in me.polygons) < 0: me.flip_normals()
    me.materials.append(mesh_m)
    uv = me.uv_layers.new(name='Elevation')
    for p in me.polygons:
        for k in p.loop_indices:
            v = me.vertices[me.loops[k].vertex_index].co; uv.data[k].uv = (v.y, v.z)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    bpy.data.collections['Body key receivers'].objects.link(ob)
    mod = ob.modifiers.new('Grille depth', 'SOLIDIFY'); mod.thickness = MESH_THICK / 1000; mod.offset = -1
    ob['stage'] = STAGE
side = lambda c: sum(p[1] for p in c[0]) / 6
cells = data['extra']['cells']
outside = lambda c: abs(side(c)) * 1000 > EXHAUST[0] + 60 and sum(p[2] for p in c[0]) / 6 * 1000 < EXHAUST[1] + EXHAUST[3]
honeycomb('Rear_Mesh', [c for c in cells if not outside(c)])
honeycomb('Rear_Mesh_Side_L', [c for c in cells if outside(c) and side(c) < 0])
honeycomb('Rear_Mesh_Side_R', [c for c in cells if outside(c) and side(c) > 0])

sgn = -1 if sc.objects['CAM_ThreeQuarter'].location.y < 0 else 1
hero = kit.camera('CAM_Fascia34', Vector((5.9, sgn * 2.9, 1.25)), (1.35, sgn * .12, .60), 55, *HERO_RES, STAGE)
detail = kit.camera('CAM_FasciaDetail', Vector((4.3, sgn * 1.7, .95)), (2.0, sgn * .42, .62), 45, *DETAIL_RES, STAGE)
rear = kit.camera('CAM_RearView', Vector((9.2, 0., .95)), (1.6, 0., .60), 88, *HERO_RES, STAGE)
# rear view needs its own soft key: the studio lights were placed for the front
kit_lights = []
def area(tag, loc, aim, watts, w, h):
    l = bpy.data.lights.new(tag, 'AREA'); l.energy, l.shape, l.size, l.size_y = watts, 'RECTANGLE', w, h
    o = bpy.data.objects.new(tag, l); coll.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat('-Z', 'Y').to_euler(); o['stage'] = STAGE
    return o
area('Rear key', (5.6, sgn * 2.2, 3.2), (2.0, 0., .6), 120., 3.0, 1.2)
area('Rear strip', (5.4, -sgn * 2.6, 1.6), (2.0, 0., .6), 45., .5, 2.4)
profile = sc.objects['CAM_Side']
sc['Step'] = '00M | Rear bumper corners, lamp band, grille, plate recess, exhaust bezels'
if '--test' in sys.argv:
    kit.render(hero, out / 'test.png', 1280, 768, 10)
    kit.render(detail, out / 'test_detail.png', 1280, 720, 10)
    kit.render(rear, out / 'test_rear.png', 1280, 768, 10)
    kit.render(profile, out / 'test_profile.png', 1120, 447, 8)
    sys.exit(0)
kit.save(OUTPUT, hero, HERO_RES, SAMPLES, '//../renders/00m.png')
kit.render(hero, out / '00m.png', *HERO_RES, SAMPLES)
kit.render(detail, out / 'detail.png', *DETAIL_RES, 32)
kit.render(rear, out / 'rear.png', *HERO_RES, SAMPLES)
kit.render(profile, out / 'profile.png', *PROFILE_RES, 20)
