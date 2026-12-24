"""Look at a .blend without saving. blender -b <file.blend> -P look.py -- <out_prefix> <zebra 0|1> <shot> [<shot> ...]
shot = camera object name, or  x,y,z>ax,ay,az@lens  in Blender metres. Renders 960x540, 12 samples, as <out_prefix><i>.png."""
import bpy, sys
from pathlib import Path
from mathutils import Vector
pre, zebra, *shots = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'CUDA'; p.get_devices()
for d in p.devices: d.use = d.type == 'CUDA'
sc.cycles.device = 'GPU'; sc.render.use_persistent_data = True; sc.cycles.samples = 12
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
if zebra == '1':
    nt = bpy.data.materials['Satin silver study.001'].node_tree; N, L = nt.nodes.new, nt.links.new
    o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    tc, sep, mul, sn, gt, em = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMapRange'), N('ShaderNodeEmission')
    mul.operation, sn.operation = 'MULTIPLY', 'SINE'; mul.inputs[1].default_value = 42.
    gt.inputs['From Min'].default_value, gt.inputs['From Max'].default_value = -.25, .25
    L(tc.outputs['Reflection'], sep.inputs[0]); L(sep.outputs['Z'], mul.inputs[0]); L(mul.outputs[0], sn.inputs[0]); L(sn.outputs[0], gt.inputs['Value'])
    L(gt.outputs['Result'], em.inputs['Color']); em.inputs['Strength'].default_value = .85; L(em.outputs[0], o.inputs['Surface'])
for i, s in enumerate(shots):
    if '>' in s:
        a, b = s.split('>'); b, lens = b.split('@'); c = bpy.data.objects.new(f'look{i}', bpy.data.cameras.new(f'look{i}')); sc.collection.objects.link(c)
        c.location = [float(k) for k in a.split(',')]; c.rotation_euler = (Vector([float(k) for k in b.split(',')]) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = float(lens)
    else: c = sc.objects[s]
    sc.camera = c; sc.render.filepath = str(Path(f'{pre}{i}.png').resolve()); bpy.ops.render.render(write_still=True)
