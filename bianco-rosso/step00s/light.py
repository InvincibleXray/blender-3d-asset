"""Light car for games and simulators: blender -b scenes/bianco-rosso_00s.blend --python-exit-code 1 -P light.py -- 220000
Writes sim/bianco-rosso_light.glb. The source file is only read. Every moving part is its own node; each turns about its local Y (doors, steering) or Z (wheels, lids)."""
import bpy, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix
root = Path(__file__).resolve().parent; BUDGET = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 220000
sc = bpy.context.scene; O = sc.objects; sc.render.use_simplify = False; O['CAR_Control'].update_tag(); bpy.context.view_layer.update()
STUDIO = ('Cyclorama', 'Side card', 'Wheel card', 'Nose card', 'Tail card', 'Top card', 'Ceiling strip', 'Nose low', 'Tail low', 'Ground')
SKIP = ('Door_Jamb', 'Strut_',  'Brake_Line', 'Belt_Anchor', 'Lug', 'Prisms')                   # never seen at this size
MOVE = [f'Door_Hinge_{s}' for s in 'LR'] + ['Bonnet_Hinge', 'Engine_Cover_Hinge', 'Steering_Pivot'] + [f'Spin_{a}{s}' for a in ('Front', 'Rear') for s in 'LR'] + [f'Steer_Front{s}' for s in 'LR']
def group(o):
    p = o
    while p:
        if p.name in MOVE: return p.name
        if p.name.startswith('Knuckle_Rear'): return 'Axle_Rear'
        if p == O['CAR_Body']: return 'Body'
        p = p.parent
    return 'Axle_Rear'
def flat(s, m):
    """Plain value of a material input, also when a procedural texture feeds it."""
    if not s.is_linked: return s.default_value
    n = s.links[0].from_node
    if n.type == 'VALTORGB': e = [x.color[:] for x in n.color_ramp.elements]; c = np.mean(e, 0); return c if s.type == 'RGBA' else float(c[:3].mean())
    if n.type in ('MIX', 'MIX_RGB'):
        k = [i for i in n.inputs if i.type == s.type and i.enabled and i.name in ('A', 'B', 'Color1', 'Color2')]
        if k: v = [flat(i, m) for i in k]; return np.mean([list(q) for q in v], 0) if s.type == 'RGBA' else float(np.mean(v))
    if n.type == 'MAP_RANGE': return (n.inputs['To Min'].default_value + n.inputs['To Max'].default_value) / 2
    return m.diffuse_color[:] if s.type == 'RGBA' else s.default_value
CACHE = {}
def plain(m):
    if m is None: return None
    if m.name in CACHE: return CACHE[m.name]
    key = m.name.split('.0')[0]; b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None; em = next((n for n in m.node_tree.nodes if n.type == 'EMISSION'), None) if m.node_tree else None
    n = bpy.data.materials.new('G ' + key); n.use_nodes = True; q = n.node_tree.nodes['Principled BSDF']; img = next((x.image for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image), None) if m.node_tree else None
    if b:
        c = list(flat(b.inputs['Base Color'], m))[:3]; q.inputs['Base Color'].default_value = (*c, 1); q.inputs['Metallic'].default_value = flat(b.inputs['Metallic'], m); q.inputs['Roughness'].default_value = float(np.clip(flat(b.inputs['Roughness'], m), .04, 1))
        if flat(b.inputs['Coat Weight'], m) > .3: q.inputs['Coat Weight'].default_value = 1.; q.inputs['Coat Roughness'].default_value = .04
        e = flat(b.inputs['Emission Strength'], m)
        if e > 0: q.inputs['Emission Color'].default_value = (*list(flat(b.inputs['Emission Color'], m))[:3], 1); q.inputs['Emission Strength'].default_value = min(e, 3.)
        if flat(b.inputs['Transmission Weight'], m) > .3 or flat(b.inputs['Alpha'], m) < .95: q.inputs['Alpha'].default_value = .16 if 'lens' in key.lower() or 'clear' in key.lower() else .55; q.inputs['Base Color'].default_value = (.02, .022, .025, 1); q.inputs['Roughness'].default_value = .05; n.surface_render_method = 'BLENDED'
    elif 'lass' in key or 'lens' in key.lower() or 'clear' in key.lower(): q.inputs['Alpha'].default_value = .5; q.inputs['Base Color'].default_value = (.02, .022, .025, 1); q.inputs['Roughness'].default_value = .05; n.surface_render_method = 'BLENDED'
    if em and not b: q.inputs['Emission Color'].default_value = (*list(em.inputs[0].default_value)[:3], 1); q.inputs['Emission Strength'].default_value = min(em.inputs[1].default_value, 3.)
    if img: t = n.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; n.node_tree.links.new(t.outputs[0], q.inputs['Emission Color']); q.inputs['Emission Strength'].default_value = 1.
    CACHE[m.name] = n; return n

