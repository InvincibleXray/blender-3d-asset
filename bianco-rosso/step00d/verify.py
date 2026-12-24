"""Verify the saved step against the approved static assembly in Blender 5.3."""
import bpy,sys,json
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from inspect_fit import fit,scene_audit
from config import PREVIOUS
from mathutils import Vector
from mathutils.kdtree import KDTree
sc=bpy.context.scene
assert sc.camera.name=='CAM_ThreeQuarter'
assert all(not o.library and not o.data.library for o in sc.objects)
audit=scene_audit.run()
(root/'renders/audit.json').write_text(json.dumps(audit,indent=2,default=str))
assert audit['ok']
base=[o.name for o in sc.objects if o.type=='MESH' and o.get('stage')!='00D']
assert len(base)==30
with bpy.data.libraries.load(str(PREVIOUS),link=False) as (src,dst):
    dst.objects=base[:]
for o in dst.objects:sc.collection.objects.link(o)
bpy.context.view_layer.update()
for name,ref in zip(base,dst.objects):
    ob=sc.objects[name]
    assert ob.matrix_world==ref.matrix_world and len(ob.data.vertices)==len(ref.data.vertices),name
    assert all(a.co==b.co for a,b in zip(ob.data.vertices,ref.data.vertices))
    assert [m.type for m in ob.modifiers]==[m.type for m in ref.modifiers]
    assert ob.hide_render==(name.startswith('Pocket_') or ref.hide_render)
for ob in dst.objects:sc.collection.objects.unlink(ob)
bpy.context.view_layer.update()
print('Approved 00C geometry unmodified. Temporary pocket inserts hidden.',flush=True)
checks={}
for s in ('L','R'):
    q=fit(s,True)
    bad=[]
    for n,data in q['objects'].items():
        for k in ['nonmanifold_edges','boundary_edges','zero_length_edges','duplicate_verts','loose_verts','degenerate_faces','inside_out_islands','inconsistent_normals_edges','uv_zero_area_faces']:
            if data[k]:bad.append([n,k,data[k]])
    checks[s]=dict(passed=q['pass'],clashes=q['clashes'],part_count=len(q['objects']),issues=bad)
errors=[]
for ob in sc.objects:
    if ob.get('stage')!='00D' or not ob.name.endswith('_L'):continue
    right=sc.objects[ob.name[:-1]+'R']
    assert len(ob.data.vertices)==len(right.data.vertices)
    kd=KDTree(len(right.data.vertices))
    for i,v in enumerate(right.data.vertices):kd.insert(right.matrix_world@v.co,i)
    kd.balance()
    delta=max(kd.find((ob.matrix_world@v.co)*Vector((1,-1,1)))[2] for v in ob.data.vertices)
    errors.append(delta*1000)
ok=all(c['passed'] and not c['clashes'] and not c['issues'] for c in checks.values()) and max(errors)<.005
result=dict(qa_pass=ok,lights=checks,symmetry_error_mm=max(errors),approved_geometry_unchanged=True)
(root/'renders/qa.json').write_text(json.dumps(result,indent=2))
print(result,flush=True)
assert ok
print('PASS | Both lights checked. No clashes with lens covers or approved panels.')
