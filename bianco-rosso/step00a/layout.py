"""Blender 5.3. Build the wheel layout and optional side drawing only."""
import bpy, bmesh, sys, math, json, ast
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
skills=Path("C:/Users/A/AgentSkillsLibrary/blender")
sys.path[:0]=[str(root),str(skills/'blender-asset-qa/scripts'),str(skills/'blender-scene-setup/scripts')]
from config import *
import qa_check, scene_audit, side_guides
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.length_unit='MILLIMETERS'
sc.unit_settings.scale_length=1
sc.render.engine='CYCLES'
sc.cycles.samples=SAMPLES
sc.cycles.max_bounces=3
sc.cycles.use_denoising=True
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='CUDA'
pref.get_devices()
for device in pref.devices:device.use=device.type=='CUDA'
if any(d.use for d in pref.devices):sc.cycles.device='GPU'
sc.view_settings.view_transform='Standard'
sc.world=bpy.data.worlds.new('Studio grey')
sc.world.use_nodes=True
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.029,.037,.05,1)
sc.render.resolution_percentage=100
out=root/'renders'
def group(name):
    g=bpy.data.collections.new(name)
    sc.collection.children.link(g)
    return g
def place(o,g):
    for c in list(o.users_collection):c.objects.unlink(o)
    g.objects.link(o)
front=group('01  Front  245-30 R20')
rear=group('02  Rear  305-30 R20')
guides=group('03  Side drawing  |  2D only')
marks=group('04  Track guides')
lights=group('Studio')
rig=group('CAM_Rig')
def camera(name,pos,aim,span):
    ca=bpy.data.cameras.new(name)
    ca.type='ORTHO'
    ca.ortho_scale=span
    ca.sensor_fit='HORIZONTAL'
    ob=bpy.data.objects.new(name,ca)
    rig.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
