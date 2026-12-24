"""Build 00V from 00U (only read): body frame and engine mounting.  blender -b ../step00u/scenes/bianco-rosso_00u.blend -P build_all.py"""
import bpy, sys, time
from pathlib import Path
root = Path(__file__).resolve().parent; sys.path[:0] = [str(root), str(root.parent / 'step00u'), str(root.parent / 'step00t'), str(root.parent), str(root.parent / 'step00s')]
import parts; parts.STAGE = '00V'; import chassis
sc = bpy.context.scene; assert Path(bpy.data.filepath).name == 'bianco-rosso_00u.blend'; before = {o.name: o.matrix_world.copy() for o in sc.objects}; t = time.time()
col = bpy.data.collections.new('00V  |  Body frame and engine mounting'); sc.collection.children.link(col); made = chassis.build(sc, col); bpy.context.view_layer.update()
bad = [n for n, M in before.items() if n in sc.objects and (sc.objects[n].matrix_world.translation - M.translation).length > 1e-5]; assert not bad, bad[:5]
for c in (bpy.data.meshes, bpy.data.materials): [c.remove(d) for d in list(c) if not d.users]
OUT = root / 'scenes/bianco-rosso_00v.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('INFO SAVED', OUT, len(made), 'new parts', round(time.time() - t, 1), 's')
