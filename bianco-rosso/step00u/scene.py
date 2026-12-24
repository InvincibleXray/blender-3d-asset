"""Build 00U from 00T (only read): engine and cabin.  python build_all.py [engine|cabin]"""
import bpy, sys, time
from pathlib import Path
root = Path(__file__).resolve().parent; sys.path[:0] = [str(root), str(root.parent / 'step00t'), str(root.parent), str(root.parent / 'step00s')]
import parts, bmesh; parts.STAGE = '00U'; _text = parts.text
def text(*a, **k):                                                               # letters with the hair-fine gaps of the font closed
    me = _text(*a, **k); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
parts.text = text
sc = bpy.context.scene; assert Path(bpy.data.filepath).name == 'bianco-rosso_00t.blend'
part = (sys.argv[sys.argv.index('--') + 1:] + [''])[0]; before = {o.name: o.matrix_world.copy() for o in sc.objects}; t = time.time()
for key, title in (('engine', 'Engine close-up'), ('cabin', 'Cabin close-up')):
    if part in ('', key):
        col = bpy.data.collections.new('00U  |  ' + title); sc.collection.children.link(col); __import__('engine2' if key == 'engine' else 'cabin2').build(sc, col); print('INFO', key, round(time.time() - t, 1), 's', flush=True)
b = bpy.data.scenes.get('_bench'); b and bpy.data.scenes.remove(b)
sc.frame_set(1); bad = [n for n, M in before.items() if n in sc.objects and (sc.objects[n].matrix_world.translation - M.translation).length > 1e-5]; assert not bad, bad[:5]
wrong = [(o.name, d.data_path, d.driver.expression, [(v.name, v.targets[0].id and v.targets[0].id.name, v.targets[0].data_path) for v in d.driver.variables]) for o in sc.objects for s in (o, o.data) if s and getattr(s, 'animation_data', None) for d in s.animation_data.drivers if not d.driver.is_valid]; print('INFO invalid', len(wrong), sorted({w[0] for w in wrong})); assert not wrong, wrong[:2]
for c in (bpy.data.meshes, bpy.data.materials): [c.remove(d) for d in list(c) if not d.users]
OUT = root / (f'work/try_{part}.blend' if part else 'scenes/bianco-rosso_00u.blend'); bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('INFO SAVED', OUT)
