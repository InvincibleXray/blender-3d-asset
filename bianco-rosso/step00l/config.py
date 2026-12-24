"""Step 00L | engine deck: body-colour deck with ducktail trailing edge, black cover frame, louvres, engine glass, red side strips.

mm; station s from the nose, +y right, z up.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00k/scenes/bianco-rosso_00k.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00l.blend'
STAGE = '00L'

PANEL_T = 3.0
DECK_GAP = 1.3                       # deck to sail (inner edge)
# Body-colour deck: front edge = rear edge of the engine cover (centre station, chamfer corners as fractions of half width)
DECK_FRONT, DECK_FRONT_SIDE, DECK_CHAMFER = 4118.0, 3890.0, (.68, 1.0)
BAND_S = 4244.0                      # where the deck runs out past the sail tails into the full-width trailing edge
TAIL_CENTRE, TAIL_TIP = (4394.0, 927.0), (4235.0, 832.0)   # trailing edge: centre (s, z), outer tip above the lamp
TAIL_HALF = 846.0
TIP_GAP = 4.5                        # even joint between the trailing edge and the quarter's corner
TAIL_POW = (2.4, 3.0)                # plan sweep and height roll-off toward the tips
TAIL_KICK = .09                      # ducktail: upward slope at the trailing edge
LIP_DROP, LIP_UNDER = 38.0, 44.0     # thickness of the trailing edge and its return underneath
# Engine cover
COVER_FRONT_GAP, COVER_SIDE_GAP = 5.0, 9.0
COVER_CORNER = (474.0, 3007.0)       # front corner chamfer (|y| on the front edge, s on the side edge)
COVER_CLEAR = 5.0                    # cover to deck front edge
FRAME_W, FRAME_RECESS = 46.0, 5.0
WELL_DEPTH = 122.0
GLASS_DEPTH = 108.0
LOUVRES = [3145.0, 3322.0, 3499.0, 3676.0, 3853.0, 4026.0]  # trailing-edge stations
LOUVRE_CHORD = 190.0
LOUVRE_HIGH, LOUVRE_LOW, LOUVRE_LIP = 11.0, 74.0, 14.0      # depth below the deck surface at rear / front, turned-down lip
# chevron steps: (fraction of half width, station offset, height offset)
CHEVRON = [(0., 26., 4.), (.46, 2., 2.), (.52, 24., 3.), (1., -10., 0.)]
STRIP_S, STRIP_W, STRIP_PROUD = (3010.0, 3858.0), 13.0, 2.0

SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
TOP_RES = (1400, 760)