src = [o for o in O if o.type in ('MESH', 'CURVE') and not o.hide_render and not o.name.startswith(STUDIO) and not any(k in o.name for k in SKIP)]
for o in src:                                                                # single skins for body panels; the round shapes are re-reduced below
    if o.type == 'MESH' and o.material_slots and o.material_slots[0].name == 'Paint | Bianco':
        for m in o.modifiers: m.show_viewport = m.type == 'SUBSURF'
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); item = []
for o in src:
    e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, depsgraph=dg); me.calc_loop_triangles(); t = len(me.loop_triangles)
    if t: item.append([o.name, group(o), me, t, max(e.dimensions), o.matrix_world.copy()])
t = np.array([i[3] for i in item], float); w = t ** .5 * np.array([i[4] for i in item]) ** .8 * np.array([1.6 if i[1].startswith('Spin') or i[0].startswith(('Front_Bumper', 'Bonnet', 'Rear_Quarter', 'Front_Fender', 'Door_Panel', 'Roof')) else 1. for i in item])
lo, hi = 0., 1e9
for _ in range(60): k = (lo + hi) / 2; lo, hi = (k, hi) if np.minimum(t, w * k).sum() < BUDGET else (lo, k)
goal = np.minimum(t, np.maximum(w * lo, 24)); new = bpy.data.scenes.new('Light'); part = {}
for (n, g, me, tt, _, M), a in zip(item, goal):
    x = bpy.data.objects.new('L_' + n, me); new.collection.objects.link(x); me.transform(M); x.matrix_world = Matrix.Identity(4)
    if M.determinant() < 0: me.flip_normals()
    if a < tt * .97: d = x.modifiers.new('d', 'DECIMATE'); d.ratio = a / tt; d.use_collapse_triangulate = True
    part.setdefault(g, []).append(x)
bpy.context.window.scene = new; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
frame = {g: (O[g + '_Base'].matrix_world.copy() if g in MOVE else Matrix.Identity(4)) for g in part}
rootn = bpy.data.objects.new('CAR', None); new.collection.objects.link(rootn); node = {}; total = 0
def make(name, parent, M):
    for k in (name, name + '_Base'):                                         # the rig in the source file uses the same names
        if k in bpy.data.objects: bpy.data.objects[k].name = 'src_' + k
    a = bpy.data.objects.new(name + '_Base', None); b = bpy.data.objects.new(name, None)
    for q in (a, b): new.collection.objects.link(q)
    a.parent = parent; a.matrix_basis = parent_inv(parent) @ M; b.parent = a; bpy.context.view_layer.update(); return b
def parent_inv(p): return p.matrix_world.inverted()
for g in ['Body', 'Axle_Rear'] + [m for m in MOVE if m.startswith('Steer_')] + [m for m in MOVE if not m.startswith('Steer_')]:
    if g not in frame: continue
    par = rootn if g in ('Body', 'Axle_Rear') or g.startswith(('Steer_', 'Spin_Rear')) else node['Steer_' + g[5:]] if g.startswith('Spin_Front') else node['Body']
    node[g] = make(g, par, frame[g])
for g, xs in part.items():
    mats, V, F, MI, UV = [], [], [], [], []; base = 0
    for x in xs:
        me = bpy.data.meshes.new_from_object(x.evaluated_get(dg)); me.calc_loop_triangles(); nv, nt = len(me.vertices), len(me.loop_triangles)
        v = np.empty(nv * 3); me.vertices.foreach_get('co', v); f = np.empty(nt * 3, int); me.loop_triangles.foreach_get('vertices', f); mi = np.empty(nt, int); me.loop_triangles.foreach_get('material_index', mi)
        lp = np.empty(nt * 3, int); me.loop_triangles.foreach_get('loops', lp); uv = np.zeros(len(me.loops) * 2)
        if me.uv_layers.active: me.uv_layers.active.data.foreach_get('uv', uv)
        UV.append(uv.reshape(-1, 2)[lp]); slot = []
        for m in (me.materials or [None]):
            p = plain(m)
            if p not in mats: mats.append(p)
            slot.append(mats.index(p))
        V.append(v.reshape(-1, 3)); F.append(f.reshape(-1, 3) + base); MI.append(np.array(slot)[np.clip(mi, 0, len(slot) - 1)]); base += nv
    V, F, MI = np.concatenate(V), np.concatenate(F), np.concatenate(MI); total += len(F); me = bpy.data.meshes.new('M_' + g); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('material_index', MI)
    me.uv_layers.new(name='UV').data.foreach_set('uv', np.concatenate(UV).ravel())
    for m in mats: me.materials.append(m)
    me.transform(frame[g].inverted()); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new('M_' + g, me); new.collection.objects.link(o); o.parent = node[g]
for xs in part.values():
    for x in xs: bpy.data.objects.remove(x)
out = root / 'sim/bianco-rosso_light.glb'; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_active_scene=True, export_animations=False, export_yup=True, export_apply=False, export_cameras=False, export_lights=False)
print('LIGHT triangles', int(t.sum()), '->', total, 'nodes', len(node), 'materials', len(CACHE), 'MB', round(out.stat().st_size / 1e6, 1))
