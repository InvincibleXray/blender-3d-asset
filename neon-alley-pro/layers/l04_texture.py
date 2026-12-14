"""Layer 04 — Procedural Urban Surface Textures (`l04_texture.py`).

Adds 24+ procedural Blender shader-node patterns across every surface with
ZERO image downloads (`0 image textures`):
- Alley asphalt: gritty coarse/fine tarmac aggregate, clearly readable longitudinal
  tire-wear tracks, rare warped organic hairline tar cracks, curb gutter grime &
  weathered/chipped painted white road stripes.
- Curbs: concrete expansion-joint grooves, speckled granite grain, lower splash grime.
- Brick walls & piers: running-bond red/terracotta & grey masonry with mortar relief,
  kiln grain, damp base grime & vertical rainwater streaks.
- Lower piers / shop alcoves: stacked square mosaic ceramic tiles with crisp dark grout.
- Far-left cream piers & 2F-5F apartment blocks: high-contrast concrete formwork panel
  grids, multi-scale mottled concrete stains, rainwater streaks under overhangs & bump.
- Shutters, awnings, metal trim, utility poles, crates & signs: dusty streak-stained
  corrugated shutters, woven canvas, scuffed industrial plastic & bottom road dust.
"""

import bpy


def _get_existing_base_socket(nt: bpy.types.NodeTree, bsdf: bpy.types.Node):
    """Return upstream Base Color output socket from Layer 3 (or fallback constant node)."""
    inp = bsdf.inputs.get("Base Color")
    if inp and inp.is_linked:
        return inp.links[0].from_socket
    val = tuple(inp.default_value) if inp else (0.5, 0.5, 0.5, 1.0)
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = val
    return rgb.outputs[0]


def _mix_rgba(nt: bpy.types.NodeTree, blend_type: str, factor, col_a, col_b):
    """Create a Blender 5.3 ShaderNodeMix (RGBA) node cleanly."""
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


