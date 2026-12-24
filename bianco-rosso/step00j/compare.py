"""Build the two 00J review sheets."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
press = load(car / 'step00a/reference/press.jpg', (75, 326, 1535, 884))
main = [('SIDE PROFILE', load(out / 'profile.png').crop((15, 17, 1665, 647)), press, 'HURAC\u00c1N EVO  /  PRESS'),
        ('SILL AND INTAKE 3/4', load(out / '00j.png'), load(ref, (1150, 530, 1530, 710)), 'USER SHEET  /  REAR 3/4')]
crops = [('SIDE INTAKE AND RED ACCENT', load(out / 'detail.png'), load(ref, (662, 810, 872, 975)), 'USER SHEET  /  SIDE DETAIL'),
         ('FRONT 3/4', load(out / 'front34.png'), load(ref, (752, 532, 1128, 708)), 'USER SHEET  /  FRONT 3/4'),
         ('LOWER SIDE LINE', load(out / 'profile.png').crop((500, 330, 1300, 490)), load(ref, (740, 355, 1010, 410)), 'USER SHEET  /  LEFT SIDE CROP')]
scope = 'Black wedge, folded red accent with knee and tip, body-colour sill rail, recessed duct.'
sheet(out / 'l00j_vs_ref.png', '00J  /  SILLS AND INTAKES', 760, 380, main, scope)
sheet(out / 'l00j_crops_vs_ref.png', '00J  /  SILLS AND INTAKES', 625, 400, crops, scope)
print('sheets written')
