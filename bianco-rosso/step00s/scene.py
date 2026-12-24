"""Build 00S from 00R (source is only read): door closures, rig, fairing, paint, studio, cameras.  python build_all.py"""
import bpy, sys
from pathlib import Path
from mathutils import Vector
root = Path(__file__).resolve().parent; sys.path[:0] = [str(root), str(root.parent)]
import trim, rig, fair, look, cabin, lamps, extras, panels, engine
OUT = root / 'scenes/bianco-rosso_00s.blend'
sc = bpy.context.scene; assert Path(bpy.data.filepath).name == 'bianco-rosso_00r.blend'
before = {o.name: o.matrix_world.copy() for o in sc.objects}
trim.build(sc); fair.build(sc); rig.STEERING += cabin.build(sc); lamps.build(sc); extras.build(sc); panels.build(sc); engine.build(sc); ctrl, info = rig.build(sc); look.build(sc)
assert all((sc.objects[n].matrix_world.translation - M.translation).length < 1e-5 for n, M in before.items()), 'a part moved at rest'
col = bpy.data.collections.new('00S  |  Cameras'); sc.collection.children.link(col)
CAMS = {'Front34': ((-5.9, -3.6, 1.15), (-.1, 0, .5), 50), 'Rear34': ((5.9, -3.2, 1.2), (.2, 0, .55), 50), 'Side': ((0, -8, 1.0), (0, 0, .55), 55),
        'Wheel': ((-2.6, -2.3, .55), (-1.25, -.85, .38), 60), 'Headlight': ((-3.3, -1.75, .85), (-1.8, -.65, .5), 70), 'Top': ((-3.4, -2.2, 4.4), (0, 0, .4), 45),
        'DoorOpen': ((1.0, -3.2, 1.35), (-.35, -.75, .55), 32)}
for n, (c, t, l) in CAMS.items():
    cam = bpy.data.objects.new('S_' + n, bpy.data.cameras.new('S_' + n)); col.objects.link(cam); cam['stage'] = '00S'
    cam.location = c; cam.rotation_euler = (Vector(t) - Vector(c)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = l
sc.camera = sc.objects['S_Front34']; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1600, 960, 100; r.filepath = '//../renders/00s.png'
# working in the window: lighter shapes and a short, cleaned preview; final renders keep full detail
r.use_simplify = True; r.simplify_subdivision = 0; r.simplify_subdivision_render = 6; sc.cycles.preview_samples = 24; sc.cycles.use_preview_denoising = True; r.preview_pixel_size = '2'
sc.cycles.samples = 64; sc.cycles.use_denoising = True
OUT.parent.mkdir(exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('INFO', info, 'SAVED', OUT)
