"""Build the two 00L review sheets."""
import sys
from pathlib import Path
from PIL import ImageOps
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
rear34 = ImageOps.mirror(load(ref, (1150, 530, 1530, 710)))
main = [('REAR 3/4', load(out / '00l.png'), rear34, 'USER SHEET  /  REAR 3/4 (MIRRORED)'),
        ('TOP', load(out / 'top.png'), load(ref, (15, 505, 365, 720)), 'USER SHEET  /  TOP')]
crops = [('ENGINE COVER', load(out / 'detail.png'), load(ref, (1096, 809, 1336, 970)), 'USER SHEET  /  ENGINE COVER DETAIL'),
         ('REAR, UPPER HALF', load(out / 'rear.png'), load(ref, (358, 272, 660, 445)), 'USER SHEET  /  REAR'),
         ('SIDE PROFILE', load(out / 'profile.png').crop((15, 17, 1665, 647)), load(car / 'step00a/reference/press.jpg', (75, 326, 1535, 884)), 'HURAC\u00c1N EVO  /  PRESS')]
scope = 'Deck with ducktail trailing edge, black cover frame, six chevron louvres, smoked glass, red side strips.'
sheet(out / 'l00l_vs_ref.png', '00L  /  ENGINE DECK', 760, 380, main, scope)
sheet(out / 'l00l_crops_vs_ref.png', '00L  /  ENGINE DECK', 625, 400, crops, scope)
print('sheets written')
