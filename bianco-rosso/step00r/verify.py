"""Verify saved 00R, or one module's work file: blender -b <file> --python-exit-code 1 -P verify.py [-- --only=<name>]"""
import sys, json
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
import bpy
from config import *
from common import check
only = next((a.split('=')[1] for a in sys.argv if a.startswith('--only=')), None)
R = check.Report(root)
P = json.loads((root / f'assets/{only or "parts"}.json').read_text())
obs = bpy.context.scene.objects
NEW = [o.name for o in obs if o.get('stage') == STAGE and o.type in ('MESH', 'CURVE')]
OLD = list(bpy.data.collections['00R  |  Surface corrections']['replaced'])
R.need(set(NEW) <= set(P['grids']) | set(P['curves']) | set(P['extra']['lofts']), 'part list')
R.need(all(obs[n].hide_render and obs[n].hide_get() for n in OLD), 'old panels still visible')
if not only: check.settings(R, OUTPUT, 'CAM_FrontFull', HERO_RES, root / 'renders/00r.png')
check.baseline(R, PREVIOUS, NEW, hidden_ok=OLD)
BODY = [o.name for o in obs if o.type in ('MESH', 'CURVE') and o.get('stage') != STAGE and o.name != 'Ground' and not o.hide_render and not o.hide_get()]
# contacts that the replaced panel already had on purpose in 00Q; each module lists its own in SEATED = {(new, neighbour)}
import parts
seated = set().union(*[getattr(m, 'SEATED', set()) for m in parts.load([only] if only else None).values()])
pairs = [(a, b) for a in NEW for b in BODY] + [(a, b) for i, a in enumerate(NEW) for b in NEW[i + 1:]]
check.interference(R, [p for p in pairs if p not in seated and p[::-1] not in seated])
check.qa(R, [n for n in NEW if n not in P['curves']])
check.symmetry(R, [n for n in NEW if not n.endswith('_R')])
if only: R.root = root / 'work' / only; (R.root / 'renders').mkdir(parents=True, exist_ok=True)
R.finish('00R ' + (only or 'surface corrections'))
