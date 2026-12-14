"""Layer 07 — Wet Neon Puddles, Fading Rain Ripples, Wall Streaks & Falling Rain (`l07_weather.py`).

Builds Layer 7 weather FX cleanly on top of Layer 6 without degrading neon saturation:
- Wet road puddles (`L03_Road_Asphalt`): domain-warped organic water pools sweeping along
  the alley centerline & curb gutters (`Coat Weight = 1.0`, `Coat Roughness = 0.010`,
  `Roughness = 0.016`, flattened base tarmac normal inside puddles, bright pinpoint wet
  aggregate glints outside puddles, protected damp white edge lines).
- Subtle concentric raindrop ripples strictly inside puddles: perturb ONLY `Coat Normal` &
  fade outward as they expand (zero dark painted rings!).
- Wet facades, ceramic alcoves, shutters, curbs, manholes, crates, bike & shopfront glass:
  glossy water coat, vertical wall rain streaks & rain-streaked glass normal.
- Backlit curved-corridor falling rain (`07_Weather -> L07_Rain_Streaks`): Geometry Nodes
  system deterministically following `alley_to_world` with raycast stops at street/awnings/
  balconies, camera near-clear cutout (`> 2.1m`), impact splash crowns & fast `shadow=False`
  silver-blue translucent rain shader.
"""

import math
import random
import bpy
from mathutils import Vector

from alley_math import alley_half_width, alley_to_world


def _sock(coll, key):
    if isinstance(key, int):
        return [s for s in coll if s.enabled][key]
    s = next((s for s in coll if s.enabled and (s.name == key or s.identifier == key)), None)
    if s is None:
        raise KeyError(f"{key} not in {[s.name for s in coll if s.enabled]}")
    return s


def _link_or_val(nt, dst_sock, val):
    if isinstance(val, bpy.types.NodeSocket):
        nt.links.new(val, dst_sock)
    elif val is not None:
        dst_sock.default_value = val


def _math(nt, op, a, b=0.0, clamp=False):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    _link_or_val(nt, m.inputs[0], a)
    _link_or_val(nt, m.inputs[1], b)
    return m.outputs[0]


def _vmath(nt, op, a, b=None, scale=None):
    m = nt.nodes.new("ShaderNodeVectorMath")
    m.operation = op
    if a is not None:
        _link_or_val(nt, m.inputs[0], a)
    if b is not None:
        _link_or_val(nt, m.inputs[1], b)
    if scale is not None:
        _link_or_val(nt, m.inputs[3], scale)
    return m.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]


def _mrange(nt, val, fmin, fmax, tmin, tmax, clamp=True):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = clamp
    _link_or_val(nt, mr.inputs["Value"], val)
    _link_or_val(nt, mr.inputs["From Min"], fmin)
    _link_or_val(nt, mr.inputs["From Max"], fmax)
    _link_or_val(nt, mr.inputs["To Min"], tmin)
    _link_or_val(nt, mr.inputs["To Max"], tmax)
    return mr.outputs["Result"]


