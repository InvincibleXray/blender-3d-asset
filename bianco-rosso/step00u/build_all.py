"""python build_all.py [engine|cabin] -> scenes/bianco-rosso_00u.blend (one part: work/try_<part>.blend). First time or after changing shapes: python castings.py"""
import subprocess, sys
from pathlib import Path
r = Path(__file__).resolve().parent
subprocess.run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe', '-b', str(r.parent / 'step00t/scenes/bianco-rosso_00t.blend'), '--python-exit-code', '1', '-P', str(r / 'scene.py'), '--', *sys.argv[1:]], check=True)
