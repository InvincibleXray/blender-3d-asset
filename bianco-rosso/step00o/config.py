"""Step 00O | diffuser with red outline and strakes, rear corner vents, hexagonal exhaust pipes, undertray.

mm; station s from the nose, +y right, z up. The red outline and the strakes are measured on the user sheet's rear view.
"""
from pathlib import Path
BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / 'step00n/scenes/bianco-rosso_00n.blend'
OUTPUT = BASE / 'scenes/bianco-rosso_00o.blend'
STAGE = '00O'
# Stations by height on the centre line (z, s)
RIM_REAR = [(196, 4392), (307, 4462), (446, 4512), (474, 4499)]          # outer face of the diffuser surround
TUNNEL_REAR = [(196, 4196), (250, 4296), (330, 4402), (400, 4462), (446, 4484), (474, 4484)]   # recessed floor, sweeping forward
# Half outlines (|y|, z): tunnel opening (carries the red line) and outside of the surround
OPENING = [(0., 446.), (560., 446.), (686., 310.), (692., 200.)]
OUTSIDE = [(0., 473.), (684., 473.), (757., 345.), (752., 200.)]
RED_START, RED_W, RED_RISE = 238.0, 11.0, 3.0
STRAKES = [0., 241., 467.]                   # |y|; the centre one stays black
STRAKE_T, STRAKE_INSET = 8.0, 7.0            # thickness; how far the blades stay inside the surround face
SLOT = (214.0, 386.0, 412.0)                 # centre lamp slot: half width, z low, z high
# Corner vents under the bumper
VENT_LOW, VENT_OUT = 252.0, 896.0            # lower edge height, |y| of its outer end
VENT_IN = [(250, 766), (345, 769), (448, 722), (473, 712)]   # inner edge (z, |y|)
VENT_RECESS, VENT_GAP = 46.0, 6.5
# Exhaust pipes inside the 00M bezels
PIPE_IN, PIPE_WALL, PIPE_TIP, PIPE_DEPTH = 9.0, 6.0, 9.0, 47.0
# Undertray (s, half width)
TRAY = [(1480., 770.), (1640., 826.), (3170., 826.), (3330., 560.), (4118., 560.)]
TRAY_Z, TRAY_RIB, TRAY_RISE = 172.0, 7.0, (3850.0, 20.0)   # the floor climbs to the diffuser from this station by this much
# Dark bulkhead behind the fascia: depth behind the bumper surface, half width and top edge at centre / outer end
SHIELD = (80.0, 842.0, 838.0, 788.0)
SAMPLES = 32
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
PROFILE_RES = (1680, 670)
