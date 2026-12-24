"""Reopen the 00C .blend in Blender and compare the approved panel geometry."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
out=root/'renders'
sys.path.insert(0,'C:/Users/A/AgentSkillsLibrary/blender/blender-asset-qa/scripts')
import qa_check
sc=bpy.context.scene
qa=json.loads((out/'qa.json').read_text())
assert qa['qa_pass'] and not qa['intersections']
keep=['Tyre_FrontR','Tyre_FrontL','Rim_FrontR','Rim_FrontL','Bonnet','Fender_L','Fender_R']
assert {o.name for o in sc.objects if o.type=='MESH'}==set(keep+['Ground']+list(qa['parts']))
assert all(not o.library and not o.data.library for o in sc.objects)
assert sc.camera.name=='CAM_ThreeQuarter'
for n,q in qa['parts'].items():
    ob=sc.objects[n]
    assert all(len(p.vertices)==4 for p in ob.data.polygons)
    assert all(m.show_render for m in ob.modifiers)
    checks=q['objects'][n]
    assert not any(checks[k] for k in ['boundary_edges','nonmanifold_edges','zero_length_edges','duplicate_verts','inconsistent_normals_edges','degenerate_faces','loose_verts','uv_zero_area_faces']), n
    print(n,len(ob.data.polygons),'base quads',checks['faces'],'evaluated faces')
    if n.endswith('_L'):
        right=sc.objects[n[:-1]+'R']
        err=max(((ob.matrix_world@v.co)*Vector((1,-1,1))-(right.matrix_world@w.co)).length for v,w in zip(ob.data.vertices,right.data.vertices))
        assert err<.000005,err
with bpy.data.libraries.load(str(root.parent/'step00b/scenes/bianco-rosso_00b.blend'),link=False) as (src,dst):
    dst.objects=keep[:]
for b in dst.objects:sc.collection.objects.link(b)
bpy.context.view_layer.update()
for name,b in zip(keep,dst.objects):
    a=sc.objects[name]
    assert len(a.data.vertices)==len(b.data.vertices) and len(a.data.polygons)==len(b.data.polygons)
    assert a.matrix_world==b.matrix_world,(name,a.matrix_world,b.matrix_world)
    assert all(v.co==w.co for v,w in zip(a.data.vertices,b.data.vertices)), name
    assert [m.type for m in a.modifiers]==[m.type for m in b.modifiers]
for b in dst.objects:sc.collection.objects.unlink(b)
print('Approved parts match original transforms, vertices and modifier types.')
print('Editable front pieces',len(qa['parts']),'grille cells',sc.objects['Grille']['cells'])
print('Assembly clearances in millimetres',qa['clearances_mm'])
assembly=qa_check.run(objects=list(qa['parts']),profile='render',max_tris=800000)
(out/'assembly.json').write_text(json.dumps(assembly,indent=2,default=str))
print('Assembly errors',assembly['errors'],'warnings',assembly['warnings'])
assert assembly['pass']
print('PASS | All scene objects local, 00A and 00B preserved. Active camera',sc.camera.name)
