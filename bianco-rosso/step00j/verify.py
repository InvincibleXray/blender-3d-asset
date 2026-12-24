"""Verify the saved 00J scene. Run: blender -b scenes/bianco-rosso_00j.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
import bpy
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import *
from common import check
R = check.Report(root)
KINDS = ('Sill_Wedge', 'Sill_Accent', 'Sill_Rail', 'Intake_Duct')
NEW = [f'{k}_{s}' for s in 'LR' for k in KINDS]
check.settings(R, OUTPUT, 'CAM_Sill34', HERO_RES, root / 'renders/00j.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Sill34', 'CAM_IntakeDetail'])
pairs = []
for s in 'LR':
    names = [f'{k}_{s}' for k in KINDS]
    pairs += [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    pairs += [(a, b) for a in names for b in (f'Door_{s}', f'Fender_{s}')]
check.interference(R, pairs)
check.qa(R, NEW)
check.symmetry(R, [f'{k}_L' for k in KINDS])
R.finish('00J sills and intakes')
