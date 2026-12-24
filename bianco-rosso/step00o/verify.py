"""Verify the saved 00O scene. Run: blender -b scenes/bianco-rosso_00o.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
import bpy
from config import *
from common import check
R = check.Report(root)
MID = ['Diffuser_Floor', 'Diffuser_Surround', 'Diffuser_Slot', 'Undertray', 'Strake_Centre', 'Rear_Bulkhead', 'Lamp_Upstand', 'Corner_Closeout_L', 'Corner_Closeout_R', 'Undertray_Fence_L', 'Undertray_Fence_R']
ONE = ['Diffuser_Line', 'Corner_Vent', 'Strake_1', 'Strake_2', 'Strake_Edge_1', 'Strake_Edge_2', 'Exhaust_Pipe', 'Exhaust_Baffle']
NEW = MID + [f'{k}_{s}' for s in 'LR' for k in ONE]
check.settings(R, OUTPUT, 'CAM_RearFull', HERO_RES, root / 'renders/00o.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_RearFull', 'CAM_DiffuserDetail', 'CAM_Under'])
tyre = [o.name for o in bpy.context.scene.objects if o.type == 'MESH' and 'Tyre_' in o.name]
seated = lambda a, b: {'Diffuser_Floor', 'Strake'} <= {n if n == 'Diffuser_Floor' else n.split('_')[0] for n in (a, b)}   # blades are rooted in the floor
pairs = [(a, b) for i, a in enumerate(NEW) for b in NEW[i + 1:] if not (seated(a, b) and 'Edge' not in a + b)]
OLD = ['Roof_Skin', 'Tail_Band', 'Deck', 'Rear_Frame', 'Rear_Back', 'Plate_Recess', 'Rear_Mesh'] + [f'{k}_{s}' for s in 'LR' for k in ('Bumper', 'Exhaust_Bezel', 'Rear_Mesh_Side', 'Arch_Liner', 'Arch_Wall', 'Quarter', 'Sill_Rail', 'Intake_Duct')] + tyre
pairs += [(a, b) for a in NEW for b in OLD]
check.interference(R, pairs)
check.qa(R, NEW)
check.symmetry(R, MID + [f'{k}_L' for k in ONE])
R.finish('00O diffuser and exhaust')
