"""Draws the two cabin screens (python screens.py)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from math import cos, sin, radians
from pathlib import Path
A = Path(__file__).parent / 'assets'; F = lambda s, b=True: ImageFont.truetype('C:/Windows/Fonts/' + ('bahnschrift.ttf' if b else 'arial.ttf'), s)
RED, W, G = (255, 34, 30), (238, 242, 248), (120, 130, 145)
def glow(im): return Image.blend(im, Image.composite(im, im, None) if 0 else im.filter(ImageFilter.GaussianBlur(9)), .28)
w, h = 1700, 500; im = Image.new('RGB', (w, h), (5, 6, 9)); d = ImageDraw.Draw(im); c, r = (w // 2, h // 2 + 40), 225
for i in range(0, 91):                                                        # rev counter 0-9
    a = radians(180 + i * 2); big = i % 10 == 0; k = RED if i >= 80 else W if big else G
    d.line([(c[0] + (r - (34 if big else 16)) * cos(a), c[1] + (r - (34 if big else 16)) * sin(a)), (c[0] + r * cos(a), c[1] + r * sin(a))], k, 7 if big else 3)
    if big: d.text((c[0] + (r - 62) * cos(a), c[1] + (r - 62) * sin(a)), str(i // 10), k, F(34), anchor='mm')
d.arc([c[0] - r - 16, c[1] - r - 16, c[0] + r + 16, c[1] + r + 16], 180, 222, RED, 9)
d.text(c, 'N', W, F(120), anchor='mm'); d.text((c[0], c[1] + 92), '1 050 rpm', G, F(34), anchor='mm')
for x, t, v, u in ((250, 'SPEED', '0', 'km/h'), (w - 250, 'RANGE', '412', 'km')):
    d.text((x, 130), t, G, F(36), anchor='mm'); d.text((x, 235), v, W, F(130), anchor='mm'); d.text((x, 330), u, G, F(36), anchor='mm')
    d.line([(x - 150, 385), (x + 150, 385)], (50, 56, 66), 6); d.line([(x - 150, 385), (x + 20, 385)], RED, 6)
glow(im).save(A / 'cluster.png')
w, h = 900, 1240; im = Image.new('RGB', (w, h), (6, 7, 10)); d = ImageDraw.Draw(im)
d.text((50, 50), '21:08', W, F(64)); d.text((w - 50, 62), '22°C', G, F(48), anchor='ra'); d.line([(50, 145), (w - 50, 145)], (46, 50, 60), 3)
d.text((50, 180), 'DRIVE MODE', G, F(38))
for i, (n, on) in enumerate((('STREET', 0), ('SPORT', 1), ('TRACK', 0))):
    y = 250 + i * 118; d.rectangle([50, y, w - 50, y + 96], fill=(120, 12, 12) if on else (20, 23, 30)); d.rectangle([50, y, 60, y + 96], fill=RED if on else (60, 66, 78)); d.text((95, y + 48), n, W if on else G, F(50), anchor='lm')
d.text((50, 640), 'TYRES  bar', G, F(38)); x0 = w // 2
d.rounded_rectangle([x0 - 95, 700, x0 + 95, 1090], 70, outline=(90, 98, 112), width=5); d.rounded_rectangle([x0 - 70, 830, x0 + 70, 970], 30, outline=(60, 66, 78), width=4)
for sx in (-1, 1):
    for y, v in ((770, '2.3'), (1015, '2.5')): d.rounded_rectangle([x0 + sx * 118 - 16, y - 44, x0 + sx * 118 + 16, y + 44], 8, fill=W); d.text((x0 + sx * 250, y), v, W, F(66), anchor='mm')
for i, n in enumerate(('NAV', 'MEDIA', 'CAR')): d.text((170 + i * 280, 1170), n, RED if n == 'CAR' else G, F(46), anchor='mm')
glow(im).save(A / 'centre.png')
