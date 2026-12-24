"""Open the approved 00C scene, append only the headlamps, then save a distinct step."""
from pathlib import Path
import sys,json,math
import bpy,bmesh
from mathutils import Vector
from math import sin,cos,radians,pi
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from config import *
out=root/'renders'
test='--test' in sys.argv
sc=bpy.context.scene
assert Path(bpy.data.filepath).resolve()==PREVIOUS.resolve()
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1.
sc.unit_settings.length_unit='MILLIMETERS'
sc.render.engine='CYCLES'
sc.cycles.max_bounces=10
sc.cycles.transmission_bounces=8
sc.cycles.transparent_max_bounces=12
sc.cycles.glossy_bounces=5
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.018
sc.cycles.sample_clamp_indirect=6
sc.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='CUDA'
if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
def group(name,parent):
    g=bpy.data.collections.new(name)
    parent.children.link(g)
    return g
head=group('00D  |  Headlights',sc.collection)
sides={s:group('Optics  |  '+side,head) for s,side in [('L','Left'),('R','Right')]}
# Retain the two temporary pocket inserts in the file for comparison.
for s in sides:
    ob=sc.objects['Pocket_'+s]
    ob.hide_render=True
    ob.hide_set(True)
mats={}
def material(key,name,color,rough,metal=0,coat=0,trans=0,ior=1.5,em=0):
    mat=bpy.data.materials.new(name)
    if not mat.node_tree:mat.use_nodes=True
    mats[key]=mat
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    mat.diffuse_color=node.inputs['Base Color'].default_value=(*color,1.)
    for k,v in [('Roughness',rough),('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.095),
                ('Transmission Weight',trans),('IOR',ior),('Emission Strength',em),('Emission Color',(*LED_COLOR,1.))]:
        node.inputs[k].default_value=v
    return node
glass=material('Clear','Optical clear | polycarbonate',(.969,.988,1),COATING,trans=1,ior=1.49)
glass.inputs['Thin Film Thickness'].default_value=342.
glass.inputs['Thin Film IOR'].default_value=1.37
mats['Clear'].diffuse_color=(.15,.21,.26,.15)
material('Seal','Lens perimeter | rubber',(.008,.009,.012),.51)
material('Graphite','Injection moulded housing',(.013,.016,.021),.26,coat=.2)
material('Alloy','Satin aluminium',(.115,.14,.168),.178,1)
material('Bright','Polished reflector',(.75,.79,.82),.114,1)
material('Dark','Black chrome',(.077,.094,.132),.205,1)
material('Cavity','Baffle',(.007,.009,.014),.375)
diffuser=material('Light','DRL | opal white',(.44,.53,.56),.25,coat=.52,em=LED_POWER)
graph=mats['Light'].node_tree
ramp=graph.nodes.new('ShaderNodeValToRGB')
ramp.name='Diffuser falloff'
ramp.location=(-365,130)
ramp.color_ramp.elements[0].position=.07
ramp.color_ramp.elements[0].color=(.862,.956,1,1)
ramp.color_ramp.elements[1].position=.68
ramp.color_ramp.elements[1].color=(.055,.07,.086,1)
facing=graph.nodes.new('ShaderNodeLayerWeight')
facing.location=(-620,130)
graph.links.new(facing.outputs['Facing'],ramp.inputs[0])
graph.links.new(ramp.outputs['Color'],diffuser.inputs['Emission Color'])
lens=material('Optic','Focus | optical glass',(.35,.46,.56),.023,trans=.989,ior=1.60,coat=.12)
lens.inputs['Thin Film Thickness'].default_value=319
lens.inputs['Thin Film IOR'].default_value=1.28
material('Iris','Iris | cobalt reflector',(.124,.17,.22),.24,1)
material('Edge','DRL fluting',(.29,.36,.405),.156,coat=.25,em=LED_POWER*.095)
def finish(ob,s,key,bevel=0):
    for col in list(ob.users_collection):col.objects.unlink(ob)
    sides[s].objects.link(ob)
    mesh=ob.data
    mesh.materials.clear()
    mesh.materials.append(mats[key])
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000003)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<radians(38)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert len(mesh.polygons)>0,ob.name
    if bevel and not ob.name.startswith(('EdgeC','SocketA','SocketC')):
        mod=ob.modifiers.new('Edge catchlight','BEVEL')
        mod.width=.001*bevel
        mod.segments=3
        mod.angle_limit=radians(40)
        mod.harden_normals=True
    if key=='Clear':ob.display_type='WIRE'
    ob['stage']='00D'
    if key in ('Clear','Optic'):ob.visible_shadow=False
    return ob
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.import_scene.gltf(filepath=str(root/'assets/lamps.glb'))
for tag,meta in json.loads((root/'assets/names.json').read_text()).items():
    ob=finish(sc.objects[tag],tag[-1],meta['material'],meta['bevel'])
    ob['source']='Sculta / '+tag
    ob['nominal shell mm']=meta['t']
