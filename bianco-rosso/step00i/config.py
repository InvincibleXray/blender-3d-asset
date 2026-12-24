"""Step 00I | doors (outer skins), shut lines, flush door releases.

mm; station s from the nose, +y right, z up. The left door is built; the right is its exact mirror.
Door outline from the 0A guide '28 Door sweep'; flank section flush with the 0B fender's door edge.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00h/scenes/bianco-rosso_00h.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00i.blend'
STAGE = '00I'

PANEL_T = 3.0
SHUT = 3.8                       # door shut gap to the fender (same as bonnet / fender gaps)
TOP_RISE, TOP_OUT = 6.0, 9.0     # door top edge above / outboard of the glass bottom edge
TOP_OUT_TIP = 7.0                # ...eased in at the tongue tip
TOP_DROP_Q = 15.0                # ...and below the quarter-glass seal behind the B-pillar
QUARTER_START = (2470.0, 2585.0)
# Door outline (s, z), traced from the press photo: bottom line, then the rear shut line rising from the
# side intake's front corner up and back to a tight top-rear corner below the quarter window.
BOTTOM = [(1478.0, 220.0), (2400.0, 245.0), (2700.0, 250.0)]
REAR = [(2700.0, 250.0), (2738.0, 370.0), (2785.0, 490.0), (2832.0, 610.0), (2866.0, 700.0)]
TOP_CORNER = (2884.0, 742.0)
TOP_HOLD = 2572.0                # door top stays on the glass line to here (under the B-pillar), then falls to the corner
FRONT_TIP = 1350.0               # tongue tip at the A-pillar base
# Character line (0A guide 27) carries the crest of the flank section
CHAR = [(1355.0, 602.0), (2074.0, 670.0), (2747.0, 759.0), (3196.0, 877.0)]
# Flank section at the door's front (from the fender's door edge): (z, |y|)
FRONT_SECTION = [(154, 902), (218, 911), (286, 919), (393, 929), (485, 932), (586, 923), (684, 898)]
CREST_Z = 485.0
WIDEN = 7.0                      # flank grows outward toward the rear haunch
# Lower-door scoop: a crisp feature line rising toward the intake, surface set in below it
CREASE = [(1560.0, 340.0), (2200.0, 368.0), (2745.0, 398.0), (3150.0, 410.0)]
CREASE_DEPTH, CREASE_SOFT = 34.0, 13.0
CREASE_EASE, CREASE_EASE_AT = .55, (2620.0, 2740.0)   # set-in eased over the last stretch before the rear shut
CREASE_START = (1540.0, 2700.0)
# Flush door handle (press photo): rounded outline on the door's upper rear
HANDLE = dict(centre=(2695.0, 690.0), length=230.0, height=15.0, radius=7.0, tube=.9, proud=1.8)

SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
TOP_RES = (1400, 760)
