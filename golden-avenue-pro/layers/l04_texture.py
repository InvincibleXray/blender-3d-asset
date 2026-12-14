"""Layer 04 — High-Detail Procedural Urban Surface Textures (`l04_texture.py`).

Upgrades Stage 3 AO shaders in-place with ZERO external bitmaps (`0 image textures`),
pushing Facades, Glass, Shutters, Pavers & Asphalt toward 10/10 photorealism:
- Asphalt: crisp `Voronoi 40` + `Noise 20` pebble salt-and-pepper grit + tactile bump (`1.0`),
  curved matte tire tracks (`RoadTrackCoord`), hairline tar cracks & gutter grime.
- Painted road lines & tactile curb strip: gritty asphalt wear/chipping + segmented ochre blocks.
- Sidewalk pavers & granite curbs: concrete pitting bump (`0.45`), mottled grime & mineral grain.
- Facades & Glass (`f_10.0.png` fidelity):
  * `R02` (`L03_R02_ForestGreen`): glossy bottle-green curtain-glass panel grid (`0.14` panel / `0.58` seam roughness) + Fresnel reflection + rain streaks.
  * `R01` (`L03_R01_Charcoal`): sleek anodized metallic structural cladding (`Roughness 0.36`, `Metallic 0.35`).
  * `R03` / `L01..L05` concrete: subtle fine poured architectural formwork seams + strong rainwater drip streaks & stucco bump.
  * `R05`: crisp terracotta running-bond brick masonry.
  * `L03_Glass_DarkTint`: per-room interior depth variation (`TexBrick` + interior room warmth) + Fresnel dual-coat glazing.
  * `L03_Glass_Storefront` (`Marutoku` bright showcase glass) vs `L03_Shutter_Metal` (corrugated steel shutters).
"""

import bpy

from layers.l03_color import _build_s_lut, _world_to_s_lat


def _get_existing_base_socket(nt: bpy.types.NodeTree, bsdf: bpy.types.Node):
    inp = bsdf.inputs.get("Base Color")
    if inp and inp.is_linked:
        return inp.links[0].from_socket
    val = tuple(inp.default_value) if inp else (0.5, 0.5, 0.5, 1.0)
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = val
    return rgb.outputs[0]


def _mix_rgba(nt: bpy.types.NodeTree, blend_type: str, factor, col_a, col_b):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    if isinstance(factor, (int, float)):
        mix.inputs["Factor"].default_value = float(factor)
    else:
        nt.links.new(factor, mix.inputs["Factor"])

    if isinstance(col_a, tuple):
        mix.inputs["A"].default_value = col_a
    else:
        nt.links.new(col_a, mix.inputs["A"])

    if isinstance(col_b, tuple):
        mix.inputs["B"].default_value = col_b
    else:
        nt.links.new(col_b, mix.inputs["B"])
    return mix.outputs["Result"]