# The machined optics use radial profiles in a local vehicle frame.
def obj(tag,s,verts,faces,key,bev=0):
    data=bpy.data.meshes.new(tag+' '+s)
    data.from_pydata([((x-MID)*.001,y*(.001 if s=='R' else -.001),z*.001) for x,y,z in verts],[],faces)
    data.update()
    ob=bpy.data.objects.new(tag+'_'+s,data)
    return finish(ob,s,key,bev)
def projector(tag,s,xyz,radius):
    O=Vector(xyz)
    A=Vector((1,-.16,-.12)).normalized()
    U=Vector((.16,1,0)).normalized()
    V=A.cross(U).normalized()
    segments=72
    def part(name,profile,key,bev=0,hexagon=0,cap=False):
        v=[];f=[]
        for i,(x,r) in enumerate(profile):
            for j in range(segments):
                a=2*pi*j/segments
                k=1+hexagon*(cos(pi/6)/cos((a%(pi/3))-pi/6)-1)
                v.append(O+radius/22.*(A*x+(U*cos(a)+V*sin(a))*r*k))
        for i in range(len(profile)-int(cap)):
            for j in range(segments):
                a=i*segments+j;b=i*segments+(j+1)%segments
                f.append([a,b,(b+segments)%len(v),(a+segments)%len(v)])
        if cap:
            f.append(list(range(segments))[::-1])
            f.append(list(range(len(v)-segments,len(v))))
        return obj(tag+name,s,v,f,key,bev)
    part('Shield',[(-6,27),(-8,29),(-8,34),(-6,36),(5,40),(35,38),(49,33),(49,30),(21,25),(2,25)],'Graphite',.42,.84)
    part('Rim',[(-7.8,30),(-9.4,30.6),(-9.6,31.3),(-8.7,32.2),(-6,32.8),(-5,30)],'Bright',.12,.80)
    part('Barrel',[(-5,21),(-5,23),(-2,26),(0,28),(16,25),(19,20)],'Dark',.24,.41)
    part('Bezel',[(-4.82,20.3),(-6.1,21.35),(-5.75,22.5),(-3.45,22.8),(-3.15,20.91)],'Alloy',.08)
    # Aspheric front element, curved face, polished rim and plano rear.
    part('Lens',[(-11.5,1.2),(-11.33,3.5),(-10.8,7),(-9.9,10),(-8.6,13),(-7,16),
         (-4.5,19),(-2.2,21.5),(2,21.5),(3,20.4),(3,1.2)],'Optic',.09,cap=True)
    part('Reflector',[(4,20.5),(6,18.5),(12,14),(19,8),(22,4),(24,4),(23,13),(13,20),(8,23),(4,23)],'Iris',.12)
    part('Pupil',[(20,5.4),(22,8.8),(26,9)],'Cavity',.1,cap=True)
for s in sides:
    projector('Main',s,(367,581,518),22.8)
    projector('High',s,(479,704,554),21.4)
    verts=[]; faces=[]
    for rib in json.loads((root/'assets/flutes.json').read_text()):
        start=len(verts)
        verts.extend(rib)
        for i in range(3):
            a=start+i*5
            for j in range(5):
                k=(j+1)%5
                faces.append((a+j,a+k,a+k+5,a+j+5))
        faces.extend([list(range(start,start+5)),list(range(start+15,start+20))[::-1]])
    obj('Prisms',s,verts,faces,'Edge')
