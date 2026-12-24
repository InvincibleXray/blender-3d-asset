"""Zebra-stripe surface check. blender -b <stage.blend> -P common/zebra.py -- <out.png> <camera> [material name]
Replaces the body paint with black/white stripes that depend only on the reflection direction, then renders. Never saves."""
import bpy, sys
out, cam, mat = (sys.argv[sys.argv.index('--') + 1:] + ['Satin silver study.001'])[:3]
sc = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'CUDA'; prefs.get_devices()
for d in prefs.devices: d.use = d.type == 'CUDA'
m = bpy.data.materials[mat]; nt = m.node_tree
o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
N = nt.nodes.new
tc, sep, mul, sn, gt, em = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMapRange'), N('ShaderNodeEmission')
mul.operation, sn.operation = 'MULTIPLY', 'SINE'
mul.inputs[1].default_value = 42.
gt.inputs['From Min'].default_value, gt.inputs['From Max'].default_value = -.25, .25
L = nt.links.new
L(tc.outputs['Reflection'], sep.inputs[0]); L(sep.outputs['Z'], mul.inputs[0]); L(mul.outputs[0], sn.inputs[0]); L(sn.outputs[0], gt.inputs['Value'])
L(gt.outputs['Result'], em.inputs['Color']); em.inputs['Strength'].default_value = .85
L(em.outputs[0], o.inputs['Surface'])
sc.camera = bpy.data.objects[cam]
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1440, 810, 100
sc.cycles.samples = 16; sc.render.filepath = out
bpy.ops.render.render(write_still=True)
