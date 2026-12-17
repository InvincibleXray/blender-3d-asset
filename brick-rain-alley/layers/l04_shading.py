"""Stage 4 — Photoreal Wet PBR Shading & Puddle Reflections (`04_Shading`) for brick-rain-alley.

Matches `t_10_8.jpg` (`4 shading — wet, shiny or dull`):
- Cures behind-camera infinite-sky reflection blowout via tall matte dark reflection blocker (`48m` high)
- Seamless depressed puddle edge (`broad wet_halo damp transition BEFORE water_core -> ZERO glowing raised rim!`)
- Recognizable low-distortion foreground puddle reflection framing both bright sky strip & 3-story opposite windows
- Restores visible mid-alley asphalt microtexture (`meso Noise 26 + Voronoi 46`, NOT denoised-out subpixel grit) paired with natural `1.5m` wet-sheen vs matte-dry roughness patches
- Calibrated diffuse/specular response preserving detail in crinkled black trash bags, brushed galvanized cans, and lower brick shadows
"""

import math
import bmesh
import bpy
from mathutils import Vector

from config import CFG
from layers import l01_model, l03_texture


def _build_behind_cam_reflection_blocker():
    """Place an invisible matte dark wall behind camera (`y=-6.5m`) so mirror reflections see alley shadow, not infinite white sky."""
    col = l01_model.ensure_collection("04_Shading")
    l01_model.clear_collection("04_Shading")

    mat = bpy.data.materials.get("M04_BehindCamShadow") or bpy.data.materials.new("M04_BehindCamShadow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = l01_model.hex_to_linear("#161414")
    bsdf.inputs["Roughness"].default_value = 0.92
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm = bmesh.new()
    l01_model._add_box_mat(bm, Vector((0.0, -6.5, 20.0)), Vector((24.0, 0.4, 48.0)), mat_idx=0)
    obj = l01_model._finalize_bmesh("M04_BehindCamReflectionBackdrop", bm, [mat], col)
    obj.visible_camera = False
    obj.visible_diffuse = False
    obj.visible_transmission = False
    obj.visible_volume_scatter = False
    obj.visible_shadow = False
    return obj


def _upgrade_pbr_wet_material(
    mat,
    albedo_scale: float = 0.85,
    sat_scale: float = 1.0,
    rough_min: float = 0.25,
    rough_max: float = 0.55,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.08,
    metallic: float = None,
    ior: float = 1.48,
    streak_coat: bool = False,
):
    """Adjust existing Stage 3 Principled BSDF cleanly for wet/shiny/dull physical shading."""
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    if metallic is not None:
        bsdf.inputs["Metallic"].default_value = metallic
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness

    if albedo_scale != 1.0 or sat_scale != 1.0:
        bc_inp = bsdf.inputs["Base Color"]
        if bc_inp.is_linked:
            src_sock = bc_inp.links[0].from_socket
            nt.links.remove(bc_inp.links[0])
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = sat_scale
            hsv.inputs["Value"].default_value = albedo_scale
            nt.links.new(src_sock, hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bc_inp)
        else:
            c = bc_inp.default_value
            bc_inp.default_value = (c[0] * albedo_scale, c[1] * albedo_scale, c[2] * albedo_scale, c[3])

    r_inp = bsdf.inputs["Roughness"]
    if r_inp.is_linked:
        src_r = r_inp.links[0].from_socket
        nt.links.remove(r_inp.links[0])
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["From Min"].default_value = 0.35
        rm.inputs["From Max"].default_value = 0.95
        rm.inputs["To Min"].default_value = rough_min
        rm.inputs["To Max"].default_value = rough_max
        nt.links.new(src_r, rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], r_inp)
    else:
        r_inp.default_value = (rough_min + rough_max) * 0.5

    if "Coat Weight" in bsdf.inputs:
        if streak_coat:
            tex = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1.2, 1.2, 0.25)
            nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
            n_st = nt.nodes.new("ShaderNodeTexNoise")
            n_st.inputs["Scale"].default_value = 2.6
            n_st.inputs["Detail"].default_value = 5.0
            nt.links.new(mp.outputs["Vector"], n_st.inputs["Vector"])
            cr_st = nt.nodes.new("ShaderNodeMapRange")
            cr_st.inputs["From Min"].default_value = 0.38
            cr_st.inputs["From Max"].default_value = 0.66
            cr_st.inputs["To Min"].default_value = 0.06
            cr_st.inputs["To Max"].default_value = coat_weight
            nt.links.new(n_st.outputs["Fac"], cr_st.inputs["Value"])
            nt.links.new(cr_st.outputs["Result"], bsdf.inputs["Coat Weight"])
            # Porous fired clay absorbs water unevenly, especially near grade.
            xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tex.outputs["Object"], xyz.inputs[0])
            damp = nt.nodes.new("ShaderNodeMapRange")
            damp.inputs["From Max"].default_value = 1.85
            damp.inputs["To Min"].default_value = 0.52
            damp.inputs["To Max"].default_value = 1.0
            nt.links.new(xyz.outputs["Z"], damp.inputs[0])
            tone = nt.nodes.new("ShaderNodeMath")
            tone.operation = "SUBTRACT"
            nt.links.new(damp.outputs[0], tone.inputs[0])
            nt.links.new(cr_st.outputs[0], tone.inputs[1])
            shade = nt.nodes.new("ShaderNodeVectorMath")
            shade.operation = "SCALE"
            nt.links.new(bc_inp.links[0].from_socket, shade.inputs[0])
            nt.links.new(tone.outputs[0], shade.inputs["Scale"])
            nt.links.new(shade.outputs[0], bc_inp)
            if bsdf.inputs["Normal"].is_linked:
                nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bsdf.inputs["Coat Normal"])
        else:
            bsdf.inputs["Coat Weight"].default_value = coat_weight


