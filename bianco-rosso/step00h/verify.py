"""Verify the saved 00H scene. Run: blender -b scenes/bianco-rosso_00h.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
import bpy
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import *
from common import check
R = check.Report(root)
NEW = ['Roof_Skin'] + [f'{k}_{s}' for s in 'LR' for k in ('Door_Glass', 'Quarter_Glass', 'B_Pillar_Trim', 'Window_Seal', 'Quarter_Seal')]
check.settings(R, OUTPUT, 'CAM_Rear34', HERO_RES, root / 'renders/00h.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Rear34', 'CAM_SailDetail', 'Side glass strip L', 'Side glass strip R'], hidden_ok=('Roof_Outline_Guide', 'Roof_Crown_Guide'))
sc = bpy.context.scene
R.need(all(sc.objects[k].hide_render for k in ('Roof_Outline_Guide', 'Roof_Crown_Guide')), 'guides still visible')
meshes = [n for n in NEW if sc.objects[n].type == 'MESH']
pairs = [('Roof_Skin', 'Greenhouse_Frame'), ('Roof_Skin', 'Windscreen')]
for s in 'LR':
    pairs += [(f'Door_Glass_{s}', f'Window_Seal_{s}'), (f'Door_Glass_{s}', 'Greenhouse_Frame'), (f'Door_Glass_{s}', f'B_Pillar_Trim_{s}'),
              (f'Quarter_Glass_{s}', f'B_Pillar_Trim_{s}'), (f'Quarter_Glass_{s}', f'Quarter_Seal_{s}'), (f'Quarter_Seal_{s}', 'Roof_Skin'),
              (f'Window_Seal_{s}', 'Roof_Skin'), (f'Window_Seal_{s}', 'Greenhouse_Frame'), 
              (f'Door_Glass_{s}', 'Roof_Skin'), (f'Quarter_Glass_{s}', 'Roof_Skin'), 
              (f'Door_Glass_{s}', f'Fender_{s}'), (f'Window_Seal_{s}', f'B_Pillar_Trim_{s}'), (f'Quarter_Seal_{s}', 'Roof_Skin'), (f'Window_Seal_{s}', f'Quarter_Seal_{s}')]
check.interference(R, pairs)
check.qa(R, meshes)
check.symmetry(R, [n for n in NEW if not n.endswith('Seal_L') and not n.endswith('Seal_R')] , tol=.05)
R.finish('00H roof, side glass and rear pillars')
