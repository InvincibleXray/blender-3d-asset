"""Build the two 00P review sheets."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
main = [('FRONT 3/4', load(out / '00p.png'), load(ref, (740, 530, 1150, 700)), 'USER SHEET  /  FRONT 3/4'),
        ('SIDE', load(out / 'profile.png'), load(ref, (672, 290, 1100, 420)), 'USER SHEET  /  LEFT SIDE')]
crops = [('MIRROR', load(out / 'detail.png'), load(car / 'step00b/reference/ev18.jpg', (760, 400, 1120, 600)), 'HURAC\u00c1N EVO  /  PRESS CROP'),
         ('WHEEL AND TYRE', load(out / 'tyre.png'), load(ref, (445, 809, 656, 970)), 'USER SHEET  /  WHEEL DETAIL'),
         ('WIPERS AND NOSE', load(out / 'front.png').crop((380, 330, 1220, 780)), load(car / 'step00b/reference/ev16.jpg', (500, 400, 1120, 840)), 'HURAC\u00c1N EVO  /  PRESS CROP')]
scope = 'Mirrors, wipers, window trim, nose shield, tyres. Badge artwork left plain on purpose.'
sheet(out / 'l00p_vs_ref.png', '00P  /  EXTERIOR HARDWARE', 760, 380, main, scope)
sheet(out / 'l00p_crops_vs_ref.png', '00P  /  EXTERIOR HARDWARE', 625, 400, crops, scope)
print('sheets written')
