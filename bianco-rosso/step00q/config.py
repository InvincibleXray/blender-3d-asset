"""Step 00Q | simple cabin and engine bay, seen through the glass and the louvres.

mm; station s from the nose, +y right, z up. Left-hand drive: the driver sits at y < 0.
Layout from ev16.jpg / ev18.jpg / ev13.jpg (press photos); sizes not visible there are modelling decisions.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00p/scenes/bianco-rosso_00p.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00q.blend'
STAGE = '00Q'
FLOOR_Z = 205.0
SEAT_Y = 372.0
# Seat front surface on its centre line: (s, z, half width, bolster height, thickness)
SEAT = [(1935, 318, 205, 8, 70), (1925, 366, 222, 22, 95), (1985, 388, 236, 48, 120), (2110, 366, 242, 66, 125), (2250, 336, 244, 74, 120), (2345, 326, 244, 78, 120),
        (2418, 362, 244, 88, 120), (2458, 450, 246, 100, 115), (2490, 560, 252, 104, 105), (2522, 680, 262, 92, 95), (2552, 800, 256, 66, 85), (2574, 880, 214, 40, 78),
        (2588, 936, 160, 20, 74), (2602, 990, 138, 14, 72), (2616, 1040, 130, 10, 64), (2628, 1070, 112, 4, 48)]
# Steering wheel: centre, radius, rim radius, rake from vertical (degrees)
WHEEL = dict(centre=(1772., -372., 748.), r=178., grip=15.5, rake=24.)
DASH_TOP = 786.0
CONSOLE = [(1470, 150, 735), (1560, 150, 722), (1640, 146, 655), (1730, 138, 575), (1830, 128, 512), (2000, 118, 478), (2250, 118, 480), (2480, 122, 500), (2610, 124, 540)]   # (s, half width, top z)
ENGINE_S = (3070., 3700.)
# Glass colour per face (the pane passes about its square) so the cabin reads through it
WINDSCREEN_TINT, SIDE_TINT, ENGINE_TINT = (.80, .84, .83), (.58, .62, .61), (.55, .56, .57)
STRIP_SOFT = (1.2, 4.0)                       # windscreen strip light: depth (m), power (W)
CABIN_LIGHT, ENGINE_LIGHT = 48.0, 30.0         # W, linked to the interior parts only
SAMPLES = 32
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
