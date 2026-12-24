"""Step 00G | windscreen, cowl, A-pillars, header and roof outline.

Lengths in mm. Station s is measured from the nose (Blender X = (s - 2260) / 1000), +y is the car's
right side, z is height above the ground. The glass is a height field z = Zc(s) - crown(y): Zc is the
centreline profile fitted to the press side photograph, crown(y) is the cross curvature.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00f/scenes/bianco-rosso_00f.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00g.blend'
BONNET = BASE.parent / 'step00b'          # its bonnet() edge is the anchor for the cowl and the glass base
STAGE = '00G'
MID = 2260.0

# Centreline profile (s, z): quadratic Beziers, glass then roof. Fitted to press.jpg (within ~8 mm).
COWL_DEPTH = 48.0                         # bonnet trailing edge -> glass base, measured along s
GLASS_PROFILE = [(930.0, 778.0), (1400.0, 982.0), (1862.0, 1126.0)]
ROOF_PROFILE = [(1862.0, 1126.0), (2000.0, 1169.0), (2300.0, 1172.0), (2600.0, 1172.0), (2950.0, 1127.0)]

# Plan shape of the glass (half widths) and cross curvature
GLASS_HALF = (745.0, 588.0)               # at the base corners and at the header
GLASS_BOW = 10.0                          # side edges bow outward in plan
HEADER_SWEEP = 22.0                       # header corners sit this much further back
CORNER_R = (42.0, 58.0)                   # glass corner radius, base / header
CROWN = (8.5e-5, 1.25e-4)                 # z drop = c*y^2 (+ quartic below) at base / header
CROWN_Q = 18.0                            # extra quartic drop at the base corner half width

GLASS_T = 5.0
SEAL_R = 3.0
SEAL_CLEAR = .6                           # glass edge to seal
FRAME_CLEAR = 1.8                         # seal to frame and cowl (the solidified edge leans inward on slopes)
PANEL_T = 3.0                             # frame and cowl, solidified inward like the 0B panels
FLUSH = 1.2                               # frame inner edge sits this much proud of the glass surface

# A-pillar outer edge (window top line): half width added to the glass edge, foot -> top
PILLAR_WIDTH = (64.0, 42.0)
PILLAR_ROLL = (10.0, 26.0)                # how far the pillar rolls down towards the side window
PILLAR_FOOT = (1214.0, 806.0)             # station and half width where the foot lands on the fender
HEADER_DEPTH = 72.0                       # roof leading edge behind the glass, along s
FOOT_END, FOOT_BLEND = 1330.0, 160.0      # pillar foot lands on the fender shoulder up to here

# Roof outline guide (for 0H): roof edge half width along s, and the rear edge station
ROOF_EDGE = [(1900.0, 628.0), (2300.0, 600.0), (2700.0, 578.0), (2950.0, 545.0)]
GUIDE_R = 2.5

GLASS_TINT = (.15, .175, .17)            # grey-green, ~15-25% transmission
GLASS_EXCLUDE = ['Wall wash', 'Fender strip', 'Opening fill']   # unlinked 0B studio lights
STRIP_LOC, STRIP_AIM = (.7, .4, 3.0), (-.85, 0, .95)          # windscreen-only reflection strip (m)
STRIP_SIZE, STRIP_POWER = (8.0, .07), 18.
SKY_RANGE, SKY_GLOW, SKY_TINT = (-.1, .9), .09, (.78, .83, .88)   # shader sky gradient in the glass
FRIT = (50.0, 75.0, 70.0, 14.0)            # solid black band mm: base, header, sides; dot fade width
SUBDIV = 2
SAMPLES = 28
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
TOP_RES = (1400, 760)
FRONT_RES = (1200, 700)
