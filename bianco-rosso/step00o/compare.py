"""Build the two 00O review sheets."""
import sys
from pathlib import Path
from PIL import ImageOps
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
main = [('REAR 3/4', load(out / '00o.png'), ImageOps.mirror(load(ref, (1150, 530, 1530, 710))), 'USER SHEET  /  REAR 3/4 (MIRRORED)'),
        ('REAR VIEW', load(out / 'rear.png'), load(ref, (358, 272, 660, 445)), 'USER SHEET  /  REAR')]
crops = [('LAMP', load(root.parent / 'step00n/renders/detail.png'), load(ref, (230, 809, 438, 970)), 'USER SHEET  /  TAIL-LIGHT DETAIL'),
         ('DIFFUSER AND EXHAUST', load(out / 'detail.png'), ImageOps.mirror(load(ref, (1150, 600, 1370, 710))), 'USER SHEET  /  REAR 3/4 CROP (MIRRORED)'),
         ('SIDE PROFILE, TAIL', load(out / 'profile.png').crop((1130, 130, 1680, 560)), load(car / 'step00a/reference/press.jpg', (1150, 450, 1535, 800)), 'HURAC\u00c1N EVO  /  PRESS CROP')]
scope = 'Complete rear: engine deck, fascia, tail lights, diffuser, exhaust, undertray. Badge lettering left out on purpose.'
sheet(out / 'l00o_vs_ref.png', '00O  /  COMPLETE REAR', 760, 380, main, scope)
sheet(out / 'l00o_crops_vs_ref.png', '00O  /  COMPLETE REAR', 625, 400, crops, scope)
print('sheets written')
