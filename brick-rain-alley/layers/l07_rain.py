"""Stage 7. Animated rain, collision crowns and expanding reflected wave fronts."""
import sys
import bpy
from config import CFG
from layers import l01_model, rain_water

WEATHER = "C:/Users/A/AgentSkillsLibrary/blender/blender-weather-fx/scripts"


def _water(name, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (.009, .012, .015, 1)
    bs.inputs["IOR"].default_value = 1.333
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Coat Weight"].default_value = 1
    bs.inputs["Coat Roughness"].default_value = .045
    return mat, bs


def _streaks(helper):
    # Exposure integrated over a partly open shutter. A transparent light
    # contribution lets the wall show through each subpixel trail.
    mat = bpy.data.materials.new("M07_RainStreak")
    mat.use_nodes = True
    mat.cycles.emission_sampling = 'NONE'
    tree = mat.node_tree
    tree.nodes.clear()
    t = helper(tree)
    pos = t.out(t.n("ShaderNodeNewGeometry"), "Position")
    color = (.014, .017, .024)
    for light, tint in (("L06_AmberScatter", (5.7, 4.23, 2.48)),
                        ("L06_BlueScatter", (.58, 1.16, 2.45))):
        d = t.vmath("DISTANCE", pos, bpy.data.objects[light].location)
        falloff = t.math("DIVIDE", 1., t.math("MULTIPLY_ADD", t.math("MULTIPLY", d, d), 1.12, 1.))
        color = t.vmath("ADD", color, t.vmath("SCALE", tint, scale=falloff))
    # Suppress very close, oversized streaks and feather both ends.
    depth = t.out(t.n("ShaderNodeCameraData"), "View Distance")
    focus = t.out(t.n("ShaderNodeMapRange", {"Value": depth, "From Min": 1.5, "From Max": 4.5,
                      "To Min": .04, "To Max": 1.}))
    along = t.out(t.n("ShaderNodeAttribute", attribute_name="shutter"), "Fac")
    taper = t.math("SINE", t.math("MULTIPLY", along, 3.14159))
    side = t.out(t.n("ShaderNodeLayerWeight"), "Facing")
    profile = t.math("MULTIPLY", taper, t.math("SUBTRACT", 1., side))
    rand = t.out(t.n("ShaderNodeObjectInfo"), "Random")
    energy = t.math("MULTIPLY_ADD", t.math("MULTIPLY", rand, rand), 1.9, .13)
    # Gradual breakup where a drop travels through shadow and light.
    z = t.out(t.n("ShaderNodeSeparateXYZ", {0: pos}), "Z")
    shade = t.out(t.n("ShaderNodeMapRange", {"Value": z, "From Min": 3.45, "From Max": 4.51,
                  "To Min": 1.15, "To Max": .34}))
    fleck = t.out(t.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": 5.8, "Detail": 2.}), "Fac")
    sparkle = t.math("MULTIPLY", shade, t.math("MAXIMUM", 0., t.math("MULTIPLY_ADD", fleck, 3.4, -.62)))
    gain = t.math("MULTIPLY", t.math("MULTIPLY", energy, focus), t.math("MULTIPLY", profile, sparkle))
    emit = t.n("ShaderNodeEmission", {"Color": t.vmath("SCALE", color, scale=gain),
                                      "Strength": CFG.rain_gain})
    add = t.n("ShaderNodeAddShader", {0: t.out(t.n("ShaderNodeBsdfTransparent")), 1: t.out(emit)})
    t.n("ShaderNodeOutputMaterial", {"Surface": t.out(add)})
    return mat


def _trajectory(tree, t):
    # Sample wind and terminal speed before both the raycast and shutter.
    inputs = next(n for n in tree.nodes if n.type == "GROUP_INPUT")
    ray = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeRaycast")
    start = ray.inputs["Source Position"].links[0].from_socket
    # Spawn above the practicals. Even the slower drops have time to land.
    spawn_z = start.node.inputs["Z"]
    high = t.math("ADD", spawn_z.links[0].from_socket, 8.9)
    tree.links.new(high, spawn_z)
    idx = t.out(t.n("GeometryNodeInputIndex"))
    def variation(seed, lo, hi):
        rv = t.out(t.n("FunctionNodeRandomValue", {"ID": idx, "Seed": seed, "Min": lo,
                                                    "Max": hi}, data_type="FLOAT"))
        return rv
    wind, speed = inputs.outputs["Wind"], inputs.outputs["Speed"]
    wind_targets = [l.to_socket for l in wind.links]
    speed_targets = [l.to_socket for l in speed.links]
    gust = t.out(t.n("ShaderNodeCombineXYZ", {"X": variation(208, -.29, .59),
                                               "Y": variation(174, -.38, .34)}))
    velocity = t.vmath("ADD", wind, gust)
    terminal = t.math("ADD", speed, variation(119, -2.6, .38))
    for sock in wind_targets:
        tree.links.new(velocity, sock)
    for sock in speed_targets:
        tree.links.new(terminal, sock)
    # Per-drop exposure and diameter respond to terminal speed.
    inst = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeInstanceOnPoints")
    scale = inst.inputs["Scale"].links[0].from_node
    width = t.math("MULTIPLY", scale.inputs["X"].links[0].from_socket,
                   t.math("MULTIPLY_ADD", terminal, .145, -.18))
    for axis in ("X", "Y"):
        tree.links.new(width, scale.inputs[axis])
    length = t.math("MULTIPLY", scale.inputs["Z"].links[0].from_socket, t.math("DIVIDE", terminal, 8.75))
    # Shorten the last trace to the remaining distance above the impact.
    alive = inst.inputs["Selection"].links[0].from_node.inputs[0].links[0].from_node
    travel, stop = [s.links[0].from_socket for s in alive.inputs[:2]]
    remaining = t.math("DIVIDE", t.math("SUBTRACT", stop, travel), inputs.outputs["Streak Length"])
    tree.links.new(t.math("MINIMUM", length, remaining), scale.inputs["Z"])
    mesh = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeMeshCone" and n.inputs["Vertices"].default_value == 3)
    tree.links.new(inputs.outputs["Particle Size"], mesh.inputs["Radius Bottom"])
    z = t.out(t.n("ShaderNodeSeparateXYZ", {0: t.out(t.n("GeometryNodeInputPosition"))}), "Z")
    u = t.math("DIVIDE", z, inputs.outputs["Streak Length"])
    target = mesh.outputs["Mesh"].links[0].to_socket
    attrib = t.n("GeometryNodeStoreNamedAttribute", {"Geometry": mesh.outputs["Mesh"],
                 "Name": "shutter", "Value": u}, data_type="FLOAT", domain="POINT")
    tree.links.new(t.out(attrib), target)


def _crest_glints(mat, surface, helper):
    # Grazing light catches only short arcs of a nearly transparent wave.
    t = helper(mat.node_tree)
    geo = t.n("ShaderNodeNewGeometry")
    def horizontal(vector):
        return t.vmath("NORMALIZE", t.vmath("MULTIPLY", vector, (1, 1, 0)))
    normal = horizontal(t.out(geo, "Normal"))
    lamp = bpy.data.objects["L05_Gooseneck"].location
    toward = horizontal(t.vmath("SUBTRACT", lamp, t.out(geo, "Position")))
    facing = t.out(t.n("ShaderNodeVectorMath", {0: normal, 1: toward}, operation="DOT_PRODUCT"), "Value")
    # A backlit face catches more light than the returning side of the wave.
    arc = t.math("POWER", t.math("ABSOLUTE", facing), 8.)
    arc = t.math("MULTIPLY", arc, t.math("MULTIPLY_ADD", facing, .32, .68))
    d = t.vmath("DISTANCE", t.out(geo, "Position"), (-.52, 1.8, 0))
    gain = t.math("DIVIDE", 14.2, t.math("MULTIPLY_ADD", t.math("MULTIPLY", d, d), 36., 1.))
    surface.inputs["Emission Color"].default_value = (1, .71, .4, 1)
    mat.node_tree.links.new(t.math("MULTIPLY", arc, gain), surface.inputs["Emission Strength"])
    # Break up the perimeter. Only short, uneven arcs catch reflected light.
    texture = t.out(t.n("ShaderNodeTexNoise", {"Vector": t.out(geo, "Position"), "Scale": 13., "Detail": 3., "Distortion": .4}), "Fac")
    breakup = t.out(t.n("ShaderNodeMapRange", {"Value": texture, "From Min": .39,
                           "From Max": .61, "To Min": .035, "To Max": 1.}))
    opacity = t.math("MULTIPLY", t.math("MULTIPLY_ADD", arc, .64, .002), breakup)
    mat.node_tree.links.new(opacity, surface.inputs["Alpha"])
    mat.cycles.emission_sampling = 'NONE'


def _spray(t, points, hit, since, strength, join):
    """Give energetic ground impacts a short flight of secondary beads."""
    seconds = t.math("MULTIPLY", since, 2.)
    ground = t.math("LESS_THAN", t.math("ABSOLUTE", t.out(t.n("ShaderNodeSeparateXYZ",
                         {0: hit}), "Z")), .01)
    index = t.out(t.n("GeometryNodeInputIndex"))
    material, bs = _water("M07_Spray", .09)
    bs.inputs["Emission Color"].default_value = (.72, .58, .41, 1)
    bs.inputs["Emission Strength"].default_value = .95
    bs.inputs["Alpha"].default_value = .74
    material.cycles.emission_sampling = 'NONE'
    bead = t.n("GeometryNodeMeshIcoSphere", {"Radius": .0019, "Subdivisions": 1})
    shaded = t.n("GeometryNodeSetMaterial", {"Geometry": t.out(bead), "Material": material})
    for seed, limit in ((128, .30), (314, .13)):
        def rnd(lo, hi, k):
            return t.out(t.n("FunctionNodeRandomValue", {"ID": index, "Seed": seed+k,
                           "Min": lo, "Max": hi}, data_type="FLOAT"))
        velocity = rnd(.39, .78, 0)
        z = t.math("MULTIPLY", seconds, t.math("MULTIPLY_ADD", seconds, -4.905, velocity))
        offset = t.out(t.n("ShaderNodeCombineXYZ", {
            "X": t.math("MULTIPLY", rnd(-.41, .32, 1), seconds),
            "Y": t.math("MULTIPLY", rnd(-.42, .42, 2), seconds), "Z": z}))
        select = t.math("MULTIPLY", ground, t.math("MULTIPLY",
                    t.math("LESS_THAN", strength, limit), t.math("GREATER_THAN", z, .002)))
        travel = t.n("GeometryNodeSetPosition", {"Geometry": points, "Offset": offset})
        trail = t.math("MULTIPLY_ADD", t.math("ABSOLUTE", t.math("MULTIPLY_ADD",
                       seconds, -9.81, velocity)), 2.1, 1.)
        scale = t.out(t.n("ShaderNodeCombineXYZ", {"X": .93, "Y": .93, "Z": trail}))
        spray = t.n("GeometryNodeInstanceOnPoints", {"Points": t.out(travel),
                    "Selection": select, "Instance": t.out(shaded), "Scale": scale})
        spray.label = "Ballistic splash droplets"
        t.nt.links.new(t.out(spray), join.inputs[0])


def _rings(tree, t, rain):
    # Follow the skill's actual impact coordinates and normalized splash clock.
    crown = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeInstanceOnPoints"
                 and n.inputs["Scale"].links[0].from_node.inputs["Z"].links[0].from_node.operation == "SUBTRACT")
    scale = crown.inputs["Scale"].links[0].from_node
    elapsed = scale.inputs["Z"].links[0].from_node.inputs[1].links[0].from_node
    since = elapsed.inputs[0].links[0].from_socket
    ray = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeRaycast")
    hit = t.vmath("ADD", t.out(ray, "Hit Position"), rain.location)
    # Restrict wave fronts to the pools defined in Stage 4.
    mask = 0.
    for x, y, a, b in [(-.04, 1.78, 1.04, .86), (.35, 3.7, .62, .41), (-1.29, 4.32, .52, .39)]:
        xy = t.vmath("MULTIPLY", t.vmath("SUBTRACT", hit, (x, y, .002)), (1/a, 1/b, 200))
        mask = t.math("MAXIMUM", mask, t.math("LESS_THAN", t.vmath("LENGTH", xy), 1))
    age = t.math("DIVIDE", since, CFG.ring_seconds / 2)
    active = t.math("MULTIPLY", t.math("GREATER_THAN", age, 0), t.math("LESS_THAN", age, 1))
    # Only the heavier impacts leave a resolved wave after the initial splash.
    strength = t.out(t.n("FunctionNodeRandomValue", {"Min": 0., "Max": 1.,
                     "ID": t.out(t.n("GeometryNodeInputIndex")), "Seed": 21}, data_type="FLOAT"))
    heavy = t.math("LESS_THAN", strength, CFG.ring_fraction)
    key_area = t.math("LESS_THAN", t.vmath("DISTANCE", hit, (-.51, 1.65, .002)), .27)
    key_hits = t.math("MULTIPLY", key_area, t.math("LESS_THAN", strength, .34))
    selected = t.math("MAXIMUM", heavy, key_hits)
    select = t.math("MULTIPLY", mask, t.math("MULTIPLY", selected, active))
    # A flattened circular crest redirects real reflections as its radius increases.
    path = t.n("GeometryNodeCurvePrimitiveCircle", {"Resolution": 64, "Radius": .164})
    profile = t.n("GeometryNodeCurvePrimitiveCircle", {"Resolution": 10, "Radius": .0045})
    crest = t.n("GeometryNodeCurveToMesh", {"Curve": t.out(path), "Profile Curve": t.out(profile)})
    smooth = t.n("GeometryNodeSetShadeSmooth", {"Geometry": t.out(crest)})
    water, surface = _water("M07_RippleCrest", .045)
    surface.inputs["Base Color"].default_value = (.026, .022, .019, 1)
    _crest_glints(water, surface, type(t))
    # Keep a small scattering lip, then fade it into the normal disturbance.
    opacity = surface.inputs["Alpha"]
    shader = type(t)(water.node_tree)
    life = shader.out(shader.n("ShaderNodeAttribute", attribute_type="INSTANCER",
                               attribute_name="crest_life"), "Fac")
    fade = shader.math("MINIMUM", 1., shader.math("MULTIPLY", 5., life))
    water.node_tree.links.new(shader.math("MULTIPLY", opacity.links[0].from_socket, fade), opacity)
    wave = t.n("GeometryNodeSetMaterial", {"Geometry": t.out(smooth), "Material": water})
    radius = t.math("MULTIPLY_ADD", age, .95, .05)
    height = t.math("MULTIPLY", .095, t.math("SUBTRACT", 1, age))
    size = t.n("ShaderNodeCombineXYZ", {"X": radius, "Y": radius, "Z": height})
    rings = t.n("GeometryNodeInstanceOnPoints", {"Points": crown.inputs["Points"].links[0].from_socket,
              "Selection": select, "Instance": t.out(wave), "Scale": t.out(size)})
    rings.label = "Puddle wave fronts"
    join = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeJoinGeometry")
    crests = t.n("GeometryNodeStoreNamedAttribute", {"Geometry": rings.inputs["Points"].links[0].from_socket, "Name": "crest_life",
                 "Value": t.math("SUBTRACT", 1., age)}, domain="POINT", data_type="FLOAT")
    tree.links.new(t.out(crests), rings.inputs["Points"])
    tree.links.new(t.out(rings), join.inputs[0])
    _spray(t, crown.inputs["Points"].links[0].from_socket, hit, since, strength, join)
    return rain_water.packed_map(rain, t, since, strength, CFG.fps)


def _reflection_waves(helper, image):
    """Refract the lamp highlight on the water branch of the existing asphalt."""
    tree = bpy.data.materials["M02_FlatAsphalt"].node_tree
    t = helper(tree)
    bs = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    water = bs.inputs["Normal"].links[0].from_node.inputs["B"]
    original = water.links[0].from_socket
    pos = t.out(t.n("ShaderNodeNewGeometry"), "Position")
    clock = t.n("ShaderNodeValue")
    clock.label = "Rain cycle in frames"
    clock.outputs[0].driver_add("default_value").driver.expression = f"(frame - 1 + {CFG.rain_phase_frames}) % 96"
    # Interference from fine wind-driven capillary waves on the same water normal.
    phase = t.math("MULTIPLY", clock.outputs[0], 6.2831853 / 96)
    drift = t.out(t.n("ShaderNodeCombineXYZ", {"X": t.math("MULTIPLY", t.math("SINE", phase), .12),
                                               "Y": t.math("MULTIPLY", t.math("COSINE", phase), .09)}))
    noise = t.out(t.n("ShaderNodeTexNoise", {"Vector": t.vmath("ADD", pos, drift),
                                           "Scale": 14., "Detail": 2.1, "Roughness": .53}), "Fac")
    jitter = t.math("SUBTRACT", noise, .5)
    height = t.math("MULTIPLY", jitter, 1.42)
    impacts = rain_water.sample(t, pos, clock.outputs[0], image)
    height = t.math("MULTIPLY_ADD", impacts, CFG.wave_gain, height)
    wave = t.n("ShaderNodeBump", {"Strength": .72, "Distance": .00088, "Height": height, "Normal": original})
    wave.label = "Reflected wave train"
    tree.links.new(wave.outputs["Normal"], water)


def setup(time_sec):
    if WEATHER not in sys.path:
        sys.path.insert(0, WEATHER)
    import precipitation as weather
    scene = bpy.context.scene
    col = l01_model.ensure_collection("07_Rain")
    ground = bpy.data.collections.new("07_RainColliders")
    for key in ("M01_AlleyBrickWalls", "M01_FloorPavers", "M01_AlleyStreetProps", "M01_CrinkledBags",
                "M01_FireEscapeAndWires", "M01_WallFixturesAndPipes", "M01_CrossStreet"):
        ground.objects.link(bpy.data.objects[key])
    rain = bpy.data.objects.new("Rain_Street", bpy.data.meshes.new("Rain_Seeds"))
    col.objects.link(rain)
    rain.location = (.1, 8.83, 0)
    rain.visible_shadow = False
    rain.visible_diffuse = False
    rain.visible_volume_scatter = False
    tree = weather.build_tree("Rain_Street", "rain")
    mod = rain.modifiers.new("Rain and impacts", "NODES")
    mod.node_group = tree
    material = _streaks(weather._T)
    # Two 2-second trajectories per particle, looped at 24 fps.
    vals = {"Count": CFG.rain_count, "Size": (3.58, 15.4, 1.65), "Speed": 8.75,
            "Wind": (CFG.rain_wind, .04, 0), "Gravity Sign": -1., "Lives": 2,
            "Loop Frames": 4 * CFG.fps, "Start Frame": 1, "FPS": float(CFG.fps),
            "Particle Size": CFG.rain_radius, "Streak Length": 8.75 * .405 / CFG.fps,
            "Sway": 0., "Seed": 73, "Ground": ground, "Splash": True, "Splash Time": .08,
            "Material": material, "Camera": scene.camera, "Near Clear": 1.85, "Viewport Fraction": .45}
    for item in tree.interface.items_tree:
        if item.name in vals:
            getattr(mod.properties.inputs, item.identifier).value = vals[item.name]
    for n in list(tree.nodes):
        if n.bl_idname == "GeometryNodeMeshCone" and n.inputs["Vertices"].default_value == 8:
            n.inputs["Radius Top"].default_value = .012
            n.inputs["Depth"].default_value = .019
            setter = n.outputs["Mesh"].links[0].to_node
            splash, bs = _water("M07_Splash", .11)
            bs.inputs["Emission Color"].default_value = (.18, .16, .14, 1)
            bs.inputs["Emission Strength"].default_value = 1.19
            bs.inputs["Alpha"].default_value = .68
            # Break the perfect cone lip into uneven jets while keeping the foot anchored.
            t = weather._T(tree)
            position = t.out(t.n("GeometryNodeInputPosition"))
            z = t.out(t.n("ShaderNodeSeparateXYZ", {0: position}), "Z")
            jitter = t.out(t.n("FunctionNodeRandomValue", {"Min": (-.42, -.42, -.85),
                "Max": (.42, .42, .6), "Seed": 33}, data_type="FLOAT_VECTOR"))
            crown = t.n("GeometryNodeSetPosition", {"Geometry": n.outputs["Mesh"],
                      "Offset": t.vmath("SCALE", jitter, scale=z)})
            tree.links.new(t.out(crown), setter.inputs["Geometry"])
            tree.links.remove(setter.inputs["Material"].links[0])
            setter.inputs["Material"].default_value = splash
    _trajectory(tree, weather._T(tree))
    impacts = _rings(tree, weather._T(tree), rain)
    # Bake once in canonical cycle order. Offset the live drops and water
    # together, so a change in timing preserves their exact contact points.
    start = next(i for i in tree.interface.items_tree if i.name == "Start Frame")
    getattr(mod.properties.inputs, start.identifier).value = 1 - CFG.rain_phase_frames
    _reflection_waves(weather._T, impacts)
    # Focus on the lit alley at the 34 mm lens setting. Foreground rain
    # spreads across the aperture instead of rendering as sharp white lines.
    bpy.data.objects["L05_AmberReturn"].data.energy *= 1.55
    # Restore practical highlights lost to rough, moving water.
    bulb = bpy.data.materials["M02_LampBulbWarm"].node_tree
    emitter = next(n for n in bulb.nodes if n.type == "BSDF_PRINCIPLED")
    emitter.inputs["Emission Strength"].links[0].from_node.inputs["To Max"].default_value *= 1.38
    dof = scene.camera.data.dof
    dof.use_dof = True
    dof.focus_distance = 5.45
    dof.aperture_fstop = CFG.rain_fstop
    dof.aperture_blades = 7
    scene.frame_start, scene.frame_end = 1, round(25.333 * CFG.fps)
    scene.frame_set(1 + round(time_sec * CFG.fps))
