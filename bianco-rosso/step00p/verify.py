"""Verify the saved 00P scene. Run: blender -b scenes/bianco-rosso_00p.blend --python-exit-code 1 -P verify.py"""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
import bpy
from config import *
from common import check
R = check.Report(root)
ONE = ['Mirror_Head', 'Mirror_Bezel', 'Mirror_Glass', 'Mirror_Arm', 'Mirror_Arm_Upper', 'Mirror_Arm_Joint', 'Mirror_Gasket', 'Quarterlight_Bar', 'Corner_Cap', 'Waist_Seal', 'Front_Liner', 'Front_Liner_Wall', 'Tyre_Front', 'Tyre_Rear']
WIPE = [f'Wiper_{k}_{i}' for i in range(len(WIPERS)) for k in ('Rubber', 'Beam', 'Arm', 'Pivot', 'Clip')]
BADGE_ = ['Badge_Rim', 'Badge_Field']
NEW = WIPE + BADGE_ + [f'{k}_{s}' for s in 'LR' for k in ONE]
OLDT = [f'Tyre_{k}{s}' for k in ('Front', 'Rear') for s in 'LR']
check.settings(R, OUTPUT, 'CAM_FrontFull', HERO_RES, root / 'renders/00p.png')
check.baseline(R, PREVIOUS, NEW + ['CAM_FrontFull', 'CAM_MirrorDetail', 'CAM_TyreDetail', 'CAM_MirrorRear'], hidden_ok=OLDT)
R.need(all(bpy.data.objects[n].hide_render for n in OLDT), 'old tyres still render')
base = lambda n: n[:-2] if n[-2:] in ('_L', '_R') else n
# parts that are joined on purpose
JOIN = [{'Mirror_Head', 'Mirror_Bezel'}, {'Mirror_Head', 'Mirror_Arm_Upper'}, {'Mirror_Arm_Upper', 'Mirror_Arm_Joint'}, {'Mirror_Arm', 'Mirror_Arm_Joint'}, {'Mirror_Arm', 'Mirror_Gasket'},
        {'Mirror_Bezel', 'Mirror_Glass'}, {'Mirror_Arm', 'Door'}, {'Mirror_Gasket', 'Door'}]
JOIN += [{f'Wiper_{a}_{i}', f'Wiper_{b}_{i}'} for i in (0, 1) for a, b in (('Arm', 'Pivot'), ('Arm', 'Clip'), ('Beam', 'Clip'))] + [{f'Wiper_Pivot_{i}', 'Cowl'} for i in (0, 1)] + [{b, 'Bumper'} for b in BADGE_]
ok = lambda a, b: {base(a), base(b)} not in JOIN
pairs = [(a, b) for i, a in enumerate(NEW) for b in NEW[i + 1:] if ok(a, b) and not ('Tyre' in a + b)]
BODY = [f'{k}_{s}' for s in 'LR' for k in ('Door', 'Fender', 'Door_Glass', 'Window_Seal', 'Door_Jamb', 'Pillar_Foot_Seal')] + ['Greenhouse_Frame', 'Windscreen', 'Windscreen_Seal', 'Cowl', 'Bonnet', 'Bumper', 'Splitter', 'Screen', 'Grille', 'Undertray'] + [f'{k}_{s}' for s in 'LR' for k in ('Tub', 'Liner', 'Outer', 'SocketD', 'Sill_Rail', 'Sill_Wedge', 'Sill_Accent')]
pairs += [(a, b) for a in NEW if 'Tyre' not in a for b in BODY if ok(a, b)]
for s in 'LR':
    pairs += [(f'Tyre_Front_{s}', n) for n in (f'Fender_{s}', 'Bumper', 'Splitter', f'Door_{s}', f'Liner_{s}', f'Front_Liner_{s}', f'Front_Liner_Wall_{s}')]
    pairs += [(f'Front_Liner{w}_{s}', f'{k}_Front{s}') for w in ('', '_Wall') for k in ('Wheel', 'Disc', 'Caliper')]
    pairs += [(f'Tyre_Rear_{s}', n) for n in (f'Quarter_{s}', f'Arch_Liner_{s}', f'Arch_Wall_{s}', f'Corner_Vent_{s}', f'Bumper_{s}', 'Undertray', 'Diffuser_Surround')]
G = check.interference(R, pairs)
low = {n: round(min(v.z for v in check.Geo([n]).v[n]) * 1000, 3) for n in NEW if 'Tyre' in n}
R.data['tyre_bottom_mm'] = low
R.need(all(abs(z) < 1.5 for z in low.values()), f'tyre contact {low}')
R.data['width_with_mirrors_mm'] = round(2000 * max(abs(v.y) for v in check.Geo(['Mirror_Head_L']).v['Mirror_Head_L']), 1)
check.qa(R, [n for n in NEW if 'Waist' not in n])
check.symmetry(R, BADGE_ + [f'{k}_L' for k in ONE])
R.finish('00P mirrors, wipers, trim, tyres')
