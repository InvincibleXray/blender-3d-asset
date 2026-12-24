"""Create a perforated metal grille from joined hexagonal rings."""
from math import cos,sin,sqrt,radians,ceil
import bpy
from config import MID,GRILLE_PITCH
def add_grille(panels,mesh_metal):
    vertices=[]
    faces=[]
    lookup={}
    def point(y,z):
        key=round(y,4),round(z,4)
        if key not in lookup:
            lookup[key]=len(vertices)
            vertices.append(((202+.000463*y*y-MID)*.001,y*.001,z*.001))
        return lookup[key]
    pitch=GRILLE_PITCH
    r=pitch/sqrt(3)
    for j in range(14):
        z=148+j*r*1.5
        for i in range(-33,34):
            y=pitch*(i+(j%2)*.5)
            if abs(y)>780 or z>min(385,295+.00017*y*y):continue
            outer,inner=[[point(y+s*r*cos(radians(a)),z+s*r*sin(radians(a))) for a in range(30,390,60)] for s in (1,.862)]
            for k in range(6):
                faces.append((outer[k],outer[k-1],inner[k-1],inner[k]))
    mesh=bpy.data.meshes.new('Staggered cells')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    mesh.materials.append(mesh_metal)
    uv=mesh.uv_layers.new(name='Elevation')
    for p in mesh.polygons:
        for k in p.loop_indices:
            _,y,z=vertices[mesh.loops[k].vertex_index]
            uv.data[k].uv=(.5+y*.57,(z-.1)*3)
    ob=bpy.data.objects.new('Grille',mesh)
    panels.objects.link(ob)
    mod=ob.modifiers.new('Grille depth','SOLIDIFY')
    mod.thickness=.009
    mod.offset=-1
    ob['step']='00C'
    ob['cells']=len(faces)//6
    return ob
