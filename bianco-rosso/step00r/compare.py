"""Build the 00R review sheets: against the reference, and before (00P/00Q) / after."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'; q = car / 'step00q/renders'; p = car / 'step00p/renders'
main = [('FRONT 3/4', load(out / '00r.png'), load(ref, (740, 530, 1150, 700)), 'USER SHEET  /  FRONT 3/4'),
        ('CABIN AND ROOF', load(out / 'cabin.png'), load(car / 'step00b/reference/ev18.jpg', (440, 330, 1000, 645)), 'HURAC\u00c1N EVO  /  PRESS CROP')]
pairs = [('FENDER, MIRROR, CORNER', load(out / 'detail.png'), load(p / 'detail.png'), 'BEFORE'),
         ('BUMPER SIDE AND WHEEL', load(out / 'tyre.png'), load(p / 'tyre.png'), 'BEFORE'),
         ('ROOF LINE', load(out / 'roof.png'), load(q / 'cabin_side.png'), 'BEFORE')]
scope = 'Corrected surfaces: front fenders, bumper sides, roof, rear shoulders, deck, A-pillar corner, mirror shells. Final paint comes later.'
sheet(out / 'l00r_vs_ref.png', '00R  /  SURFACE CORRECTIONS', 760, 420, main, scope)
sheet(out / 'l00r_before_after.png', '00R  /  SURFACE CORRECTIONS', 760, 430, pairs, scope)
print('sheets written')
