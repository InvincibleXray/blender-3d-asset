"""Build the two 00I review sheets."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
press = load(car / 'step00a/reference/press.jpg', (75, 326, 1535, 884))
main = [('SIDE PROFILE', load(out / 'profile.png').crop((15, 17, 1665, 647)), press, 'HURAC\u00c1N EVO  /  PRESS'),
        ('FRONT 3/4', load(out / '00i.png'), load(ref, (752, 532, 1128, 708)), 'USER SHEET  /  FRONT 3/4')]
crops = [('DOOR SHUT AND TONGUE', load(out / 'detail.png'), load(ref, (680, 290, 900, 420)), 'USER SHEET  /  LEFT SIDE CROP'),
         ('FLUSH HANDLE AND SCOOP', load(out / 'release.png'), load(ref, (662, 810, 872, 975)), 'USER SHEET  /  SIDE DETAIL'),
         ('REAR 3/4', load(out / 'rear34.png'), load(ref, (1150, 530, 1530, 710)), 'USER SHEET  /  REAR 3/4')]
scope = 'Door outer skins flush with the fenders, 3.8 mm shut lines, crisp lower scoop line toward the intake, flush door handles.'
sheet(out / 'l00i_vs_ref.png', '00I  /  DOORS', 760, 380, main, scope)
sheet(out / 'l00i_crops_vs_ref.png', '00I  /  DOORS', 625, 400, crops, scope)
print('sheets written')
