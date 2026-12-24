"""Verify the saved 00L scene. Run: blender -b scenes/bianco-rosso_00l.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import *
from common import check
R = check.Report(root)
LV = [f'Louvre_{i + 1}' for i in range(len(LOUVRES))]
NEW = ['Deck', 'Cover_Frame', 'Engine_Glass', 'Cover_Accent_L', 'Cover_Accent_R', 'Deck_Seam_L', 'Deck_Seam_R'] + LV
check.settings(R, OUTPUT, 'CAM_Deck34', HERO_RES, root / 'renders/00l.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Deck34', 'CAM_DeckDetail', 'CAM_RearLow'])
pairs = [(a, b) for i, a in enumerate(NEW) for b in NEW[i + 1:]]
OLD = ['Roof_Skin'] + [f'{k}_{s}' for s in 'LR' for k in ('Quarter', 'Quarter_Seam', 'Arch_Liner', 'Quarter_Glass', 'Quarter_Seal')]
pairs += [(a, b) for a in NEW for b in OLD]
check.interference(R, pairs)
check.qa(R, NEW)
check.symmetry(R, ['Deck', 'Cover_Frame', 'Engine_Glass', 'Cover_Accent_L', 'Deck_Seam_L'] + LV)
R.finish('00L engine deck')
