"""Build the two 00F review sheets: l00f_vs_ref.png and l00f_crops_vs_ref.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).resolve().parent
out = root / 'renders'
car = root.parent
F = ImageFont.truetype('arialbd.ttf', 17)
S = ImageFont.truetype('arial.ttf', 15)

def load(p, box=None, size=None):
    im = Image.open(p).convert('RGB')
    if size:
        assert im.size == size, (p, im.size)
    return im.crop(box) if box else im

sheet_png = car / 'reference/sheet.png'
profile = load(out / 'profile.png', size=(1680, 670))
rows_main = [
    # Same windows as the approved 0A profile proof (orthographic render vs press photograph).
    ('SIDE PROFILE', profile.crop((15, 17, 1665, 647)), load(car / 'step00a/reference/press.jpg', (75, 326, 1535, 884)), 'HURACÁN EVO  /  PRESS'),
    ('FOUR-WHEEL STANCE', load(out / '00f.png', size=(1600, 960)), load(sheet_png, (752, 532, 1128, 708)), 'USER SHEET  /  FRONT 3/4'),
]
rows_crop = [
    ('REAR HUB AND SPOKES', load(out / 'side.png', size=(1050, 800)), load(sheet_png, (982, 338, 1062, 414)), 'USER SHEET  /  REAR WHEEL'),
    ('CALIPER POSITIONS', profile.crop((50, 200, 1500, 640)), load(root / 'reference/sheet_left_side.png'), 'USER SHEET  /  LEFT SIDE'),
    ('TRACK AND WHEELBASE', load(out / 'top.png', size=(1400, 760)), load(sheet_png, (18, 512, 362, 718)), 'USER SHEET  /  TOP VIEW'),
]

def sheet(name, width, height, rows, scope):
    board = Image.new('RGB', (width * 2 + 3, (height + 48) * len(rows) + 54), '#141920')
    d = ImageDraw.Draw(board)
    y = 0
    for section, mine, theirs, label in rows:
        for j, pic in enumerate((mine, theirs)):
            x = j * (width + 3)
            d.rectangle((x + 18, y + 16, x + 20, y + 32), fill='#EE4A3E')
            d.text((x + 33, y + 24), '00F  /  REAR AXLE' if not j else label, font=F, fill='white', anchor='lm')
            d.text((x + width - 20, y + 25), section, font=S, fill='#C7D0DD', anchor='rm')
            k = min(width / pic.width, height / pic.height)
            im = pic.resize((round(pic.width * k), round(pic.height * k)), Image.Resampling.LANCZOS)
            board.paste(im, (x + (width - im.width) // 2, y + 48 + (height - im.height) // 2))
        y += height + 48
    d.text((18, y + 25), 'Scope  /  ' + scope, fill='#E9EEF2', anchor='lm', font=S)
    d.text((width * 2 - 18, y + 25), 'References  /  user sheet  +  Lamborghini via Zero2Turbo', fill='#C7D0DD', anchor='rm', font=S)
    board.save(out / f'l00f_{name}.png')

scope = '305/30 R20 rear tyres, 11J split 10-spoke alloys, 356 x 32 drilled discs, red four-piston calipers.'
sheet('vs_ref', 760, 380, rows_main, scope)
sheet('crops_vs_ref', 625, 420, rows_crop, scope)
print('sheets written')
