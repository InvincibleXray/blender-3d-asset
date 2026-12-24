"""Fast pre-check: run a stage's scene.py only as far as saving, then verify. python ../common/quickqa.py (inside a step folder)"""
import subprocess, sys
from pathlib import Path
root = Path.cwd(); sys.path[:0] = [str(root)]; sys.path.append(str(root.parent))
from config import PREVIOUS, OUTPUT
import geometry
from common.build import BLENDER
geometry.build()
a = subprocess.run([BLENDER, '-b', str(PREVIOUS), '--python-exit-code', '1', '-P', str(root / 'scene.py'), '--', '--save-only'], capture_output=True, text=True, errors='replace')
if 'STAGE SAVED' not in a.stdout:
    print(a.stdout[-1500:], a.stderr[-800:]); sys.exit('FAIL: not saved')
b = subprocess.run([BLENDER, '-b', str(OUTPUT), '--python-exit-code', '1', '-P', str(root / 'verify.py')], capture_output=True, text=True, errors='replace')
for l in (b.stdout + b.stderr).splitlines():
    if l.startswith(('FAIL', 'PASS', 'Traceback', 'KeyError')): print(l[:600])
