"""Run with system Python. Rebuild Step 00E only.

  python build_all.py --geometry   Sculta solids only (assets/wheels.glb + assets/quad.png)
  python build_all.py --test       + quick Blender previews, nothing saved
  python build_all.py              + save scenes/bianco-rosso_00e.blend, review renders, compare, verify
"""
from pathlib import Path
import subprocess, sys
from geometry import build
from config import PREVIOUS, OUTPUT
root = Path(__file__).resolve().parent
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
SCULTA = 'C:/Users/A/AgentSkillsLibrary/blender/sculta/bin/sculta.mjs'

def run(args, log):
    cp = subprocess.run([str(a) for a in args], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (root / log).write_bytes(cp.stdout)
    msg = cp.stdout.decode('utf8', errors='replace')
    print(msg[-1500:])
    cp.check_returncode()
    return msg

count = build()
log = run(['node', SCULTA, 'eval', '--strict', '--scene', '--out', 'assets/wheels.glb', '--render', 'assets/quad.png',
           '--view', 'quad', '--size', '800', 'assets/wheels.sculta'], 'assets/sculta.log')
assert sum(1 for line in log.splitlines() if line.startswith('- ') and 'WT=ok NM=0' in line) == count, 'Sculta solids failed'
if '--geometry' not in sys.argv:
    run([BLENDER, '-b', PREVIOUS, '--python-exit-code', '1', '-P', root / 'scene.py', '--', *sys.argv[1:]], 'renders/blender.log')
    if '--test' not in sys.argv:
        subprocess.run([sys.executable, 'compare.py'], cwd=root, check=True)
        run([BLENDER, '-b', OUTPUT, '--python-exit-code', '1', '-P', root / 'verify.py'], 'renders/saved_check.txt')
