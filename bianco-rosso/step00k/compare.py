"""Build the two 00K review sheets."""
import sys
from pathlib import Path
from PIL import ImageOps
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
press = load(car / 'step00a/reference/press.jpg', (75, 326, 1535, 884))
rear = ImageOps.mirror(load(ref, (1150, 530, 1530, 710)))
main = [('SIDE PROFILE', load(out / 'profile.png').crop((15, 17, 1665, 647)), press, 'HURAC\u00c1N EVO  /  PRESS'),
        ('REAR QUARTER 3/4', load(out / '00k.png'), rear, 'USER SHEET  /  REAR 3/4 (MIRRORED)')]
crops = [('QUARTER, ARCH AND INTAKE', load(out / 'detail.png'), load(car / 'step00a/reference/press.jpg', (950, 400, 1535, 820)), 'HURAC\u00c1N EVO  /  PRESS CROP'),
         ('FRONT 3/4', load(out / 'front34.png'), load(ref, (752, 532, 1128, 708)), 'USER SHEET  /  FRONT 3/4'),
         ('TOP VIEW', load(out / 'top.png'), load(ref, (15, 505, 365, 720)), 'USER SHEET  /  TOP')]
scope = 'Rear quarter panels, arches with rolled lip, shoulder, liners. Rear end is still open.'
sheet(out / 'l00k_vs_ref.png', '00K  /  REAR QUARTERS', 760, 380, main, scope)
sheet(out / 'l00k_crops_vs_ref.png', '00K  /  REAR QUARTERS', 625, 400, crops, scope)
print('sheets written')
