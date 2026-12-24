"""Step 00M | rear fascia: bumper corners, black lamp band, grille frame with mesh, plate recess, exhaust bezels.

mm; station s from the nose, +y right, z up. Heights and half widths are measured on the user sheet's rear view
(z = 180 + (735 - row) * 1.583 and |y| = 1.427 * column offset on the 4.84x crop); stations come from the press side photo.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00l/scenes/bianco-rosso_00l.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00m.blend'
STAGE = '00M'

PANEL_T = 3.0
# Rear plan curve: superellipse from the arch to the centre line; stations by height (z, s)
PLAN_N, PLAN_HALF = 2.15, 968.0
PLAN_FRONT = [(380, 4050), (473, 4030), (590, 3960), (697, 3915), (900, 3900)]
BODY_REAR = [(380, 4290), (473, 4360), (590, 4440), (697, 4466), (900, 4440)]
BLACK_REAR = [(440, 4506), (476, 4492), (580, 4490), (700, 4478), (790, 4452), (900, 4400)]
# Bumper corner surface: viewing direction it is shaped along (degrees from sideways), softness at edges / lower edge / quarter
FACE_AXIS, FACE_FIT, FLOW_COLS = 32.0, (1e-5, 1e-2, 1e-5), (2, 4)
# Bumper corner outline (|y|, z)
ARCH_A0, ARCH_A1 = 5.4, 37.55               # rear arch angles covered by the bumper
SEAM_GAP = 3.2
LAMP_EDGE = [(531.0, 651.0)]                # inner end of the lamp's lower edge
INNER_LOW = (703.0, 473.0)
CHAMFER = (13.0, 17.0)                      # ledge under the lamps: set-in, height
TURN = 18.0
# Lamp band (black, under the trailing edge)
BAND_RECESS, BAND_GAP = 13.0, 7.0
BAND_END = 27.0                             # the band stops inside the quarter's turned edge
BAND_CENTRE_Z, BAND_CENTRE_Y = 790.0, 318.0
# Grille frame outline (|y|, z) from the top centre to the bottom centre
FRAME = [(0., 785.), (314., 785.), (526., 645.), (694., 478.), (0., 478.)]
FRAME_W, WELL = 24.0, 58.0
MESH_PITCH, MESH_DEPTH, MESH_THICK = 27.0, 34.0, 8.0
PLATE = (212.0, 560.0, 704.0)               # half width, z low, z high
EXHAUST = (367.0, 580.0, 106.0, 60.0)       # |y|, z, half width, half height of the hexagonal opening

SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
