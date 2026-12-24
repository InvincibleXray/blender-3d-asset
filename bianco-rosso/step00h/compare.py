"""Build the two 00H review sheets."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
press = load(car / 'step00a/reference/press.jpg', (75, 326, 1535, 884))
main = [('SIDE PROFILE', load(out / 'profile.png').crop((15, 17, 1665, 647)), press, 'HURAC\u00c1N EVO  /  PRESS'),
        ('REAR 3/4', load(out / '00h.png'), load(ref, (1150, 530, 1530, 710)), 'USER SHEET  /  REAR 3/4')]
crops = [('FRONT 3/4 GLASSHOUSE', load(out / 'front34.png'), load(ref, (752, 532, 1128, 708)), 'USER SHEET  /  FRONT 3/4'),
         ('SAIL AND QUARTER GLASS', load(out / 'detail.png'), load(ref, (1150, 530, 1530, 640)), 'USER SHEET  /  REAR 3/4 CROP'),
         ('PLAN: ROOF AND SAILS', load(out / 'top.png'), load(ref, (18, 512, 362, 718)), 'USER SHEET  /  TOP VIEW')]
scope = 'Roof skin, door and quarter glass, B-pillar trim, window seals, rear pillars (sails). Doors, deck and rear body come later.'
sheet(out / 'l00h_vs_ref.png', '00H  /  ROOF AND GLASSHOUSE', 760, 380, main, scope)
sheet(out / 'l00h_crops_vs_ref.png', '00H  /  ROOF AND GLASSHOUSE', 625, 400, crops, scope)
print('sheets written')
