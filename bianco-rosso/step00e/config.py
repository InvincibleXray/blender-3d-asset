"""Step 00E | front alloys, carbon-ceramic discs and red calipers.

All lengths in mm unless noted. Wheel parts are designed in a LOCAL wheel frame:
local Z = axle, +Z = outward face, local X/Y = the wheel plane.
Angles are in degrees measured in the LEFT wheel's local frame (0 = rearward, 90 = up);
geometry.py mirrors them for the right wheel so both sides are true mirror images.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00d/scenes/bianco-rosso_00d.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00e.blend'
STAGE = '00E'

# Axle datum (factory sheet + approved 0A gauges)
AXLE_X = -1220.0          # Blender X of the front axle, mm
TRACK_HALF = 834.0        # |Y| of each wheel centre
CENTRE_Z = 327.5          # wheel centre height = nominal tyre radius
SEGS = 96                 # revolve segments, same as the approved tyres

# Rim barrel profile (r, z). Bead seat sits 0.5 mm inside the approved tyre bead (r 254);
# flanges stay outside the tyre sidewall; deep front lip at z = 116.
BARREL = [(238, -108), (244, -116), (256.5, -116), (258, -114.5), (258, -113), (253.5, -110.2),
          (253.5, 110.2), (258, 113), (258, 114.5), (256.5, 116), (250, 116), (246, 113),
          (240, 104), (234, 96), (234, 68), (238, 62), (238, -108)]

# Hub pad and centre bore (r, z). Back face z = MOUNT_Z bolts to the disc hat.
MOUNT_Z = 40.0
HUB = [(28, 40), (100, 40), (102, 60), (96, 76), (72, 80.5), (40, 80.5), (36, 78.5), (34, 74), (34, 66), (28, 66), (28, 40)]
CAP_LIFT = 6.0            # cap/badge raised with the hub face
PCD = 112.0               # 5 x 112 lug circle
LUGS = 5
LUG_RECESS_R = 12.5       # lug pocket in the hub face
LUG_FLOOR_Z = 56.0

# Split multi-spoke face (sheet style): 5 pairs = 10 spokes
SPOKE_PAIRS = 5
SPOKE_ROOT_SPLIT = 2.0    # half-angle between the twin spokes at the hub
SPOKE_TIP_SPLIT = 7.5     # half-angle between the twin spokes at the rim
SPOKE_ROOT_R, SPOKE_TIP_R = 64.0, 250.0
# (radius, front z, back z, width): concave face, ~26 mm deep spokes with casting draft
SPOKE_TABLE = [(64, 79, 44, 32), (100, 81, 52, 28), (140, 86, 60, 25),
               (190, 94, 70, 22), (228, 100, 77, 20), (250, 107, 82, 34)]   # tapers, then flares into the lip
SPOKE_BACK = .8           # back width / face width (casting draft)
SPOKE_RIDGE = 0.0         # flat machined face (a crease shades round)
SPOKE_CHAMFER = 3.6       # facet that catches the narrow highlight
VALVE_ANGLE = 126.0       # between two spoke pairs

# Ventilated, drilled carbon-ceramic rotor 380 x 38 (factory)
ROTOR_R, ROTOR_IN = 190.0, 128.0
ROTOR_Z = -8.0            # rotor mid-plane, 48 mm inboard of the mounting face
ROTOR_T = 38.0
PLATE_T = 12.0            # each friction plate; 14 mm cooling gap between
VANES = 36
DRILL_R = 3.2
DRILL_RINGS = [(142, -3.0), (154, -1.0), (166, 1.0), (178, 3.0)]   # curved arcs of 4 holes

# Six-piston monoblock caliper, fixed to the knuckle (does not rotate)
CALIPER_ANGLE = 22.0      # rear, just above the axle line, as in the user's sheet
CALIPER_R = (120.0, 230.0)
CALIPER_HALF = 38.0       # half arc to the flat ends
CALIPER_FILLET = 22.0     # corner radius of the flat-ended body
CALIPER_Z = (-66.0, 50.0)
CALIPER_SHOULDER = (7.0, 6.0)   # outboard face plateau: inset, height
PISTON_BOSSES = [-23.0, 0.0, 23.0]   # outboard piston-bore domes, degrees along the caliper
PAD_T = 12.0
RUNNING_GAP = 0.5         # pad to rotor

# Materials (sRGB-ish display values, converted in scene.py)
CALIPER_RED = (0.843, 0.0, 0.0)     # #D70000 from the user's sheet
WHEEL_COLOR = (0.045, 0.048, 0.054)   # dark graphite, linear

# Render
SAMPLES = 26
DETAIL_SAMPLES = 46
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
SIDE_RES = (1050, 800)
