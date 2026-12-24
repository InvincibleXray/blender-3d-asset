"""Blender-side helpers shared by stages 0H onward (run inside Blender 5.3)."""
import bpy, json, sys
from pathlib import Path
from math import radians
from mathutils import Vector

def open_stage(root, previous, output, stage, folder):
    sc = bpy.context.scene
    assert root.name == folder and Path(bpy.data.filepath).resolve() == Path(previous).resolve()
    assert Path(output).resolve() != Path(previous).resolve() and Path(output).parent == root / 'scenes'
    assert not any(o.get('stage') == stage for o in sc.objects), f'source already contains {stage} parts'
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == 'CUDA'
    if any(d.use for d in prefs.devices):
        sc.cycles.device = 'GPU'
    sc.render.use_persistent_data = '--test' in sys.argv      # test shots reuse the loaded scene
    return sc

def group(name, parent=None):
    g = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(g)
    return g

def material(name, color, rough, metal=0., coat=0., spec=None):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    n = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = (*color, 1.)
    m.diffuse_color = (*color, 1.)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    n.inputs['Coat Weight'].default_value = coat
    if spec is not None:
        n.inputs['Specular IOR Level'].default_value = spec
    return m, n

def glass_material(name, tint, glow=.09, rng=(-.1, .9), sky=(.78, .83, .88)):
    """Transmissive tinted glass with a soft shader sky gradient (no hard light edges)."""
    m, n = material(name, tint, .015)
    n.inputs['IOR'].default_value = 1.52
    n.inputs['Transmission Weight'].default_value = 1.
    nt = m.node_tree
    tco = nt.nodes.new('ShaderNodeTexCoord'); tco.location = (-900, -500)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-700, -500)
    nt.links.new(tco.outputs['Reflection'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-500, -500)
    mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = rng
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (-500, -700)
    lw.inputs['Blend'].default_value = .35
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'ADD'; a.location = (-300, -700)
    nt.links.new(lw.outputs['Fresnel'], a.inputs[0]); a.inputs[1].default_value = .25
    b = nt.nodes.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.location = (-150, -600)
    nt.links.new(mr.outputs['Result'], b.inputs[0]); nt.links.new(a.outputs[0], b.inputs[1])
    c = nt.nodes.new('ShaderNodeMath'); c.operation = 'MULTIPLY'; c.location = (0, -600)
    nt.links.new(b.outputs[0], c.inputs[0]); c.inputs[1].default_value = glow
    n.inputs['Emission Color'].default_value = (*sky, 1)
    nt.links.new(c.outputs[0], n.inputs['Emission Strength'])
    return m, n

def skin(name, rows, mat, thick, coll, stage, uvs=None, bevel=True, receivers=True, subdiv=2, offset=-1, extra=()):
    """0B method: quad control mesh + Subsurf + Solidify (+ rolled-edge Bevel).
    extra: more grids welded to this one where they share boundary points (one continuous panel)."""
    m_, n_ = len(rows), len(rows[0])
    verts = [Vector(p) for r in rows for p in r]
    faces = [(i * n_ + j, (i + 1) * n_ + j, (i + 1) * n_ + j + 1, i * n_ + j + 1) for i in range(m_ - 1) for j in range(n_ - 1)]
    for g in extra:
        o_, gm, gn = len(verts), len(g), len(g[0])
        verts += [Vector(p) for r in g for p in r]
        faces += [(o_ + i * gn + j, o_ + (i + 1) * gn + j, o_ + (i + 1) * gn + j + 1, o_ + i * gn + j + 1) for i in range(gm - 1) for j in range(gn - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    if extra:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh); bm.free()
    mesh.update()
    if sum(p.normal.z * p.area for p in mesh.polygons) < 0 and abs(sum(p.normal.z * p.area for p in mesh.polygons)) > 1e-9:
        mesh.flip_normals()
    mesh.materials.append(mat)
    layer = mesh.uv_layers.new(name='Panel layout')
    for p in mesh.polygons:
        p.use_smooth = True
        for k in p.loop_indices:
            v = mesh.vertices[mesh.loops[k].vertex_index].co
            layer.data[k].uv = (v.x, v.y) if extra else (uvs(*divmod(mesh.loops[k].vertex_index, n_)) if uvs else
                                                       tuple(c / (q - 1) for c, q in zip(divmod(mesh.loops[k].vertex_index, n_), (m_, n_))))
    o = bpy.data.objects.new(name, mesh)
    coll.objects.link(o)
    if receivers:
        bpy.data.collections['Body key receivers'].objects.link(o)
    sub = o.modifiers.new('Continuous surface', 'SUBSURF')
    sub.levels = sub.render_levels = subdiv
    sub.boundary_smooth = 'PRESERVE_CORNERS'
    th = o.modifiers.new('Inward return', 'SOLIDIFY')
    th.thickness = thick / 1000
    th.offset = offset
    th.use_even_offset = True
    if bevel:
        be = o.modifiers.new('Rolled edges', 'BEVEL')
        be.width = .00016
        be.segments = 3
        be.angle_limit = radians(48)
        be.harden_normals = True
    o['stage'] = stage
    o['source'] = 'geometry.py grid / editable quad skin (Sculta sheet = watertight check)'
    return o

def flip_outward(o, side_axis=None):
    """Make normals point away from the car centre plane (for side panels)."""
    me = o.data
    s = sum((p.center.y * p.normal.y) * p.area for p in me.polygons)
    if s < 0:
        me.flip_normals()

def tube(name, spec, mat, coll, stage, receivers=True):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = spec['r'] / 1000
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    for pts in spec['splines']:
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (*q, 1.)
        sp.use_cyclic_u = spec['closed']
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    if receivers:
        bpy.data.collections['Body key receivers'].objects.link(o)
    o['stage'] = stage
    return o

def camera(tag, loc, aim, lens, w, h, stage, ortho=0.):
    c = bpy.data.objects.new(tag, bpy.data.cameras.new(tag))
    bpy.data.collections['CAM_Rig'].objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(aim) - c.location).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.sensor_fit = 'HORIZONTAL'
    if ortho:
        c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
    c['res'] = (w, h)
    c['stage'] = stage
    return c

def exclude_from_studio(objs):
    """Add glass objects to the 0G exclude-only receiver set used by the unlinked studio lights."""
    shade = bpy.data.collections['Light link  |  exclude windscreen']
    for o in objs:
        shade.objects.link(o)
        shade.collection_objects[len(shade.objects) - 1].light_linking.link_state = 'EXCLUDE'

def render(cam, path, w, h, samples):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)

