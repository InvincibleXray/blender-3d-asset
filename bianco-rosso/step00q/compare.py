"""Build the two 00Q review sheets."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
main = [('FRONT 3/4', load(out / '00q.png'), load(ref, (740, 530, 1150, 700)), 'USER SHEET  /  FRONT 3/4'),
        ('CABIN THROUGH THE GLASS', load(out / 'cabin.png'), load(car / 'step00b/reference/ev18.jpg', (440, 330, 1000, 645)), 'HURAC\u00c1N EVO  /  PRESS CROP')]
crops = [('ENGINE COVER', load(out / 'engine.png'), load(ref, (1096, 809, 1336, 970)), 'USER SHEET  /  ENGINE COVER'),
         ('CABIN, ROOF HIDDEN', load(out / 'open_cabin.png'), load(car / 'step00b/reference/ev16.jpg', (600, 390, 1010, 570)), 'HURAC\u00c1N EVO  /  PRESS CROP'),
         ('ENGINE, COVER HIDDEN', load(out / 'open_engine.png'), load(car / 'step00b/reference/ev13.jpg', (1040, 380, 1300, 700)), 'HURAC\u00c1N EVO  /  PRESS CROP')]
scope = 'Simple cabin and engine bay for exterior viewing distances. No lettering or screen artwork.'
sheet(out / 'l00q_vs_ref.png', '00Q  /  CABIN AND ENGINE BAY', 760, 420, main, scope)
sheet(out / 'l00q_crops_vs_ref.png', '00Q  /  CABIN AND ENGINE BAY', 625, 400, crops, scope)
print('sheets written')
