"""Build 00T from 00S (only read): detailed hubs, discs, brakes, emblem, name and V10 plate.  python build_all.py"""
import bpy, sys, time
from pathlib import Path
root = Path(__file__).resolve().parent; sys.path[:0] = [str(root), str(root.parent), str(root.parent / 'step00s')]
import wheel
import badge
OUT = root / 'scenes/bianco-rosso_00t.blend'; sc = bpy.context.scene; assert Path(bpy.data.filepath).name == 'bianco-rosso_00s.blend'
before = {o.name: o.matrix_world.copy() for o in sc.objects}; col = bpy.data.collections.new('00T  |  Close-up details'); sc.collection.children.link(col); t = time.time()
part = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else ''                    # `-- badge` tries one half only, into work/
if part != 'badge': wheel.build(sc, col)
print('INFO wheel', round(time.time() - t, 1), 's', flush=True)
if part != 'wheel': badge.build(sc, col); print('INFO badge', round(time.time() - t, 1), 's', flush=True)
b = bpy.data.scenes.get('_bench'); b and bpy.data.scenes.remove(b)
bpy.context.view_layer.update(); assert all((sc.objects[n].matrix_world.translation - M.translation).length < 1e-5 for n, M in before.items()), 'a part moved at rest'
for c in (bpy.data.meshes, bpy.data.materials): [c.remove(d) for d in list(c) if not d.users]
if part: OUT = root / f'work/try_{part}.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('INFO SAVED', OUT)
