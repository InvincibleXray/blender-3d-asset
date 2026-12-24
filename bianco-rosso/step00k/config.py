"""Step 00K | rear quarter panels, rear wheel arches, shoulder.

mm; station s from the nose, +y right, z up. Left built, right mirrored.
The panel is a loft of smooth sections that run from its outer outline (sill, intake, door shut, quarter window,
buttress, tail) to the rear wheel arch.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00j/scenes/bianco-rosso_00j.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00k.blend'
STAGE = '00K'

PANEL_T = 3.0
DOOR_GAP, TRIM_GAP, SAIL_GAP, SEAL_GAP = 3.8, 2.5, 1.8, 4.2
# Wheel arch (axle from step 0F); angles in degrees, 0 = rearward, 90 = up
AXLE_S, AXLE_Z = 3660.0, 345.5
ARCH_R = 378.0
ARCH_BAND = 20.0                     # flat flange around the arch; its outer edge is the crisp flare line
ARCH_Y, ARCH_Y_DROP = 966.0, 5.0
ARCH_REAR = 24.0                     # the arch narrows behind the wheel centre, so the plan taper has no kink     # |y| at the arch top; a little less toward front and rear
ARCH_RETURN = 34.0                   # rolled-in lip depth
# Lower edge and sill
SILL_Z = 143.0
SILL_TUCK, SILL_TUCK_Z = 24.0, 160.0
# Where each outline corner is drawn to on the arch (degrees)
ARCH_AT = dict(start=211.0, knee=205.0, tip=186.0, top_rear=173.0, top_front=165.0, door_top=137.0,
               window=121.0, tail=56.0, tail_out=48.0, end=38.0)
# Tail outline: buttress tail -> outer corner above the lamp -> lamp's front corner (s, |y|, z); from there the bumper shut runs to the arch
TAIL = [(4236.0, 866.0, 842.0), (4170.0, 891.0, 768.0), (4092.0, 914.0, 697.0)]
CORNER_R = 100.0                      # rounding of the corner above the lamp
# Section direction (outward, down) where the panel leaves the buttress, at the front and at the tail
SHOULDER_FRONT, SHOULDER_TAIL = (.74, -.67), (.95, -.30)
FLARE = (10.0, .30)                  # outward run of the sections where they meet the arch flange (mm, share of the width gained)
TAIL_FULL = 2.1                      # fullness of the side wall ahead of the lamp
TAIL_TURN = (3300.0, 4230.0)
# Interior smoothing: outline corners fade out over this fraction of each section
SMOOTH_W, SMOOTH_DEPTH = 190.0, .38
FIT = (5e-6, 2e-3)                   # fair surface: softness of boundary points, of edge slopes
EDGE_SOFT = 1.5e-3                   # the edge beside the lamp follows the fair surface instead of bending it
FILLER = (2584.0, 2637.0, 7.0)        # black trim piece at the B-pillar base: stations, depth
LINER_R, LINER_Y = 385.0, (938.0, 600.0)
WALL_R, WALL_FLOOR = (391.0, 290.0, 200.0, 118.0), 150.0   # inner wall of the wheel house: radii (outer is cut at this height)
ARCH_SLOPE = (34.0, 5.0)               # above the arch the panel starts almost upright: mm away from the flange, mm of fall-in
DOOR_FLOW = (420.0, .06, 30.0)         # the door's shoulder roll flows rearward: fade length, rise per mm, softening radius of its profile
# Shoulder line: crisp ridge from the window tip back to the corner above the lamp (s, z), slope change, radius mm
RIDGE = [(3000.0, 940.0), (3300.0, 898.0), (3700.0, 866.0), (4050.0, 846.0), (4236.0, 838.0)]
RIDGE_K, RIDGE_R, RIDGE_L, RIDGE_FADE, RIDGE_OUT = .26, 12.0, 140.0, (2996.0, 3350.0), (4300.0, 4600.0)
EDGE_TURN = 17.0                      # turned-in edge where the lamp and the bumper meet the panel

SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
TOP_RES = (1400, 760)
