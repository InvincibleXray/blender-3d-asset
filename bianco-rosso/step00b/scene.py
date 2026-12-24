"""Build only the three front skins. Keep the approved axle as a separate reference."""
from pathlib import Path
import bpy, bmesh, sys, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from itertools import combinations
root=Path(__file__).resolve().parent
out=root/'renders'
skill=Path('C:/Users/A/AgentSkillsLibrary/blender')
sys.path[:0]=[str(root),str(skill/'blender-asset-qa/scripts'),str(skill/'blender-scene-setup/scripts')]
import qa_check,scene_audit
from panels import grids
from config import *
test='--test' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1.0
sc.unit_settings.length_unit='MILLIMETERS'
sc.render.engine='CYCLES'
sc.cycles.samples=6 if test else SAMPLES
sc.cycles.max_bounces=5
sc.cycles.use_denoising=True
sc.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='CUDA'
if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Charcoal surround')
sc.world.use_nodes=True
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.115,.13,.17,1)
def group(name):
    g=bpy.data.collections.new(name)
    sc.collection.children.link(g)
    return g
panels=group('00B  |  Bonnet and front fenders')
rig=group('CAM_Rig')
stud=group('Studio')
wheels=group('00A  |  Approved front wheel gauges')
def add(name,data,col):
    o=bpy.data.objects.new(name,data)
    col.objects.link(o)
    return o
def point(o,pos,target):
    o.location=pos
    o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def cam(tag,az,el,d,aim,lens):
    a,h=math.radians(az),math.radians(el)
    pos=Vector(aim)+d*Vector((-math.cos(a)*math.cos(h),-math.sin(a)*math.cos(h),math.sin(h)))
    c=add(tag,bpy.data.cameras.new(tag),rig)
    point(c,pos,aim)
    c.data.sensor_fit='HORIZONTAL'
    c.data.lens=lens
    return c
hero=cam('CAM_ThreeQuarter',HERO_YAW,HERO_ALT,4.62,(-1.32,-.148,.465),HERO_LENS)
isolated=cam('CAM_OnlyPanels',-23,37,4.33,(-1.41,.103,.605),61)
sc.camera=hero
# Cropped press cameras from corresponding landmarks, with no view-dependent scaling of the mesh.
refs=json.loads((root/'reference/fit.json').read_text())['cameras']
pairs={}
for name,(az,el,cx,cy,k,dist),(x,y,w,h) in zip(['plan','front','angle'],refs,
        [(-6,-10,510,600),(3,-4,720,424),(12,102,804,482)]):
    c=cam('CAM_'+name,az,el,dist/1000,(0,0,.55),36*k*dist/w)
    c.data.shift_x=.5-(cx-x)/w
    c.data.shift_y=(cy-y-h/2)/w
    pairs[name]=(c,w,h)
