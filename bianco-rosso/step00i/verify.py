"""Verify the saved 00I scene. Run: blender -b scenes/bianco-rosso_00i.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
import bpy
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import *
from common import check
R = check.Report(root)
NEW = [f'{k}_{s}' for s in 'LR' for k in ('Door', 'Door_Handle', 'Door_Jamb')]
check.settings(R, OUTPUT, 'CAM_Door34', HERO_RES, root / 'renders/00i.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Door34', 'CAM_DoorShut', 'CAM_DoorRelease'])
pairs = []
for s in 'LR':
    pairs += [(f'Door_{s}', f'Fender_{s}'), (f'Door_{s}', f'Door_Glass_{s}'), (f'Door_{s}', 'Greenhouse_Frame'),
              (f'Door_{s}', f'Pillar_Foot_Seal_{s}'), (f'Door_{s}', f'Quarter_Glass_{s}'), (f'Door_{s}', f'B_Pillar_Trim_{s}'),
              (f'Door_{s}', f'Door_Handle_{s}'), (f'Door_{s}', f'Window_Seal_{s}'), (f'Door_{s}', f'Quarter_Seal_{s}'), (f'Door_{s}', 'Roof_Skin'),
              (f'Door_{s}', 'Cowl'), (f'Door_Jamb_{s}', f'Door_{s}'), (f'Door_Jamb_{s}', f'Fender_{s}')]
check.interference(R, pairs)
check.qa(R, [n for n in NEW if 'Handle' not in n])
check.symmetry(R, ['Door_L', 'Door_Jamb_L'])
R.finish('00I doors')
