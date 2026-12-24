"""Build the two 00E review sheets: l00e_vs_ref.png and l00e_crops_vs_ref.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).resolve().parent
out = root / 'renders'
ref = root.parent / 'step00b/reference'
F = ImageFont.truetype('arialbd.ttf', 17)
S = ImageFont.truetype('arial.ttf', 15)

def load(p, box=None, size=None):
    im = Image.open(p).convert('RGB')
    if size:
        assert im.size == size, (p, im.size)
    return im.crop(box) if box else im

angle = load(out / 'angle.png', size=(804, 482))
front = load(out / 'front.png', size=(720, 424))
ev18 = load(ref / 'ev18.jpg', (174, 362, 978, 844))
ev16 = load(ref / 'ev16.jpg', (448, 451, 1168, 875))
arch = (470, 150, 804, 482)  # same window on the fitted CAM_angle render and the press crop
rows_main = [('THREE-QUARTER', angle, ev18, 'HURACÁN EVO  /  PRESS'),
             ('FRONT', front, ev16, 'HURACÁN EVO  /  PRESS')]
detail = load(out / 'detail.png', size=(1440, 810))
side = load(out / 'side.png', size=(1050, 800))
rows_crop = [('HUB, SPOKES AND LUGS', side, load(root / 'reference/sheet_wheel.png'), 'USER SHEET  /  WHEEL & BRAKE'),
             ('CALIPER AND ROTOR DEPTH', detail.crop((330, 60, 1130, 760)), load(root / 'reference/ev18_wheel.png'), 'HURACÁN EVO  /  PRESS'),
             ('LIP, TYRE AND ARCH', angle.crop(arch), ev18.crop(arch), 'HURACÁN EVO  /  PRESS')]

def sheet(name, width, height, rows, scope):
    board = Image.new('RGB', (width * 2 + 3, (height + 48) * len(rows) + 54), '#141920')
    d = ImageDraw.Draw(board)
    y = 0
    for section, mine, theirs, label in rows:
        for j, pic in enumerate((mine, theirs)):
            x = j * (width + 3)
            d.rectangle((x + 18, y + 16, x + 20, y + 32), fill='#EE4A3E')
            d.text((x + 33, y + 24), '00E  /  FRONT WHEELS' if not j else label, font=F, fill='white', anchor='lm')
            d.text((x + width - 20, y + 25), section, font=S, fill='#C7D0DD', anchor='rm')
            k = min(width / pic.width, height / pic.height)
            im = pic.resize((round(pic.width * k), round(pic.height * k)), Image.Resampling.LANCZOS)
            board.paste(im, (x + (width - im.width) // 2, y + 48 + (height - im.height) // 2))
        y += height + 48
    d.text((18, y + 25), 'Scope  /  ' + scope, fill='#E9EEF2', anchor='lm', font=S)
    d.text((width * 2 - 18, y + 25), 'References  /  user sheet  +  Lamborghini via Zero2Turbo', fill='#C7D0DD', anchor='rm', font=S)
    board.save(out / f'l00e_{name}.png')

scope = 'Split 10-spoke alloys, drilled carbon-ceramic discs, red six-piston calipers.'
sheet('vs_ref', 700, 420, rows_main, scope)
sheet('crops_vs_ref', 625, 470, rows_crop, scope)
print('sheets written')