def paint(name,color,rough,metal=0,coat=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    m.diffuse_color=bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Coat Weight'].default_value=coat
    bs.inputs['Coat Roughness'].default_value=.185
    return m
satin=paint('Satin silver study',(.49,.51,.535),.275,.38,.34)
floor=paint('Graphite floor',(.014,.017,.024),.56,.09)
def light(tag,pos,aim,watts,width,depth,rgb):
    l=add(tag,bpy.data.lights.new(tag,'AREA'),stud)
    l.data.energy=watts*POWER
    l.data.color=rgb
    l.data.shape='RECTANGLE'
    l.data.size=width
    l.data.size_y=depth
    point(l,pos,aim)
target=(-1.48,0,.47)
light('Key',(-2.86,-2.34,3.65),target,165,3.25,1.15,(1,.953,.908))
light('Ribbon',(-.38,1.6,2.65),target,119,3.3,.38,(.85,.92,1))
light('Fender strip',(.88,-1.78,1.34),target,82,2.15,.25,(.79,.88,1))
light('Kicker',(-3.25,2.1,1.3),target,78,1.85,.58,(.95,.97,1))
light('Wall wash',(.82,.5,2.6),(.72,.32,0),98,3.9,1.1,(.68,.78,1))
bpy.ops.mesh.primitive_plane_add(size=120)
ground=bpy.context.object
ground.name='Ground'
for g in list(ground.users_collection):g.objects.unlink(ground)
stud.objects.link(ground)
ground.data.materials.append(floor)
with bpy.data.libraries.load(str(BASE/'scenes/bianco-rosso_00a.blend'),link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith(('Tyre_Front','Rim_Front'))]
for ob in dst.objects:wheels.objects.link(ob)
assert len(wheels.objects)==4
bpy.ops.import_scene.gltf(filepath=str(root/'assets/front.glb'))
def restore(tag,rows):
    # Pair the two surfaces of Sculta's thickened sheet at every known station.
    # Its mid-surface becomes the editable all-quad Blender control mesh.
    o=bpy.data.objects[tag]
    cloud={tuple(round(x,7) for x in o.matrix_world@v.co) for v in o.data.vertices}
    kd=KDTree(len(cloud))
    for i,p in enumerate(cloud):kd.insert(p,i)
    kd.balance()
    verts=[]
    for row in rows:
        for x,y,z in row:
            pt=Vector(((x-MID)*.001,y*.001,z*.001))
            near=kd.find_range(pt,PANEL_THICKNESS*.0005+.000003)
            mid=min(((a[0]+b[0])*.5 for a,b in combinations(near,2)),key=lambda v:(v-pt).length)
            assert (mid-pt).length<.000002,(tag,mid,pt)
            verts.append(mid)
    m,n=len(rows),len(rows[0])
    faces=[]
    for i in range(m-1):
        for j in range(n-1):
            k=i*n+j
            quad=(k,k+n,k+n+1,k+1)
            faces.append(quad[::-1] if tag=='Fender_L' else quad)
    mesh=bpy.data.meshes.new(tag+' | quad skin')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(satin)
    o.data=mesh
    for g in list(o.users_collection):g.objects.unlink(o)
    panels.objects.link(o)
    uv=mesh.uv_layers.new(name='Panel layout')
    for p in mesh.polygons:
        p.use_smooth=True
        for k in p.loop_indices:
            i,j=divmod(mesh.loops[k].vertex_index,n)
            uv.data[k].uv=(i/(m-1),j/(n-1))
    sub=o.modifiers.new('Continuous surface','SUBSURF')
    sub.levels=sub.render_levels=SUBDIV
    sub.boundary_smooth='PRESERVE_CORNERS'
    thick=o.modifiers.new('Inward return','SOLIDIFY')
    thick.thickness=PANEL_THICKNESS/1000
    thick.offset=-1
    thick.use_even_offset=True
    be=o.modifiers.new('Rolled edges','BEVEL')
    be.width=EDGE_RADIUS/1000
    be.segments=3
    be.angle_limit=math.radians(48)
    be.harden_normals=True
    weld=o.modifiers.new('Corner cleanup','WELD')
    weld.merge_threshold=.000012
    weld.mode='CONNECTED'
    for prop in list(o.keys()):del o[prop]
    o['source']='Sculta section pairs / editable quad skin'
    o['step']='00B'
for tag,rows in grids().items():restore(tag,rows)
bpy.ops.object.select_all(action='DESELECT')
for o in panels.objects:o.select_set(True)
bpy.context.view_layer.objects.active=panels.objects['Bonnet']
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.update()
bpy.data.orphans_purge(do_recursive=True)
# Test separate loose panels independently, then test inter-part clearance.
def check():
    qa={}
    for ob in panels.objects:
        q=qa_check.run(objects=[ob.name],profile='render')
        print(ob.name,q['errors'],q['warnings'],flush=True)
        qa[ob.name]=q
    dg=bpy.context.evaluated_depsgraph_get()
    spatial={}
    for ob in list(panels.objects)+[w for w in wheels.objects if w.name.startswith('Tyre')]:
        ev=ob.evaluated_get(dg)
        me=ev.to_mesh()
        try:
            verts=[ev.matrix_world@v.co for v in me.vertices]
            spatial[ob.name]=(BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in me.polygons]),verts)
        finally:ev.to_mesh_clear()
    gap={}
    for a,b in combinations(spatial,2):
        one,va=spatial[a]
        two,vb=spatial[b]
        assert not one.overlap(two),(a,b)
        gap[a+' / '+b]=round(1000*min(min(two.find_nearest(p)[3] for p in va),min(one.find_nearest(p)[3] for p in vb)),2)
    print('CLEARANCES',gap,flush=True)
    ok=all(q['pass'] for q in qa.values())
    (out/'qa.json').write_text(json.dumps(dict(qa_pass=ok,parts=qa,clearances_mm=gap),default=str,indent=2))
    assert ok
if not test:check()
if "--check" in sys.argv:sys.exit(0)
def render(c,w,h,name):
    sc.camera=c
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
if test:
    render(hero,960,576,'test')
    render(*pairs['angle'],'test_angle')
else:
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                sp=a.spaces.active
                sp.region_3d.view_perspective='CAMERA'
                sp.region_3d.view_location=target
                sp.region_3d.view_distance=3.5
                sp.overlay.show_overlays=False
                sp.shading.color_type='MATERIAL'
                sp.shading.light='STUDIO'
                sp.shading.show_cavity=True
    sc['Step']='00B | Three removable panels only. Wheel gauges from 00A.'
    sc['Design datum']='1040 mm front overhang estimate from 00A'
    render(hero,*RESOLUTION,'00b')
    sc.render.filepath='//../renders/00b.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'scenes/bianco-rosso_00b.blend'))
    (out/'audit.json').write_text(json.dumps(scene_audit.run(),indent=2,default=str))
    sc.cycles.samples=10
    for name,inputs in pairs.items():render(*inputs,name)
    wheels.hide_render=True
    render(isolated,1360,830,'panels')