def _mix_rgba(nt, blend_type, fac, col_a, col_b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    _link_or_val(nt, m.inputs["Factor"], fac)
    _link_or_val(nt, m.inputs["A"], col_a)
    _link_or_val(nt, m.inputs["B"], col_b)
    return m.outputs["Result"]


def _mix_float(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    _link_or_val(nt, m.inputs[0], fac)
    _link_or_val(nt, m.inputs[2], a)
    _link_or_val(nt, m.inputs[3], b)
    return m.outputs[0]


def _mix_vec(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "VECTOR"
    _link_or_val(nt, m.inputs[0], fac)
    _link_or_val(nt, m.inputs[4], a)
    _link_or_val(nt, m.inputs[5], b)
    return m.outputs[1]


def _capture_socket(nt, bsdf, input_name: str, fallback):
    inp = bsdf.inputs.get(input_name)
    if inp and inp.is_linked:
        return inp.links[0].from_socket
    if input_name in ("Normal", "Coat Normal"):
        return fallback
    return fallback if not inp else inp.default_value


def _upgrade_road_wet_puddles(mat: bpy.types.Material, cfg) -> None:
    """Turn asphalt into dark wet tarmac with mirror neon puddles & fading concentric ripples."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    orig_base = _capture_socket(nt, bsdf, "Base Color", (0.04, 0.042, 0.048, 1.0))
    orig_rough = _capture_socket(nt, bsdf, "Roughness", 0.45)
    orig_coat = _capture_socket(nt, bsdf, "Coat Weight", 0.0)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    orig_norm = _capture_socket(nt, bsdf, "Normal", geom.outputs["Normal"])

    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    abs_u = _math(nt, "ABSOLUTE", sep_uv.outputs["X"])

    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    flat_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep_p.outputs["X"], flat_xy.inputs["X"])
    nt.links.new(sep_p.outputs["Y"], flat_xy.inputs["Y"])

    # Domain-warped organic puddle field stretched gently along alley drainage paths
    inv_scale = 1.0 / max(0.5, cfg.puddle_scale_m)
    warp_n = nt.nodes.new("ShaderNodeTexNoise")
    warp_n.noise_dimensions = "2D"
    warp_n.inputs["Scale"].default_value = inv_scale * 0.72
    warp_n.inputs["Detail"].default_value = 3.0
    nt.links.new(flat_xy.outputs["Vector"], warp_n.inputs["Vector"])

    amp_scale = cfg.puddle_scale_m * 0.34
    amp_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    amp_vec.inputs["X"].default_value = amp_scale
    amp_vec.inputs["Y"].default_value = amp_scale
    warped = _vmath(nt, "MULTIPLY_ADD", warp_n.outputs["Color"], amp_vec.outputs["Vector"])
    # Link add input cleanly via ShaderNodeVectorMath
    warped_node = warped.node
    nt.links.new(flat_xy.outputs["Vector"], warped_node.inputs[2])

    puddle_map = nt.nodes.new("ShaderNodeMapping")
    puddle_map.inputs["Scale"].default_value = (1.25, 0.62, 1.0)  # natural rainwater channels breaking across lane
    nt.links.new(warped, puddle_map.inputs["Vector"])

    pn = nt.nodes.new("ShaderNodeTexNoise")
    pn.noise_dimensions = "2D"
    pn.inputs["Scale"].default_value = inv_scale * 1.25
    pn.inputs["Detail"].default_value = 6.0
    pn.inputs["Roughness"].default_value = 0.60
    nt.links.new(puddle_map.outputs["Vector"], pn.inputs["Vector"])

    # 2.5cm faceted wet tarmac aggregate (Voronoi F1 -> survives denoising as crisp pinpoint wet gravel sparkles!)
    u_m = _math(nt, "MULTIPLY", sep_uv.outputs["X"], 2.1)
    road_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_m, road_uv.inputs["X"])
    nt.links.new(sep_uv.outputs["Y"], road_uv.inputs["Y"])

    pebble_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    pebble_vor.voronoi_dimensions = "2D"
    pebble_vor.feature = "DISTANCE_TO_EDGE"
    pebble_vor.inputs["Scale"].default_value = 34.0
    nt.links.new(road_uv.outputs["Vector"], pebble_vor.inputs["Vector"])

    grit_n = nt.nodes.new("ShaderNodeTexNoise")
    grit_n.noise_dimensions = "2D"
    grit_n.inputs["Scale"].default_value = 38.0
    grit_n.inputs["Detail"].default_value = 6.0
    grit_n.inputs["Roughness"].default_value = 0.72
    nt.links.new(road_uv.outputs["Vector"], grit_n.inputs["Vector"])

    grit_sharp = nt.nodes.new("ShaderNodeValToRGB")
    grit_sharp.color_ramp.elements[0].position = 0.04
    grit_sharp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    grit_sharp.color_ramp.elements[1].position = 0.28
    grit_sharp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(pebble_vor.outputs["Distance"], grit_sharp.inputs["Fac"])

    # Balanced ~48% organic pools: more textured foreground gravel (`s < 8m`), sleek center & alley pools (`s > 8m`)
    center_basin = _mrange(nt, abs_u, 0.45, 0.75, 0.035, 0.0)
    gutter_basin = _mrange(nt, abs_u, 0.76, 0.88, 0.0, 0.045)
    near_dry_bias = _mrange(nt, sep_uv.outputs["Y"], 4.5, 9.8, -0.095, 0.025)
    edge_grit = _mrange(nt, grit_n.outputs["Fac"], 0.25, 0.75, -0.045, 0.045)
    puddle_field = _math(nt, "ADD", pn.outputs["Fac"], _math(nt, "ADD", center_basin, gutter_basin))
    puddle_field = _math(nt, "ADD", puddle_field, _math(nt, "ADD", near_dry_bias, edge_grit))

    thr = 0.56 - cfg.puddle_coverage * 0.12
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    up_mask = _mrange(nt, sep_n.outputs["Z"], 0.88, 0.96, 0.0, 1.0)
    puddle = _math(nt, "MULTIPLY", _mrange(nt, puddle_field, thr, thr + 0.075, 0.0, 1.0), up_mask, clamp=True)

    # Keep white edge stripes crisp damp paint while turning ALL wet tarmac deep cool night charcoal
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    if isinstance(orig_base, bpy.types.NodeSocket):
        nt.links.new(orig_base, bw.inputs["Color"])
    else:
        bw.inputs["Color"].default_value = orig_base
    is_paint = _mrange(nt, bw.outputs["Val"], 0.22, 0.44, 0.0, 1.0)

    tarmac_dark_fac = _mix_float(nt, puddle, 0.13, 0.08)
    paint_dark_fac = _mix_float(nt, puddle, 0.76, 0.62)
    dark_scalar = _mix_float(nt, is_paint, tarmac_dark_fac, paint_dark_fac)
    cool_r = _math(nt, "MULTIPLY", dark_scalar, 0.90)
    cool_g = _math(nt, "MULTIPLY", dark_scalar, 0.96)
    cool_b = _math(nt, "MULTIPLY", dark_scalar, 1.08)
    dark_tint = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(cool_r, dark_tint.inputs["Red"])
    nt.links.new(cool_g, dark_tint.inputs["Green"])
    nt.links.new(cool_b, dark_tint.inputs["Blue"])
    wet_base = _mix_rgba(nt, "MULTIPLY", 1.0, orig_base, dark_tint.outputs["Color"])
    nt.links.new(wet_base, bsdf.inputs["Base Color"])

    # Outside puddles: crisp wet tarmac roughness (`0.22..0.34`, no cloudy reflection smudge!) vs active puddle (`0.048`)
    damp_rough = _math(nt, "MULTIPLY", orig_rough, 0.62, clamp=True)
    wet_rough = _mix_float(nt, puddle, damp_rough, 0.048)
    nt.links.new(wet_rough, bsdf.inputs["Roughness"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85

    # Sharp 2.5cm faceted wet pebble relief outside puddles -> crisp white gravel glints under streetlamps
    grit_bump = nt.nodes.new("ShaderNodeBump")
    grit_bump.inputs["Strength"].default_value = 0.68
    grit_bump.inputs["Distance"].default_value = 0.0042
    nt.links.new(grit_sharp.outputs["Color"], grit_bump.inputs["Height"])
    nt.links.new(orig_norm, grit_bump.inputs["Normal"])

    # Lower clearcoat outside puddles (`0.38`) prevents fuzzy brown cloud blurs while keeping pinpoint faceted glints!
    damp_coat = _math(nt, "MAXIMUM", orig_coat, 0.38)
    wet_coat = _mix_float(nt, puddle, damp_coat, 1.0)
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(wet_coat, bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs:
        nt.links.new(_mix_float(nt, puddle, 0.042, 0.028), bsdf.inputs["Coat Roughness"])
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.333

    # Subtle wind-kissed micro-ripples + fading concentric raindrop rings strictly inside puddles
    t_val = nt.nodes.new("ShaderNodeValue")
    t_val.label = "L07_RippleTime"
    fc = t_val.outputs[0].driver_add("default_value")
    fps = float(max(1, cfg.fps))
    fc.driver.expression = f"frame / {fps:g}"

    wind_map = nt.nodes.new("ShaderNodeMapping")
    wind_map.inputs["Scale"].default_value = (5.5, 14.0, 1.0)
    nt.links.new(flat_xy.outputs["Vector"], wind_map.inputs["Vector"])
    wind_n = nt.nodes.new("ShaderNodeTexNoise")
    wind_n.noise_dimensions = "2D"
    wind_n.inputs["Scale"].default_value = 1.6
    wind_n.inputs["Detail"].default_value = 2.5
    nt.links.new(wind_map.outputs["Vector"], wind_n.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.inputs["Scale"].default_value = 3.6
    nt.links.new(flat_xy.outputs["Vector"], vor.inputs["Vector"])

    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])

    phase = _math(nt, "FRACT", _math(nt, "ADD", _math(nt, "MULTIPLY", t_val.outputs[0], 1.45), sep_c.outputs["Red"]))
    wave_radius = _math(nt, "MULTIPLY", phase, 0.44)
    delta_r = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", vor.outputs["Distance"], wave_radius))
    crest = _math(nt, "SUBTRACT", 1.0, _mrange(nt, delta_r, 0.0, 0.068, 0.0, 1.0), clamp=True)
    cell_fade = _math(nt, "SUBTRACT", 1.0, _mrange(nt, vor.outputs["Distance"], 0.28, 0.48, 0.0, 1.0), clamp=True)
    life_fade = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, phase, clamp=True), 1.05)
    ring_h = _math(nt, "MULTIPLY", crest, _math(nt, "MULTIPLY", cell_fade, life_fade))
    rip_h = _math(nt, "MULTIPLY", _math(nt, "ADD", ring_h, _math(nt, "MULTIPLY", wind_n.outputs["Fac"], 0.16)), puddle)

    bump_r = nt.nodes.new("ShaderNodeBump")
    bump_r.inputs["Strength"].default_value = cfg.ripple_strength
    bump_r.inputs["Distance"].default_value = 0.0045
    nt.links.new(rip_h, bump_r.inputs["Height"])
    nt.links.new(geom.outputs["Normal"], bump_r.inputs["Normal"])

    # Link active puddle ripple normal to BOTH Base Normal & Coat Normal so neon reflections genuinely shimmer!
    final_normal = _mix_vec(nt, puddle, grit_bump.outputs["Normal"], bump_r.outputs["Normal"])
    nt.links.new(final_normal, bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(final_normal, bsdf.inputs["Coat Normal"])


def _add_wet_sheen_and_streaks(mat: bpy.types.Material, cfg, porous_dark: float = 1.0, add_wall_streaks: bool = False, is_glass: bool = False) -> None:
    """Apply water film coat, optional lower wet splash darkening & vertical wall/glass streaks."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    orig_base = _capture_socket(nt, bsdf, "Base Color", (0.5, 0.5, 0.5, 1.0))
    orig_rough = _capture_socket(nt, bsdf, "Roughness", 0.5)
    orig_coat = _capture_socket(nt, bsdf, "Coat Weight", 0.0)
    orig_norm = _capture_socket(nt, bsdf, "Normal", geom.outputs["Normal"])

    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Damp porous darkening (stronger near splash-height Z < 2.6m)
    if porous_dark < 0.999:
        splash_mask = _mrange(nt, sep_p.outputs["Z"], 0.4, 2.8, 1.0, 0.45)
        dfac = _mix_float(nt, splash_mask, 1.0, porous_dark)
        d_col = nt.nodes.new("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            nt.links.new(dfac, d_col.inputs[ch])
        nt.links.new(_mix_rgba(nt, "MULTIPLY", 1.0, orig_base, d_col.outputs["Color"]), bsdf.inputs["Base Color"])

    if not is_glass:
        nt.links.new(_math(nt, "MULTIPLY", orig_rough, 0.64, clamp=True), bsdf.inputs["Roughness"])

    if add_wall_streaks:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (12.0, 12.0, 0.42)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        sn = nt.nodes.new("ShaderNodeTexNoise")
        sn.inputs["Scale"].default_value = 1.25
        sn.inputs["Detail"].default_value = 5.0
        sn.inputs["Roughness"].default_value = 0.62
        nt.links.new(mp.outputs["Vector"], sn.inputs["Vector"])

        streak = _mrange(nt, sn.outputs["Fac"], 0.44, 0.66, 0.35, 0.94)
        splash_c = _mrange(nt, sep_p.outputs["Z"], 0.3, 2.5, 0.92, 0.0)
        coat_w = _math(nt, "MAXIMUM", orig_coat, _math(nt, "MAXIMUM", splash_c, _math(nt, "MULTIPLY", streak, cfg.wall_streak_strength + 0.35), clamp=True))
        if "Coat Weight" in bsdf.inputs:
            nt.links.new(coat_w, bsdf.inputs["Coat Weight"])
        if "Coat Roughness" in bsdf.inputs:
            nt.links.new(_mrange(nt, streak, 0.35, 0.94, 0.14, 0.035), bsdf.inputs["Coat Roughness"])

        bump_w = nt.nodes.new("ShaderNodeBump")
        bump_w.inputs["Strength"].default_value = 0.045 if is_glass else 0.035
        bump_w.inputs["Distance"].default_value = 0.002
        nt.links.new(sn.outputs["Fac"], bump_w.inputs["Height"])
        nt.links.new(orig_norm, bump_w.inputs["Normal"])
        if "Coat Normal" in bsdf.inputs:
            nt.links.new(bump_w.outputs["Normal"], bsdf.inputs["Coat Normal"])
    else:
        if "Coat Weight" in bsdf.inputs:
            nt.links.new(_math(nt, "MAXIMUM", orig_coat, 0.90), bsdf.inputs["Coat Weight"])
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.042
        # Delicate droplet micro-beading on flat upward metal/manhole/crate surfaces
        drop_n = nt.nodes.new("ShaderNodeTexNoise")
        drop_n.inputs["Scale"].default_value = 88.0
        drop_n.inputs["Detail"].default_value = 2.0
        nt.links.new(geom.outputs["Position"], drop_n.inputs["Vector"])
        bump_d = nt.nodes.new("ShaderNodeBump")
        bump_d.inputs["Strength"].default_value = 0.025
        bump_d.inputs["Distance"].default_value = 0.001
        nt.links.new(drop_n.outputs["Fac"], bump_d.inputs["Height"])
        nt.links.new(orig_norm, bump_d.inputs["Normal"])
        if "Coat Normal" in bsdf.inputs:
            nt.links.new(bump_d.outputs["Normal"], bsdf.inputs["Coat Normal"])

    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.333


def _ensure_rain_streak_material() -> bpy.types.Material:
    name = "L07_Rain_Streak"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.88, 1.0, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.05
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 1.0
    # Balanced silver-blue gossamer rain streaks clearly visible against twilight sky & alleys without overpowering signs
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.76, 0.87, 1.0, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.58

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    alpha_fac = _mrange(nt, lw.outputs["Facing"], 0.0, 1.0, 0.20, 0.42)

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_fac, mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_rain_system(cfg) -> int:
    """Spawn deterministic curved-corridor falling rain & street splash crowns in `07_Weather`."""
    col = bpy.data.collections.get("07_Weather")
    if col is None:
        col = bpy.data.collections.new("07_Weather")
        bpy.context.scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Nested raycast ground collection holding street + projecting awnings/balconies (prevents side walls swallowing drops!)
    ground_col = bpy.data.collections.get("07_Weather_Ground")
    if ground_col is None:
        ground_col = bpy.data.collections.new("07_Weather_Ground")
        col.children.link(ground_col)
    for o in list(ground_col.objects):
        ground_col.objects.unlink(o)

    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        if ob.name == "L01_Street_Asphalt" or ob.name.endswith(("_Storefront", "_Balcony", "_FireEscape_Left")):
            ground_col.objects.link(ob)

    # Pre-sample base spawn vertices evenly across alley volume (gentle bias away from dense distant convergence)
    rng = random.Random(707)
    verts = []
    for i in range(cfg.rain_count):
        # Uniform-to-foreground s weighting prevents converging spaghetti density down the deep vanishing point
        u = rng.random()
        if u < 0.72:
            s_m = 6.2 + (u / 0.72) ** 0.88 * 24.0
        else:
            s_m = 30.2 + ((u - 0.72) / 0.28) * 20.0
        hw = alley_half_width(s_m, cfg)
        lat = rng.uniform(-(hw - 0.14), hw - 0.14)
        z_top = rng.uniform(15.2, 20.5)
        verts.append(alley_to_world(s_m, lat, z_top, cfg))

    mesh = bpy.data.meshes.new("L07_RainSpawn_Mesh")
    mesh.from_pydata(verts, [], [])
    mesh.update()

    rain_obj = bpy.data.objects.new("L07_Rain_Streaks", mesh)
    rain_obj.visible_shadow = False
    rain_obj.visible_diffuse = False
    rain_obj.visible_glossy = True
    rain_obj.visible_transmission = True
    rain_obj["layer_role"] = "weather_rain"
    col.objects.link(rain_obj)

    rain_mat = _ensure_rain_streak_material()
    cam_obj = bpy.data.objects.get("AlleyCam")

    # Build deterministic looping GeoNodes modifier (editable live in Blender UI!)
    nt = bpy.data.node_groups.get("L07_AlleyRain_GN") or bpy.data.node_groups.new("L07_AlleyRain_GN", "GeometryNodeTree")
    nt.nodes.clear()
    nt.interface.clear()
    nt.is_modifier = True

    def iface(name, kind, default=None, io="INPUT"):
        s = nt.interface.new_socket(name, in_out=io, socket_type=f"NodeSocket{kind}")
        if default is not None:
            s.default_value = default
        return s

    iface("Geometry", "Geometry")
    iface("Speed", "Float", cfg.rain_fall_speed)
    iface("Wind", "Vector", (cfg.rain_wind_x, cfg.rain_wind_y, 0.0))
    iface("Drop Radius", "Float", cfg.rain_drop_radius)
    iface("Streak Length", "Float", cfg.rain_streak_length)
    iface("Splash Radius", "Float", cfg.rain_splash_radius)
    iface("Near Clear", "Float", cfg.rain_near_clear_m)
    iface("Loop Frames", "Int", max(120, int(round(cfg.total_duration_sec * cfg.fps))))
    iface("Lives", "Int", 16)
    iface("FPS", "Float", float(cfg.fps))
    iface("Ground", "Collection", ground_col)
    iface("Camera", "Object", cam_obj)
    iface("Material", "Material", rain_mat)
    iface("Geometry", "Geometry", io="OUTPUT")

    def gn(type_, ins=None, **props):
        node = nt.nodes.new(type_)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (ins or {}).items():
            s = _sock(node.inputs, k)
            _link_or_val(nt, s, v)
        return node

    gi = gn("NodeGroupInput")
    go = gn("NodeGroupOutput")
    I = lambda k: _sock(gi.outputs, k)

    idx = _sock(gn("GeometryNodeInputIndex").outputs, 0)
    tm = gn("GeometryNodeInputSceneTime")
    frame_s = _sock(tm.outputs, "Frame")

    loop_t = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", frame_s, 1.0), I("Loop Frames"))
    phase0 = _sock(gn("FunctionNodeRandomValue", {"Min": 0.0, "Max": 1.0, "ID": idx, "Seed": 11}, data_type="FLOAT").outputs, 0)
    tl = _math(nt, "MULTIPLY_ADD", loop_t, I("Lives"))
    _link_or_val(nt, tl.node.inputs[2], phase0)
    life = _math(nt, "FLOOR", tl)
    f = _math(nt, "FRACT", tl)
    lid = _math(nt, "MULTIPLY_ADD", idx, 64.0)
    _link_or_val(nt, lid.node.inputs[2], life)

    def rnd(off, lo=0.0, hi=1.0):
        return _sock(gn("FunctionNodeRandomValue", {"Min": lo, "Max": hi, "ID": lid, "Seed": off}, data_type="FLOAT").outputs, 0)

    # Travel direction & fall path
    wdir = _vmath(nt, "SCALE", I("Wind"), scale=_math(nt, "DIVIDE", 1.0, I("Speed")))
    grav = _sock(gn("ShaderNodeCombineXYZ", {"Z": -1.0}).outputs, 0)
    direc = _vmath(nt, "NORMALIZE", _vmath(nt, "ADD", wdir, grav))

    eff_speed = _vmath(nt, "LENGTH", _vmath(nt, "ADD", I("Wind"), _sock(gn("ShaderNodeCombineXYZ", {"Z": I("Speed")}).outputs, 0)))
    life_s = _math(nt, "DIVIDE", _math(nt, "DIVIDE", I("Loop Frames"), I("FPS")), I("Lives"))
    path_len = _math(nt, "MULTIPLY", eff_speed, life_s)

    # Slight per-life horizontal micro-jitter within corridor
    raw_pos = _sock(gn("GeometryNodeInputPosition").outputs, 0)
    jitter = _sock(gn("ShaderNodeCombineXYZ", {"X": rnd(1, -0.35, 0.35), "Y": rnd(2, -0.45, 0.45), "Z": 0.0}).outputs, 0)
    start_pos = _vmath(nt, "ADD", raw_pos, jitter)

    g_col = gn("GeometryNodeCollectionInfo", {"Collection": I("Ground")}, transform_space="RELATIVE")
    real_g = gn("GeometryNodeRealizeInstances", {"Geometry": _sock(g_col.outputs, 0)})
    ray = gn("GeometryNodeRaycast", {"Target Geometry": _sock(real_g.outputs, 0), "Source Position": start_pos, "Ray Direction": direc, "Ray Length": path_len}, data_type="FLOAT")

    hit = _sock(ray.outputs, "Is Hit")
    hit_dist = _sock(gn("GeometryNodeSwitch", {"Switch": hit, "False": path_len, "True": _sock(ray.outputs, "Hit Distance")}, input_type="FLOAT").outputs, 0)

    travel = _math(nt, "MULTIPLY", f, path_len)
    pos = _vmath(nt, "ADD", start_pos, _vmath(nt, "SCALE", direc, scale=travel))
    above_ground = _math(nt, "LESS_THAN", travel, hit_dist)

    cam_info = gn("GeometryNodeObjectInfo", {"Object": I("Camera")}, transform_space="RELATIVE")
    near_ok = _math(nt, "GREATER_THAN", _vmath(nt, "DISTANCE", pos, _sock(cam_info.outputs, "Location")), I("Near Clear"))
    alive = _math(nt, "MULTIPLY", above_ground, near_ok)

    # Fade streak cleanly at start/end of life and keep 20% subset in GUI viewport for smoothness (100% on render)
    vp_keep = _math(nt, "LESS_THAN", rnd(3, 0.0, 1.0), 0.25)
    vp_sel = _sock(gn("GeometryNodeSwitch", {"Switch": _sock(gn("GeometryNodeIsViewport").outputs, 0), "False": alive, "True": _math(nt, "MULTIPLY", alive, vp_keep)}, input_type="BOOLEAN").outputs, 0)

    pts = gn("GeometryNodeMeshToPoints", {"Mesh": I("Geometry"), "Selection": vp_sel, "Position": pos})
    drop_mesh = gn("GeometryNodeMeshCone", {"Vertices": 4, "Radius Top": _math(nt, "MULTIPLY", I("Drop Radius"), 0.28), "Radius Bottom": I("Drop Radius"), "Depth": I("Streak Length")}, fill_type="NONE")
    mat_drop = gn("GeometryNodeSetMaterial", {"Geometry": _sock(drop_mesh.outputs, 0), "Material": I("Material")})
    rot_drop = _sock(gn("FunctionNodeAlignRotationToVector", {"Vector": direc}, axis="Z").outputs, 0)
    fade = _math(nt, "MINIMUM", _math(nt, "MINIMUM", _math(nt, "MULTIPLY", f, 12.0), _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, f), 12.0)), 1.0)
    sc_drop = _sock(gn("ShaderNodeCombineXYZ", {"X": fade, "Y": fade, "Z": _math(nt, "MULTIPLY", fade, rnd(4, 0.72, 1.28))}).outputs, 0)

    inst_drops = gn("GeometryNodeInstanceOnPoints", {"Points": _sock(pts.outputs, 0), "Instance": _sock(mat_drop.outputs, 0), "Rotation": rot_drop, "Scale": sc_drop})

    # Subtle ground/awning impact splash crowns lasting 70ms at Hit Position
    win = _math(nt, "DIVIDE", 0.070, life_s)
    since = _math(nt, "SUBTRACT", f, _math(nt, "DIVIDE", hit_dist, path_len))
    sp_on = _math(nt, "MULTIPLY", hit, _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", since, 0.0), _math(nt, "LESS_THAN", since, win)))
    sp_on = _math(nt, "MULTIPLY", sp_on, near_ok)
    grow = _math(nt, "DIVIDE", since, win, clamp=True)

    sp_pts = gn("GeometryNodeMeshToPoints", {"Mesh": I("Geometry"), "Selection": sp_on, "Position": _sock(ray.outputs, "Hit Position")})
    crown = gn("GeometryNodeMeshCone", {"Vertices": 6, "Radius Top": I("Splash Radius"), "Radius Bottom": _math(nt, "MULTIPLY", I("Splash Radius"), 0.22), "Depth": 0.015}, fill_type="NONE")
    mat_crown = gn("GeometryNodeSetMaterial", {"Geometry": _sock(crown.outputs, 0), "Material": I("Material")})
    rot_sp = _sock(gn("FunctionNodeAlignRotationToVector", {"Vector": _sock(ray.outputs, "Hit Normal")}, axis="Z").outputs, 0)
    r_g = _math(nt, "MULTIPLY_ADD", grow, 0.85)
    _link_or_val(nt, r_g.node.inputs[2], 0.15)
    sc_sp = _sock(gn("ShaderNodeCombineXYZ", {"X": r_g, "Y": r_g, "Z": _math(nt, "SUBTRACT", 1.0, grow, clamp=True)}).outputs, 0)

    inst_sp = gn("GeometryNodeInstanceOnPoints", {"Points": _sock(sp_pts.outputs, 0), "Instance": _sock(mat_crown.outputs, 0), "Rotation": rot_sp, "Scale": sc_sp})

    join = gn("GeometryNodeJoinGeometry")
    nt.links.new(_sock(inst_sp.outputs, 0), join.inputs[0])
    nt.links.new(_sock(inst_drops.outputs, 0), join.inputs[0])
    nt.links.new(_sock(join.outputs, 0), go.inputs["Geometry"])

    mod = rain_obj.modifiers.new(name="L07_AlleyRain", type="NODES")
    mod.node_group = nt
    return len(verts)


def apply(cfg) -> dict:
    """Apply Layer 07 wet road puddles, ripple normals, wet surface sheen & falling rain."""
    if getattr(bpy.context.scene, "cycles", None):
        bpy.context.scene.cycles.transparent_max_bounces = max(16, bpy.context.scene.cycles.transparent_max_bounces)

    # Prevent invisible diffuse bounce/fill point/area lights from reflecting as giant spheres in puddles;
    # keep crisp streetlamp bulbs at true physical radius (`0.09m`) for wet asphalt gravel sparkles!
    l06_col = bpy.data.collections.get("06_Lighting")
    if l06_col:
        for lo in l06_col.objects:
            if lo.type != "LIGHT":
                continue
            if lo.name.startswith("L06_Streetlamp_Spot_"):
                lo.visible_glossy = True
                if hasattr(lo.data, "shadow_soft_size"):
                    lo.data.shadow_soft_size = 0.09
            else:
                lo.visible_glossy = False

    weathered_mats = 0
    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.name.startswith("L03_"):
            continue
        name = mat.name

        if name == "L03_Road_Asphalt":
            _upgrade_road_wet_puddles(mat, cfg)
            weathered_mats += 1
        elif name == "L03_Curb_Concrete":
            _add_wet_sheen_and_streaks(mat, cfg, porous_dark=0.48, add_wall_streaks=False)
            weathered_mats += 1
        elif name.startswith("L03_Facade_"):
            _add_wet_sheen_and_streaks(mat, cfg, porous_dark=0.72, add_wall_streaks=True)
            weathered_mats += 1
        elif name in ("L03_ShopGlass_Warm", "L03_WindowGlass_Tint"):
            _add_wet_sheen_and_streaks(mat, cfg, porous_dark=1.0, add_wall_streaks=True, is_glass=True)
            weathered_mats += 1
        elif name in ("L03_Shutter_Steel", "L03_Awning_LeftRed", "L03_Awning_RightRed", "L03_AC_Shell",
                      "L03_Metal_Dark", "L03_UtilityPole_Dark", "L03_WindowFrame_Charcoal",
                      "L03_Crates_KirinBlueRed", "L03_Bin_MunicipBlue", "L03_Bin_DarkGreen",
                      "L03_Cone_Orange", "L03_Bike_CrimsonFrame", "L03_Sign_CabinetDark", "L03_AFrame_DarkSlate"):
            _add_wet_sheen_and_streaks(mat, cfg, porous_dark=0.88 if "Awning" in name else 1.0, add_wall_streaks=False)
            weathered_mats += 1
        elif name.startswith("L03_Sign_S") and (name.endswith("_Face") or name.endswith("_FaceBand") or name.endswith("_Rim")):
            _add_wet_sheen_and_streaks(mat, cfg, porous_dark=1.0, add_wall_streaks=False)
            weathered_mats += 1

    rain_particles = _build_rain_system(cfg)
    return {"layer": 7, "weathered_materials": weathered_mats, "rain_particles": rain_particles}
