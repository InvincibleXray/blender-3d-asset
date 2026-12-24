"""Verify the saved 00N scene. Run: blender -b scenes/bianco-rosso_00n.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
import bpy
from config import *
from common import check
R = check.Report(root)
ONE = ['Guide_Bar', 'Guide_Fork1', 'Guide_Fork2', 'Guide_Fork3', 'Guide_Fork4', 'Lens', 'Lamp_Honeycomb'] + [f'Reflector_{k}' for k in range(5)]
NEW = [f'{k}_{s}' for s in 'LR' for k in ONE]
check.settings(R, OUTPUT, 'CAM_Tail34', HERO_RES, root / 'renders/00n.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Tail34', 'CAM_LampDetail'])
pairs = []
for s in 'LR':
    g = [f'{k}_{s}' for k in ONE]
    pairs += [(g[i], x) for i in range(5) for x in (f'Lens_{s}', f'Lamp_Honeycomb_{s}')] + [(f'Lens_{s}', f'Lamp_Honeycomb_{s}')]
    pairs += [(a, b) for a in g for b in ('Tail_Band', 'Deck', f'Bumper_{s}', f'Quarter_{s}', 'Rear_Frame')]
check.interference(R, pairs)                                 # the guide bars meet each other at the Y joints on purpose
check.qa(R, NEW)
check.symmetry(R, [f'{k}_L' for k in ONE])
R.finish('00N tail lights')
