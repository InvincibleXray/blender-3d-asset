"""Build the two 00M review sheets."""
import sys
from pathlib import Path
from PIL import ImageOps
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.sheets import load, sheet
out, car = root / 'renders', root.parent
ref = car / 'reference/sheet.png'
rear34 = ImageOps.mirror(load(ref, (1150, 530, 1530, 710)))
main = [('REAR 3/4', load(out / '00m.png'), rear34, 'USER SHEET  /  REAR 3/4 (MIRRORED)'),
        ('REAR VIEW', load(out / 'rear.png'), load(ref, (358, 272, 660, 445)), 'USER SHEET  /  REAR')]
crops = [('LAMP BAND AND GRILLE', load(out / 'detail.png'), load(ref, (230, 809, 438, 970)), 'USER SHEET  /  TAIL-LIGHT DETAIL'),
         ('SIDE PROFILE, TAIL', load(out / 'profile.png').crop((1130, 130, 1680, 560)), load(car / 'step00a/reference/press.jpg', (1150, 450, 1535, 800)), 'HURAC\u00c1N EVO  /  PRESS CROP'),
         ('LOWER REAR', load(out / 'rear.png').crop((420, 380, 1180, 800)), load(ref, (362, 330, 656, 445)), 'USER SHEET  /  REAR CROP')]
scope = 'Bumper corners, black lamp band, grille frame with mesh, blank plate recess, exhaust bezels. Lamps (0N) and diffuser (0O) follow.'
sheet(out / 'l00m_vs_ref.png', '00M  /  REAR FASCIA', 760, 380, main, scope)
sheet(out / 'l00m_crops_vs_ref.png', '00M  /  REAR FASCIA', 625, 400, crops, scope)
print('sheets written')
