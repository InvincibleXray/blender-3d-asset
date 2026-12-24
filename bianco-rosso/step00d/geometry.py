"""Generate inspection-grade closed shells in millimetres, prior to Blender."""
from shape import *
import json
STATIONS = [3,6,9,14,17,21,25,30,34,40,46,54,65,80,100,120,142,164,185,201,217,228,237,242,247,252,258,264,273,286,300,315,330,345,360,375,390,405,420,435,447,456,462,466,469]
def part(tag,rows,thick,material,bevel=.2):
    for side,sign in [('L',-1),('R',1)]:
        grid=np.array(rows)*[1,sign,1]-[MID,0,0]
        name=tag+'_'+side
        parts[name]={'material':material,'bevel':bevel,'t':thick}
        lines.append(f'{name} = sheet({grid.round(5).tolist()},t={thick})')
def cover():
    shell=[]
    box=[]
    upper=[]
    lower=[]
    for a in STATIONS:
        h,k=hi(a)
        b,m=lo(a)
        depth=b-h
        r=min(2.35/depth,.26)
        shell.append([xyz(a,r+(1-2*r)*t,.15) for t in np.linspace(0,1,12)])
        box.append([xyz(a,t,6)+np.array([gap,0,0]) for t,gap in
               [(0,0),(.035,20),(.12,67),(.19,108),(.30,120),(.68,120),(.85,95),(.96,54),(1,0)]])
        for rim,sign in [(upper,1),(lower,-1)]:
            edge=0 if sign==1 else 1
            rim.append([xyz(a,edge+sign*(f+(1.92 if sign==1 else 0))/depth,z) for f,z in [(.1,3.4),(2,3.25),(4,4.2),(5.3,7.2)]])
    part('Cover',shell,COVER_THICKNESS,'Clear',0)
    part('Tub',box,2.6,'Graphite',0)
    part('Brow',upper,1.15,'Seal',.16)
    part('Sill',lower,1.15,'Seal',.16)
    for name,a,sign in [('Inner',3,1),('Outer',469,-1)]:
        part(name,[[xyz(a,t,3.1)+np.array([q,0,0]) for q in [0,4,36,87,119]]
                for t in ((.19,.34,.58,.75,1) if sign==1 else (.49,.58,.72,.87,1))],1.8,'Seal')
def guide(label,stations):
    # Fillet the mitres in the plane of the aperture, then drape across the glass.
    xy=np.array([[(xyz(a,t)-origin)@u,(xyz(a,t)-origin)@frame[1],w] for a,t,w in stations])
    xy[:,2]*=.90
    knots=[xy[0]]
    for i,p in enumerate(xy[1:-1],1):
        v0,v1=xy[i-1]-p,xy[i+1]-p
        s=p+v0*min(.40,(10.5 if label=='C' else 6)/np.linalg.norm(v0))
        e=p+v1*min(.40,(10.5 if label=='C' else 6)/np.linalg.norm(v1))
        knots.extend([s,.25*s+.5*p+.25*e,e])
    knots.append(xy[-1])
    path=[]
    for s,e in zip(knots,knots[1:]):
        path.extend(np.linspace(s,e,max(1,int(np.linalg.norm(s-e)/7)),endpoint=False))
    path.append(xy[-1])
    path=np.array(path)
    normals=np.gradient(path[:,:2],axis=0)[:,::-1]*[1,-1]
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    def strip(width,dx):
        grid=[]
        for (x,y,w),axis in zip(path,normals):
            row=[]
            for f in [-1,0,1]:
                a,d=np.array([x,y])+axis*(w*.5+width)*f
                row.append(at(a,d,0)+[dx+.38*f*f,0,0])
            grid.append(row)
        return grid
    stagger=2.35 if label=='C' else 0.0
    part('Light'+label,strip(0,18+stagger),3.4,'Light',.62)
    part('Edge'+label,strip(2.1,23.9+stagger),5.3,'Alloy',.18)
    part('Socket'+label,strip(4,33.0+stagger),8.3,'Graphite',.36)
    grid=np.array(strip(0,18+stagger))
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid[:,1],axis=0),axis=1))]
    for d in np.arange(3,s[-1]-1.4,6.8):
        i=max(0,np.searchsorted(s,d)-1)
        row=grid[i]+(d-s[i])/(s[i+1]-s[i])*(grid[i+1]-grid[i])
        t=grid[i+1,1]-grid[i,1];t/=np.linalg.norm(t)
        side=row[2]-row[0]
        face=np.cross(side,t)
        face/=np.linalg.norm(face)
        if face[0]>0:face=-face
        verts=[]
        for w in (-.485,-.355,.355,.485):
            center=row[1]+side*w+np.array([.38*(2*w)**2,0,0])
            wide=abs(w)>.4
            for f,z in [(-.48,.96),(-.39,1.78),(0,2.14),(.39,1.78),(.48,.96)]:
                verts.append((center+face*z+t*f*(3.3 if wide else 1.)).tolist())
        ribs.append(verts)
def build():
    global parts,lines,ribs
    ribs=[]
    parts={}
    lines=['units("mm")']
    cover()
    guide('A',[(60,.085,13),(51,.765,13),(33,.932,13)])
    guide('B',[(69,.917,14),(163,.48,14),(218,.078,14)])
    guide('C',[(188,.315,9.7),(195,.751,13),(166,.934,13)])
    guide('D',[(207,.922,14),(303,.743,14),(355,.596,13),(399,.399,11),(416,.325,9)])
    (BASE/'assets/lamps.sculta').write_text('\n'.join(lines)+'\n')
    (BASE/'assets/names.json').write_text(json.dumps(parts,indent=2))
    (BASE/'assets/flutes.json').write_text(json.dumps(ribs))
    return len(parts)
if __name__=='__main__':print(build())