def save(output, hero, res, samples, rel):
    sc = bpy.context.scene
    sc.camera = hero
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = rel
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    sc.render.use_persistent_data = True                     # faster follow-up renders (set after saving)
    print('STAGE SAVED', flush=True)
    if '--save-only' in sys.argv:                            # quick QA loop without renders
        sys.exit(0)

def loft(name, spec, mat, coll, stage, subdiv=1, sharp=None, receivers=True, smooth=True):
    """Closed solid through a list of closed rings (geo.loft_data). Rings that collapse to a line or a point are welded.
    sharp: angle in degrees for hard edges (used with subdiv=0)."""
    import bmesh
    R = spec['rings']; n = len(R[0])
    verts = [Vector(p) for r in R for p in r]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]
    if spec.get('loop'):                                     # ring of sections, e.g. a tyre
        q = (len(R) - 1) * n; faces += [(q + j, q + (j + 1) % n, (j + 1) % n, j) for j in range(n)]
    if spec['caps'][0]: faces.append(tuple(range(n))[::-1])
    if spec['caps'][1]: faces.append(tuple(range((len(R) - 1) * n, len(R) * n)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new('Panel layout')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x + l.vert.co.z * .3, l.vert.co.y + l.vert.co.z * .7)
        f.smooth = smooth
    bm.to_mesh(me); bm.free(); me.update()
    me.materials.append(mat)
    if sharp is not None: me.set_sharp_from_angle(angle=radians(sharp))
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if receivers: bpy.data.collections['Body key receivers'].objects.link(o)
    if subdiv:
        s = o.modifiers.new('Continuous surface', 'SUBSURF'); s.levels = s.render_levels = subdiv
    o['stage'] = stage
    return o
