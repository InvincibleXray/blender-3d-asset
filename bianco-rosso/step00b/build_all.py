"""Run with system Python. Rebuild Step 00B only."""
from pathlib import Path
import subprocess,sys
from panels import sculta
root=Path(__file__).resolve().parent
def run(args,log):
    cp=subprocess.run(args,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (root/log).write_bytes(cp.stdout)
    msg=cp.stdout.decode('utf8',errors='replace')
    print(msg[-1350:])
    cp.check_returncode()
    return msg
(root/'assets/front.sculta').write_text(sculta())
log=run(['node','C:/Users/A/AgentSkillsLibrary/blender/sculta/bin/sculta.mjs','eval','--strict','--scene','--out','assets/front.glb','--render','assets/quad.png','--view','quad','--size','800','assets/front.sculta'],'assets/sculta.log')
assert log.count('WT=ok NM=0')==3
if '--geometry' not in sys.argv:
    run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe','-b','--factory-startup','--python-exit-code','1','-P',root/'scene.py','--',*sys.argv[1:]],'renders/blender.log')
    if '--test' not in sys.argv:subprocess.run([sys.executable,'compare.py'],cwd=root,check=True)

