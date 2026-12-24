"""python build_all.py  ->  scenes/bianco-rosso_00s.blend"""
import subprocess
from pathlib import Path
r = Path(__file__).resolve().parent
subprocess.run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe', '-b', str(r.parent / 'step00r/scenes/bianco-rosso_00r.blend'), '--python-exit-code', '1', '-P', str(r / 'scene.py')], check=True)
