"""Step 00N | tail lights: red Y-shaped light guides, reflector ledges, honeycomb inserts, smoked lenses.

mm; station s from the nose, +y right, z up. Guide nodes are measured on the user sheet's rear view and fitted into the lamp band.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00m/scenes/bianco-rosso_00m.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00n.blend'
STAGE = '00N'
# Guide polylines (|y|, z): one bar with a Y fork at each end
BAR = [(735.0, 781.0), (530.0, 793.0)]
FORKS = [[(735.0, 781.0), (763.0, 807.0)], [(735.0, 781.0), (792.0, 720.0)], [(530.0, 793.0), (504.0, 840.0)], [(530.0, 793.0), (437.0, 748.0)]]
GUIDE_W, GUIDE_H, GUIDE_RISE = 16.0, 7.0, 2.0      # width on the surface, height, clearance above the band
END_TAPER = .78
LEDGE_W, LEDGE_H = 38.0, 1.1                       # dark red reflector band around the guides
HOUSING = [(843.0, 702.0), (812.0, 802.0), (560.0, 845.0), (395.0, 858.0), (350.0, 778.0), (532.0, 668.0)]   # lens outline (|y|, z)
LENS_RISE, LENS_T = 15.5, 2.5
MESH_PITCH, MESH_T = 17.0, 4.0
LENS_TINT, LENS_ALPHA = (.10, .006, .006), .42
RED_EMIT, RED_POWER = (1.0, .008, .003), 2.3
SAMPLES = 32
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
