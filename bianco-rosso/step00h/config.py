"""Step 00H | roof skin, side glass (door + quarter), B-pillar trim, window seals, rear pillars (sails).

mm; station s from the nose, +y right, z up. Left side is built, right side is its exact mirror.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00g/scenes/bianco-rosso_00g.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00h.blend'
STAGE = '00H'

PANEL_T, GLASS_T, SEAL_R = 3.0, 4.0, 3.0
JOINT = 2.0                     # roof skin behind the 0G header edge (hairline joint)
ROOF_REAR = 2950.0              # roof rear edge at the sides (centre 25 mm further forward)
ROOF_REAR_HALF = 545.0
ROOF_ROLL_BAND = .22            # outer fraction of the roof half width that rolls down to the window

# Rear centreline beyond the roof, from the press silhouette (s, z)
REAR_PROFILE = [(2950, 1127), (3172, 1090), (3463, 1046), (3755, 1003), (4047, 959), (4265, 930)]

# Belt line (door-glass bottom) on the left side: s, |y|, z
BELT = [(1335, 826, 792), (1474, 858, 770), (1874, 866, 772), (2575, 872, 821), (3000, 878, 856)]
GLASS_GAP = 2 * SEAL_R + 4.5    # window top line -> glass top edge (seal between)
SEAL_DROP = SEAL_R + 3.6        # window top line -> seal centre
SEAL_CLEAR = .9                 # glass edge -> seal surface, in the glass plane
GLASS_BOW = 13.0                # outward bow of the side glass
DOOR_GLASS = dict(front=1340.0, rear_top=2518.0, rear_bottom=2566.0)
B_PILLAR = 36.0                 # trim width along s
QUARTER = dict(top_rear=2790.0, point=(2996.0, 935.0), bottom_mid=(2928.0, 902.0), corner=48.0)   # 0A guide '20 Quarter glass'

# Upper surface (roof + sails)
ROOF_TAPER = 28.0               # extra plan taper of the roof side edges toward the rear
CROWN_EXTRA = 10.0              # extra transverse crown away from the header
LAM_R = .62                     # section parameter where the roll toward the outer edge starts
ROLL_H = [0, .1, .2, .3, .41, .52, .63, .73, .82, .9, .96, 1.]
ROLL_T = (.95, .55)             # Hermite tangent lengths (start, end) as fractions of the roll span
SHOULDER_DIR = (.42, -1.0)      # section tangent at the sail's outer shoulder (outward, down)
REAR_BOW = 25.0                 # roof rear edge: centre this much ahead of the sides
SAIL_INNER_START = 520.0        # engine-deck edge of the sails at the roof joint (|y|)
YR_TAIL = 560.0                 # roll start at the tail: narrows the sails ~35 % toward the tail
SAIL_OUTER = [(3300, 815, 930), (3800, 790, 905), (4100, 770, 882), (4230, 738, 864)]   # tail tapers in plan   # rear shoulder line (s, |y|, z)
SAIL_END = 4230.0
CREST, FALL_END, DECK_SLOPE = 2150.0, 3195.0, .157   # silhouette: level crest, parabolic fall, straight deck (press photo)
CROWN_FADE = (2450.0, 2900.0)  # stations over which the roof crown relaxes into the flatter sails
SAIL_CROWN_KEEP = .06
CREST_RISE = 8.0               # gentle rise of the roof over the driver (mm at the peak)
SAIL_LIFT = (2560.0, 2905.0)   # stations over which the sail's inner edge climbs onto the crowned surface
SAIL_INNER = [(2560.0, 450.0), (2950.0, 506.0), (3300.0, 560.0), (4230.0, 625.0)]
CORNER_FILLET = 26.0           # plan radius where the roof's rear edge turns into the sail's inner edge
TIP_BLEND = 70.0                # how far the buttress edge runs on past the glass tip before turning into the shoulder
FLANGE = 38.0                   # inboard flange depth (engine-deck wall)
TAIL_DROP = 30.0                # turned-down tail of the sails

SIDE_TINT = (.12, .14, .135)
TRIM_COLOR = (.008, .008, .009)
SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
TOP_RES = (1400, 760)
