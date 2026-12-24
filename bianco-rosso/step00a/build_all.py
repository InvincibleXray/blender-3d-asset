"""Rebuild only the two axles, their gauges and the profile study."""
from pathlib import Path
import subprocess as sp
import sys
from config import *
root = Path(__file__).resolve().parent
skills = Path('C:/Users/A/AgentSkillsLibrary/blender')
def run(args,log):
    p=sp.run(args,cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT)
    (root/log).write_bytes(p.stdout)
    msg=p.stdout.decode('utf8',errors='replace')
    print(msg[-650:] if p.returncode else msg[:90])
    p.check_returncode()
    return msg

def gauges():
    lines=['units("mm")']
    for i,(x,t,(width,ratio,d),r) in enumerate(zip(AXLES,TRACKS,TYRES,RADII)):
        h=width/2
        b=d*12.7
        half=[(b,h-13),(b+7,h-10),(b+14,h-5),(b+26,h-1),(b+33,h),
              (r-28,h-2),(r-17,h-5),(r-9,h-10),(r-4,h-17),(r-1,h-26),(r,h-34)]
        pts=[(a,-z) for a,z in half]
        for f in (-.47,-.15,.15,.47):
            y=round(h*f,2)
            pts.extend([(r,y-4),(r-5,y-3),(r-5,y+3),(r,y+4)])
        pts+=[*reversed(half),pts[0]]
        # Stepped blank rim with an open central bore, without finished alloys.
        lip=[(b-16,-h+21),(b-11,-h+12),(b+4,-h+12),(b+4,-h+19),
             (b-4,-h+27),(b-4,h-27),(b+4,h-19),(b+4,h-12),
             (b-11,h-12),(b-16,h-21),(b-16,-h+21)]
        for side,sign in [('L',-1),('R',1)]:
            loc=(x-LENGTH/2,sign*t/2,r)
            key=('Front' if i==0 else 'Rear')+side
            for tag,section in [('Tyre',pts),('Rim',lip)]:
                lines.append(f'{tag}_{key} = revolve({section},segs=96) | rot(90,0,0) | move{loc}')
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    (root/'assets/stance.sculta').write_text(gauges())
    report=run(['node',skills/'sculta/bin/sculta.mjs','eval','--strict','--scene','--out','assets/stance.glb','--render','assets/quad.png','--view','quad','--size','640','assets/stance.sculta'],'assets/geometry.log')
    assert report.count('WT=ok NM=0')==8
    if '--geometry' not in sys.argv:
        run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe','-b','--factory-startup','--python-exit-code','1','-P',root/'layout.py','--','--refresh'],'renders/render.log')
        sp.run([sys.executable,'review.py'],cwd=root,check=True)

