"""Read-only checks against the saved scene. Run in Blender after opening 00B."""
from pathlib import Path
from mathutils import Vector
import bpy, json
root=Path(__file__).resolve().parent
sc=bpy.context.scene
qa=json.loads((root/'renders/qa.json').read_text())
assert qa['qa_pass']
assert {o.name for o in sc.objects if o.type=='MESH'}=={'Tyre_FrontR','Tyre_FrontL','Rim_FrontR','Rim_FrontL','Bonnet','Fender_L','Fender_R','Ground'}
assert all(not o.library and not o.data.library for o in sc.objects)
for n in ['Bonnet','Fender_L','Fender_R']:
    ob=sc.objects[n]
    assert all(len(p.vertices)==4 for p in ob.data.polygons)
    assert all(m.show_render for m in ob.modifiers)
    checks=qa['parts'][n]['objects'][n]
    assert not any(checks[k] for k in ['boundary_edges','nonmanifold_edges','zero_length_edges','duplicate_verts','inconsistent_normals_edges','degenerate_faces','loose_verts','uv_zero_area_faces'])
    print(n,len(ob.data.polygons),'base quads',checks['faces'],'evaluated faces')
left,right=[sc.objects['Fender_'+s] for s in ('L','R')]
assert len(left.data.vertices)==len(right.data.vertices)
err=max(((left.matrix_world@v.co)*Vector((1,-1,1))-(right.matrix_world@w.co)).length for v,w in zip(left.data.vertices,right.data.vertices))
assert err<.000005,err
for side,sign in [('L',-1),('R',1)]:
    t=sc.objects['Tyre_Front'+side]
    assert (t.location-Vector((-1.22,.834*sign,.3275))).length<.00001
    assert abs(t.location.z-t.dimensions.z*.5)<.00001
print('PASS | Three editable panels. Reflection symmetry deviation in mm',round(err*1000,6))
print('All objects and their geometry local. Active view',sc.camera.name)

