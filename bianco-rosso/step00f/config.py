"""Step 00F | rear axle: 305/30 R20 tyres (0A guides), 11J alloys, carbon-ceramic discs, red calipers.

All lengths in mm unless noted. Same LOCAL wheel frame as 00E (Z = axle, +Z = outward face,
angles in the LEFT wheel's frame, 0 = rearward, 90 = up). The rear wheel reuses the approved 00E
face design; the 11J barrel is 30 mm wider per side and the spoke face is 30 mm deeper at the lip.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00e/scenes/bianco-rosso_00e.blend'
GUIDES = BASE.parent / 'step00a/scenes/bianco-rosso_00a.blend'
GUIDE_NAMES = ['Tyre_RearL', 'Tyre_RearR', 'Rim_RearL', 'Rim_RearR']
OUTPUT = BASE / 'scenes/bianco-rosso_00f.blend'
STAGE = '00F'
AXLE = 'Rear'

# Axle datum (factory sheet + approved 0A gauges)
AXLE_X = 1400.0           # wheelbase 2620 from the front axle at -1220
TRACK_HALF = 810.0        # 1620 rear track
CENTRE_Z = 345.5          # nominal 305/30 R20 radius
SEGS = 96
WIDEN = 30.0              # 11J vs 8.5J: extra half-width of the barrel (bead at +-139.5)

_FRONT_BARREL = [(238, -108), (244, -116), (256.5, -116), (258, -114.5), (258, -113), (253.5, -110.2),
                 (253.5, 110.2), (258, 113), (258, 114.5), (256.5, 116), (250, 116), (246, 113),
                 (240, 104), (234, 96), (234, 68), (238, 62), (238, -108)]
BARREL = [(r, z + (WIDEN if z > 0 else -WIDEN)) for r, z in _FRONT_BARREL]

MOUNT_Z = 40.0
HUB = [(28, 40), (100, 40), (102, 60), (96, 76), (72, 80.5), (40, 80.5), (36, 78.5), (34, 74), (34, 66), (28, 66), (28, 40)]
CAP_LIFT = 6.0
PCD = 112.0
LUGS = 5
LUG_RECESS_R = 12.5
LUG_FLOOR_Z = 56.0

SPOKE_PAIRS = 5
SPOKE_ROOT_SPLIT = 2.0
SPOKE_TIP_SPLIT = 7.5
SPOKE_ROOT_R, SPOKE_TIP_R = 64.0, 250.0
_FRONT_SPOKES = [(64, 79, 44, 32), (100, 81, 52, 28), (140, 86, 60, 25),
                 (190, 94, 70, 22), (228, 100, 77, 20), (250, 107, 82, 34)]
# Deeper concave: the face is pushed out by up to WIDEN towards the lip, unchanged at the hub.
SPOKE_TABLE = [(r, zf + WIDEN * (r - 64) / 186, zb + WIDEN * (r - 64) / 186, w) for r, zf, zb, w in _FRONT_SPOKES]
SPOKE_BACK = .8
SPOKE_RIDGE = 0.0
SPOKE_CHAMFER = 3.6
VALVE_ANGLE = 126.0
VALVE_Z = 88.0 + WIDEN

# Ventilated, drilled carbon-ceramic rotor 356 x 32 (factory)
ROTOR_R, ROTOR_IN = 178.0, 122.0
ROTOR_Z = -8.0
ROTOR_T = 32.0
PLATE_T = 10.0
VANES = 36
DRILL_R = 3.0
DRILL_RINGS = [(134, -2.5), (145, -0.8), (156, 0.8), (167, 2.5)]

# Four-piston caliper on the leading side of the rear disc, as in the user's sheet
CALIPER_ANGLE = 158.0     # 22 deg above the axle line, ahead of the axle
CALIPER_R = (120.0, 216.0)
CALIPER_HALF = 30.0
CALIPER_FILLET = 20.0
PAD_T = 12.0
CALIPER_Z = (ROTOR_Z - ROTOR_T / 2 - PAD_T - 1 - 26, ROTOR_Z + ROTOR_T / 2 + PAD_T + 1 + 26)
CALIPER_SHOULDER = (7.0, 5.0)
PISTON_BOSSES = [-14.0, 14.0]
PAD_R, PAD_HALF = (130.0, 176.0), 22.0
RUNNING_GAP = 0.5

CALIPER_RED = (0.843, 0.0, 0.0)
WHEEL_COLOR = (0.045, 0.048, 0.054)

SAMPLES = 26
DETAIL_SAMPLES = 46
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
SIDE_RES = (1050, 800)
PROFILE_RES = (1680, 670)   # same orthographic profile as 00A
TOP_RES = (1400, 760)
