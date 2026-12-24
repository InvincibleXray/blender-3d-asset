"""00S final look: white gloss paint, dark studio with softboxes, soft floor reflection."""
import bpy, math
from mathutils import Vector
WHITE = (.80, .805, .81); RED = (.62, .004, .006)

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def put(m, **k):
    n = bsdf(m)
    for a, v in k.items(): n.inputs[a.replace('_', ' ')].default_value = (*v, 1) if isinstance(v, tuple) else v

def paint():
    M = bpy.data.materials
    m = M['Satin silver study.001']; m.name = 'Paint | Bianco'
    put(m, Base_Color=WHITE, Metallic=0., Roughness=.38, Coat_Weight=1., Coat_Roughness=.025, Coat_IOR=1.55, Specular_IOR_Level=.5)
    m.diffuse_color = (*WHITE, 1)
    for x in M:                                                               # one red for every accent
        if x.name.startswith(('Rosso', 'Accent | gloss red')): put(x, Base_Color=RED, Metallic=0., Roughness=.30, Coat_Weight=1., Coat_Roughness=.03)
        if x.name.startswith('Caliper'): put(x, Base_Color=RED, Roughness=.34, Coat_Weight=.8, Coat_Roughness=.05)

def area(name, loc, aim, size, power, col, colour=(1, 1, 1), spread=180):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = colour; l.spread = math.radians(spread)
    o = bpy.data.objects.new(name, l); col.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o['stage'] = '00S'; return o

def card(name, loc, aim, size, strength, col, colour=(1, 1, 1)):
    """Softbox with feathered edges, unseen by the camera: reflections fade out instead of ending in a hard line."""
    a, b = size[0] / 2, size[1] / 2; me = bpy.data.meshes.new(name)
    me.from_pydata([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [], [(3, 2, 1, 0)])          # faces local -Z, like a lamp
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); me.materials.append(m)
    N, L = nt.nodes.new, nt.links.new
    tc, sep, em, out, geo, tr, mix = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'), N('ShaderNodeNewGeometry'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader')
    L(tc.outputs['Generated'], sep.inputs[0]); prod = None
    for ax, soft in (('X', .22), ('Y', .5)):                                 # distance from the edge, smooth fade
        s = N('ShaderNodeMath'); s.operation = 'PINGPONG'; s.inputs[1].default_value = .5; L(sep.outputs[ax], s.inputs[0])
        r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; r.inputs['From Max'].default_value = soft; L(s.outputs[0], r.inputs[0])
        if prod is None: prod = r
        else: p = N('ShaderNodeMath'); p.operation = 'MULTIPLY'; L(prod.outputs[0], p.inputs[0]); L(r.outputs[0], p.inputs[1]); prod = p
    k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.name = 'Power'; k.inputs[1].default_value = strength; L(prod.outputs[0], k.inputs[0])
    em.inputs[0].default_value = (*colour, 1); L(k.outputs[0], em.inputs[1])
    L(geo.outputs['Backfacing'], mix.inputs[0]); L(em.outputs[0], mix.inputs[1]); L(tr.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs[0])
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_shadow = False; o['stage'] = '00S'; return o

def strip(*a):
    o = card(*a); [setattr(n.inputs['From Max'], 'default_value', v) for n, v in zip([n for n in o.data.materials[0].node_tree.nodes if n.type == 'MAP_RANGE'], (.10, .16))]; return o

def studio(sc):
    O = sc.objects
    for o in O:
        if o.type == 'LIGHT' and o.get('stage') != '00S': o.hide_render = True; o.hide_set(True)
    O['Ground'].hide_render = True; O['Ground'].hide_set(True)
    col = bpy.data.collections.new('00S  |  Studio'); sc.collection.children.link(col)
    N, R0, R1, H = 96, 13., 17., 9.                                           # round cyclorama: no horizon line from any camera
    prof = [(0, 0), (6, 0), (R0, 0)] + [(R0 + (R1 - R0) * math.sin(a), (R1 - R0) * (1 - math.cos(a))) for a in [math.pi / 2 * i / 10 for i in range(1, 11)]] + [(R1, H)]
    v, f = [(0, 0, 0)], []
    for r, z in prof[1:]: v += [(r * math.cos(2 * math.pi * i / N), r * math.sin(2 * math.pi * i / N), z) for i in range(N)]
    f += [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)]
    for k in range(len(prof) - 2):
        a, b = 1 + k * N, 1 + (k + 1) * N
        f += [(a + i, b + i, b + (i + 1) % N, a + (i + 1) % N) for i in range(N)]
    me = bpy.data.meshes.new('Cyclorama'); me.from_pydata(v, [], f); me.shade_smooth(); cy = bpy.data.objects.new('Cyclorama', me); col.objects.link(cy); cy['stage'] = '00S'
    m = bpy.data.materials.new('Studio floor'); m.use_nodes = True; me.materials.append(m); nt = m.node_tree; b = bsdf(m)
    put(m, Base_Color=(.030, .032, .036), Roughness=.30, Specular_IOR_Level=.45)
    tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.7; no.inputs['Detail'].default_value = 8
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .20; mr.inputs['To Max'].default_value = .42
    nt.links.new(tc.outputs['Object'], no.inputs['Vector']); nt.links.new(no.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    card('Top card', (-.1, 0, 3.7), (-.1, 0, 0), (7.6, 3.4), 1.7, col)
    for s, y in (('L', -1), ('R', 1)):
        strip(f'Ceiling strip {s}', (-.1, 1.05 * y, 3.5), (-.1, .35 * y, 0), (7.4, .13), 46, col)                 # crisp lines on bonnet, roof and shoulder
        card(f'Side card {s}', (-.1, 4.7 * y, 2.1), (-.1, 0, .75), (8.0, 1.7), 1.7, col, (.92, .96, 1))           # soft on the doors
        card(f'Wheel card {s}', (-.1, 4.0 * y, .55), (-.1, 0, .42), (6.4, .35), 5.5, col)
    card('Nose card', (-6.4, 0, 2.2), (-1.6, 0, .5), (4.6, 1.0), 1.7, col)
    card('Nose low', (-5.6, 0, .35), (-2.1, 0, .3), (3.4, .4), 2.4, col)
    card('Tail card', (6.8, 0, 2.9), (1.9, 0, .7), (4.2, .8), 1.5, col)
    card('Tail low', (5.8, 0, .55), (2.2, 0, .5), (3.0, .5), 3.0, col)
    for s in 'LR': O[f'Prisms_{s}'].hide_render = True; O[f'Prisms_{s}'].hide_set(True)                           # fluting made the day lights look like cut tape
    w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out, bg = nt.nodes.new('ShaderNodeOutputWorld'), nt.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (.55, .62, .72, 1); bg.inputs[1].default_value = .035; nt.links.new(bg.outputs[0], out.inputs[0])
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0
    c = sc.cycles; c.max_bounces = 10; c.glossy_bounces = 5; c.transmission_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    return col

def build(sc): paint(); return studio(sc)
