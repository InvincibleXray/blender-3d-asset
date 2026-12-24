"""Run with system Python. Rebuild Step 00C only."""
from pathlib import Path
import subprocess,sys
from geometry import build
root=Path(__file__).resolve().parent
def run(args,log):
    cp=subprocess.run(args,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (root/log).write_bytes(cp.stdout)
    msg=cp.stdout.decode('utf8',errors='replace')
    print(msg[-1350:])
    cp.check_returncode()
    return msg
count=build()
log=run(['node','C:/Users/A/AgentSkillsLibrary/blender/sculta/bin/sculta.mjs','eval','--strict','--scene','--out','assets/lamps.glb','--render','assets/quad.png','--view','quad','--size','800','assets/lamps.sculta'],'assets/sculta.log')
assert log.count('WT=ok NM=0')==count
if '--geometry' not in sys.argv:
    run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe','-b',root.parent/'step00c/scenes/bianco-rosso_00c.blend','--python-exit-code','1','-P',root/'scene.py','--',*sys.argv[1:]],'renders/blender.log')
    if not any(flag in sys.argv for flag in ('--test','--assembly','--check')):
        subprocess.run([sys.executable,'compare.py'],cwd=root,check=True)
        run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe','-b',root/'scenes/bianco-rosso_00d.blend','--python-exit-code','1','-P',root/'verify.py'],'renders/saved_check.txt')

