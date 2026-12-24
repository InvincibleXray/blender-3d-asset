"""Interference analysis on the actual evaluated surfaces."""
import bpy,sys,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.path[:0]=['C:/Users/A/AgentSkillsLibrary/blender/blender-asset-qa/scripts','C:/Users/A/AgentSkillsLibrary/blender/blender-scene-setup/scripts']
import qa_check,scene_audit
root=Path(__file__).resolve().parent
def fit(side,final=False):
    dg=bpy.context.evaluated_depsgraph_get()
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.get('stage')=='00D' and o.name.endswith('_'+side)]
    names=[o.name for o in obs]
    qa=qa_check.run(objects=names,profile='render',eps=.00010,tol=.002)
    print('QA',side,qa['errors'],qa['warnings'][:7],flush=True)
    spatial={}
    ext=['Fender_'+side,'Bonnet','Bumper']
    for ob in obs+[sc.objects[n] for n in ext]:
        ev=ob.evaluated_get(dg)
        me=ev.to_mesh()
        try:
            pts=[ev.matrix_world@v.co for v in me.vertices]
            spatial[ob.name]=BVHTree.FromPolygons(pts,[tuple(p.vertices) for p in me.polygons])
        finally:ev.to_mesh_clear()
    cover='Cover_'+side
    clashes={}
    for a in names:
        for b in ext+[cover]:
            if a==b:continue
            count=len(spatial[a].overlap(spatial[b]))
            if count:clashes[a+' / '+b]=count
    print('CLASH',clashes,flush=True)
    qa['clashes']=clashes
    (root/f'renders/qa_{side}.json').write_text(json.dumps(qa,indent=2,default=str))
    return qa

