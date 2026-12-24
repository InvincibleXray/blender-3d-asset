"""Verify the saved 00K scene. Run: blender -b scenes/bianco-rosso_00k.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
import bpy
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import *
from common import check
R = check.Report(root)
KINDS = ('Quarter', 'Arch_Liner', 'Arch_Wall', 'Pillar_Filler', 'Quarter_Seam', 'Quarter_Jamb')
NEW = [f'{k}_{s}' for s in 'LR' for k in KINDS]
check.settings(R, OUTPUT, 'CAM_Quarter34', HERO_RES, root / 'renders/00k.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_Quarter34', 'CAM_QuarterDetail'])
tyre = [o.name for o in bpy.context.scene.objects if o.type == 'MESH' and 'Tyre_Rear' in o.name]
R.need(len(tyre) >= 2, f'rear tyres not found {tyre}')
hw = [o.name for o in bpy.context.scene.objects if o.type == 'MESH' and 'Rear' in o.name and o.name.split('_')[0] in ('Caliper', 'Disc', 'Pads', 'Wheel', 'Lugs')]
pairs = []
for s in 'LR':
    names = [f'{k}_{s}' for k in KINDS]
    pairs += [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    old = [f'Door_{s}', f'Door_Jamb_{s}', f'Quarter_Glass_{s}', f'Quarter_Seal_{s}', f'B_Pillar_Trim_{s}', f'Door_Glass_{s}', 'Roof_Skin',
           f'Sill_Wedge_{s}', f'Sill_Accent_{s}', f'Sill_Rail_{s}', f'Intake_Duct_{s}'] + [t for t in tyre + hw if t.endswith(s)]
    pairs += [(a, b) for a in names for b in old]
check.interference(R, pairs)
check.qa(R, NEW)
check.symmetry(R, [f'{k}_L' for k in KINDS])
R.finish('00K rear quarters')
