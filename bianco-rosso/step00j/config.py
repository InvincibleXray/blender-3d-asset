"""Step 00J | sills, side intakes, red sill accents.

mm; station s from the nose, +y right, z up. Left built, right mirrored.
Shapes traced from the user sheet's side view (2.633 mm per enlarged pixel, axles 1040 / 3660) and fitted to the 0I door:
a black wedge under the door, a red accent that starts as a point, knees below the intake, climbs straight to the
rear tip and wraps forward along the upper edge, and a body-colour sill rail below it.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00i/scenes/bianco-rosso_00i.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00j.blend'
STAGE = '00J'

SHUT = 3.8
PANEL_T = 3.0
# Intake opening (s, z): front-bottom, knee, rear tip, top-rear, front-top. The front edge follows the door's rear shut.
A_FB, A_KNEE, A_TIP, A_TR, A_FT = (2716.0, 236.0), (2810.0, 216.0), (3040.0, 308.0), (2850.0, 372.0), (2758.0, 396.0)
INTAKE_DEPTH, INTAKE_RIM = 115.0, 27.0   # duct depth; rim sits behind the accent's fold
# Red accent: inner edge (against the opening / wedge) and outer edge, matching corner by corner
ACC_IN = [(1500.0, 189.5), (2808.0, 211.0), (3048.0, 308.0), (2836.0, 383.0)]
ACC_OUT = [(1500.0, 183.5), (2818.0, 180.0), (3098.0, 305.0), (2836.0, 387.0)]   # both arms run to a fine point
ACCENT_PROUD = .9
ACCENT_T = 2.1
ACCENT_FOLD = (6.0, 13.0)        # the inner edge folds into the opening: width in side view, depth
# Black wedge between door and accent
WEDGE_INSET = (21.0, 5.0)        # wedge face behind the flank: at the accent, at the door
WEDGE_END = 2792.0
# Body-colour sill rail under the accent; ends square just behind the knee, where the 0K rear quarter takes over
RAIL_BOTTOM = [(1482.0, 143.0), (2400.0, 144.0), (3286.0, 150.0)]
RAIL_END = 2812.0
RAIL_GAP = 3.0
RAIL_TUCK = 24.0                 # lower half of the rail rolls under
# The flank swells toward the rear wheel (0K haunch)
FLARE, FLARE_AT = 46.0, (2860.0, 3290.0)
RED = (.68, .0, .0)              # sheet accent #D70000 in linear light

SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
