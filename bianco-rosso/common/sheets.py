"""Comparison sheets (system python, PIL)."""
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('arialbd.ttf', 17)
S = ImageFont.truetype('arial.ttf', 15)
def load(p, box=None):
    im = Image.open(p).convert('RGB')
    return im.crop(box) if box else im
def sheet(path, title, width, height, rows, scope):
    board = Image.new('RGB', (width * 2 + 3, (height + 48) * len(rows) + 54), '#141920')
    d = ImageDraw.Draw(board)
    y = 0
    for section, mine, theirs, label in rows:
        for j, pic in enumerate((mine, theirs)):
            x = j * (width + 3)
            d.rectangle((x + 18, y + 16, x + 20, y + 32), fill='#EE4A3E')
            d.text((x + 33, y + 24), title if not j else label, font=F, fill='white', anchor='lm')
            d.text((x + width - 20, y + 25), section, font=S, fill='#C7D0DD', anchor='rm')
            k = min(width / pic.width, height / pic.height)
            im = pic.resize((round(pic.width * k), round(pic.height * k)), Image.Resampling.LANCZOS)
            board.paste(im, (x + (width - im.width) // 2, y + 48 + (height - im.height) // 2))
        y += height + 48
    d.text((18, y + 25), 'Scope  /  ' + scope, fill='#E9EEF2', anchor='lm', font=S)
    d.text((width * 2 - 18, y + 25), 'References  /  user sheet  +  Lamborghini via Zero2Turbo', fill='#C7D0DD', anchor='rm', font=S)
    board.save(path)