def _attach_bump(nt: bpy.types.NodeTree, bsdf: bpy.types.Node, height_sock, strength: float, distance: float):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    nt.links.new(height_sock, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _wall_planar_coords(nt: bpy.types.NodeTree):
    """Map world-space `(X + Y, Z)` in meters cleanly onto `(U, V)` for facade seams & bricks."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    return geom, sep, comb.outputs["Vector"]


def _encode_road_track_attribute(cfg) -> None:
    """Encode normalized `(s/220, (lat+10)/20, 0)` onto `L01_Road_Surface` vertex attribute `RoadTrackCoord`."""
    ob = bpy.data.objects.get("L01_Road_Surface")
    if not ob or ob.type != "MESH":
        return
    me = ob.data
    lut = _build_s_lut(cfg)
    attr = me.color_attributes.get("RoadTrackCoord")
    if attr is None:
        attr = me.color_attributes.new(name="RoadTrackCoord", type="FLOAT_COLOR", domain="POINT")
    for vi, v in enumerate(me.vertices):
        s, lat = _world_to_s_lat(ob.matrix_world @ v.co, lut)
        u_s = max(0.0, min(1.0, s / 220.0))
        v_lat = max(0.0, min(1.0, (lat + 10.0) / 20.0))
        attr.data[vi].color = (u_s, v_lat, 0.0, 1.0)


def _texture_road_asphalt(mat: bpy.types.Material) -> None:
    """Crisp salt-and-pepper coarse pebble tarmac, curved matte tire tracks & hairline cracks (`f_10.0.png`)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    grit = nt.nodes.new("ShaderNodeTexNoise")
    grit.inputs["Scale"].default_value = 20.0
    grit.inputs["Detail"].default_value = 15.0
    grit.inputs["Roughness"].default_value = 0.92
    nt.links.new(geom.outputs["Position"], grit.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 40.0
    vor.inputs["Randomness"].default_value = 1.0
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    vor_ramp = nt.nodes.new("ShaderNodeValToRGB")
    vor_ramp.color_ramp.elements[0].position = 0.22
    vor_ramp.color_ramp.elements[0].color = (0.34, 0.35, 0.37, 1.0)
    vor_ramp.color_ramp.elements[1].position = 0.68
    vor_ramp.color_ramp.elements[1].color = (1.92, 1.92, 1.88, 1.0)
    nt.links.new(vor.outputs["Distance"], vor_ramp.inputs["Fac"])

    grit_ramp = nt.nodes.new("ShaderNodeValToRGB")
    grit_ramp.color_ramp.elements[0].position = 0.36
    grit_ramp.color_ramp.elements[0].color = (0.42, 0.43, 0.44, 1.0)
    grit_ramp.color_ramp.elements[1].position = 0.64
    grit_ramp.color_ramp.elements[1].color = (1.76, 1.76, 1.73, 1.0)
    nt.links.new(grit.outputs["Fac"], grit_ramp.inputs["Fac"])

    patch = nt.nodes.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 5.4
    patch.inputs["Detail"].default_value = 12.0
    patch.inputs["Roughness"].default_value = 0.82
    nt.links.new(geom.outputs["Position"], patch.inputs["Vector"])

    patch_ramp = nt.nodes.new("ShaderNodeValToRGB")
    patch_ramp.color_ramp.elements[0].position = 0.32
    patch_ramp.color_ramp.elements[0].color = (0.50, 0.51, 0.52, 1.0)
    patch_ramp.color_ramp.elements[1].position = 0.68
    patch_ramp.color_ramp.elements[1].color = (1.32, 1.32, 1.30, 1.0)
    nt.links.new(patch.outputs["Fac"], patch_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.90, base_sock, vor_ramp.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.85, col, grit_ramp.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.78, col, patch_ramp.outputs["Color"])

    # Curved longitudinal tire tracks via RoadTrackCoord
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "RoadTrackCoord"
    sep_attr = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep_attr.inputs["Color"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 7.0
    wave.inputs["Distortion"].default_value = 0.65
    wave.inputs["Detail"].default_value = 3.0
    comb_track = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep_attr.outputs["Red"], comb_track.inputs["X"])
    nt.links.new(sep_attr.outputs["Green"], comb_track.inputs["Y"])
    nt.links.new(comb_track.outputs["Vector"], wave.inputs["Vector"])

    track_ramp = nt.nodes.new("ShaderNodeValToRGB")
    track_ramp.color_ramp.elements[0].position = 0.30
    track_ramp.color_ramp.elements[0].color = (0.56, 0.57, 0.58, 1.0)
    track_ramp.color_ramp.elements[1].position = 0.74
    track_ramp.color_ramp.elements[1].color = (1.04, 1.04, 1.04, 1.0)
    nt.links.new(wave.outputs["Fac"], track_ramp.inputs["Fac"])
    col = _mix_rgba(nt, "MULTIPLY", 0.76, col, track_ramp.outputs["Color"])

    # Hairline tar cracks
    crack = nt.nodes.new("ShaderNodeTexNoise")
    crack.inputs["Scale"].default_value = 0.72
    crack.inputs["Detail"].default_value = 10.0
    crack.inputs["Roughness"].default_value = 0.74
    nt.links.new(geom.outputs["Position"], crack.inputs["Vector"])
    crack_ramp = nt.nodes.new("ShaderNodeValToRGB")
    crack_ramp.color_ramp.elements[0].position = 0.490
    crack_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    crack_ramp.color_ramp.elements[1].position = 0.510
    crack_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    e_mid = crack_ramp.color_ramp.elements.new(0.500)
    e_mid.color = (0.35, 0.35, 0.36, 1.0)
    nt.links.new(crack.outputs["Fac"], crack_ramp.inputs["Fac"])
    col = _mix_rgba(nt, "MULTIPLY", 0.75, col, crack_ramp.outputs["Color"])

    nt.links.new(col, bsdf.inputs["Base Color"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.38
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.15
    r_map.inputs["From Max"].default_value = 0.75
    r_map.inputs["To Min"].default_value = 0.54
    r_map.inputs["To Max"].default_value = 0.96
    nt.links.new(vor.outputs["Distance"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    b_mix = nt.nodes.new("ShaderNodeMath")
    b_mix.operation = "MULTIPLY_ADD"
    b_mix.inputs[1].default_value = 0.85
    nt.links.new(grit.outputs["Fac"], b_mix.inputs[0])
    nt.links.new(vor.outputs["Distance"], b_mix.inputs[2])
    _attach_bump(nt, bsdf, b_mix.outputs["Value"], strength=1.0, distance=0.028)


def _texture_road_paint(mat: bpy.types.Material, is_tactile: bool = False) -> None:
    """Chipped weathered road stripes + muted segmented dusty-ochre & stone curb blocks."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    grit = nt.nodes.new("ShaderNodeTexNoise")
    grit.inputs["Scale"].default_value = 14.0
    grit.inputs["Detail"].default_value = 12.0
    nt.links.new(geom.outputs["Position"], grit.inputs["Vector"])

    wear = nt.nodes.new("ShaderNodeTexNoise")
    wear.inputs["Scale"].default_value = 10.5
    wear.inputs["Detail"].default_value = 9.0
    nt.links.new(geom.outputs["Position"], wear.inputs["Vector"])

    wear_ramp = nt.nodes.new("ShaderNodeValToRGB")
    wear_ramp.color_ramp.elements[0].position = 0.42
    wear_ramp.color_ramp.elements[0].color = (0.24, 0.25, 0.27, 1.0)
    wear_ramp.color_ramp.elements[1].position = 0.62
    wear_ramp.color_ramp.elements[1].color = (1.02, 1.01, 0.98, 1.0)
    nt.links.new(wear.outputs["Fac"], wear_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.85, base_sock, wear_ramp.outputs["Color"])

    if is_tactile:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.42
        hsv.inputs["Value"].default_value = 0.78
        nt.links.new(col, hsv.inputs["Color"])

        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(sep.outputs["X"], comb.inputs["X"])
        nt.links.new(sep.outputs["Y"], comb.inputs["Y"])

        tile = nt.nodes.new("ShaderNodeTexBrick")
        tile.offset = 0.0
        tile.inputs["Scale"].default_value = 0.85
        tile.inputs["Mortar Size"].default_value = 0.065
        tile.inputs["Brick Width"].default_value = 1.00
        tile.inputs["Row Height"].default_value = 1.15
        tile.inputs["Color1"].default_value = (1.05, 0.94, 0.78, 1.0)
        tile.inputs["Color2"].default_value = (0.44, 0.44, 0.44, 1.0)
        tile.inputs["Mortar"].default_value = (0.18, 0.18, 0.18, 1.0)
        nt.links.new(comb.outputs["Vector"], tile.inputs["Vector"])
        col = _mix_rgba(nt, "MULTIPLY", 0.92, hsv.outputs["Color"], tile.outputs["Color"])

    nt.links.new(col, bsdf.inputs["Base Color"])
    _attach_bump(nt, bsdf, grit.outputs["Fac"], strength=0.58, distance=0.014)


def _texture_paver_or_curb(mat: bpy.types.Material, is_curb: bool = False) -> None:
    """High-definition concrete stone pitting, mottled grime patches & aggregate bump (`f_10.0.png`)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    speckle = nt.nodes.new("ShaderNodeTexNoise")
    speckle.inputs["Scale"].default_value = 34.0 if is_curb else 22.0
    speckle.inputs["Detail"].default_value = 10.0
    speckle.inputs["Roughness"].default_value = 0.78
    nt.links.new(geom.outputs["Position"], speckle.inputs["Vector"])

    mottle = nt.nodes.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 2.4
    mottle.inputs["Detail"].default_value = 6.0
    mottle.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], mottle.inputs["Vector"])

    s_ramp = nt.nodes.new("ShaderNodeValToRGB")
    s_ramp.color_ramp.elements[0].position = 0.28
    s_ramp.color_ramp.elements[0].color = (0.56, 0.56, 0.57, 1.0) if is_curb else (0.70, 0.71, 0.72, 1.0)
    s_ramp.color_ramp.elements[1].position = 0.74
    s_ramp.color_ramp.elements[1].color = (1.36, 1.35, 1.32, 1.0) if is_curb else (1.18, 1.18, 1.16, 1.0)
    nt.links.new(speckle.outputs["Fac"], s_ramp.inputs["Fac"])

    m_ramp = nt.nodes.new("ShaderNodeValToRGB")
    m_ramp.color_ramp.elements[0].position = 0.30
    m_ramp.color_ramp.elements[0].color = (0.58, 0.57, 0.56, 1.0) if is_curb else (0.76, 0.76, 0.77, 1.0)
    m_ramp.color_ramp.elements[1].position = 0.72
    m_ramp.color_ramp.elements[1].color = (1.16, 1.15, 1.12, 1.0) if is_curb else (1.10, 1.10, 1.09, 1.0)
    nt.links.new(mottle.outputs["Fac"], m_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.78 if is_curb else 0.58, base_sock, s_ramp.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.68 if is_curb else 0.52, col, m_ramp.outputs["Color"])
    nt.links.new(col, bsdf.inputs["Base Color"])
    _attach_bump(nt, bsdf, speckle.outputs["Fac"], strength=0.45 if is_curb else 0.30, distance=0.011)


def _texture_green_curtain_facade(mat: bpy.types.Material) -> None:
    """R02 (`hero_glass_tower`): glossy bottle-green curtain-glass grid with matte mullions & sky Fresnel."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom, sep, uv_2d = _wall_planar_coords(nt)

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.92
    brick.inputs["Mortar Size"].default_value = 0.048
    brick.inputs["Mortar Smooth"].default_value = 0.08
    brick.inputs["Brick Width"].default_value = 1.35
    brick.inputs["Row Height"].default_value = 1.85
    brick.inputs["Color1"].default_value = (1.18, 1.30, 1.22, 1.0)
    brick.inputs["Color2"].default_value = (0.76, 0.90, 0.82, 1.0)
    brick.inputs["Mortar"].default_value = (0.04, 0.05, 0.05, 1.0)
    nt.links.new(uv_2d, brick.inputs["Vector"])

    # Subtle overcast Fresnel sheen over bottle-green glass panels (no white softbox glare)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    col = _mix_rgba(nt, "MULTIPLY", 0.88, base_sock, brick.outputs["Color"])
    col = _mix_rgba(nt, "MIX", lw.outputs["Facing"], col, (0.040, 0.056, 0.050, 1.0))

    # Subtle vertical weathering streaks
    map_drip = nt.nodes.new("ShaderNodeMapping")
    map_drip.inputs["Scale"].default_value = (2.6, 2.6, 0.14)
    nt.links.new(geom.outputs["Position"], map_drip.inputs["Vector"])
    drip = nt.nodes.new("ShaderNodeTexNoise")
    drip.inputs["Scale"].default_value = 2.4
    drip.inputs["Detail"].default_value = 7.0
    nt.links.new(map_drip.outputs["Vector"], drip.inputs["Vector"])
    drip_ramp = nt.nodes.new("ShaderNodeValToRGB")
    drip_ramp.color_ramp.elements[0].position = 0.38
    drip_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    drip_ramp.color_ramp.elements[1].position = 0.74
    drip_ramp.color_ramp.elements[1].color = (0.70, 0.72, 0.72, 1.0)
    nt.links.new(drip.outputs["Fac"], drip_ramp.inputs["Fac"])
    col = _mix_rgba(nt, "MULTIPLY", 0.32, col, drip_ramp.outputs["Color"])

    nt.links.new(col, bsdf.inputs["Base Color"])

    # Crisp emerald curtain glass (`0.046`) reflecting opposite buildings cleanly without washing upper green tint
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = 0.046
    r_map.inputs["To Max"].default_value = 0.62
    nt.links.new(brick.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    if "Metallic" in bsdf.inputs:
        m_map = nt.nodes.new("ShaderNodeMapRange")
        m_map.clamp = True
        m_map.inputs["From Min"].default_value = 0.0
        m_map.inputs["From Max"].default_value = 1.0
        m_map.inputs["To Min"].default_value = 0.04
        m_map.inputs["To Max"].default_value = 0.16
        nt.links.new(brick.outputs["Fac"], m_map.inputs["Value"])
        nt.links.new(m_map.outputs["Result"], bsdf.inputs["Metallic"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.78
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.44
        bsdf.inputs["Coat Roughness"].default_value = 0.025
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.52

    _attach_bump(nt, bsdf, brick.outputs["Fac"], strength=0.34, distance=0.014)


def _texture_facade_concrete(mat: bpy.types.Material, is_brick: bool = False, is_cladding: bool = False) -> None:
    """Fine architectural concrete formwork seams, vertical rainwater streaks, terracotta brick & satin metal cladding."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom, sep, uv_2d = _wall_planar_coords(nt)

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5 if is_brick else 0.0
    brick.inputs["Scale"].default_value = 2.2 if is_brick else (0.90 if is_cladding else 0.72)
    brick.inputs["Mortar Size"].default_value = 0.045 if is_brick else (0.024 if is_cladding else 0.018)
    brick.inputs["Mortar Smooth"].default_value = 0.22
    brick.inputs["Brick Width"].default_value = 0.75 if is_brick else (1.40 if is_cladding else 1.85)
    brick.inputs["Row Height"].default_value = 0.25 if is_brick else (1.05 if is_cladding else 1.15)
    brick.inputs["Color1"].default_value = (1.10, 1.08, 1.05, 1.0) if is_brick else (1.04, 1.03, 1.02, 1.0)
    brick.inputs["Color2"].default_value = (0.80, 0.82, 0.84, 1.0) if is_brick else (0.91, 0.92, 0.93, 1.0)
    brick.inputs["Mortar"].default_value = (0.28, 0.29, 0.31, 1.0) if is_brick else (0.56, 0.57, 0.59, 1.0)
    nt.links.new(uv_2d, brick.inputs["Vector"])

    # Subtle vertical rainwater streaks near upper parapets without muddy overall browning
    map_drip = nt.nodes.new("ShaderNodeMapping")
    map_drip.inputs["Scale"].default_value = (3.8, 3.8, 0.14)
    nt.links.new(geom.outputs["Position"], map_drip.inputs["Vector"])

    drip = nt.nodes.new("ShaderNodeTexNoise")
    drip.inputs["Scale"].default_value = 2.6
    drip.inputs["Detail"].default_value = 8.0
    drip.inputs["Roughness"].default_value = 0.74
    nt.links.new(map_drip.outputs["Vector"], drip.inputs["Vector"])

    drip_ramp = nt.nodes.new("ShaderNodeValToRGB")
    drip_ramp.color_ramp.elements[0].position = 0.36
    drip_ramp.color_ramp.elements[0].color = (1.06, 1.06, 1.06, 1.0)
    drip_ramp.color_ramp.elements[1].position = 0.72
    drip_ramp.color_ramp.elements[1].color = (0.58, 0.59, 0.60, 1.0)
    nt.links.new(drip.outputs["Fac"], drip_ramp.inputs["Fac"])

    stucco = nt.nodes.new("ShaderNodeTexNoise")
    stucco.inputs["Scale"].default_value = 26.0
    stucco.inputs["Detail"].default_value = 9.0
    nt.links.new(geom.outputs["Position"], stucco.inputs["Vector"])

    grid_fac = 0.72 if is_brick else (0.45 if is_cladding else 0.32)
    col = _mix_rgba(nt, "MULTIPLY", grid_fac, base_sock, brick.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.30 if is_cladding else 0.48, col, drip_ramp.outputs["Color"])

    # Ground splash grime (`z < 1.8m`)
    z_map = nt.nodes.new("ShaderNodeMapRange")
    z_map.clamp = True
    z_map.inputs["From Min"].default_value = 0.0
    z_map.inputs["From Max"].default_value = 1.85
    z_map.inputs["To Min"].default_value = 0.42
    z_map.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_map.inputs["Value"])
    col = _mix_rgba(nt, "MIX", z_map.outputs["Result"], col, (0.032, 0.030, 0.028, 1.0))

    nt.links.new(col, bsdf.inputs["Base Color"])

    if is_cladding:
        bsdf.inputs["Roughness"].default_value = 0.36
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = 0.35
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.55

    b_mix = nt.nodes.new("ShaderNodeMath")
    b_mix.operation = "MULTIPLY_ADD"
    b_mix.inputs[1].default_value = 0.65
    nt.links.new(brick.outputs["Fac"], b_mix.inputs[0])
    nt.links.new(stucco.outputs["Fac"], b_mix.inputs[2])
    _attach_bump(nt, bsdf, b_mix.outputs["Value"], strength=0.35 if is_brick else (0.14 if is_cladding else 0.28), distance=0.012)


def _texture_metal_or_pole(mat: bpy.types.Material) -> None:
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    n_ramp = nt.nodes.new("ShaderNodeValToRGB")
    n_ramp.color_ramp.elements[0].position = 0.28
    n_ramp.color_ramp.elements[0].color = (0.72, 0.73, 0.75, 1.0)
    n_ramp.color_ramp.elements[1].position = 0.74
    n_ramp.color_ramp.elements[1].color = (1.14, 1.14, 1.16, 1.0)
    nt.links.new(noise.outputs["Fac"], n_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.50, base_sock, n_ramp.outputs["Color"])
    nt.links.new(col, bsdf.inputs["Base Color"])
    _attach_bump(nt, bsdf, noise.outputs["Fac"], strength=0.14, distance=0.005)


def _texture_window_glass(mat: bpy.types.Material, mode: str = "office") -> None:
    """Upgraded architectural glazing (`office` per-room interior grid + coat, `storefront` warm glass, `shutter` corrugated)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom, sep, uv_2d = _wall_planar_coords(nt)

    if mode == "shutter":
        # Corrugated galvanized roller shutters (`f_10.0.png` R02/R03 ground doors)
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 18.0
        wave.inputs["Distortion"].default_value = 0.20
        nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.52, 0.54, 0.56, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (1.18, 1.20, 1.22, 1.0)
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

        col = _mix_rgba(nt, "MULTIPLY", 0.70, base_sock, ramp.outputs["Color"])
        nt.links.new(col, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.42
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = 0.45
        _attach_bump(nt, bsdf, wave.outputs["Fac"], strength=0.42, distance=0.012)
        return

    if mode == "storefront":
        # Fine retail shelves with vibrant multi-color produce boxes (`Marutoku` bottom-right, 0 bitmaps!)
        shelves = nt.nodes.new("ShaderNodeTexBrick")
        shelves.offset = 0.0
        shelves.inputs["Scale"].default_value = 1.05
        shelves.inputs["Mortar Size"].default_value = 0.014
        shelves.inputs["Mortar Smooth"].default_value = 0.05
        shelves.inputs["Brick Width"].default_value = 0.16
        shelves.inputs["Row Height"].default_value = 0.34
        shelves.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
        shelves.inputs["Color2"].default_value = (0.86, 0.86, 0.86, 1.0)
        shelves.inputs["Mortar"].default_value = (0.24, 0.24, 0.26, 1.0)
        nt.links.new(uv_2d, shelves.inputs["Vector"])

        goods = nt.nodes.new("ShaderNodeTexVoronoi")
        goods.inputs["Scale"].default_value = 7.5
        goods.inputs["Randomness"].default_value = 0.10
        nt.links.new(uv_2d, goods.inputs["Vector"])

        g_ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = g_ramp.color_ramp
        cr.elements[0].position = 0.16
        cr.elements[0].color = (0.48, 0.08, 0.06, 1.0)
        cr.elements[1].position = 0.84
        cr.elements[1].color = (0.08, 0.34, 0.12, 1.0)
        s1 = cr.elements.new(0.34)
        s1.color = (0.54, 0.34, 0.07, 1.0)
        s2 = cr.elements.new(0.50)
        s2.color = (0.50, 0.49, 0.46, 1.0)
        s3 = cr.elements.new(0.66)
        s3.color = (0.07, 0.22, 0.44, 1.0)
        nt.links.new(goods.outputs["Color"], g_ramp.inputs["Fac"])

        display_col = _mix_rgba(nt, "MULTIPLY", 1.0, shelves.outputs["Color"], g_ramp.outputs["Color"])

        # Smooth reflective transom above z=2.88m (no black void stripe)
        z_mask = nt.nodes.new("ShaderNodeMapRange")
        z_mask.clamp = True
        z_mask.inputs["From Min"].default_value = 2.82
        z_mask.inputs["From Max"].default_value = 3.00
        z_mask.inputs["To Min"].default_value = 1.0
        z_mask.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], z_mask.inputs["Value"])

        col = _mix_rgba(nt, "MIX", z_mask.outputs["Result"], (0.09, 0.10, 0.11, 1.0), display_col)
        nt.links.new(col, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.06
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.82
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.65
            bsdf.inputs["Coat Roughness"].default_value = 0.03
        if "Emission Color" in bsdf.inputs:
            nt.links.new(display_col, bsdf.inputs["Emission Color"])
            em_str = nt.nodes.new("ShaderNodeMath")
            em_str.operation = "MULTIPLY"
            em_str.inputs[1].default_value = 0.24
            nt.links.new(z_mask.outputs["Result"], em_str.inputs[0])
            nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        return

    if mode == "r02_facade":
        # R02 pale steel shutter + dark glass storefront entrance door (`Reference Blue Circle #2`)
        panel_grid = nt.nodes.new("ShaderNodeTexBrick")
        panel_grid.offset = 0.0
        panel_grid.inputs["Scale"].default_value = 0.60
        panel_grid.inputs["Mortar Size"].default_value = 0.035
        panel_grid.inputs["Brick Width"].default_value = 1.90
        panel_grid.inputs["Row Height"].default_value = 2.15
        panel_grid.inputs["Color1"].default_value = (1.08, 1.09, 1.10, 1.0)
        panel_grid.inputs["Color2"].default_value = (0.36, 0.38, 0.40, 1.0)
        panel_grid.inputs["Mortar"].default_value = (0.24, 0.25, 0.27, 1.0)
        nt.links.new(uv_2d, panel_grid.inputs["Vector"])

        slat = nt.nodes.new("ShaderNodeTexWave")
        slat.wave_type = "BANDS"
        slat.bands_direction = "Z"
        slat.inputs["Scale"].default_value = 16.0
        slat.inputs["Distortion"].default_value = 0.15
        nt.links.new(geom.outputs["Position"], slat.inputs["Vector"])
        s_ramp = nt.nodes.new("ShaderNodeValToRGB")
        s_ramp.color_ramp.elements[0].position = 0.25
        s_ramp.color_ramp.elements[0].color = (0.78, 0.80, 0.82, 1.0)
        s_ramp.color_ramp.elements[1].position = 0.78
        s_ramp.color_ramp.elements[1].color = (1.12, 1.13, 1.14, 1.0)
        nt.links.new(slat.outputs["Fac"], s_ramp.inputs["Fac"])

        col = _mix_rgba(nt, "MULTIPLY", 0.80, base_sock, panel_grid.outputs["Color"])
        col = _mix_rgba(nt, "MULTIPLY", 0.45, col, s_ramp.outputs["Color"])
        nt.links.new(col, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.34
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = 0.18
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.16
            bsdf.inputs["Coat Roughness"].default_value = 0.10
        _attach_bump(nt, bsdf, slat.outputs["Fac"], strength=0.22, distance=0.008)
        return

    if mode == "cafe":
        # Active lit ground-floor shopfront & cafe glazing (`Reference Blue Circle #3`)
        mullion = nt.nodes.new("ShaderNodeTexBrick")
        mullion.offset = 0.0
        mullion.inputs["Scale"].default_value = 0.85
        mullion.inputs["Mortar Size"].default_value = 0.042
        mullion.inputs["Brick Width"].default_value = 1.15
        mullion.inputs["Row Height"].default_value = 2.40
        mullion.inputs["Color1"].default_value = (1.15, 0.94, 0.72, 1.0)
        mullion.inputs["Color2"].default_value = (0.82, 0.72, 0.60, 1.0)
        mullion.inputs["Mortar"].default_value = (0.14, 0.15, 0.17, 1.0)
        nt.links.new(uv_2d, mullion.inputs["Vector"])

        z_win = nt.nodes.new("ShaderNodeMapRange")
        z_win.clamp = True
        z_win.inputs["From Min"].default_value = 0.65
        z_win.inputs["From Max"].default_value = 0.82
        z_win.inputs["To Min"].default_value = 0.0
        z_win.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], z_win.inputs["Value"])

        col = _mix_rgba(nt, "MULTIPLY", 0.85, base_sock, mullion.outputs["Color"])
        col = _mix_rgba(nt, "MIX", z_win.outputs["Result"], (0.045, 0.042, 0.040, 1.0), col)
        nt.links.new(col, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.06
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.82
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.62
            bsdf.inputs["Coat Roughness"].default_value = 0.03
        if "Emission Color" in bsdf.inputs:
            nt.links.new(col, bsdf.inputs["Emission Color"])
            em_str = nt.nodes.new("ShaderNodeMath")
            em_str.operation = "MULTIPLY"
            em_str.inputs[1].default_value = 0.28
            nt.links.new(z_win.outputs["Result"], em_str.inputs[0])
            nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        return

    # `office` mode: crisp mirror-reflective dark glass with smoky per-room blinds (`f_10.0.png` R01/R03)
    rooms = nt.nodes.new("ShaderNodeTexBrick")
    rooms.offset = 0.0
    rooms.inputs["Scale"].default_value = 0.55
    rooms.inputs["Mortar Size"].default_value = 0.022
    rooms.inputs["Brick Width"].default_value = 1.40
    rooms.inputs["Row Height"].default_value = 1.85
    rooms.inputs["Color1"].default_value = (0.78, 0.86, 0.90, 1.0)
    rooms.inputs["Color2"].default_value = (1.42, 1.46, 1.40, 1.0)
    rooms.inputs["Mortar"].default_value = (0.32, 0.35, 0.38, 1.0)
    nt.links.new(uv_2d, rooms.inputs["Vector"])

    blinds = nt.nodes.new("ShaderNodeTexWave")
    blinds.wave_type = "BANDS"
    blinds.bands_direction = "Z"
    blinds.inputs["Scale"].default_value = 11.0
    blinds.inputs["Distortion"].default_value = 0.10
    nt.links.new(geom.outputs["Position"], blinds.inputs["Vector"])
    b_ramp = nt.nodes.new("ShaderNodeValToRGB")
    b_ramp.color_ramp.elements[0].position = 0.25
    b_ramp.color_ramp.elements[0].color = (0.84, 0.87, 0.89, 1.0)
    b_ramp.color_ramp.elements[1].position = 0.78
    b_ramp.color_ramp.elements[1].color = (1.14, 1.15, 1.13, 1.0)
    nt.links.new(blinds.outputs["Fac"], b_ramp.inputs["Fac"])

    # Soft floor-to-floor interior variation (avoid pitch-black crush)
    var = nt.nodes.new("ShaderNodeTexNoise")
    var.inputs["Scale"].default_value = 0.42
    var.inputs["Detail"].default_value = 2.0
    nt.links.new(geom.outputs["Position"], var.inputs["Vector"])
    v_ramp = nt.nodes.new("ShaderNodeValToRGB")
    v_ramp.color_ramp.elements[0].position = 0.35
    v_ramp.color_ramp.elements[0].color = (0.78, 0.84, 0.88, 1.0)
    v_ramp.color_ramp.elements[1].position = 0.72
    v_ramp.color_ramp.elements[1].color = (1.42, 1.40, 1.34, 1.0)
    nt.links.new(var.outputs["Fac"], v_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.68, base_sock, rooms.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.55, col, b_ramp.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.55, col, v_ramp.outputs["Color"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    col = _mix_rgba(nt, "MIX", lw.outputs["Facing"], col, (0.048, 0.058, 0.068, 1.0))

    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.040
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.92
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.018


def _texture_skyline_tower_windows(mat: bpy.types.Material, has_top_sign: bool = False) -> None:
    """Multi-story procedural office windows & rooftop fascia on background skyline towers (`Blue Circle #1` & `Red Circle #4`)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom, sep, uv_2d = _wall_planar_coords(nt)

    win = nt.nodes.new("ShaderNodeTexBrick")
    win.offset = 0.0
    win.inputs["Scale"].default_value = 0.86
    win.inputs["Mortar Size"].default_value = 0.22
    win.inputs["Mortar Smooth"].default_value = 0.05
    win.inputs["Brick Width"].default_value = 1.05
    win.inputs["Row Height"].default_value = 1.65
    win.inputs["Color1"].default_value = (0.14, 0.16, 0.20, 1.0)
    win.inputs["Color2"].default_value = (0.30, 0.33, 0.38, 1.0)
    win.inputs["Mortar"].default_value = (1.10, 1.10, 1.08, 1.0)
    nt.links.new(uv_2d, win.inputs["Vector"])

    col = _mix_rgba(nt, "MULTIPLY", 0.92, base_sock, win.outputs["Color"])
    if has_top_sign:
        # Clean dark architectural parapet cap strictly at roof rim (`46.4..47.4m`), keeping full-height windows crisp
        z_sign = nt.nodes.new("ShaderNodeMapRange")
        z_sign.clamp = True
        z_sign.inputs["From Min"].default_value = 46.2
        z_sign.inputs["From Max"].default_value = 47.4
        z_sign.inputs["To Min"].default_value = 0.0
        z_sign.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], z_sign.inputs["Value"])
        col = _mix_rgba(nt, "MIX", z_sign.outputs["Result"], col, (0.14, 0.15, 0.17, 1.0))

    nt.links.new(col, bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = 0.07
    r_map.inputs["To Max"].default_value = 0.84
    nt.links.new(win.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    _attach_bump(nt, bsdf, win.outputs["Fac"], strength=0.35, distance=0.025)


def _texture_sign_weathering(mat: bpy.types.Material) -> None:
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    grit = nt.nodes.new("ShaderNodeTexNoise")
    grit.inputs["Scale"].default_value = 14.0
    grit.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], grit.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.82, 0.82, 0.83, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (1.05, 1.05, 1.04, 1.0)
    nt.links.new(grit.outputs["Fac"], ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.42, base_sock, ramp.outputs["Color"])
    nt.links.new(col, bsdf.inputs["Base Color"])


def build(cfg) -> dict:
    """Apply procedural texture upgrades cleanly onto existing Stage 3 `L03_*` materials."""
    _encode_road_track_attribute(cfg)
    upgraded = 0

    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nm = mat.name
        if nm == "L03_Road_Asphalt":
            _texture_road_asphalt(mat)
            upgraded += 1
        elif nm in ("L03_RoadPaint_Yellow", "L03_RoadPaint_White", "L03_Tactile_Ochre"):
            _texture_road_paint(mat, is_tactile=(nm == "L03_Tactile_Ochre"))
            upgraded += 1
        elif nm.startswith("L03_Paver_") or nm in ("L03_Sidewalk_Base", "L03_Curb_Granite"):
            _texture_paver_or_curb(mat, is_curb=(nm == "L03_Curb_Granite"))
            upgraded += 1
        elif nm == "L03_R02_ForestGreen":
            _texture_green_curtain_facade(mat)
            upgraded += 1
        elif nm == "L03_R05_Terracotta":
            _texture_facade_concrete(mat, is_brick=True)
            upgraded += 1
        elif nm in ("L03_R01_Charcoal", "L03_Skyline_DarkSteel"):
            _texture_facade_concrete(mat, is_cladding=True)
            upgraded += 1
        elif nm in ("L03_Skyline_WarmStone", "L03_Skyline_CoolSlate", "L03_R_SandTaupe"):
            _texture_skyline_tower_windows(mat, has_top_sign=(nm == "L03_Skyline_WarmStone"))
            upgraded += 1
        elif nm in (
            "L03_R03_WarmCream", "L03_R03_GroundWood", "L03_R04_NavySlate",
            "L03_L01_WarmBeige", "L03_L02_CoolConcrete", "L03_L03_SteelBlue",
            "L03_L04_WarmTaupe", "L03_L05_SageSlate", "L03_Overpass_Concrete", "L03_Overpass_Pier",
            "L03_Awning_Crimson",
        ):
            _texture_facade_concrete(mat, is_brick=False)
            upgraded += 1
        elif nm in ("L03_Rail_GalvSteel", "L03_Pole_Silver", "L03_Iron_Cast", "L03_Vending_Blue", "L03_Vending_White"):
            _texture_metal_or_pole(mat)
            upgraded += 1
        elif nm == "L03_Vending_Showcase":
            _texture_window_glass(mat, mode="storefront")
            upgraded += 1
        elif nm == "L03_Glass_DarkTint":
            _texture_window_glass(mat, mode="office")
            upgraded += 1
        elif nm == "L03_Glass_Storefront":
            _texture_window_glass(mat, mode="storefront")
            upgraded += 1
        elif nm == "L03_Shop_R02_Facade":
            _texture_window_glass(mat, mode="r02_facade")
            upgraded += 1
        elif nm == "L03_Shop_ActiveCafe":
            _texture_window_glass(mat, mode="cafe")
            upgraded += 1
        elif nm == "L03_Shutter_Metal":
            _texture_window_glass(mat, mode="shutter")
            upgraded += 1
        elif nm.startswith("L03_Tex_") or nm.startswith("L03_Sign_"):
            _texture_sign_weathering(mat)
            upgraded += 1

    return {"procedural_materials_upgraded": upgraded, "external_bitmaps_added": 0}
