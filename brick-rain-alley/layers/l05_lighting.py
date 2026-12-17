"""Stage 5. Blue-hour ambient, shaded street lamp and an occupied room."""
import math
import bpy
from mathutils import Vector
from config import CFG
from layers import l01_model


def _surface(name):
    return next(n for n in bpy.data.materials[name].node_tree.nodes
                if n.type == "BSDF_PRINCIPLED")


def _source(collection, name, kind, at, direction, watts, color):
    light = bpy.data.lights.new(name, kind)
    light.energy, light.color = watts, color
    obj = bpy.data.objects.new(name, light)
    obj.location = at
    obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return light


def _room():
    # Only the right-hand glass is occupied. Leave the stone sash in silhouette.
    mesh = bpy.data.objects["M01_AlleyBrickWalls"].data
    mat = bpy.data.materials["M02_WindowDarkSlate"].copy()
    mat.name = "M05_BlueRoom"
    mesh.materials.append(mat)
    panes = [p for p in mesh.polygons if p.material_index == 3 and p.center.x > 0
             and abs(p.center.y - CFG.right_win_y) < .8]
    assert panes, "Right window missing"
    for p in panes:
        p.material_index = len(mesh.materials) - 1
    tree = mat.node_tree
    glass = _surface(mat.name)
    glass.inputs["Roughness"].default_value = .27
    glass.inputs["Coat Weight"].default_value = .16
    # Local interior light behind the lower sash, falling away into the curtains.
    glass.inputs["Emission Strength"].default_value = CFG.room_emission
    pos = tree.nodes.new("ShaderNodeNewGeometry")
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (1, 6, .65)
    folds = tree.nodes.new("ShaderNodeTexNoise")
    folds.inputs["Scale"].default_value = 1.8
    folds.inputs["Detail"].default_value = 3
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    a, b = ramp.color_ramp.elements
    a.position, a.color = .27, (.004, .012, .032, 1)
    b.position, b.color = .74, (.13, .38, .84, 1)
    tree.links.new(pos.outputs["Position"], scale.inputs[0])
    tree.links.new(scale.outputs[0], folds.inputs["Vector"])
    tree.links.new(folds.outputs["Fac"], ramp.inputs[0])
    dist = tree.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (CFG.alley_width / 2 - .069,
                                    CFG.right_win_y + .14, CFG.right_win_z - .19)
    tree.links.new(pos.outputs["Position"], dist.inputs[0])
    glow = tree.nodes.new("ShaderNodeValToRGB")
    curve = glow.color_ramp
    curve.interpolation = "EASE"
    curve.elements[0].color = (1, 1, 1, 1)
    curve.elements[1].color = (0, 0, 0, 1)
    curve.elements[1].position = .84
    curve.elements.new(.095).color = (.046, .12, .24, 1)
    curve.elements.new(.34).color = (.014, .044, .092, 1)
    tree.links.new(dist.outputs["Value"], glow.inputs[0])
    add = tree.nodes.new("ShaderNodeVectorMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = (3.6, 4.3, 5.0)
    tree.links.new(glow.outputs[0], add.inputs[0])
    tree.links.new(ramp.outputs[0], add.inputs[2])
    tree.links.new(add.outputs[0], glass.inputs["Emission Color"])


def setup():
    col = l01_model.ensure_collection("05_Lighting")
    world = bpy.context.scene.world.node_tree
    bg = next(n for n in world.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (.32, .52, .86, 1)
    sky = bg.inputs["Strength"].links[0].from_node
    sky.inputs["To Min"].default_value = .11
    sky.inputs["To Max"].default_value = CFG.twilight
    for key, watts in {"OvercastSun": .054, "SkySlitFill": 8, "FrontBounce": 12,
                       "MidAlleyShadowFill": 8, "CrossStreetFacadeBounce": 112,
                       "StreetReturn": 1.6}.items():
        light = bpy.data.objects["L04_" + key].data
        light.energy = watts
        light.color = (.68, .78, 1)

    _room()
    half = CFG.alley_width / 2
    window = _source(col, "L05_BlueWindow", "AREA",
                     (half - .17, CFG.right_win_y, CFG.right_win_z),
                     (-1, -.35, -.42), CFG.window_w, (.14, .39, 1))
    window.shape, window.size, window.size_y = "RECTANGLE", 1.08, 1.78
    bpy.data.objects[window.name].visible_glossy = False

    # Use the real shade underside for the bright disc in the puddle.
    x, y = -half + .69, CFG.left_lamp_y
    z = CFG.left_lamp_z + .52 * math.sin(.94 * math.pi) - .21
    fixture = bpy.data.objects["M01_WallFixturesAndPipes"].data
    cap = [p for p in fixture.polygons if p.material_index == 5
           and abs(p.center.z - z) < .001 and p.normal.z < -.99]
    assert cap, "Lamp reflector missing"
    for p in cap:
        p.material_index = 2
    bulb = _surface("M02_LampBulbWarm")
    bulb.inputs["Emission Color"].default_value = (1, .69, .39, 1)
    bulb.inputs["Emission Strength"].default_value = CFG.lamp_emission
    lamp = _source(col, "L05_Gooseneck", "SPOT", (x, y, z - .085),
                   (.30, .08, -1), CFG.lamp_w, (1, .59, .29))
    lamp.spot_size = math.radians(164)
    lamp.spot_blend = .36
    lamp.shadow_soft_size = .28
    # The shade already supplies the visible reflection. Avoid a second specular disc.
    bpy.data.objects[lamp.name].visible_glossy = False
    tree = bulb.id_data
    path = tree.nodes.new("ShaderNodeLightPath")
    power = tree.nodes.new("ShaderNodeMapRange")
    power.inputs["To Min"].default_value = CFG.lamp_emission
    power.inputs["To Max"].default_value = CFG.lamp_emission * 1.26
    tree.links.new(path.outputs["Is Glossy Ray"], power.inputs[0])
    tree.links.new(power.outputs[0], bulb.inputs["Emission Strength"])


    # Window spill across the bins, with soft shadow detail on the utility box.
    fill = _source(col, "L05_WindowReturn", "AREA", (.55, 2.45, 2.55),
                   (-1, 1, -.27), CFG.cool_fill_w, (.32, .52, 1))
    fill.shape, fill.size = "DISK", 2.2
    # Reflect a broad amber pool on rough aggregate behind the mirror waterline.
    road = _source(col, "L05_AmberReturn", "AREA", (-1.44, 9.5, 1.38),
                   (0, -1, -.25), CFG.road_bounce_w, (1, .64, .33))
    road.shape, road.size, road.size_y = "RECTANGLE", 2.8, .54
    road.diffuse_factor = .1
    bpy.data.objects[road.name].light_linking.receiver_collection = (
        bpy.data.objects["L04_StreetReturn"].light_linking.receiver_collection)

    # Soft reflected light under the enamel shade reaches the opposite masonry.
    rim = _source(col, "L05_ShadeReturn", "AREA", (x + .24, y, z - .19),
                  (1, -.04, -.39), CFG.reflector_w, (1, .56, .27))
    rim.shape, rim.size = "DISK", .68
    bpy.data.objects[rim.name].visible_glossy = False
    _surface("M02_RearWindowAmberLit").inputs["Emission Strength"].default_value = 1.14

    # Restrict the soft underside bounce to the existing refuse props.
    lid = _source(col, "L05_BinReturn", "AREA", (-1.1, 5.96, 2.43),
                  (-.22, .27, -1), 20, (1, .68, .39))
    lid.shape, lid.size = "DISK", .95
    props = bpy.data.collections.new("05_RefuseReceivers")
    for key in ("M01_AlleyStreetProps", "M01_CrinkledBags"):
        props.objects.link(bpy.data.objects[key])
    bpy.data.objects[lid.name].light_linking.receiver_collection = props

    # Restore wet masonry highlights independently of the foreground mirror.
    wall = _source(col, "L05_BrickSheen", "SPOT", (x, y, z - .085),
                   (.30, .08, -1), CFG.lamp_w * .86, lamp.color)
    wall.spot_size, wall.spot_blend = lamp.spot_size, lamp.spot_blend
    wall.shadow_soft_size = lamp.shadow_soft_size
    wall.diffuse_factor = 0
    wall.volume_factor = 0
    masonry = bpy.data.collections.new("05_MasonryReceivers")
    masonry.objects.link(bpy.data.objects["M01_AlleyBrickWalls"])
    bpy.data.objects[wall.name].light_linking.receiver_collection = masonry
