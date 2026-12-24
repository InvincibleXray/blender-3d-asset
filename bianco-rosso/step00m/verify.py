"""Verify the saved 00M scene. Run: blender -b scenes/bianco-rosso_00m.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
import bpy
from config import *
from common import check
R = check.Report(root)
NEW = ['Bumper_L', 'Bumper_R', 'Exhaust_Bezel_L', 'Exhaust_Bezel_R', 'Tail_Band', 'Rear_Frame', 'Rear_Back', 'Plate_Recess', 'Rear_Mesh', 'Rear_Mesh_Side_L', 'Rear_Mesh_Side_R']
check.settings(R, OUTPUT, 'CAM_Fascia34', HERO_RES, root / 'renders/00m.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Fascia34', 'CAM_FasciaDetail', 'CAM_RearView', 'Rear key', 'Rear strip'])
tyre = [o.name for o in bpy.context.scene.objects if o.type == 'MESH' and 'Tyre_Rear' in o.name]
pairs = [(a, b) for i, a in enumerate(NEW) for b in NEW[i + 1:]]
OLD = ['Deck', 'Roof_Skin'] + [f'{k}_{s}' for s in 'LR' for k in ('Quarter', 'Arch_Liner')] + tyre
pairs += [(a, b) for a in NEW for b in OLD]
check.interference(R, pairs)
check.qa(R, NEW)
check.symmetry(R, ['Bumper_L', 'Exhaust_Bezel_L', 'Tail_Band', 'Rear_Frame', 'Rear_Back', 'Plate_Recess', 'Rear_Mesh', 'Rear_Mesh_Side_L'])
R.finish('00M rear fascia')
