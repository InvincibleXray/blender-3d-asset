"""Verify the saved 00Q scene. Run: blender -b scenes/bianco-rosso_00q.blend --python-exit-code 1 -P verify.py"""
import sys, json
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
import bpy
from config import *
from common import check
R = check.Report(root)
P = json.loads((root / 'assets/parts.json').read_text())
NEW = [o.name for o in bpy.context.scene.objects if o.get('stage') == STAGE and o.type in ('MESH', 'CURVE')]
R.need(set(NEW) == set(P['grids']) | set(P['curves']) | set(P['extra']['lofts']), 'part list')
check.settings(R, OUTPUT, 'CAM_FrontFull', HERO_RES, root / 'renders/00q.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_CabinClose', 'CAM_CabinSide', 'CAM_EngineBay', 'CAM_Open', 'Cabin fill', 'Engine fill'])
# nothing new may poke through the body, the glass or the running gear; furniture inside is seated in its neighbours on purpose
BODY = [o.name for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE') and o.get('stage') != STAGE and o.name != 'Ground' and not o.hide_render and not o.hide_get()]
seated = {('Cabin_Mirror_Stalk', 'Windscreen')}
check.interference(R, [(a, b) for a in NEW for b in BODY if (a, b) not in seated])
check.qa(R, [n for n in NEW if n not in P['curves']])
check.symmetry(R, [n for n in NEW if n.endswith('_L') and not n.startswith(('Wheel', 'Paddle', 'Switch'))])
R.finish('00Q cabin and engine bay')