def _wall_planar_uv(nt: bpy.types.NodeTree):
    """Map object-space horizontal perimeter (X+Y) -> U and vertical Z -> V in meters for TexBrick."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    return tc, sep, comb.outputs["Vector"]


def _add_rain_streak_and_grime(
    nt: bpy.types.NodeTree, tc, sep, base_col_sock, bottom_z: float = 1.4, strength: float = 0.45
):
    """Overlay visible vertical rainwater drip streaks + damp ground-splash grime along Z."""
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.8, 1.8, 0.22)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    drip_noise = nt.nodes.new("ShaderNodeTexNoise")
    drip_noise.inputs["Scale"].default_value = 2.8
    drip_noise.inputs["Detail"].default_value = 7.0
    drip_noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(mapping.outputs["Vector"], drip_noise.inputs["Vector"])

    drip_ramp = nt.nodes.new("ShaderNodeValToRGB")
    drip_ramp.color_ramp.elements[0].position = 0.34
    drip_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    drip_ramp.color_ramp.elements[1].position = 0.74
    drip_ramp.color_ramp.elements[1].color = (0.42, 0.40, 0.39, 1.0)
    nt.links.new(drip_noise.outputs["Fac"], drip_ramp.inputs["Fac"])

    z_div = nt.nodes.new("ShaderNodeMapRange")
    z_div.clamp = True
    z_div.inputs["From Min"].default_value = 0.0
    z_div.inputs["From Max"].default_value = bottom_z
    z_div.inputs["To Min"].default_value = 0.60
    z_div.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_div.inputs["Value"])

    dirt_dark = _mix_rgba(nt, "MULTIPLY", strength, base_col_sock, drip_ramp.outputs["Color"])
    dirty = _mix_rgba(nt, "MIX", z_div.outputs["Result"], dirt_dark, (0.038, 0.036, 0.035, 1.0))
    return dirty, drip_noise.outputs["Fac"]


def _texture_road_asphalt(mat: bpy.types.Material) -> None:
    """Upgrade road asphalt with gritty tarmac aggregate, visible tire ruts, fine organic cracks & chipped white stripes."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    u_m = nt.nodes.new("ShaderNodeMath")
    u_m.operation = "MULTIPLY"
    u_m.inputs[1].default_value = 2.1
    nt.links.new(sep_uv.outputs["X"], u_m.inputs[0])

    road_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_m.outputs["Value"], road_vec.inputs["X"])
    nt.links.new(sep_uv.outputs["Y"], road_vec.inputs["Y"])

    # 1. Strong gritty coarse + fine asphalt tarmac speckle (reads crisply at phone size!)
    agg_pebble = nt.nodes.new("ShaderNodeTexNoise")
    agg_pebble.noise_dimensions = "2D"
    agg_pebble.inputs["Scale"].default_value = 68.0
    agg_pebble.inputs["Detail"].default_value = 12.0
    agg_pebble.inputs["Roughness"].default_value = 0.80
    nt.links.new(road_vec.outputs["Vector"], agg_pebble.inputs["Vector"])

    agg_mid = nt.nodes.new("ShaderNodeTexNoise")
    agg_mid.noise_dimensions = "2D"
    agg_mid.inputs["Scale"].default_value = 18.0
    agg_mid.inputs["Detail"].default_value = 8.0
    agg_mid.inputs["Roughness"].default_value = 0.70
    nt.links.new(road_vec.outputs["Vector"], agg_mid.inputs["Vector"])

    agg_coarse = nt.nodes.new("ShaderNodeTexNoise")
    agg_coarse.noise_dimensions = "2D"
    agg_coarse.inputs["Scale"].default_value = 1.65
    agg_coarse.inputs["Detail"].default_value = 5.0
    agg_coarse.inputs["Roughness"].default_value = 0.62
    nt.links.new(road_vec.outputs["Vector"], agg_coarse.inputs["Vector"])

    # Specked mineral aggregate contrast (subtle light quartz + dark bitumen bits)
    agg_tint = nt.nodes.new("ShaderNodeValToRGB")
    agg_tint.color_ramp.elements[0].position = 0.28
    agg_tint.color_ramp.elements[0].color = (0.62, 0.64, 0.68, 1.0)
    agg_tint.color_ramp.elements[1].position = 0.72
    agg_tint.color_ramp.elements[1].color = (1.30, 1.30, 1.32, 1.0)
    nt.links.new(agg_pebble.outputs["Fac"], agg_tint.inputs["Fac"])

    mid_tint = nt.nodes.new("ShaderNodeValToRGB")
    mid_tint.color_ramp.elements[0].position = 0.30
    mid_tint.color_ramp.elements[0].color = (0.76, 0.78, 0.82, 1.0)
    mid_tint.color_ramp.elements[1].position = 0.74
    mid_tint.color_ramp.elements[1].color = (1.20, 1.20, 1.22, 1.0)
    nt.links.new(agg_mid.outputs["Fac"], mid_tint.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.85, base_sock, agg_tint.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.65, col, mid_tint.outputs["Color"])

    # 2. Longitudinal tire-wear tracks with subtle longitudinal streak modulation (UV.x = +-0.32 & faint center line)
    abs_u = nt.nodes.new("ShaderNodeMath")
    abs_u.operation = "ABSOLUTE"
    nt.links.new(sep_uv.outputs["X"], abs_u.inputs[0])

    # Slight organic wander along v so tire ruts don't look ruler-drawn
    rut_wander = nt.nodes.new("ShaderNodeTexNoise")
    rut_wander.noise_dimensions = "2D"
    rut_wander.inputs["Scale"].default_value = 0.35
    nt.links.new(road_vec.outputs["Vector"], rut_wander.inputs["Vector"])

    u_jiggle = nt.nodes.new("ShaderNodeMapRange")
    u_jiggle.inputs["From Min"].default_value = 0.0
    u_jiggle.inputs["From Max"].default_value = 1.0
    u_jiggle.inputs["To Min"].default_value = -0.025
    u_jiggle.inputs["To Max"].default_value = 0.025
    nt.links.new(rut_wander.outputs["Fac"], u_jiggle.inputs["Value"])

    u_shifted = nt.nodes.new("ShaderNodeMath")
    u_shifted.operation = "ADD"
    nt.links.new(abs_u.outputs["Value"], u_shifted.inputs[0])
    nt.links.new(u_jiggle.outputs["Result"], u_shifted.inputs[1])

    dist_track = nt.nodes.new("ShaderNodeMath")
    dist_track.operation = "SUBTRACT"
    dist_track.inputs[1].default_value = 0.32
    nt.links.new(u_shifted.outputs["Value"], dist_track.inputs[0])

    abs_track = nt.nodes.new("ShaderNodeMath")
    abs_track.operation = "ABSOLUTE"
    nt.links.new(dist_track.outputs["Value"], abs_track.inputs[0])

    track_mask = nt.nodes.new("ShaderNodeMapRange")
    track_mask.clamp = True
    track_mask.inputs["From Min"].default_value = 0.02
    track_mask.inputs["From Max"].default_value = 0.22
    track_mask.inputs["To Min"].default_value = 0.56
    track_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_track.outputs["Value"], track_mask.inputs["Value"])

    # Fine longitudinal asphalt wear streaks (stretched along V)
    streak_vec = nt.nodes.new("ShaderNodeMapping")
    streak_vec.inputs["Scale"].default_value = (12.0, 0.35, 1.0)
    nt.links.new(road_vec.outputs["Vector"], streak_vec.inputs["Vector"])

    tire_streaks = nt.nodes.new("ShaderNodeTexNoise")
    tire_streaks.noise_dimensions = "2D"
    tire_streaks.inputs["Scale"].default_value = 1.8
    tire_streaks.inputs["Detail"].default_value = 6.0
    nt.links.new(streak_vec.outputs["Vector"], tire_streaks.inputs["Vector"])

    streak_darken = nt.nodes.new("ShaderNodeValToRGB")
    streak_darken.color_ramp.elements[0].position = 0.35
    streak_darken.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    streak_darken.color_ramp.elements[1].position = 0.78
    streak_darken.color_ramp.elements[1].color = (0.48, 0.50, 0.54, 1.0)
    nt.links.new(tire_streaks.outputs["Fac"], streak_darken.inputs["Fac"])

    col = _mix_rgba(nt, "MIX", track_mask.outputs["Result"], col, (0.010, 0.012, 0.016, 1.0))
    col = _mix_rgba(nt, "MULTIPLY", 0.55, col, streak_darken.outputs["Color"])

    # Edge curb gutter dirt & damp darkening (|u| > 0.77)
    gutter_mask = nt.nodes.new("ShaderNodeMapRange")
    gutter_mask.clamp = True
    gutter_mask.inputs["From Min"].default_value = 0.77
    gutter_mask.inputs["From Max"].default_value = 0.96
    gutter_mask.inputs["To Min"].default_value = 0.0
    gutter_mask.inputs["To Max"].default_value = 0.45
    nt.links.new(abs_u.outputs["Value"], gutter_mask.inputs["Value"])
    col = _mix_rgba(nt, "MIX", gutter_mask.outputs["Result"], col, (0.011, 0.012, 0.015, 1.0))

    # 3. Rare heavily-warped organic hairline tar cracks (NO geometric polygon cobwebs!)
    warp_noise = nt.nodes.new("ShaderNodeTexNoise")
    warp_noise.noise_dimensions = "2D"
    warp_noise.inputs["Scale"].default_value = 3.2
    warp_noise.inputs["Detail"].default_value = 6.0
    warp_noise.inputs["Distortion"].default_value = 1.6
    nt.links.new(road_vec.outputs["Vector"], warp_noise.inputs["Vector"])

    crack_warp = _mix_rgba(nt, "MIX", 0.46, road_vec.outputs["Vector"], warp_noise.outputs["Color"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 1.55
    nt.links.new(crack_warp, vor.inputs["Vector"])

    crack_edge = nt.nodes.new("ShaderNodeMapRange")
    crack_edge.clamp = True
    crack_edge.inputs["From Min"].default_value = 0.0
    crack_edge.inputs["From Max"].default_value = 0.013
    crack_edge.inputs["To Min"].default_value = 1.0
    crack_edge.inputs["To Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], crack_edge.inputs["Value"])

    patch_gate = nt.nodes.new("ShaderNodeMapRange")
    patch_gate.clamp = True
    patch_gate.inputs["From Min"].default_value = 0.56
    patch_gate.inputs["From Max"].default_value = 0.74
    patch_gate.inputs["To Min"].default_value = 0.0
    patch_gate.inputs["To Max"].default_value = 0.48
    nt.links.new(agg_coarse.outputs["Fac"], patch_gate.inputs["Value"])

    crack_fac = nt.nodes.new("ShaderNodeMath")
    crack_fac.operation = "MULTIPLY"
    nt.links.new(crack_edge.outputs["Result"], crack_fac.inputs[0])
    nt.links.new(patch_gate.outputs["Result"], crack_fac.inputs[1])
    col = _mix_rgba(nt, "MIX", crack_fac.outputs["Value"], col, (0.005, 0.006, 0.008, 1.0))

    # 4. Weathered chipping & tyre scuff breaks on painted white shoulder stripes (0.68 < |u| < 0.745)
    stripe_gt = nt.nodes.new("ShaderNodeMath")
    stripe_gt.operation = "GREATER_THAN"
    stripe_gt.inputs[1].default_value = 0.675
    nt.links.new(abs_u.outputs["Value"], stripe_gt.inputs[0])

    stripe_lt = nt.nodes.new("ShaderNodeMath")
    stripe_lt.operation = "LESS_THAN"
    stripe_lt.inputs[1].default_value = 0.750
    nt.links.new(abs_u.outputs["Value"], stripe_lt.inputs[0])

    stripe_band = nt.nodes.new("ShaderNodeMath")
    stripe_band.operation = "MULTIPLY"
    nt.links.new(stripe_gt.outputs["Value"], stripe_band.inputs[0])
    nt.links.new(stripe_lt.outputs["Value"], stripe_band.inputs[1])

    chip_mask = nt.nodes.new("ShaderNodeMapRange")
    chip_mask.clamp = True
    chip_mask.inputs["From Min"].default_value = 0.54
    chip_mask.inputs["From Max"].default_value = 0.68
    chip_mask.inputs["To Min"].default_value = 0.0
    chip_mask.inputs["To Max"].default_value = 0.85
    nt.links.new(agg_mid.outputs["Fac"], chip_mask.inputs["Value"])

    stripe_chip = nt.nodes.new("ShaderNodeMath")
    stripe_chip.operation = "MULTIPLY"
    nt.links.new(stripe_band.outputs["Value"], stripe_chip.inputs[0])
    nt.links.new(chip_mask.outputs["Result"], stripe_chip.inputs[1])
    col = _mix_rgba(nt, "MIX", stripe_chip.outputs["Value"], col, (0.022, 0.025, 0.030, 1.0))

    # Roughness nuance: tire ruts slightly smoother 0.58 vs gritty coarse tarmac 0.86
    r_var = nt.nodes.new("ShaderNodeMapRange")
    r_var.clamp = True
    r_var.inputs["From Min"].default_value = 0.0
    r_var.inputs["From Max"].default_value = 0.56
    r_var.inputs["To Min"].default_value = 0.86
    r_var.inputs["To Max"].default_value = 0.58
    nt.links.new(track_mask.outputs["Result"], r_var.inputs["Value"])
    nt.links.new(r_var.outputs["Result"], bsdf.inputs["Roughness"])

    # Asphalt pebble + aggregate + hairline crack bump
    bump_sum = nt.nodes.new("ShaderNodeMath")
    bump_sum.operation = "ADD"
    p_sc = nt.nodes.new("ShaderNodeMath")
    p_sc.operation = "MULTIPLY"
    p_sc.inputs[1].default_value = 0.72
    nt.links.new(agg_pebble.outputs["Fac"], p_sc.inputs[0])
    m_sc = nt.nodes.new("ShaderNodeMath")
    m_sc.operation = "MULTIPLY"
    m_sc.inputs[1].default_value = 0.28
    nt.links.new(agg_mid.outputs["Fac"], m_sc.inputs[0])
    nt.links.new(p_sc.outputs["Value"], bump_sum.inputs[0])
    nt.links.new(m_sc.outputs["Value"], bump_sum.inputs[1])

    bump_h = nt.nodes.new("ShaderNodeMath")
    bump_h.operation = "SUBTRACT"
    nt.links.new(bump_sum.outputs["Value"], bump_h.inputs[0])
    crack_depth = nt.nodes.new("ShaderNodeMath")
    crack_depth.operation = "MULTIPLY"
    crack_depth.inputs[1].default_value = 1.2
    nt.links.new(crack_fac.outputs["Value"], crack_depth.inputs[0])
    nt.links.new(crack_depth.outputs["Value"], bump_h.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.78
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(bump_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(col, bsdf.inputs["Base Color"])


def _texture_brick_facade(mat: bpy.types.Material, is_warm_brick: bool = True) -> None:
    """Apply running-bond urban masonry brick courses with mortar grooves, grime & surface relief."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc, sep, wall_uv = _wall_planar_uv(nt)

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.offset_frequency = 2
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.28
    brick.inputs["Row Height"].default_value = 0.095
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Mortar Smooth"].default_value = 0.15
    if is_warm_brick:
        brick.inputs["Color1"].default_value = (0.38, 0.072, 0.038, 1.0)
        brick.inputs["Color2"].default_value = (0.17, 0.036, 0.020, 1.0)
        brick.inputs["Mortar"].default_value = (0.18, 0.17, 0.16, 1.0)
    else:
        brick.inputs["Color1"].default_value = (0.42, 0.43, 0.46, 1.0)
        brick.inputs["Color2"].default_value = (0.24, 0.25, 0.28, 1.0)
        brick.inputs["Mortar"].default_value = (0.12, 0.12, 0.13, 1.0)
    nt.links.new(wall_uv, brick.inputs["Vector"])

    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 28.0
    grain.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])

    grain_tint = nt.nodes.new("ShaderNodeValToRGB")
    grain_tint.color_ramp.elements[0].position = 0.28
    grain_tint.color_ramp.elements[0].color = (0.72, 0.70, 0.68, 1.0)
    grain_tint.color_ramp.elements[1].position = 0.75
    grain_tint.color_ramp.elements[1].color = (1.16, 1.14, 1.12, 1.0)
    nt.links.new(grain.outputs["Fac"], grain_tint.inputs["Fac"])

    blended = _mix_rgba(nt, "MIX", 0.80, base_sock, brick.outputs["Color"])
    blended = _mix_rgba(nt, "MULTIPLY", 0.68, blended, grain_tint.outputs["Color"])
    final_col, _ = _add_rain_streak_and_grime(nt, tc, sep, blended, bottom_z=1.5, strength=0.40)

    inv_mortar = nt.nodes.new("ShaderNodeMath")
    inv_mortar.operation = "SUBTRACT"
    inv_mortar.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv_mortar.inputs[1])

    brick_h = nt.nodes.new("ShaderNodeMath")
    brick_h.operation = "MULTIPLY"
    brick_h.inputs[1].default_value = 0.85
    nt.links.new(inv_mortar.outputs["Value"], brick_h.inputs[0])

    h_sum = nt.nodes.new("ShaderNodeMath")
    h_sum.operation = "ADD"
    nt.links.new(brick_h.outputs["Value"], h_sum.inputs[0])
    g_scaled = nt.nodes.new("ShaderNodeMath")
    g_scaled.operation = "MULTIPLY"
    g_scaled.inputs[1].default_value = 0.25
    nt.links.new(grain.outputs["Fac"], g_scaled.inputs[0])
    nt.links.new(g_scaled.outputs["Value"], h_sum.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.80
    bump.inputs["Distance"].default_value = 0.016
    nt.links.new(h_sum.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(final_col, bsdf.inputs["Base Color"])


def _texture_ceramic_tiles(mat: bpy.types.Material, light_tile: bool = True) -> None:
    """Apply clean Japanese urban square mosaic ceramic tiles onto ground alcoves & piers."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc, sep, wall_uv = _wall_planar_uv(nt)

    tiles = nt.nodes.new("ShaderNodeTexBrick")
    tiles.offset = 0.0
    tiles.inputs["Scale"].default_value = 1.0
    tiles.inputs["Brick Width"].default_value = 0.16
    tiles.inputs["Row Height"].default_value = 0.16
    tiles.inputs["Mortar Size"].default_value = 0.011
    tiles.inputs["Mortar Smooth"].default_value = 0.08
    if light_tile:
        tiles.inputs["Color1"].default_value = (0.58, 0.59, 0.62, 1.0)
        tiles.inputs["Color2"].default_value = (0.44, 0.45, 0.49, 1.0)
        tiles.inputs["Mortar"].default_value = (0.08, 0.085, 0.095, 1.0)
    else:
        tiles.inputs["Color1"].default_value = (0.24, 0.27, 0.32, 1.0)
        tiles.inputs["Color2"].default_value = (0.17, 0.19, 0.23, 1.0)
        tiles.inputs["Mortar"].default_value = (0.04, 0.045, 0.055, 1.0)
    nt.links.new(wall_uv, tiles.inputs["Vector"])

    blended = _mix_rgba(nt, "MIX", 0.74, base_sock, tiles.outputs["Color"])
    final_col, _ = _add_rain_streak_and_grime(nt, tc, sep, blended, bottom_z=1.15, strength=0.36)

    inv_grout = nt.nodes.new("ShaderNodeMath")
    inv_grout.operation = "SUBTRACT"
    inv_grout.inputs[0].default_value = 1.0
    nt.links.new(tiles.outputs["Fac"], inv_grout.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.74
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(inv_grout.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.54
    nt.links.new(final_col, bsdf.inputs["Base Color"])


def _texture_concrete_panels(
    mat: bpy.types.Material,
    panel_w: float = 1.25,
    panel_h: float = 0.68,
    stagger: float = 0.0,
) -> None:
    """Apply high-contrast architectural poured concrete panel grids, blotches, rain streaks & micro-pitting."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc, sep, wall_uv = _wall_planar_uv(nt)

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 1.35
    noise_macro.inputs["Detail"].default_value = 7.0
    noise_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.inputs["Scale"].default_value = 26.0
    noise_micro.inputs["Detail"].default_value = 9.0
    noise_micro.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], noise_micro.inputs["Vector"])

    mottle = nt.nodes.new("ShaderNodeValToRGB")
    mottle.color_ramp.elements[0].position = 0.26
    mottle.color_ramp.elements[0].color = (0.62, 0.63, 0.66, 1.0)
    mottle.color_ramp.elements[1].position = 0.74
    mottle.color_ramp.elements[1].color = (1.22, 1.20, 1.18, 1.0)
    nt.links.new(noise_macro.outputs["Fac"], mottle.inputs["Fac"])

    micro_tint = nt.nodes.new("ShaderNodeValToRGB")
    micro_tint.color_ramp.elements[0].position = 0.25
    micro_tint.color_ramp.elements[0].color = (0.78, 0.78, 0.80, 1.0)
    micro_tint.color_ramp.elements[1].position = 0.76
    micro_tint.color_ramp.elements[1].color = (1.14, 1.14, 1.14, 1.0)
    nt.links.new(noise_micro.outputs["Fac"], micro_tint.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.80, base_sock, mottle.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.62, col, micro_tint.outputs["Color"])

    # High-contrast poured concrete / dressed blockwork seams (clearly readable even on 2F-5F towers!)
    panels = nt.nodes.new("ShaderNodeTexBrick")
    panels.offset = stagger
    panels.offset_frequency = 2
    panels.inputs["Scale"].default_value = 1.0
    panels.inputs["Brick Width"].default_value = panel_w
    panels.inputs["Row Height"].default_value = panel_h
    panels.inputs["Mortar Size"].default_value = 0.022
    panels.inputs["Mortar Smooth"].default_value = 0.10
    panels.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    panels.inputs["Color2"].default_value = (0.80, 0.81, 0.84, 1.0)
    panels.inputs["Mortar"].default_value = (0.20, 0.21, 0.24, 1.0)
    nt.links.new(wall_uv, panels.inputs["Vector"])

    col = _mix_rgba(nt, "MULTIPLY", 0.92, col, panels.outputs["Color"])
    final_col, _ = _add_rain_streak_and_grime(nt, tc, sep, col, bottom_z=1.55, strength=0.56)

    inv_seam = nt.nodes.new("ShaderNodeMath")
    inv_seam.operation = "SUBTRACT"
    inv_seam.inputs[0].default_value = 1.0
    nt.links.new(panels.outputs["Fac"], inv_seam.inputs[1])

    h_mix = nt.nodes.new("ShaderNodeMath")
    h_mix.operation = "ADD"
    p_scale = nt.nodes.new("ShaderNodeMath")
    p_scale.operation = "MULTIPLY"
    p_scale.inputs[1].default_value = 0.62
    nt.links.new(inv_seam.outputs["Value"], p_scale.inputs[0])
    m_scale = nt.nodes.new("ShaderNodeMath")
    m_scale.operation = "MULTIPLY"
    m_scale.inputs[1].default_value = 0.38
    nt.links.new(noise_micro.outputs["Fac"], m_scale.inputs[0])
    nt.links.new(p_scale.outputs["Value"], h_mix.inputs[0])
    nt.links.new(m_scale.outputs["Value"], h_mix.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.82
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(h_mix.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(final_col, bsdf.inputs["Base Color"])


def _texture_curb_concrete(mat: bpy.types.Material) -> None:
    """Add concrete expansion joint seams along curbs plus road-splash bottom grime."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc, sep, wall_uv = _wall_planar_uv(nt)

    joints = nt.nodes.new("ShaderNodeTexBrick")
    joints.offset = 0.0
    joints.inputs["Scale"].default_value = 1.0
    joints.inputs["Brick Width"].default_value = 1.45
    joints.inputs["Row Height"].default_value = 0.40
    joints.inputs["Mortar Size"].default_value = 0.016
    joints.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    joints.inputs["Color2"].default_value = (0.90, 0.90, 0.92, 1.0)
    joints.inputs["Mortar"].default_value = (0.24, 0.25, 0.27, 1.0)
    nt.links.new(wall_uv, joints.inputs["Vector"])

    granite = nt.nodes.new("ShaderNodeTexNoise")
    granite.inputs["Scale"].default_value = 28.0
    granite.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], granite.inputs["Vector"])

    g_tint = nt.nodes.new("ShaderNodeValToRGB")
    g_tint.color_ramp.elements[0].position = 0.25
    g_tint.color_ramp.elements[0].color = (0.74, 0.74, 0.76, 1.0)
    g_tint.color_ramp.elements[1].position = 0.78
    g_tint.color_ramp.elements[1].color = (1.16, 1.16, 1.16, 1.0)
    nt.links.new(granite.outputs["Fac"], g_tint.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.82, base_sock, joints.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.70, col, g_tint.outputs["Color"])
    final_col, _ = _add_rain_streak_and_grime(nt, tc, sep, col, bottom_z=0.14, strength=0.38)

    inv_j = nt.nodes.new("ShaderNodeMath")
    inv_j.operation = "SUBTRACT"
    inv_j.inputs[0].default_value = 1.0
    nt.links.new(joints.outputs["Fac"], inv_j.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.62
    bump.inputs["Distance"].default_value = 0.011
    nt.links.new(inv_j.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(final_col, bsdf.inputs["Base Color"])


def _texture_awning_fabric(mat: bpy.types.Material) -> None:
    """Add woven duck-canvas fabric cross-grain + weathered street dirt shading."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    weave = nt.nodes.new("ShaderNodeTexBrick")
    weave.offset = 0.5
    weave.inputs["Scale"].default_value = 52.0
    weave.inputs["Brick Width"].default_value = 0.48
    weave.inputs["Row Height"].default_value = 0.48
    weave.inputs["Mortar Size"].default_value = 0.10
    weave.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    weave.inputs["Color2"].default_value = (0.84, 0.84, 0.85, 1.0)
    weave.inputs["Mortar"].default_value = (0.58, 0.55, 0.55, 1.0)
    nt.links.new(tc.outputs["Object"], weave.inputs["Vector"])

    fade = nt.nodes.new("ShaderNodeTexNoise")
    fade.inputs["Scale"].default_value = 3.2
    fade.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], fade.inputs["Vector"])

    fade_ramp = nt.nodes.new("ShaderNodeValToRGB")
    fade_ramp.color_ramp.elements[0].position = 0.28
    fade_ramp.color_ramp.elements[0].color = (0.68, 0.68, 0.70, 1.0)
    fade_ramp.color_ramp.elements[1].position = 0.76
    fade_ramp.color_ramp.elements[1].color = (1.14, 1.12, 1.10, 1.0)
    nt.links.new(fade.outputs["Fac"], fade_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.68, base_sock, weave.outputs["Color"])
    col = _mix_rgba(nt, "MULTIPLY", 0.65, col, fade_ramp.outputs["Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(weave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(col, bsdf.inputs["Base Color"])


def _texture_brushed_shutter(mat: bpy.types.Material) -> None:
    """Add horizontal galvanized brush wear + vertical drip grime & bottom splash on steel shutters."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 0.55, 8.5)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    brush = nt.nodes.new("ShaderNodeTexNoise")
    brush.inputs["Scale"].default_value = 6.0
    brush.inputs["Detail"].default_value = 9.0
    brush.inputs["Roughness"].default_value = 0.75
    nt.links.new(mapping.outputs["Vector"], brush.inputs["Vector"])

    streak_ramp = nt.nodes.new("ShaderNodeValToRGB")
    streak_ramp.color_ramp.elements[0].position = 0.30
    streak_ramp.color_ramp.elements[0].color = (0.64, 0.66, 0.69, 1.0)
    streak_ramp.color_ramp.elements[1].position = 0.74
    streak_ramp.color_ramp.elements[1].color = (1.16, 1.16, 1.18, 1.0)
    nt.links.new(brush.outputs["Fac"], streak_ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", 0.82, base_sock, streak_ramp.outputs["Color"])
    final_col, _ = _add_rain_streak_and_grime(nt, tc, sep, col, bottom_z=0.95, strength=0.48)

    # Subtle micro-roughness grime variation on shutter slats
    r_var = nt.nodes.new("ShaderNodeMapRange")
    r_var.clamp = True
    r_var.inputs["From Min"].default_value = 0.25
    r_var.inputs["From Max"].default_value = 0.75
    r_var.inputs["To Min"].default_value = 0.48
    r_var.inputs["To Max"].default_value = 0.78
    nt.links.new(brush.outputs["Fac"], r_var.inputs["Value"])
    nt.links.new(r_var.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.44
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(brush.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(final_col, bsdf.inputs["Base Color"])


def _texture_weathered_prop(mat: bpy.types.Material, scale: float = 16.0, bump_str: float = 0.28, tint_amt: float = 0.45) -> None:
    """Add scuff wear, micro-grain, roughness modulation & bottom dust gradient on crates/bins/props."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.26
    ramp.color_ramp.elements[0].color = (0.72, 0.72, 0.74, 1.0)
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[1].color = (1.16, 1.15, 1.14, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", tint_amt, base_sock, ramp.outputs["Color"])
    final_col, _ = _add_rain_streak_and_grime(nt, tc, sep, col, bottom_z=0.22, strength=0.25)

    r_var = nt.nodes.new("ShaderNodeMapRange")
    r_var.clamp = True
    r_var.inputs["From Min"].default_value = 0.25
    r_var.inputs["From Max"].default_value = 0.75
    r_var.inputs["To Min"].default_value = 0.42
    r_var.inputs["To Max"].default_value = 0.74
    nt.links.new(noise.outputs["Fac"], r_var.inputs["Value"])
    nt.links.new(r_var.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(final_col, bsdf.inputs["Base Color"])


def _texture_subtle_micro(mat: bpy.types.Material, scale: float = 28.0, bump_str: float = 0.14, tint_amt: float = 0.16) -> None:
    """Apply clean micro-grain onto backlit sign panels & frames without dirty smudging white/bright faces."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_sock = _get_existing_base_socket(nt, bsdf)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.86, 0.86, 0.88, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (1.08, 1.08, 1.08, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    col = _mix_rgba(nt, "MULTIPLY", tint_amt, base_sock, ramp.outputs["Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(col, bsdf.inputs["Base Color"])


def apply(cfg) -> dict:
    """Apply procedural Layer 04 surface textures across all Layer 03 semantic materials."""
    textured = 0
    # Warm terracotta masonry lots + specific key lower storefront piers matching authentic alley detail
    brick_warm_tags = {"L03", "L06", "R03", "R07", "L08"}
    brick_grey_tags = {"L05", "R05"}
    # Upper dressed stone/staggered block lots (breaks up smooth flat upper 2F-5F facades!)
    staggered_upper_tags = {"L01", "L02", "L04", "L07", "R01", "R04", "R08"}

    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.name.startswith("L03_"):
            continue
        name = mat.name

        if name == "L03_Road_Asphalt":
            _texture_road_asphalt(mat)
            textured += 1
        elif name == "L03_Curb_Concrete":
            _texture_curb_concrete(mat)
            textured += 1
        elif name.startswith("L03_Facade_"):
            parts = name.split("_")
            tag = parts[2] if len(parts) >= 4 else "L01"
            role = parts[3] if len(parts) >= 4 else "Main"

            if role == "Alcove":
                _texture_ceramic_tiles(mat, light_tile=(tag.startswith("L") or tag in ("R01", "R02")))
            elif role == "Main" and tag in brick_warm_tags:
                _texture_brick_facade(mat, is_warm_brick=True)
            elif role == "Main" and tag in brick_grey_tags:
                _texture_brick_facade(mat, is_warm_brick=False)
            elif tag in staggered_upper_tags:
                # Dressed concrete / blockwork coursing cleanly breaks up far-left cream & upper terracotta/slate walls
                _texture_concrete_panels(mat, panel_w=0.95, panel_h=0.46, stagger=0.5)
            else:
                _texture_concrete_panels(mat, panel_w=1.35, panel_h=0.72, stagger=0.0)
            textured += 1
        elif name in ("L03_BackCurve_Building", "L03_ArchTrim_Concrete"):
            _texture_concrete_panels(mat, panel_w=1.25, panel_h=0.65, stagger=0.0)
            textured += 1
        elif name == "L03_Shutter_Steel":
            _texture_brushed_shutter(mat)
            textured += 1
        elif name.startswith("L03_Awning_"):
            _texture_awning_fabric(mat)
            textured += 1
        elif name in ("L03_Sign_CabinetDark", "L03_Metal_Dark", "L03_UtilityPole_Dark", "L03_WindowFrame_Charcoal"):
            _texture_weathered_prop(mat, scale=18.0, bump_str=0.30, tint_amt=0.42)
            textured += 1
        elif name in ("L03_Crates_KirinBlueRed", "L03_Bin_MunicipBlue", "L03_Bin_DarkGreen", "L03_Cone_Orange"):
            _texture_weathered_prop(mat, scale=22.0, bump_str=0.22, tint_amt=0.45)
            textured += 1
        elif "_Face" in name:
            # Fine clean acrylic diffusion micro-texture (zero blotchiness on white CAFE/焼鳥 signs!)
            _texture_subtle_micro(mat, scale=42.0, bump_str=0.08, tint_amt=0.08)
            textured += 1

    return {"layer": 4, "textured_materials": textured, "image_textures": 0}
