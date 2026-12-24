"""Full check of the saved 00S: blender -b scenes/bianco-rosso_00s.blend --python-exit-code 1 -P verify.py"""
import sys, json, hashlib
from pathlib import Path
root = Path(__file__).resolve().parent; sys.path.append(str(root.parent))
import bpy
from common import check
sc = bpy.context.scene; sc.render.use_simplify = False; bpy.context.view_layer.update(); O = sc.objects; R = check.Report(root); SRC = root.parent / 'step00r/scenes/bianco-rosso_00r.blend'
STUDIO = ('Cyclorama', 'Side card', 'Wheel card', 'Nose card', 'Tail card', 'Top card', 'Ceiling strip', 'Nose low', 'Tail low')
SHAPED = {f'{n}_{s}' for n in ('Rear_Quarter', 'Door_Card', 'Front_Liner', 'Front_Liner_Wall', 'Arch_Wall', 'Side_Glass') for s in 'LR'} | {'Front_Bumper', 'Splitter', 'Accent'}
FITTED = {f'Runner_{i}_{s}' for i in range(5) for s in 'LR'} | {'Plenum', 'Engine_Bay'}          # trimmed round the real V10
SWAPPED = {'Engine_Block', 'Oil_Cap'} | {f'{n}_{s}' for s in 'LR' for n in ('Cam_Cover', *[f'Coil_{i}' for i in range(5)])}          # solid stand-ins, now hidden
ctrl = O['CAR_Control']
def cutaway(on): ctrl['cutaway'] = float(on); ctrl['engine_fire'] = 0.; ctrl.update_tag(); bpy.context.view_layer.update()
cutaway(0)
R.data['source_sha256'] = hashlib.sha256(SRC.read_bytes()).hexdigest()
R.need(R.data['source_sha256'].startswith('76b7d4d05f22b43c'), 'source file changed')
with bpy.data.libraries.load(str(SRC), link=False) as (a, b): names = list(a.objects); b.objects = list(a.objects)
bad = []
for n, ref in zip(names, b.objects):
    o = O.get(n)
    if o is None: bad.append(n + ' missing'); continue
    if ref.type == 'MESH':
        same = len(o.data.vertices) == len(ref.data.vertices) and all((p.co - q.co).length < 1e-6 for p, q in zip(o.data.vertices, ref.data.vertices))
        if same == (n in SHAPED | FITTED): bad.append(n + (' not reshaped' if same else ' vertices'))
    if o.type in ('MESH', 'CURVE') and n not in ('Ground', 'Prisms_L', 'Prisms_R') and o.hide_render != (ref.hide_render or n in SWAPPED): bad.append(n + ' visibility')
    if ref.parent is None and any(abs(o.matrix_world[i][j] - ref.matrix_basis[i][j]) > 1e-5 for i in range(3) for j in range(4)): bad.append(n + ' moved')
for o in b.objects: bpy.data.objects.remove(o)
R.data['compared'] = len(names); R.need(not bad, f'changed without being declared: {bad}')
NEW = [o.name for o in O if o.type == 'MESH' and o.get('stage') == '00S' and not o.name.startswith(STUDIO)]
PLATE = [f'{k}{q}' for k in ('Plate', 'Front_Plate') for q in ('', '_Bands', '_Letters', '_Screws', '_Rim')]          # separate letters and screws sit on the plate: judged together with it
CUT = [n for n in NEW if n.endswith('_Cut')]; OPEN = [n[:-4] for n in CUT]; NEW = [n for n in NEW if n not in CUT and not n.startswith('Flame_')]          # flames are glowing shells, no solid parts
SETS = [n for n in NEW if '_Springs_' in n or n.startswith(('Coils_', 'Spark_Plugs_'))]                  # several separate pieces in one object, each seated in the head: only 'floating' is not asked of them
check.qa(R, [n for n in NEW if n not in PLATE and n not in SETS] + sorted(SHAPED | FITTED))
sets = {n: ([e for e in q[0] if 'floating' not in e], q[1]) for n in SETS for q in [check.qa_one(n)]}; R.data['sets'] = {n: q for n, q in sets.items() if q[0] or q[1]}; print('SETS', len(sets), R.data['sets'], flush=True); R.need(not R.data['sets'], 'coils, plugs or springs')
cutaway(1); cut = {n: check.qa_one(n) for n in CUT}; cutaway(0)                                    # the cut-open copies, checked while they are shown
R.data['cut_open'] = {n: r for n, r in cut.items() if r[0] or r[1]}; print('CUT', R.data['cut_open'], flush=True); R.need(not any(r[0] or (r[1] or {}).get('visible') for r in cut.values()), 'cut-open parts')
e = check.qa_check.run(PLATE, profile='render', eps=.00005, tol=.002).get('errors', []); R.data['plate'] = e; R.need(not e, f'plate {e}')
R.need(not any((check.self_hits(n) or {}).get('visible') for n in PLATE), 'plate self-intersections')
check.symmetry(R, [n for n in NEW if n.endswith('_L')] + [n for n in SHAPED if n.endswith('_L')] + ['Front_Bumper'] + [n for n in FITTED if n.endswith('_L')])
seams = [('Rear_Quarter_L', n) for n in ('Door_Panel_L', 'Roof_Panel', 'Bumper_L', 'Rear_Deck', 'Tyre_Rear_L', 'Rear_Side_Glass_L')] + [('Front_Bumper', n) for n in ('Front_Fender_L', 'Bonnet', 'Cover_L', 'Tyre_Front_L')]
check.interference(R, seams)
from common.check import scene_audit
au = scene_audit.run(); R.data['audit_ok'] = au['ok']; R.data['missing_images'] = au['images']['missing']; R.need(au['ok'] and not au['images']['missing'], 'scene audit')
R.finish('00S')
