"""python build_all.py  ->  scenes/bianco-rosso_00t.blend  (add `cast` after changing the caliper sizes in config.py)"""
import subprocess, sys
from pathlib import Path
r = Path(__file__).resolve().parent
if 'cast' in sys.argv: subprocess.run([sys.executable, str(r / 'caliper.py')], check=True)
subprocess.run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe', '-b', str(r.parent / 'step00s/scenes/bianco-rosso_00s.blend'), '--python-exit-code', '1', '-P', str(r / 'scene.py')], check=True)