side=camera('CAM_Profile',(0,-9,.56),(0,0,.56),SIDE_SPAN)
oblique=camera('CAM_WheelRig',(-4.6,-7,5.65),(.09,0,.31),4.94)
sc.camera=side
def finish(name,color,rough,metal=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    m.diffuse_color=p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    return m
tyre=finish('Rubber gauge',(.014,.016,.021),.54)
rim=finish('Brushed rim gauge',(.38,.405,.45),.29,.76)
floor=finish('Graphite floor',(.023,.028,.038),.62)
# Restore the periodic section coordinates for a seamless cylindrical UV on each gauge.
sections={}
for ln in (root/'assets/stance.sculta').read_text().splitlines()[1:]:
    sections[ln.split()[0]]=ast.literal_eval(ln.split('revolve(')[1].split(',segs=')[0])[:-1]
def coordinates(o):
    pts=sections[o.name]
    lut={(round(a,2),round(b,2)):i for i,(a,b) in enumerate(pts)}
    arc=[0]
    for a,b in zip(pts,pts[1:]+[pts[0]]):arc.append(arc[-1]+math.dist(a,b))
    me=o.data
    uv=me.uv_layers.new(name='Section')
    for poly in me.polygons:
        coords=[]
        for i in poly.loop_indices:
            x,y,z=me.vertices[me.loops[i].vertex_index].co*1000
            idx=lut[(round(math.hypot(x,z),2),round(-y,2))]
            coords.append((round(math.atan2(z,x)/math.tau*96)%96,idx))
        for i,(u,v) in zip(poly.loop_indices,coords):
            if u==0 and max(k[0] for k in coords)==95:u=96
            if v==0 and max(k[1] for k in coords)==len(pts)-1:v=len(pts)
            uv.data[i].uv=(u/96,arc[v]/arc[-1])
bpy.ops.import_scene.gltf(filepath=str(root/'assets/stance.glb'))
objs=[o for o in sc.objects if o.type=='MESH']
assert len(objs)==8
bpy.ops.object.select_all(action='DESELECT')
for o in objs:
    place(o,front if 'Front' in o.name else rear)
    o.select_set(True)
    o.data.materials.clear()
    o.data.materials.append(tyre if o.name.startswith('Tyre') else rim)
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<.64
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
bpy.context.view_layer.objects.active=objs[0]
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.update()
for o in objs:coordinates(o)
qa={}
centres={}
for i,ax in enumerate(('Front','Rear')):
    for end,direction in [('L',-1),('R',1)]:
        key=ax+end
        ob=bpy.data.objects['Tyre_'+key]
        centre=ob.location*1000
        actual=ob.dimensions*1000
        target=Vector((AXLES[i]-LENGTH/2,direction*TRACKS[i]/2,RADII[i]))
        assert (centre-target).length<.01,(key,centre,target)
        assert abs(actual.z-2*RADII[i])<.01 and abs(actual.y-TYRES[i][0])<.01
        centres[key]=[round(v,3) for v in centre]
        qa[key]=qa_check.run(objects=[ob.name,'Rim_'+key],profile='render')
        print(key,qa[key]['errors'],qa[key]['warnings'])
qa['actual_centres_mm']=centres
qa['qa_pass']=all(q['pass'] and q['ground_z']==0 for q in list(qa.values())[:4])
(out/'qa.json').write_text(json.dumps(qa,indent=2,default=str))
assert qa['qa_pass']
side_guides.draw(guides)
def bar(name,a,b,rad,m):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.bevel_depth=rad
    s=c.splines.new('POLY')
    s.points.add(1)
    for p,v in zip(s.points,[a,b]):p.co=(*v,1)
    ob=bpy.data.objects.new(name,c)
    marks.objects.link(ob)
    c.materials.append(m)
for i in range(2):
    x=(AXLES[i]-LENGTH/2)/1000
    y=TRACKS[i]/2000
    z=RADII[i]/1000
    bar('Track '+str(i),(x,-y-.18,z),(x,y+.18,z),.006,bpy.data.materials['Guide Datum'])
    for sign in [-1,1]:
        bar('Pitch '+str(i)+str(sign),(x,-y*sign,z),(x,-y*sign,.005),.002,bpy.data.materials['Guide Tangent'])
bar('Centreline',(-2.26,0,.004),(2.26,0,.004),.003,bpy.data.materials['Guide Tangent'])
bpy.ops.mesh.primitive_plane_add(size=100)
ground=bpy.context.object
ground.name='Ground'
place(ground,lights)
ground.data.materials.append(floor)
for name,pos,power,size in [('Long softbox',(-1,-3,4),370,4.5),('Top light',(2,2,4),540,3),('Edge',(-3,1,1.7),170,2)]:
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power*STUDIO_POWER
    data.shape='RECTANGLE'
    data.size=size
    data.size_y=size*.32
    o=bpy.data.objects.new(name,data)
    lights.objects.link(o)
    o.location=pos
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.select_all(action='DESELECT')
def frame(cam,name,w,h):
    guides.hide_render=guides.hide_viewport=cam!=side
    marks.hide_render=marks.hide_viewport=cam==side
    sc.camera=cam
    sc.render.resolution_x,sc.render.resolution_y=w,h
    sc.render.filepath=str(out/(name+'.png'))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
if not (out/'track.png').exists() or '--refresh' in sys.argv:
    frame(oblique,'track',1280,750)
sc.cycles.samples=6
frame(side,'side',1680,670)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.region_3d.view_perspective='CAMERA'
            sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'
            sp.shading.light='FLAT'
sc['Scope']='00A | Measured wheels with removable profile drawing. No body mesh.'
sc['Reference']='2019 Huracan EVO AWD Coupe'
sc['Wheelbase_mm']=WHEELBASE
sc['Overhang_estimate_mm']=FRONT_OVERHANG
bpy.ops.wm.save_as_mainfile(filepath=str(root/'scenes/bianco-rosso_00a.blend'))
(out/'audit.json').write_text(json.dumps(scene_audit.run(),default=str,indent=2))