bpy.ops.object.select_all(action='DESELECT')
for o in head.all_objects:o.select_set(True)
bpy.context.view_layer.objects.active=sc.objects['Brow_L']
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=.0015,scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
bpy.data.orphans_purge(do_recursive=True)
def camera(tag,az,el,dist,width,aim):
    a,h=radians(az),radians(el)
    c=bpy.data.objects.new(tag,bpy.data.cameras.new(tag))
    bpy.data.collections['CAM_Rig'].objects.link(c)
    c.location=Vector(aim)+dist*Vector((-cos(a)*cos(h),-sin(a)*cos(h),sin(h)))
    c.rotation_euler=(Vector(aim)-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=36*dist/width
    c.data.sensor_fit='HORIZONTAL'
    return c
hero=sc.objects['CAM_ThreeQuarter']
detail=camera('CAM_Projectors',20,12,1.65,.56,(-1.858,-.650,.541))
macro=camera('CAM_CloseFit',-6.552,-1.512,8.,.33505,(-1.89260,-.67345,.53142))
macro.data.shift_x=.5-505.357/850.
macro.data.shift_y=(246.079-232)/850.
# Restrict small specular cards to the new optical assembly.
def card(tag,location,aim,width,height,power):
    data=bpy.data.lights.new(tag,'AREA')
    ob=bpy.data.objects.new(tag,data)
    bpy.data.collections['Studio'].objects.link(ob)
    ob.location=location
    ob.rotation_euler=(Vector(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
    data.shape='RECTANGLE'
    data.size=width
    data.size_y=height
    data.energy=power
    data.color=(.87,.94,1)
    ob.light_linking.receiver_collection=head
for sign,side in [(-1,'L'),(1,'R')]:
    aim=(-1.92,sign*.64,.528)
    card('Optical highlight '+side,(-3.6,sign*.97,1.06),aim,1.25,.178,10.6)
    card('Vertical card '+side,(-3.3,sign*.02,.67),aim,.095,.79,2.5)
lamp=sc.objects['Key']
# A light-link mask lets the body keep its original broad key while the glass
# sees the narrower studio sources and optical cards.
receivers=bpy.data.collections.new('Body key receivers')
for ob in sc.objects:
    if ob.type=='MESH' and not ob.name.startswith('Cover_'):receivers.objects.link(ob)
lamp.light_linking.receiver_collection=receivers
for tag in ('Ribbon','Kicker'):
    sc.objects[tag].light_linking.receiver_collection=receivers
glazing=bpy.data.collections.new('Cover reflection receivers')
for side,sign in [('L',-1),('R',1)]:
    glazing.objects.link(sc.objects['Cover_'+side])
    for i,(y,h,en) in enumerate([(1.88,.31,7.8),(2.17,.068,1.45)]):
        tag='Glass strip '+side+str(i)
        card(tag,(-3.27,sign*y,3.32),(-1.9,sign*.659,.53),3.5,h,en)
        sc.objects[tag].light_linking.receiver_collection=glazing
def render(cam,name,w,h,samples):
    sc.camera=cam
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.cycles.samples=samples
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
sc['Step']='00D | Twin projectors, daytime light guides and optical covers'
if '--check' in sys.argv:
    from inspect_fit import fit
    fit('L')
    sys.exit(0)
if test:
    render(detail,'sample',920,480,16)
    render(macro,'match',850,464,14)
    render(hero,'test',960,576,6)
else:
    render(hero,'00d',*HERO_RES,SAMPLES)
    sc.render.filepath='//../renders/00d.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'scenes/bianco-rosso_00d.blend'))
    render(detail,'detail',*MACRO_RES,DETAIL_SAMPLES)
    render(macro,'match',850,464,28)
    render(sc.objects['CAM_front'],'front',720,424,16)
    render(sc.objects['CAM_angle'],'angle',804,482,16)
    for groupkey in ('Light','Edge'):
        next(n for n in mats[groupkey].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=0.
    render(detail,'unlit',*MACRO_RES,26)

