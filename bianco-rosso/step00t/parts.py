"""Shared helpers of 00T: materials, raised lettering, putting parts on the car."""
import bpy, bmesh, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'step00s'))
import susp, rig
STAGE = '00T'; FONT = 'C:/Windows/Fonts/seguibl.ttf'

def bench():
    """An empty scene to work in, so the whole car is not worked out again at every step."""
    s = bpy.data.scenes.get('_bench') or bpy.data.scenes.new('_bench'); return s
def worked(o):
    """Finished mesh of an object lying on the bench."""
    v = bench().view_layers[0]; v.update(); return bpy.data.meshes.new_from_object(o.evaluated_get(v.depsgraph))

def material(name, colour, rough=.35, metal=0., spread=0., scale=60., bump=0., **k):
    """Plain surface whose roughness wanders by +-spread; bump = height of the cast grain in metres."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*colour, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    if spread or bump:
        c, t = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeTexNoise'); L.new(c.outputs['Object'], t.inputs['Vector']); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 5
    if spread:
        r = N.new('ShaderNodeMapRange'); L.new(t.outputs[0], r.inputs['Value']); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = .3, .7; r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = rough - spread, rough + spread; L.new(r.outputs[0], b.inputs['Roughness'])
    if bump:
        g = N.new('ShaderNodeTexNoise'); L.new(c.outputs['Object'], g.inputs['Vector']); g.inputs['Scale'].default_value = 900; q = N.new('ShaderNodeBump'); q.inputs['Distance'].default_value = bump; q.inputs['Strength'].default_value = .5; L.new(g.outputs[0], q.inputs['Height']); L.new(q.outputs[0], b.inputs['Normal'])
    m.diffuse_color = (*colour, 1); return m
def turned(hub):
    """Machined steel with fine rings round the wheel axle of `hub`, worn a little unevenly by the pads."""
    m = material(f'Brake disc | steel {hub.name[4:]}', (.52, .52, .53), .30, 1.); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    c = N.new('ShaderNodeTexCoord'); c.object = hub; s = N.new('ShaderNodeSeparateXYZ'); L.new(c.outputs['Object'], s.inputs[0]); v = N.new('ShaderNodeCombineXYZ'); L.new(s.outputs['X'], v.inputs['X']); L.new(s.outputs['Z'], v.inputs['Y']); r = N.new('ShaderNodeVectorMath'); r.operation = 'LENGTH'; L.new(v.outputs[0], r.inputs[0])
    fine, wide = [N.new('ShaderNodeTexNoise') for _ in 'ab']
    for t, sc, d in ((fine, 4200, 2), (wide, 45, 1)): t.noise_dimensions = '1D'; L.new(r.outputs['Value'], t.inputs['W']); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = d
    q = N.new('ShaderNodeBump'); q.inputs['Distance'].default_value = .00003; q.inputs['Strength'].default_value = .16; L.new(fine.outputs[0], q.inputs['Height']); L.new(q.outputs[0], b.inputs['Normal'])
    a = N.new('ShaderNodeMapRange'); L.new(wide.outputs[0], a.inputs['Value']); a.inputs['From Min'].default_value, a.inputs['From Max'].default_value, a.inputs['To Min'].default_value, a.inputs['To Max'].default_value = .3, .7, .27, .33; L.new(a.outputs[0], b.inputs['Roughness'])
    b.inputs['Anisotropic'].default_value = .5; return m

def text(body, width=None, height=None, spacing=1.05, bevel=.012, font=FONT):
    """Raised letters centred on the origin, reading along +x, z from 0 (back) to 1 (front). Sized by width or height."""
    c = bpy.data.curves.new('_t', 'FONT'); c.body = body; c.font = bpy.data.fonts.load(font, check_existing=True); c.align_x = c.align_y = 'CENTER'; c.size = 1; c.extrude = .08; c.bevel_depth = bevel; c.bevel_resolution = 1; c.offset = -bevel; c.space_character = spacing; c.resolution_u = 8
    o = bpy.data.objects.new('_t', c); bench().collection.objects.link(o); me = worked(o); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    lo, hi = [[f(v.co[i] for v in me.vertices) for i in range(3)] for f in (min, max)]; s = width / (hi[0] - lo[0]) if width else height / (hi[1] - lo[1])
    for v in me.vertices: v.co = ((v.co.x - (lo[0] + hi[0]) / 2) * s, (v.co.y - (lo[1] + hi[1]) / 2) * s, (v.co.z - lo[2]) / (hi[2] - lo[2]))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=s * 1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=s * 1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.clear(); return me
def warp(me, f):
    for v in me.vertices: v.co = f(*v.co)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me

def finish(me, mats, angle=.6):
    k = [f.material_index for f in me.polygons]; me.materials.clear(); [me.materials.append(m) for m in (mats if isinstance(mats, (list, tuple)) else [mats])]        # clear() also wipes the numbers on the faces
    for f, i in zip(me.polygons, k): f.material_index = i if i < len(me.materials) else 0
    me.shade_smooth(); me.set_sharp_from_angle(angle=angle); return me
def put(name, me, mats, parent, col, angle=.6):
    """Give an existing part its new shape (same place in the tree) or add a new one. The mesh is in world coordinates."""
    finish(me, mats, angle); o = bpy.data.objects.get(name)
    if o: me.transform(o.matrix_world.inverted()); o.data = me; o.modifiers.clear(); o['reshaped'] = STAGE
    else: o = bpy.data.objects.new(name, me); col.objects.link(o); o['stage'] = STAGE; rig.hang(o, parent)
    me.name = name; return o
