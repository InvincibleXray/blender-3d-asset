"""Step 00P | mirrors, wipers, quarter-light bars, corner fillers, waist seals, nose badge, treaded tyres.

mm; station s from the nose, +y right, z up. The left side is built, the right side is its exact mirror.
Mirror measured on press.jpg (side), ev16.jpg (front) and ev18.jpg (three-quarter).
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00o/scenes/bianco-rosso_00o.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00p.blend'
STAGE = '00P'
# Mirror head: rear opening outline (|y|, z), clockwise from the inner middle corner; corner radii
HEAD = [(926., 862.), (948., 917.), (1080., 932.), (1118., 862.), (1062., 822.), (976., 795.)]
HEAD_R = [5., 6., 9., 4., 11., 9.]
HEAD_REAR = (1762., 1792., .07)               # station of the rear edge at the inner / outer end, lean per mm of height
NOSE_Y, NOSE_Z = (944., 1106.), (861., 862.)  # nose line
NOSE_S = (1500., 1628., 1.5)                  # its station at the inner / outer end, sweep power
TOP_POW, LOW_POW = (3.4, .60), (5.0, .56)     # fullness of the head above / below the nose line
GLASS_LIP, GLASS_INSET, GLASS_DEPTH = 4.5, 9.0, 7.0
# Mirror arm: centre (s, |y|, z) at the head and at the door, chord along s, thickness
ARM = [(1664., 968., 822.), (1742., 874., 716.)]
ARM_CHORD, ARM_THICK, ARM_SPLIT = (104., 134.), (30., 34.), .40
# Quarter-light bar on the door glass: station at the belt and at the top, width
BAR = (1556., 1574., 26.)                     # a straight post just inside the glass
CAP = (1246., 1346., 1392.)                   # black corner cap: front tip, door tongue, rear edge
WAIST = (1420., 2560., 1.2, 3.5)              # waist seal: from, to, radius, distance outside the glass
# Wipers: pivot (s, y), blade centre y, blade half length
WIPERS = [((1027., -640.), -212., 238.), ((889., -56.), 372., 250.)]
BLADE_CLEAR = 19.0                            # blade to glass base edge along s
# Nose badge: plain shield, centre station, half width, height; bumper centre line (s, z) measured on 0C
BADGE = (106., 27., 66.)
NOSE = [(39.9, 358.7), (53.7, 376.6), (63.5, 387.5), (75.8, 400.), (82.8, 406.6), (98.6, 420.4), (107.3, 427.5), (116.7, 434.7), (136.9, 449.2), (156.3, 462.), (185.1, 479.2)]
# Tyres: (station, |y|, radius, half width, pitches)
TYRES = {'Front': (1040., 834., 327.5, 122.5, 66), 'Rear': (3660., 810., 345.5, 152.5, 68)}
GROOVES = (.60, .205)                         # centre of the long grooves (fraction of half tread width)
GROOVE_W, GROOVE_D, SIPE_W, SIPE_D = 8.5, 6.2, 3.4, 4.6
TREAD = .80                                   # flat tread as a fraction of the half width
# Front wheel houses (missing since 0B: the background showed through above the tyres)
FRONT_LINER = dict(r=374., y=(926., 650.), angles=(-17., 192.), floor=160.)
SAMPLES = 32
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
