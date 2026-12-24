"""Worker for check.qa: checks a share of the parts in its own Blender. blender -b <stage.blend> -P qapart.py -- <out.json> <names...>"""
import sys, json
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from common import check
a = sys.argv[sys.argv.index('--') + 1:]
Path(a[0]).write_text(json.dumps({n: check.qa_one(n) for n in a[1:]}))