def _add_puddle_ellipse(nt, vec_socket, cx: float, cy: float, rx: float, ry: float, noise_soc, noise_amp: float = 0.28):
    """Build smooth elliptical distance field modulated by noise -> organic puddle height."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_socket, sep.inputs["Vector"])

    dx_sub = nt.nodes.new("ShaderNodeMath")
    dx_sub.operation = "SUBTRACT"
    dx_sub.inputs[1].default_value = cx
    nt.links.new(sep.outputs["X"], dx_sub.inputs[0])
    dx_div = nt.nodes.new("ShaderNodeMath")
    dx_div.operation = "DIVIDE"
    dx_div.inputs[1].default_value = rx
    nt.links.new(dx_sub.outputs["Value"], dx_div.inputs[0])
    dx_sq = nt.nodes.new("ShaderNodeMath")
    dx_sq.operation = "MULTIPLY"
    nt.links.new(dx_div.outputs["Value"], dx_sq.inputs[0])
    nt.links.new(dx_div.outputs["Value"], dx_sq.inputs[1])

    dy_sub = nt.nodes.new("ShaderNodeMath")
    dy_sub.operation = "SUBTRACT"
    dy_sub.inputs[1].default_value = cy
    nt.links.new(sep.outputs["Y"], dy_sub.inputs[0])
    dy_div = nt.nodes.new("ShaderNodeMath")
    dy_div.operation = "DIVIDE"
    dy_div.inputs[1].default_value = ry
    nt.links.new(dy_sub.outputs["Value"], dy_div.inputs[0])
    dy_sq = nt.nodes.new("ShaderNodeMath")
    dy_sq.operation = "MULTIPLY"
    nt.links.new(dy_div.outputs["Value"], dy_sq.inputs[0])
    nt.links.new(dy_div.outputs["Value"], dy_sq.inputs[1])

    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(dx_sq.outputs["Value"], r2.inputs[0])
    nt.links.new(dy_sq.outputs["Value"], r2.inputs[1])

    n_shift = nt.nodes.new("ShaderNodeMath")
    n_shift.operation = "SUBTRACT"
    n_shift.inputs[1].default_value = 0.5
    nt.links.new(noise_soc, n_shift.inputs[0])

    n_scaled = nt.nodes.new("ShaderNodeMath")
    n_scaled.operation = "MULTIPLY"
    n_scaled.inputs[1].default_value = noise_amp
    nt.links.new(n_shift.outputs["Value"], n_scaled.inputs[0])

    inv_r2 = nt.nodes.new("ShaderNodeMath")
    inv_r2.operation = "SUBTRACT"
    inv_r2.inputs[0].default_value = 1.0
    nt.links.new(r2.outputs["Value"], inv_r2.inputs[1])

    field = nt.nodes.new("ShaderNodeMath")
    field.operation = "ADD"
    nt.links.new(inv_r2.outputs["Value"], field.inputs[0])
    nt.links.new(n_scaled.outputs["Value"], field.inputs[1])
    return field.outputs["Value"]


def _build_wet_asphalt_with_puddles(mat):
    """Modify Stage 3 asphalt shader: broad rim-free wet_halo, calm recognizable puddle reflections, and visible meso gravel + wet/dry patches."""
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    tex = next((n for n in nt.nodes if n.type == "ShaderNodeTexCoord"), None)
    if tex is None:
        tex = nt.nodes.new("ShaderNodeTexCoord")

    # Multi-scale domain-warped coastline noise (`stretched along Y + fine stone-tip breakup for ragged puddle rims`)
    mp_coast = nt.nodes.new("ShaderNodeMapping")
    mp_coast.inputs["Scale"].default_value = (1.20, 0.72, 1.0)
    nt.links.new(tex.outputs["Object"], mp_coast.inputs["Vector"])

    n_coast = nt.nodes.new("ShaderNodeTexNoise")
    n_coast.inputs["Scale"].default_value = 1.75
    n_coast.inputs["Detail"].default_value = 7.0
    n_coast.inputs["Roughness"].default_value = 0.65
    n_coast.inputs["Distortion"].default_value = 0.55
    nt.links.new(mp_coast.outputs["Vector"], n_coast.inputs["Vector"])

    n_coast_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_coast_fine.inputs["Scale"].default_value = 7.2
    n_coast_fine.inputs["Detail"].default_value = 6.0
    n_coast_fine.inputs["Roughness"].default_value = 0.68
    nt.links.new(tex.outputs["Object"], n_coast_fine.inputs["Vector"])

    coast_mix = nt.nodes.new("ShaderNodeMix")
    coast_mix.data_type = "FLOAT"
    coast_mix.inputs["Factor"].default_value = 0.34
    nt.links.new(n_coast.outputs["Fac"], coast_mix.inputs["A"])
    nt.links.new(n_coast_fine.outputs["Fac"], coast_mix.inputs["B"])

    # Puddle 1: Foreground jagged rain pool spans y~0.65..2.85m (`reflects rear 3-story building + fire escape + sky cleanly!`)
    p1 = _add_puddle_ellipse(nt, tex.outputs["Object"], cx=-0.04, cy=1.78, rx=1.24, ry=1.02, noise_soc=coast_mix.outputs["Result"], noise_amp=1.52)
    # Puddle 2: Shallow broken right-center basin (`scaled to 0.46 so coarse stone peaks poke islands through it!`)
    p2_raw = _add_puddle_ellipse(nt, tex.outputs["Object"], cx=0.35, cy=3.70, rx=0.82, ry=0.56, noise_soc=coast_mix.outputs["Result"], noise_amp=1.05)
    p2 = nt.nodes.new("ShaderNodeMath")
    p2.operation = "MULTIPLY"
    p2.inputs[1].default_value = 0.46
    nt.links.new(p2_raw, p2.inputs[0])

    # Mid-alley irregular drainage puddle streaks (`organic center-track pools y=4.6..12.8m instead of neat round ellipses`)
    sep_track = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep_track.inputs["Vector"])

    mp_streak = nt.nodes.new("ShaderNodeMapping")
    mp_streak.inputs["Scale"].default_value = (1.35, 0.38, 1.0)
    nt.links.new(tex.outputs["Object"], mp_streak.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 1.95
    n_streak.inputs["Detail"].default_value = 6.0
    n_streak.inputs["Roughness"].default_value = 0.62
    n_streak.inputs["Distortion"].default_value = 0.50
    nt.links.new(mp_streak.outputs["Vector"], n_streak.inputs["Vector"])

    # Confine streaks to center track (`|X| < 0.92`) and mid-alley (`Y > 3.6`)
    x_abs_t = nt.nodes.new("ShaderNodeMath")
    x_abs_t.operation = "ABSOLUTE"
    nt.links.new(sep_track.outputs["X"], x_abs_t.inputs[0])
    x_pen = nt.nodes.new("ShaderNodeMapRange")
    x_pen.inputs["From Min"].default_value = 0.25
    x_pen.inputs["From Max"].default_value = 1.15
    x_pen.inputs["To Min"].default_value = 0.0
    x_pen.inputs["To Max"].default_value = 0.65
    nt.links.new(x_abs_t.outputs["Value"], x_pen.inputs["Value"])

    y_win = nt.nodes.new("ShaderNodeMapRange")
    y_win.inputs["From Min"].default_value = 3.2
    y_win.inputs["From Max"].default_value = 5.0
    y_win.inputs["To Min"].default_value = -0.85
    y_win.inputs["To Max"].default_value = -0.22
    nt.links.new(sep_track.outputs["Y"], y_win.inputs["Value"])

    y_far = nt.nodes.new("ShaderNodeMapRange")
    y_far.inputs["From Min"].default_value = 11.5
    y_far.inputs["From Max"].default_value = 15.2
    y_far.inputs["To Min"].default_value = 0.0
    y_far.inputs["To Max"].default_value = -0.70
    nt.links.new(sep_track.outputs["Y"], y_far.inputs["Value"])

    tr1 = nt.nodes.new("ShaderNodeMath")
    tr1.operation = "SUBTRACT"
    nt.links.new(n_streak.outputs["Fac"], tr1.inputs[0])
    nt.links.new(x_pen.outputs["Result"], tr1.inputs[1])

    tr2 = nt.nodes.new("ShaderNodeMath")
    tr2.operation = "ADD"
    nt.links.new(tr1.outputs["Value"], tr2.inputs[0])
    nt.links.new(y_win.outputs["Result"], tr2.inputs[1])

    p3 = nt.nodes.new("ShaderNodeMath")
    p3.operation = "ADD"
    nt.links.new(tr2.outputs["Value"], p3.inputs[0])
    nt.links.new(y_far.outputs["Result"], p3.inputs[1])

    # Shallow runoff by the left curb, partly broken by exposed aggregate.
    curb = _add_puddle_ellipse(nt, tex.outputs["Object"], -1.29, 4.32, 0.76, 0.63,
                               coast_mix.outputs["Result"], 2.8)
    margins = nt.nodes.new("ShaderNodeMath")
    margins.operation = "MAXIMUM"
    nt.links.new(curb, margins.inputs[0])
    nt.links.new(p3.outputs[0], margins.inputs[1])
    max12 = nt.nodes.new("ShaderNodeMath")
    max12.operation = "MAXIMUM"
    nt.links.new(p1, max12.inputs[0])
    nt.links.new(p2.outputs["Value"], max12.inputs[1])

    max_all = nt.nodes.new("ShaderNodeMath")
    max_all.operation = "MAXIMUM"
    nt.links.new(max12.outputs["Value"], max_all.inputs[0])
    nt.links.new(margins.outputs[0], max_all.inputs[1])

    # Macro road stone humps (`Scale 14, ~7cm patches`) carved OUT of shallow puddles -> stone peaks poke cleanly through water!
    n_macro_bumpy = nt.nodes.new("ShaderNodeTexNoise")
    n_macro_bumpy.inputs["Scale"].default_value = 14.0
    n_macro_bumpy.inputs["Detail"].default_value = 5.0
    n_macro_bumpy.inputs["Roughness"].default_value = 0.58
    nt.links.new(tex.outputs["Object"], n_macro_bumpy.inputs["Vector"])

    bumpy_shift = nt.nodes.new("ShaderNodeMapRange")
    bumpy_shift.inputs["From Min"].default_value = 0.25
    bumpy_shift.inputs["From Max"].default_value = 0.75
    bumpy_shift.inputs["To Min"].default_value = -0.14
    bumpy_shift.inputs["To Max"].default_value = 0.26
    nt.links.new(n_macro_bumpy.outputs["Fac"], bumpy_shift.inputs["Value"])

    puddle_relief = nt.nodes.new("ShaderNodeMath")
    puddle_relief.operation = "SUBTRACT"
    nt.links.new(max_all.outputs["Value"], puddle_relief.inputs[0])
    nt.links.new(bumpy_shift.outputs["Result"], puddle_relief.inputs[1])

    # TWO-STAGE BLENDED EDGE (`zero glowing raised rim!`):
    # 1) Broad wet_halo (-0.06..+0.25) darkens tarmac & flattens bump softly BEFORE standing water starts
    wet_halo = nt.nodes.new("ShaderNodeMapRange")
    wet_halo.interpolation_type = "SMOOTHSTEP"
    wet_halo.inputs["From Min"].default_value = -0.06
    wet_halo.inputs["From Max"].default_value = 0.25
    wet_halo.inputs["To Min"].default_value = 0.0
    wet_halo.inputs["To Max"].default_value = 1.0
    nt.links.new(puddle_relief.outputs["Value"], wet_halo.inputs["Value"])

    # 2) Inner level water_core (+0.20..+0.30) sits strictly INSIDE the already-flattened soaked halo -> ZERO white specular rim!
    water_core = nt.nodes.new("ShaderNodeMapRange")
    water_core.interpolation_type = "SMOOTHSTEP"
    water_core.inputs["From Min"].default_value = 0.20
    water_core.inputs["From Max"].default_value = 0.30
    water_core.inputs["To Min"].default_value = 0.0
    water_core.inputs["To Max"].default_value = 1.0
    nt.links.new(puddle_relief.outputs["Value"], water_core.inputs["Value"])

    # Varied 1.4m wet/dry sheen mask biased toward the center alley rain track (`crisp textured sheen outside puddles!`)
    n_wet_patch = nt.nodes.new("ShaderNodeTexNoise")
    n_wet_patch.inputs["Scale"].default_value = 1.45
    n_wet_patch.inputs["Detail"].default_value = 6.0
    n_wet_patch.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex.outputs["Object"], n_wet_patch.inputs["Vector"])

    patch_raw = nt.nodes.new("ShaderNodeMapRange")
    patch_raw.interpolation_type = "SMOOTHSTEP"
    patch_raw.inputs["From Min"].default_value = 0.24
    patch_raw.inputs["From Max"].default_value = 0.56
    patch_raw.inputs["To Min"].default_value = 0.0
    patch_raw.inputs["To Max"].default_value = 1.0
    nt.links.new(n_wet_patch.outputs["Fac"], patch_raw.inputs["Value"])

    lane_mask = nt.nodes.new("ShaderNodeMapRange")
    lane_mask.interpolation_type = "SMOOTHSTEP"
    lane_mask.inputs["From Min"].default_value = 0.70
    lane_mask.inputs["From Max"].default_value = 1.55
    lane_mask.inputs["To Min"].default_value = 1.00
    lane_mask.inputs["To Max"].default_value = 0.30
    nt.links.new(x_abs_t.outputs["Value"], lane_mask.inputs["Value"])

    patch_fac = nt.nodes.new("ShaderNodeMath")
    patch_fac.operation = "MULTIPLY"
    nt.links.new(patch_raw.outputs["Result"], patch_fac.inputs[0])
    nt.links.new(lane_mask.outputs["Result"], patch_fac.inputs[1])

    # 1. Base Color: drier charcoal (*1.42) -> glossy wet film (*0.96) -> soaked halo (*0.42) -> pool (*0.16)
    old_col_sock = bsdf.inputs["Base Color"].links[0].from_socket
    nt.links.remove(bsdf.inputs["Base Color"].links[0])

    col_dry = nt.nodes.new("ShaderNodeVectorMath")
    col_dry.operation = "SCALE"
    col_dry.inputs["Scale"].default_value = 1.42
    nt.links.new(old_col_sock, col_dry.inputs[0])

    col_wet = nt.nodes.new("ShaderNodeVectorMath")
    col_wet.operation = "SCALE"
    col_wet.inputs["Scale"].default_value = 0.96
    nt.links.new(old_col_sock, col_wet.inputs[0])

    col_mid = nt.nodes.new("ShaderNodeMix")
    col_mid.data_type = "RGBA"
    nt.links.new(patch_fac.outputs["Value"], col_mid.inputs["Factor"])
    nt.links.new(col_dry.outputs["Vector"], col_mid.inputs["A"])
    nt.links.new(col_wet.outputs["Vector"], col_mid.inputs["B"])

    col_soaked = nt.nodes.new("ShaderNodeVectorMath")
    col_soaked.operation = "SCALE"
    col_soaked.inputs["Scale"].default_value = 0.42
    nt.links.new(old_col_sock, col_soaked.inputs[0])

    col_halo_mix = nt.nodes.new("ShaderNodeMix")
    col_halo_mix.data_type = "RGBA"
    nt.links.new(wet_halo.outputs["Result"], col_halo_mix.inputs["Factor"])
    nt.links.new(col_mid.outputs["Result"], col_halo_mix.inputs["A"])
    nt.links.new(col_soaked.outputs["Vector"], col_halo_mix.inputs["B"])

    col_pool = nt.nodes.new("ShaderNodeVectorMath")
    col_pool.operation = "SCALE"
    col_pool.inputs["Scale"].default_value = 0.16
    nt.links.new(old_col_sock, col_pool.inputs[0])

    col_final = nt.nodes.new("ShaderNodeMix")
    col_final.data_type = "RGBA"
    nt.links.new(water_core.outputs["Result"], col_final.inputs["Factor"])
    nt.links.new(col_halo_mix.outputs["Result"], col_final.inputs["A"])
    nt.links.new(col_pool.outputs["Vector"], col_final.inputs["B"])
    nt.links.new(col_final.outputs["Result"], bsdf.inputs["Base Color"])

    # Reduce roughness from exposed stone through the soaked margin to open water.
    old_r_sock = bsdf.inputs["Roughness"].links[0].from_socket
    nt.links.remove(bsdf.inputs["Roughness"].links[0])

    r_dry = nt.nodes.new("ShaderNodeMapRange")
    r_dry.inputs["From Min"].default_value = 0.58
    r_dry.inputs["From Max"].default_value = 0.90
    r_dry.inputs["To Min"].default_value = 0.28
    r_dry.inputs["To Max"].default_value = 0.44
    nt.links.new(old_r_sock, r_dry.inputs["Value"])

    r_wet = nt.nodes.new("ShaderNodeMapRange")
    r_wet.inputs["From Min"].default_value = 0.58
    r_wet.inputs["From Max"].default_value = 0.90
    r_wet.inputs["To Min"].default_value = 0.11
    r_wet.inputs["To Max"].default_value = 0.22
    nt.links.new(old_r_sock, r_wet.inputs["Value"])

    r_mid = nt.nodes.new("ShaderNodeMix")
    r_mid.data_type = "FLOAT"
    nt.links.new(patch_fac.outputs["Value"], r_mid.inputs["Factor"])
    nt.links.new(r_dry.outputs["Result"], r_mid.inputs["A"])
    nt.links.new(r_wet.outputs["Result"], r_mid.inputs["B"])

    r_halo_mix = nt.nodes.new("ShaderNodeMix")
    r_halo_mix.data_type = "FLOAT"
    r_halo_mix.inputs["B"].default_value = 0.08
    nt.links.new(wet_halo.outputs["Result"], r_halo_mix.inputs["Factor"])
    nt.links.new(r_mid.outputs["Result"], r_halo_mix.inputs["A"])

    r_final = nt.nodes.new("ShaderNodeMix")
    r_final.data_type = "FLOAT"
    r_final.inputs["B"].default_value = 0.044
    nt.links.new(water_core.outputs["Result"], r_final.inputs["Factor"])
    nt.links.new(r_halo_mix.outputs["Result"], r_final.inputs["A"])
    nt.links.new(r_final.outputs["Result"], bsdf.inputs["Roughness"])

    # 3. Water Coat & IOR (`1.333`, wet coat 0.42..0.94 + Coat Roughness 0.18 on wet stone reaches overhead sky!)
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.92
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.44
    if "Coat Weight" in bsdf.inputs:
        coat_patch = nt.nodes.new("ShaderNodeMix")
        coat_patch.data_type = "FLOAT"
        coat_patch.inputs["A"].default_value = 0.42
        coat_patch.inputs["B"].default_value = 0.94
        nt.links.new(patch_fac.outputs["Value"], coat_patch.inputs["Factor"])

        coat_final = nt.nodes.new("ShaderNodeMix")
        coat_final.data_type = "FLOAT"
        coat_final.inputs["B"].default_value = 1.00
        nt.links.new(water_core.outputs["Result"], coat_final.inputs["Factor"])
        nt.links.new(coat_patch.outputs["Result"], coat_final.inputs["A"])
        nt.links.new(coat_final.outputs["Result"], bsdf.inputs["Coat Weight"])

    if "Coat Roughness" in bsdf.inputs:
        cr_patch = nt.nodes.new("ShaderNodeMix")
        cr_patch.data_type = "FLOAT"
        cr_patch.inputs["A"].default_value = 0.26
        cr_patch.inputs["B"].default_value = 0.18
        nt.links.new(patch_fac.outputs["Value"], cr_patch.inputs["Factor"])

        cr_final = nt.nodes.new("ShaderNodeMix")
        cr_final.data_type = "FLOAT"
        cr_final.inputs["B"].default_value = 0.034
        nt.links.new(water_core.outputs["Result"], cr_final.inputs["Factor"])
        nt.links.new(cr_patch.outputs["Result"], cr_final.inputs["A"])
        nt.links.new(cr_final.outputs["Result"], bsdf.inputs["Coat Roughness"])

    # 4. OIDN-proof crisp macadam stones (`Macro 14 + Meso 26 + Voronoi 46`, coarse stone slopes catch crisp silver glints!)
    n_meso = nt.nodes.new("ShaderNodeTexNoise")
    n_meso.inputs["Scale"].default_value = 26.0
    n_meso.inputs["Detail"].default_value = 6.0
    n_meso.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex.outputs["Object"], n_meso.inputs["Vector"])

    n_crisp = nt.nodes.new("ShaderNodeMapRange")
    n_crisp.inputs["From Min"].default_value = 0.34
    n_crisp.inputs["From Max"].default_value = 0.66
    n_crisp.inputs["To Min"].default_value = 0.0
    n_crisp.inputs["To Max"].default_value = 1.0
    nt.links.new(n_meso.outputs["Fac"], n_crisp.inputs["Value"])

    v_meso = nt.nodes.new("ShaderNodeTexVoronoi")
    v_meso.inputs["Scale"].default_value = 46.0
    nt.links.new(tex.outputs["Object"], v_meso.inputs["Vector"])

    v_inv = nt.nodes.new("ShaderNodeMapRange")
    v_inv.inputs["From Min"].default_value = 0.08
    v_inv.inputs["From Max"].default_value = 0.56
    v_inv.inputs["To Min"].default_value = 1.0
    v_inv.inputs["To Max"].default_value = 0.0
    nt.links.new(v_meso.outputs["Distance"], v_inv.inputs["Value"])

    bump = next((n for n in nt.nodes if n.type == "BUMP"), None)
    if bump is not None:
        bump.inputs["Distance"].default_value = 0.013
        h_inp = bump.inputs["Height"].links[0].from_socket if bump.inputs["Height"].is_linked else None
        if h_inp is not None:
            nt.links.remove(bump.inputs["Height"].links[0])
            m_add0 = nt.nodes.new("ShaderNodeMath")
            m_add0.operation = "MULTIPLY_ADD"
            m_add0.inputs[1].default_value = 0.65
            nt.links.new(n_macro_bumpy.outputs["Fac"], m_add0.inputs[0])
            nt.links.new(h_inp, m_add0.inputs[2])

            m_add1 = nt.nodes.new("ShaderNodeMath")
            m_add1.operation = "MULTIPLY_ADD"
            m_add1.inputs[1].default_value = 0.85
            nt.links.new(n_crisp.outputs["Result"], m_add1.inputs[0])
            nt.links.new(m_add0.outputs["Value"], m_add1.inputs[2])

            m_add2 = nt.nodes.new("ShaderNodeMath")
            m_add2.operation = "MULTIPLY_ADD"
            m_add2.inputs[1].default_value = 0.95
            nt.links.new(v_inv.outputs["Result"], m_add2.inputs[0])
            nt.links.new(m_add1.outputs["Value"], m_add2.inputs[2])
            nt.links.new(m_add2.outputs["Value"], bump.inputs["Height"])

        # Strong rocky bump on tarmac (`1.00 -> 0.02` across wet_halo BEFORE water_core starts!)
        b_mix = nt.nodes.new("ShaderNodeMix")
        b_mix.data_type = "FLOAT"
        b_mix.inputs["A"].default_value = 1.00
        b_mix.inputs["B"].default_value = 0.02
        nt.links.new(wet_halo.outputs["Result"], b_mix.inputs["Factor"])
        nt.links.new(b_mix.outputs["Result"], bump.inputs["Strength"])

        # Calm recognizable puddle ripple 
        mp_rip = nt.nodes.new("ShaderNodeMapping")
        mp_rip.inputs["Scale"].default_value = (1.0, 2.0, 1.0)
        nt.links.new(tex.outputs["Object"], mp_rip.inputs["Vector"])

        n_rip = nt.nodes.new("ShaderNodeTexNoise")
        n_rip.inputs["Scale"].default_value = 2.4
        n_rip.inputs["Detail"].default_value = 2.5
        n_rip.inputs["Roughness"].default_value = 0.48
        nt.links.new(mp_rip.outputs["Vector"], n_rip.inputs["Vector"])

        rip_bump = nt.nodes.new("ShaderNodeBump")
        rip_bump.inputs["Strength"].default_value = CFG.water_distortion
        rip_bump.inputs["Distance"].default_value = 0.026
        nt.links.new(n_rip.outputs["Fac"], rip_bump.inputs["Height"])

        n_mix = nt.nodes.new("ShaderNodeMix")
        n_mix.data_type = "VECTOR"
        nt.links.new(water_core.outputs["Result"], n_mix.inputs["Factor"])
        nt.links.new(bump.outputs["Normal"], n_mix.inputs["A"])
        nt.links.new(rip_bump.outputs["Normal"], n_mix.inputs["B"])
        nt.links.new(n_mix.outputs["Result"], bsdf.inputs["Normal"])
        if "Coat Normal" in bsdf.inputs:
            nt.links.new(n_mix.outputs["Result"], bsdf.inputs["Coat Normal"])


def setup(time_sec: float = 10.8):
    # 0. Prevent rear windows & damp surfaces from reflecting infinite bright void behind camera!
    _build_behind_cam_reflection_blocker()

    # 1. Foreground Calm Mirror Puddle + Rimless Wet Halo + Meso Textured Asphalt Wet/Dry Sheen
    _build_wet_asphalt_with_puddles(bpy.data.materials.get("M02_FlatAsphalt"))

    # 2. SHINY / WET surfaces (`preserve dark shadow fold detail on trash bags!`)
    l03_texture._wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_TrashBagBlack"),
        light_hex="#282B31", dark_hex="#14161A",
        noise_scale=6.5, bump_strength=0.32, bump_scale=10.5,
        rough_min=0.14, rough_max=0.34, ao_dist=0.32, ao_darken=0.45,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_TrashBagBlack"),
        albedo_scale=1.0, rough_min=0.12, rough_max=0.30, coat_weight=0.72, coat_roughness=0.105, ior=1.54,
    )
    # Crumpled film redirects the clearcoat along the same creases as the substrate.
    bag = bpy.data.materials["M02_TrashBagBlack"].node_tree
    plastic = next(n for n in bag.nodes if n.type == "BSDF_PRINCIPLED")
    crease = plastic.inputs["Normal"].links[0].from_node
    folds = crease.inputs["Height"].links[0].from_node
    folds.inputs["Detail"].default_value = 1.35
    crease.inputs["Strength"].default_value = 0.52
    crease.inputs["Distance"].default_value = 0.021
    bag.links.new(crease.outputs["Normal"], plastic.inputs["Coat Normal"])
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_TrashCanSilver"),
        albedo_scale=1.24, sat_scale=0.90, rough_min=0.14, rough_max=0.34, coat_weight=0.84, coat_roughness=0.06, metallic=0.66,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_TrashCanRim"),
        albedo_scale=1.28, sat_scale=0.90, rough_min=0.12, rough_max=0.28, coat_weight=0.88, coat_roughness=0.05, metallic=0.72,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_BottleEmerald"),
        albedo_scale=0.26, rough_min=0.08, rough_max=0.12, coat_weight=1.00, coat_roughness=0.02, ior=1.52,
    )

    # Side windows (`mirror dark glass`) vs Rear windows (`subtle dark slate, zero white void glow`)
    m_win = bpy.data.materials.get("M02_WindowDarkSlate")
    if m_win and m_win.use_nodes:
        nt_w = m_win.node_tree
        nt_w.nodes.clear()
        o_w = nt_w.nodes.new("ShaderNodeOutputMaterial")
        b_w = nt_w.nodes.new("ShaderNodeBsdfPrincipled")
        b_w.inputs["Base Color"].default_value = l01_model.hex_to_linear("#07090C")
        b_w.inputs["Roughness"].default_value = 0.020
        b_w.inputs["Metallic"].default_value = 0.0
        b_w.inputs["IOR"].default_value = 1.54
        if "Specular IOR Level" in b_w.inputs:
            b_w.inputs["Specular IOR Level"].default_value = 0.88
        if "Coat Weight" in b_w.inputs:
            b_w.inputs["Coat Weight"].default_value = 1.0
            b_w.inputs["Coat Roughness"].default_value = 0.015
        nt_w.links.new(b_w.outputs["BSDF"], o_w.inputs["Surface"])

    rear = bpy.data.objects.get("M01_RearApartment")
    if rear and rear.data:
        m_rear_glass = bpy.data.materials.get("M04_RearDarkGlass") or bpy.data.materials.new("M04_RearDarkGlass")
        m_rear_glass.use_nodes = True
        nt_rg = m_rear_glass.node_tree
        nt_rg.nodes.clear()
        o_rg = nt_rg.nodes.new("ShaderNodeOutputMaterial")
        b_rg = nt_rg.nodes.new("ShaderNodeBsdfPrincipled")
        b_rg.inputs["Base Color"].default_value = l01_model.hex_to_linear("#293034")
        b_rg.inputs["Roughness"].default_value = 0.34
        b_rg.inputs["IOR"].default_value = 1.45
        if "Coat Weight" in b_rg.inputs:
            b_rg.inputs["Coat Weight"].default_value = 0.05
            b_rg.inputs["Coat Roughness"].default_value = 0.25
        nt_rg.links.new(b_rg.outputs["BSDF"], o_rg.inputs["Surface"])
        rear.data.materials[2] = m_rear_glass
        rear.data.materials[3] = m_rear_glass

    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_StoneTrim"),
        albedo_scale=0.76, sat_scale=0.90, rough_min=0.52, rough_max=0.76, coat_weight=0.22, coat_roughness=0.16,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_RearCreamTrim"),
        albedo_scale=0.76, sat_scale=0.90, rough_min=0.62, rough_max=0.84, coat_weight=0.0,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_LampGreenEnamel"),
        albedo_scale=0.88, rough_min=0.12, rough_max=0.24, coat_weight=0.85, coat_roughness=0.05,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_IronDark"),
        albedo_scale=0.85, rough_min=0.18, rough_max=0.36, coat_weight=0.65, coat_roughness=0.08, metallic=0.52,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_PipeGrey"),
        albedo_scale=0.90, rough_min=0.20, rough_max=0.42, coat_weight=0.55, coat_roughness=0.10, metallic=0.35,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_LeafOrange"),
        albedo_scale=0.84, rough_min=0.14, rough_max=0.28, coat_weight=0.82, coat_roughness=0.06,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_LeafRusset"),
        albedo_scale=0.84, rough_min=0.14, rough_max=0.30, coat_weight=0.82, coat_roughness=0.06,
    )

    # 3. DAMP SEMI-GLOSS masonry (`preserve shadow readability in lower left courses`)
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_BrickTerracottaA"),
        albedo_scale=0.44, sat_scale=0.69, rough_min=0.36, rough_max=0.72, coat_weight=0.29, coat_roughness=0.22, streak_coat=True,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_BrickTerracottaB"),
        albedo_scale=0.44, sat_scale=0.69, rough_min=0.38, rough_max=0.74, coat_weight=0.29, coat_roughness=0.22, streak_coat=True,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_BrickMortar"),
        albedo_scale=0.35, sat_scale=0.72, rough_min=0.68, rough_max=0.88, coat_weight=0.12, coat_roughness=0.25,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_DoorForestGreen"),
        albedo_scale=0.80, rough_min=0.50, rough_max=0.74, coat_weight=0.12, coat_roughness=0.24,
    )
    l03_texture._wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_UtilityLightGrey"),
        light_hex="#ABB0B6", dark_hex="#7A7F86",
        noise_scale=2.2, bump_strength=0.08, bump_scale=38.0,
        rough_min=0.26, rough_max=0.48, ao_dist=0.30, ao_darken=0.52, stretch_z=0.30, ramp_lo=0.36, ramp_hi=0.68,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_UtilityLightGrey"),
        albedo_scale=0.52, rough_min=0.26, rough_max=0.48, coat_weight=0.48, coat_roughness=0.10,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M03_RearBrickWeatherA"),
        albedo_scale=1.02, sat_scale=0.78, rough_min=0.72, rough_max=0.90, coat_weight=0.0,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M03_RearBrickWeatherB"),
        albedo_scale=1.02, sat_scale=0.78, rough_min=0.74, rough_max=0.92, coat_weight=0.0,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M03_RearMortarGrime"),
        albedo_scale=1.02, sat_scale=0.78, rough_min=0.80, rough_max=0.94, coat_weight=0.0,
    )

    # 4. DULL MATTE porous props (`weathered driftwood grey-brown pallet, cardboard & dry litter`)
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_PalletPineWood"),
        albedo_scale=0.41, sat_scale=0.43, rough_min=0.78, rough_max=0.94, coat_weight=0.0,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M02_CardboardKraft"),
        albedo_scale=0.80, sat_scale=0.66, rough_min=0.82, rough_max=0.95, coat_weight=0.0,
    )
    _upgrade_pbr_wet_material(
        bpy.data.materials.get("M03_CurbLitterPaper"),
        albedo_scale=0.85, rough_min=0.76, rough_max=0.92, coat_weight=0.0,
    )


def setup_world_and_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.get("BrickAlleyWorld") or bpy.data.worlds.new("BrickAlleyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = l01_model.hex_to_linear("#E4E8EE")
    # Separate the visible overcast sky and its specular image from diffuse fill.
    path = nt.nodes.new("ShaderNodeLightPath")
    sky = nt.nodes.new("ShaderNodeMath")
    sky.operation = "MAXIMUM"
    for i, ray in enumerate(("Is Camera Ray", "Is Glossy Ray")):
        nt.links.new(path.outputs[ray], sky.inputs[i])
    radiance = nt.nodes.new("ShaderNodeMapRange")
    radiance.inputs["To Min"].default_value = 0.82
    radiance.inputs["To Max"].default_value = CFG.sky_radiance
    nt.links.new(sky.outputs[0], radiance.inputs["Value"])
    nt.links.new(radiance.outputs[0], bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    cam_col = l01_model.ensure_collection("CAM_Rig")
    for obj in list(cam_col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    sky_sun = bpy.data.lights.new("L04_OvercastSun", type="SUN")
    sky_sun.energy = 1.55
    sky_sun.angle = math.radians(38.0)
    sky_sun.color = (0.97, 0.98, 1.0)
    sky_sun.use_shadow = True
    sun_obj = bpy.data.objects.new("L04_OvercastSun", sky_sun)
    sun_obj.rotation_euler = Vector((0.26, 0.42, -0.87)).normalized().to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(sun_obj)

    # Overhead canyon sky slit (`z=14.5m, focused spread=88 deg lights wet road gravel bumps & cans cleanly!`)
    sky_fill = bpy.data.lights.new("L04_SkySlitFill", type="AREA")
    sky_fill.shape = "RECTANGLE"
    sky_fill.size = 3.8
    sky_fill.size_y = 16.0
    sky_fill.energy = 620.0
    sky_fill.spread = math.radians(88.0)
    sky_fill.color = (0.95, 0.97, 1.0)
    sky_fill.use_shadow = True
    sky_obj = bpy.data.objects.new("L04_SkySlitFill", sky_fill)
    sky_obj.location = Vector((0.0, 8.2, 14.5))
    sky_obj.rotation_euler = (0.0, 0.0, 0.0)
    sky_obj.visible_glossy = True
    cam_col.objects.link(sky_obj)

    # Soft front + mid-alley shadow fill (`prevents crushed black folds on trash bags, right boxes & lower tarmac crevices`)
    front_fill = bpy.data.lights.new("L04_FrontBounce", type="AREA")
    front_fill.shape = "RECTANGLE"
    front_fill.size = 2.8
    front_fill.size_y = 3.6
    front_fill.energy = 53.0
    front_fill.color = (0.94, 0.96, 0.99)
    front_fill.use_shadow = False
    front_obj = bpy.data.objects.new("L04_FrontBounce", front_fill)
    front_obj.location = Vector((0.1, -1.2, 2.3))
    front_obj.rotation_euler = Vector((-0.10, 1.0, -0.18)).normalized().to_track_quat("-Z", "Y").to_euler()
    front_obj.visible_glossy = False
    cam_col.objects.link(front_obj)

    mid_lift = bpy.data.lights.new("L04_MidAlleyShadowFill", type="AREA")
    mid_lift.shape = "RECTANGLE"
    mid_lift.size = 2.8
    mid_lift.size_y = 5.0
    mid_lift.energy = 47.0
    mid_lift.color = (0.93, 0.95, 0.98)
    mid_lift.use_shadow = False
    mid_obj = bpy.data.objects.new("L04_MidAlleyShadowFill", mid_lift)
    mid_obj.location = Vector((0.15, 4.5, 4.4))
    mid_obj.rotation_euler = Vector((-0.15, 0.25, -0.95)).normalized().to_track_quat("-Z", "Y").to_euler()
    mid_obj.visible_glossy = False
    cam_col.objects.link(mid_obj)

    rear_bounce = bpy.data.lights.new("L04_CrossStreetFacadeBounce", type="AREA")
    rear_bounce.shape = "RECTANGLE"
    rear_bounce.size = 6.5
    rear_bounce.size_y = 8.5
    rear_bounce.energy = 355.0
    rear_bounce.color = (0.95, 0.96, 1.0)
    rear_bounce.use_shadow = False
    rear_obj = bpy.data.objects.new("L04_CrossStreetFacadeBounce", rear_bounce)
    rear_obj.location = Vector((0.0, 18.8, 7.2))
    rear_obj.rotation_euler = Vector((0.0, 1.0, 0.14)).normalized().to_track_quat("-Z", "Y").to_euler()
    rear_obj.visible_glossy = False
    cam_col.objects.link(rear_obj)

    # Broad cool return from the opening of the alley at grazing angles.
    bounce = bpy.data.lights.new("L04_StreetReturn", type="AREA")
    bounce.shape = "RECTANGLE"
    bounce.size = 3.6
    bounce.size_y = 1.15
    bounce.energy = CFG.street_return_w
    bounce.color = (0.81, 0.90, 1.0)
    bounce.diffuse_factor = 0.15
    opening = bpy.data.objects.new(bounce.name, bounce)
    opening.location = (0.0, 13.5, 1.48)
    opening.rotation_euler = Vector((0, -1, -0.14)).to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(opening)

    # Keep the grazing return off the brickwork, with the mirror footprint
    # beyond the foreground pool and grate.
    receivers = bpy.data.collections.new("04_AsphaltReceivers")
    receivers.objects.link(bpy.data.objects["M01_FloorPavers"])
    opening.light_linking.receiver_collection = receivers
