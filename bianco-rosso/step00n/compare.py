"""Build the two 00N review sheets."""
import sys
from pathlib import Path
from PIL import ImageOps
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
main = [('REAR 3/4', load(out / '00n.png'), ImageOps.mirror(load(ref, (1150, 530, 1530, 710))), 'USER SHEET  /  REAR 3/4 (MIRRORED)'),
        ('REAR VIEW', load(out / 'rear.png'), load(ref, (358, 272, 660, 445)), 'USER SHEET  /  REAR')]
crops = [('TAIL LAMP', load(out / 'detail.png'), load(ref, (230, 809, 438, 970)), 'USER SHEET  /  TAIL-LIGHT DETAIL'),
         ('LAMP, REAR VIEW', load(out / 'rear.png').crop((300, 340, 800, 600)), load(ref, (384, 318, 480, 368)), 'USER SHEET  /  REAR CROP')]
scope = 'Red Y light guides, smoked red lenses, lamp honeycomb.'
sheet(out / 'l00n_vs_ref.png', '00N  /  TAIL LIGHTS', 760, 380, main, scope)
sheet(out / 'l00n_crops_vs_ref.png', '00N  /  TAIL LIGHTS', 625, 400, crops, scope)
print('sheets written')
