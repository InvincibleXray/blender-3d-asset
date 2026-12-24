"""Step 00R: whole-car surface corrections (replacement panels; the older panels stay in the file, hidden)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / 'step00q/scenes/bianco-rosso_00q.blend'
OUTPUT = ROOT / 'scenes/bianco-rosso_00r.blend'
STAGE = '00R'
SAMPLES = 32
HERO_RES = (1600, 960)
DETAIL_RES = (1440, 810)
