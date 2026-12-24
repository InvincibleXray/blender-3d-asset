"""Pictures for the live instrument panel (python screens2.py): base, digits, gears."""
try: from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError: pass                                                    # inside Blender only the sizes are needed
from math import cos, sin, radians
from pathlib import Path
A = Path(__file__).parent / 'assets'; F = lambda s: ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', s); RED, W, G, D = (255, 30, 24), (240, 244, 250), (125, 135, 150), (38, 43, 52)
W0, H0 = 2160, 800; C, R, A0, SPAN = (1080, 425), 335, 215., 250.           # dial centre, radius, angle at 0 and sweep (degrees, clockwise)
if __name__ == '__main__':
    im = Image.new('RGB', (W0, H0), (3, 4, 6)); d = ImageDraw.Draw(im); pt = lambda a, r: (C[0] + r * cos(radians(a)), C[1] - r * sin(radians(a)))
    d.ellipse([C[0] - R - 26, C[1] - R - 26, C[0] + R + 26, C[1] + R + 26], outline=(52, 58, 70), width=5); d.ellipse([C[0] - 172, C[1] - 172, C[0] + 172, C[1] + 172], outline=(48, 54, 64), width=4)
    for i in range(91):
        a = A0 - SPAN * i / 90; big = i % 10 == 0; mid = i % 5 == 0; k = RED if i >= 80 else W if mid else G; d.line([pt(a, R - (46 if big else 30 if mid else 18)), pt(a, R)], k, 10 if big else 5 if mid else 3)
        if big: d.text(pt(a, R - 84), str(i // 10), k, F(64), anchor='mm')
    e0 = -(A0 - SPAN * 80 / 90); d.arc([C[0] - R - 16, C[1] - R - 16, C[0] + R + 16, C[1] + R + 16], e0, e0 + SPAN / 9, RED, 14); d.text((C[0], C[1] + 215), 'x1000', G, F(36), anchor='mm'); d.text((C[0], C[1] + 262), 'V10', RED, F(44), anchor='mm')
    for q in (-1, 1):                                                         # side fields with slanted frames
        x = C[0] + q * 720; d.line([(C[0] + q * 430, 118), (x + q * 290, 118), (x + q * 330, 158)], (60, 66, 78), 5); d.line([(C[0] + q * 430, 720), (x + q * 290, 720), (x + q * 330, 680)], (60, 66, 78), 5); d.line([(C[0] + q * 430, 118), (C[0] + q * 520, 118)], RED, 7); d.line([(C[0] + q * 430, 720), (C[0] + q * 520, 720)], RED, 7)
    x = C[0] - 720; d.text((x, 185), 'SPEED', G, F(48), anchor='mm'); d.text((x, 545), 'km/h', G, F(52), anchor='mm'); d.text((x, 640), 'PISTA', RED, F(56), anchor='mm')
    x = C[0] + 720
    for i, (n, v, f) in enumerate((('OIL', '104°', .62), ('WATER', '91°', .55), ('BATTERY', '14.2', .74), ('FUEL', '68 l', .81))):
        y = 200 + i * 128; d.text((x - 260, y), n, G, F(40), anchor='lm'); d.text((x + 270, y), v, W, F(54), anchor='rm'); d.rounded_rectangle([x - 260, y + 38, x + 270, y + 50], 6, fill=D); d.rounded_rectangle([x - 260, y + 38, x - 260 + int(530 * f), y + 50], 6, fill=W if i else RED)
    Image.blend(im, im.filter(ImageFilter.GaussianBlur(12)), .25).save(A / 'panel.png')
    for name, chars, w, s in (('digits', '0123456789 ', 160, 250), ('gears', 'N1234567', 260, 330)):
        im = Image.new('RGB', (w * len(chars), int(s * 1.05)), (3, 4, 6)); d = ImageDraw.Draw(im); [d.text((w * (i + .5), s * .53), c, W, F(s), anchor='mm') for i, c in enumerate(chars)]; im.save(A / f'{name}.png')
