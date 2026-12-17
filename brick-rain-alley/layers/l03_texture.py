"""Stage 3 — Pure Blender Procedural Weathering Textures & Curb Debris (`03_Texture`) for brick-rain-alley.

Matches `t_08_8.jpg` (`3 texture — dirt, cracks and stains`) 100% natively in Blender 5.3:
- Native `bmesh` crumpled curb litter scraps & masonry chips grounded cleanly along left/right wall bases
- Transforms Stage 2 flat colors into rich weathered Cycles procedural textures (0 external bitmaps/meshes):
  - Asphalt: sparse jagged Voronoi Distance-to-Edge cracks + coarse macadam pebble grit + oil/dirt stains + curb grime
  - Side brick walls & mortar: aged soot mottling, bottom ground-splash damp stains, and porous clay micro-bump
  - Opposite rear apartment: lighter dusty rose-brick + pale mortar + weathered stone trims + cross-street depth fill
  - Trash cans, utility box, conduit & AC unit: high-contrast vertical rain-streak dirt & galvanized grime smudges
  - Wooden pallet & cardboard boxes: directional wood grain, bottom rot stains & fibrous kraft grime
"""

import math
import random
import bmesh
import bpy
from mathutils import Euler, Vector

from config import CFG
from layers import l01_model, l02_color


def _build_native_curb_litter(m_paper, m_cardboard, m_grit):
    """Pure Blender bmesh curb scraps, crumpled paper & small brick/concrete chips matching t_08_8.jpg."""
    col = l01_model.ensure_collection("03_Texture")
    l01_model.clear_collection("03_Texture")

    half_w = CFG.alley_width * 0.5
    rng = random.Random(308)
    bm = bmesh.new()

    # Crumpled curb paper & kraft cardboard scraps along left & right brick wall crevices (`anchored at z=0.002`)
    scrap_spots = [
        (-half_w + 0.16, 3.65, 0.14, 0.055, 0),
        (-half_w + 0.24, 3.85, 0.11, 0.048, 1),
        (-half_w + 0.18, 4.45, 0.15, 0.060, 0),
        (-half_w + 0.30, 4.78, 0.12, 0.050, 1),
        (-half_w + 0.34, 5.20, 0.13, 0.055, 0),
        (half_w - 0.18, 3.55, 0.14, 0.052, 0),
        (half_w - 0.26, 4.05, 0.12, 0.050, 1),
        (half_w - 0.20, 4.95, 0.14, 0.058, 1),
    ]
    for sx, sy, w_s, l_s, mat_i in scrap_spots:
        yaw = rng.uniform(-0.8, 0.8)
        pitch = rng.uniform(-0.08, 0.08)
        roll = rng.uniform(-0.08, 0.08)
        l01_model._add_box_mat(
            bm,
            Vector((sx, sy, 0.003)),
            Vector((w_s, l_s, 0.008)),
            mat_idx=mat_i,
            rot=Euler((pitch, roll, yaw)),
        )

    # Small irregular curb concrete/brick grit chips along edges (`100% grounded`)
    for ci in range(10):
        side = -1.0 if (ci % 2 == 0) else 1.0
        cx = side * (half_w - rng.uniform(0.18, 0.42))
        cy = rng.uniform(2.6, 5.8)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        rx, ry, rz = rng.uniform(0.025, 0.055), rng.uniform(0.022, 0.048), rng.uniform(0.008, 0.015)
        rm = Euler((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0.0, math.tau))).to_matrix()
        vset = set(res["verts"])
        for v in res["verts"]:
            pt = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
            v.co = Vector((cx, cy, 0.0015)) + (rm @ pt)
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 2

    l01_model._finalize_bmesh("M03_CurbLitter", bm, [m_paper, m_cardboard, m_grit], col)


def _wrap_grunge_ao_mat(
    mat,
    light_hex: str,
    dark_hex: str,
    noise_scale: float = 3.5,
    noise_detail: float = 8.0,
    bump_strength: float = 0.22,
    bump_scale: float = 55.0,
    rough_min: float = 0.65,
    rough_max: float = 0.90,
    ao_dist: float = 0.30,
    ao_darken: float = 0.45,
    stretch_z: float = 1.0,
    bottom_damp_z: float = 0.0,
    bottom_damp_min: float = 0.62,
    ramp_lo: float = 0.34,
    ramp_hi: float = 0.68,
    metallic: float = 0.0,
):
    """Rebuild material into multi-scale weathered Cycles shader with dirt stains, vertical streaks & bump."""
    if mat is None:
        return
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic

    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, stretch_z)
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])

    # Macro stain noise (`world-scaled for crisp blotches on cans, AC, walls & props`)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = noise_scale
    n_macro.inputs["Detail"].default_value = noise_detail
    n_macro.inputs["Roughness"].default_value = 0.65
    n_macro.inputs["Distortion"].default_value = 0.45
    nt.links.new(mp.outputs["Vector"], n_macro.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = ramp_lo
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = ramp_hi
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_macro.outputs["Fac"], ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = l01_model.hex_to_linear(dark_hex)
    mix_col.inputs["B"].default_value = l01_model.hex_to_linear(light_hex)
    nt.links.new(ramp.outputs["Color"], mix_col.inputs["Factor"])

    col_out = mix_col.outputs["Result"]

    # Optional ground-splash damp darkening along wall/prop bottoms
    if bottom_damp_z > 0.0:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])
        z_map = nt.nodes.new("ShaderNodeMapRange")
        z_map.inputs["From Min"].default_value = 0.05
        z_map.inputs["From Max"].default_value = bottom_damp_z
        z_map.inputs["To Min"].default_value = bottom_damp_min
        z_map.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], z_map.inputs["Value"])

        mult_damp = nt.nodes.new("ShaderNodeVectorMath")
        mult_damp.operation = "SCALE"
        nt.links.new(col_out, mult_damp.inputs[0])
        nt.links.new(z_map.outputs["Result"], mult_damp.inputs["Scale"])
        col_out = mult_damp.outputs["Vector"]

    # Crevice AO
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist

    ao_tint = nt.nodes.new("ShaderNodeVectorMath")
    ao_tint.operation = "SCALE"
    ao_tint.inputs["Scale"].default_value = ao_darken
    nt.links.new(col_out, ao_tint.inputs[0])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
    nt.links.new(ao_tint.outputs["Vector"], mix_ao.inputs["A"])
    nt.links.new(col_out, mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness variation from macro stain
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = rough_max
    r_map.inputs["To Max"].default_value = rough_min
    nt.links.new(ramp.outputs["Color"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Fine grain procedural bump
    if bump_strength > 0.0:
        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.inputs["Scale"].default_value = bump_scale
        n_fine.inputs["Detail"].default_value = 10.0
        n_fine.inputs["Roughness"].default_value = 0.68
        nt.links.new(mp.outputs["Vector"], n_fine.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _build_asphalt_cracks_and_grit_shader(mat):
    """Dedicated procedural asphalt shader matching t_08_8.jpg: branching Voronoi cracks + aggregate grit + oil/curb grime."""
    if mat is None:
        return
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tex = nt.nodes.new("ShaderNodeTexCoord")

    # Break continuous Voronoi honeycomb into sparse jagged organic cracks (`only ~40% of areas crack!`)
    n_break = nt.nodes.new("ShaderNodeTexNoise")
    n_break.inputs["Scale"].default_value = 0.85
    n_break.inputs["Detail"].default_value = 4.0
    nt.links.new(tex.outputs["Object"], n_break.inputs["Vector"])

    break_ramp = nt.nodes.new("ShaderNodeValToRGB")
    break_ramp.color_ramp.elements[0].position = 0.42
    break_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    break_ramp.color_ramp.elements[1].position = 0.62
    break_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_break.outputs["Fac"], break_ramp.inputs["Fac"])

    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 4.2
    n_warp.inputs["Detail"].default_value = 7.0
    nt.links.new(tex.outputs["Object"], n_warp.inputs["Vector"])

    mix_vec = nt.nodes.new("ShaderNodeMix")
    mix_vec.data_type = "VECTOR"
    mix_vec.inputs["Factor"].default_value = 0.34
    nt.links.new(tex.outputs["Object"], mix_vec.inputs["A"])
    nt.links.new(n_warp.outputs["Color"], mix_vec.inputs["B"])

    v_crack = nt.nodes.new("ShaderNodeTexVoronoi")
    v_crack.feature = "DISTANCE_TO_EDGE"
    v_crack.inputs["Scale"].default_value = 1.95
    nt.links.new(mix_vec.outputs["Result"], v_crack.inputs["Vector"])

    # Secondary smaller branching cracks
    v_crack2 = nt.nodes.new("ShaderNodeTexVoronoi")
    v_crack2.feature = "DISTANCE_TO_EDGE"
    v_crack2.inputs["Scale"].default_value = 4.5
    nt.links.new(mix_vec.outputs["Result"], v_crack2.inputs["Vector"])

    cr_ramp1 = nt.nodes.new("ShaderNodeValToRGB")
    cr_ramp1.color_ramp.elements[0].position = 0.000
    cr_ramp1.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_ramp1.color_ramp.elements[1].position = 0.015
    cr_ramp1.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(v_crack.outputs["Distance"], cr_ramp1.inputs["Fac"])

    cr_ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    cr_ramp2.color_ramp.elements[0].position = 0.000
    cr_ramp2.color_ramp.elements[0].color = (0.38, 0.38, 0.38, 1.0)
    cr_ramp2.color_ramp.elements[1].position = 0.011
    cr_ramp2.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(v_crack2.outputs["Distance"], cr_ramp2.inputs["Fac"])

    crack_raw = nt.nodes.new("ShaderNodeMath")
    crack_raw.operation = "MULTIPLY"
    nt.links.new(cr_ramp1.outputs["Color"], crack_raw.inputs[0])
    nt.links.new(cr_ramp2.outputs["Color"], crack_raw.inputs[1])

    # Apply sparse crack patch breakup (`1.0 = no crack, raw = crack`)
    crack_mask = nt.nodes.new("ShaderNodeMix")
    crack_mask.data_type = "FLOAT"
    crack_mask.inputs["A"].default_value = 1.0
    nt.links.new(break_ramp.outputs["Color"], crack_mask.inputs["Factor"])
    nt.links.new(crack_raw.outputs["Value"], crack_mask.inputs["B"])

    # 2. Broad mottled grime / oil patches + aggregate pebble grit
    n_oil = nt.nodes.new("ShaderNodeTexNoise")
    n_oil.inputs["Scale"].default_value = 1.5
    n_oil.inputs["Detail"].default_value = 6.0
    n_oil.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex.outputs["Object"], n_oil.inputs["Vector"])

    n_grit = nt.nodes.new("ShaderNodeTexNoise")
    n_grit.inputs["Scale"].default_value = 95.0
    n_grit.inputs["Detail"].default_value = 15.0
    n_grit.inputs["Roughness"].default_value = 0.82
    nt.links.new(tex.outputs["Object"], n_grit.inputs["Vector"])

    v_pebble = nt.nodes.new("ShaderNodeTexVoronoi")
    v_pebble.inputs["Scale"].default_value = 135.0
    nt.links.new(tex.outputs["Object"], v_pebble.inputs["Vector"])

    oil_ramp = nt.nodes.new("ShaderNodeValToRGB")
    oil_ramp.color_ramp.elements[0].position = 0.36
    oil_ramp.color_ramp.elements[0].color = l01_model.hex_to_linear("#212327")
    oil_ramp.color_ramp.elements[1].position = 0.68
    oil_ramp.color_ramp.elements[1].color = l01_model.hex_to_linear("#484C53")
    nt.links.new(n_oil.outputs["Fac"], oil_ramp.inputs["Fac"])

    # Mix stony aggregate pebble speckle into Base Color (`fixes smooth flat midtones!`)
    speck_ramp = nt.nodes.new("ShaderNodeValToRGB")
    speck_ramp.color_ramp.elements[0].position = 0.38
    speck_ramp.color_ramp.elements[0].color = (0.68, 0.68, 0.68, 1.0)
    speck_ramp.color_ramp.elements[1].position = 0.66
    speck_ramp.color_ramp.elements[1].color = (1.16, 1.16, 1.16, 1.0)
    nt.links.new(n_grit.outputs["Fac"], speck_ramp.inputs["Fac"])

    grit_tint = nt.nodes.new("ShaderNodeVectorMath")
    grit_tint.operation = "MULTIPLY"
    nt.links.new(oil_ramp.outputs["Color"], grit_tint.inputs[0])
    nt.links.new(speck_ramp.outputs["Color"], grit_tint.inputs[1])

    # Curbside dirt darkening near left/right walls (|X| > 1.35)
    sep_x = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep_x.inputs["Vector"])
    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    nt.links.new(sep_x.outputs["X"], abs_x.inputs[0])
    curb_map = nt.nodes.new("ShaderNodeMapRange")
    curb_map.inputs["From Min"].default_value = 1.20
    curb_map.inputs["From Max"].default_value = 1.92
    curb_map.inputs["To Min"].default_value = 1.0
    curb_map.inputs["To Max"].default_value = 0.62
    nt.links.new(abs_x.outputs["Value"], curb_map.inputs["Value"])

    dirt_scale = nt.nodes.new("ShaderNodeVectorMath")
    dirt_scale.operation = "SCALE"
    nt.links.new(grit_tint.outputs["Vector"], dirt_scale.inputs[0])
    nt.links.new(curb_map.outputs["Result"], dirt_scale.inputs["Scale"])

    # Darken cracks into base asphalt color
    crack_mix = nt.nodes.new("ShaderNodeMix")
    crack_mix.data_type = "RGBA"
    crack_mix.inputs["A"].default_value = l01_model.hex_to_linear("#16181B")
    nt.links.new(crack_mask.outputs["Result"], crack_mix.inputs["Factor"])
    nt.links.new(dirt_scale.outputs["Vector"], crack_mix.inputs["B"])

    # Crevice AO
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.40
    ao_dark = nt.nodes.new("ShaderNodeVectorMath")
    ao_dark.operation = "SCALE"
    ao_dark.inputs["Scale"].default_value = 0.42
    nt.links.new(crack_mix.outputs["Result"], ao_dark.inputs[0])
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
    nt.links.new(ao_dark.outputs["Vector"], mix_ao.inputs["A"])
    nt.links.new(crack_mix.outputs["Result"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Dry weathered tarmac roughness (`0.60..0.92`, wet gloss arrives in Stage 4!)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.25
    r_map.inputs["From Max"].default_value = 0.78
    r_map.inputs["To Min"].default_value = 0.88
    r_map.inputs["To Max"].default_value = 0.62
    nt.links.new(n_oil.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Combined bump: crisp coarse aggregate grit + incised cracks
    comb_g = nt.nodes.new("ShaderNodeMath")
    comb_g.operation = "MULTIPLY_ADD"
    comb_g.inputs[1].default_value = 0.55
    nt.links.new(n_grit.outputs["Fac"], comb_g.inputs[0])
    nt.links.new(v_pebble.outputs["Distance"], comb_g.inputs[2])

    comb_h = nt.nodes.new("ShaderNodeMath")
    comb_h.operation = "MULTIPLY_ADD"
    comb_h.inputs[1].default_value = 0.50
    nt.links.new(comb_g.outputs["Value"], comb_h.inputs[0])
    nt.links.new(crack_mask.outputs["Result"], comb_h.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.88
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(comb_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def setup(time_sec: float = 8.8):
    # 1. Asphalt cracks, macadam grit & oil/curb dirt stains (100% native Blender)
    _build_asphalt_cracks_and_grit_shader(bpy.data.materials.get("M02_FlatAsphalt"))

    # 3. Side brick walls: lift lower-left shadow slightly while keeping soot & damp patina (`Z < 1.1m`)
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_BrickTerracottaA"),
        light_hex="#8C4636", dark_hex="#4A2118",
        noise_scale=2.2, bump_strength=0.22, bump_scale=68.0,
        rough_min=0.72, rough_max=0.90, ao_dist=0.18, ao_darken=0.60, bottom_damp_z=1.10, bottom_damp_min=0.68,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_BrickTerracottaB"),
        light_hex="#7A3B2D", dark_hex="#3F1C14",
        noise_scale=2.5, bump_strength=0.22, bump_scale=72.0,
        rough_min=0.74, rough_max=0.92, ao_dist=0.18, ao_darken=0.60, bottom_damp_z=1.10, bottom_damp_min=0.68,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_BrickMortar"),
        light_hex="#4C403C", dark_hex="#2D2522",
        noise_scale=4.0, bump_strength=0.26, bump_scale=95.0,
        rough_min=0.86, rough_max=0.96, ao_dist=0.16, ao_darken=0.58, bottom_damp_z=1.00, bottom_damp_min=0.70,
    )

    # 4. Opposite Cross-Street Apartment (`weathered brick + dark mortar + vertical sill soot + warm curtain variation`)
    rear = bpy.data.objects.get("M01_RearApartment")
    if rear and rear.data:
        m_rear_mortar = l02_color._make_flat_ao_mat("M03_RearMortarGrime", "#574844")
        m_rear_brick_a = l02_color._make_flat_ao_mat("M03_RearBrickWeatherA", "#9E5C4E")
        m_rear_brick_b = l02_color._make_flat_ao_mat("M03_RearBrickWeatherB", "#864A3E")
        _wrap_grunge_ao_mat(
            m_rear_mortar, light_hex="#948782", dark_hex="#6D625D",
            noise_scale=2.6, bump_strength=0.20, bump_scale=75.0,
            rough_min=0.84, rough_max=0.94, ao_dist=0.18, ao_darken=0.68,
        )
        _wrap_grunge_ao_mat(
            m_rear_brick_a, light_hex="#BC8A7E", dark_hex="#8E645A",
            noise_scale=2.2, bump_strength=0.18, bump_scale=52.0,
            rough_min=0.74, rough_max=0.90, ao_dist=0.18, ao_darken=0.70, stretch_z=0.38, ramp_lo=0.38, ramp_hi=0.62,
        )
        _wrap_grunge_ao_mat(
            m_rear_brick_b, light_hex="#AC7B70", dark_hex="#805850",
            noise_scale=2.4, bump_strength=0.18, bump_scale=56.0,
            rough_min=0.76, rough_max=0.92, ao_dist=0.18, ao_darken=0.70, stretch_z=0.38, ramp_lo=0.38, ramp_hi=0.62,
        )
        rear.data.materials[0] = m_rear_mortar
        rear.data.materials[4] = m_rear_brick_a
        rear.data.materials[5] = m_rear_brick_b

    # Break up flat orange interior window glow (`warm golden room center vs shadowed curtain folds`)
    m_lit = bpy.data.materials.get("M02_RearWindowAmberLit")
    if m_lit and m_lit.use_nodes:
        nt_l = m_lit.node_tree
        nt_l.nodes.clear()
        o_l = nt_l.nodes.new("ShaderNodeOutputMaterial")
        b_l = nt_l.nodes.new("ShaderNodeBsdfPrincipled")
        b_l.inputs["Base Color"].default_value = l01_model.hex_to_linear("#6E4624")
        b_l.inputs["Roughness"].default_value = 0.25
        tc = nt_l.nodes.new("ShaderNodeTexCoord")
        n_c = nt_l.nodes.new("ShaderNodeTexNoise")
        n_c.inputs["Scale"].default_value = 1.65
        n_c.inputs["Detail"].default_value = 4.0
        n_c.inputs["Distortion"].default_value = 0.55
        nt_l.links.new(tc.outputs["Object"], n_c.inputs["Vector"])
        r_c = nt_l.nodes.new("ShaderNodeValToRGB")
        r_c.color_ramp.elements[0].position = 0.36
        r_c.color_ramp.elements[0].color = l01_model.hex_to_linear("#5B381B")
        r_c.color_ramp.elements[1].position = 0.68
        r_c.color_ramp.elements[1].color = l01_model.hex_to_linear("#EEB96E")
        nt_l.links.new(n_c.outputs["Fac"], r_c.inputs["Fac"])
        nt_l.links.new(r_c.outputs["Color"], b_l.inputs["Emission Color"])
        b_l.inputs["Emission Strength"].default_value = 0.85
        nt_l.links.new(b_l.outputs["BSDF"], o_l.inputs["Surface"])

    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_RearCreamTrim"),
        light_hex="#CCC8C2", dark_hex="#9B9791",
        noise_scale=2.8, bump_strength=0.16, bump_scale=44.0,
        rough_min=0.68, rough_max=0.88, ao_dist=0.26, ao_darken=0.68, stretch_z=0.35, ramp_lo=0.38, ramp_hi=0.62,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_StoneTrim"),
        light_hex="#A4A29C", dark_hex="#5E5D58",
        noise_scale=3.0, bump_strength=0.18, bump_scale=48.0,
        rough_min=0.66, rough_max=0.88, ao_dist=0.30, ao_darken=0.52, stretch_z=0.38, ramp_lo=0.38, ramp_hi=0.62,
    )

    # 5. Trash Cans, Utility Cabinet, Pipes & AC Unit (`HIGH-CONTRAST blotchy soot & vertical grime streaks!`)
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_TrashCanSilver"),
        light_hex="#C0C6CC", dark_hex="#23262A",
        noise_scale=2.4, bump_strength=0.18, bump_scale=44.0,
        rough_min=0.38, rough_max=0.84, ao_dist=0.34, ao_darken=0.42, stretch_z=0.24, ramp_lo=0.41, ramp_hi=0.59, metallic=0.26,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_TrashCanRim"),
        light_hex="#C6CCD2", dark_hex="#2A2D32",
        noise_scale=2.6, bump_strength=0.16, bump_scale=46.0,
        rough_min=0.36, rough_max=0.80, ao_dist=0.28, ao_darken=0.45, stretch_z=0.28, ramp_lo=0.41, ramp_hi=0.59, metallic=0.30,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_UtilityLightGrey"),
        light_hex="#B4B8BE", dark_hex="#43474D",
        noise_scale=2.8, bump_strength=0.16, bump_scale=42.0,
        rough_min=0.50, rough_max=0.86, ao_dist=0.32, ao_darken=0.45, stretch_z=0.24, ramp_lo=0.40, ramp_hi=0.60,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_PipeGrey"),
        light_hex="#5E636A", dark_hex="#292C30",
        noise_scale=3.0, bump_strength=0.16, bump_scale=44.0,
        rough_min=0.50, rough_max=0.82, ao_dist=0.30, ao_darken=0.42, stretch_z=0.22, ramp_lo=0.40, ramp_hi=0.60,
    )
    # Drain grate & iron hardware rust/soot stains
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_IronDark"),
        light_hex="#4E2D1A", dark_hex="#181A1D",
        noise_scale=7.5, bump_strength=0.24, bump_scale=68.0,
        rough_min=0.52, rough_max=0.88, ao_dist=0.26, ao_darken=0.42, ramp_lo=0.44, ramp_hi=0.64, metallic=0.35,
    )
    # Weather emerald glass bottle & scattered autumn leaves (`remove Stage 2 plastic sheen!`)
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_BottleEmerald"),
        light_hex="#2A582D", dark_hex="#42443C",
        noise_scale=9.0, bump_strength=0.06, bump_scale=45.0,
        rough_min=0.22, rough_max=0.64, ao_dist=0.18, ao_darken=0.50, ramp_lo=0.42, ramp_hi=0.62,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_LeafOrange"),
        light_hex="#6D411F", dark_hex="#3A2210",
        noise_scale=14.0, bump_strength=0.18, bump_scale=75.0,
        rough_min=0.68, rough_max=0.90, ao_dist=0.14, ao_darken=0.50, ramp_lo=0.38, ramp_hi=0.64,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_LeafRusset"),
        light_hex="#563218", dark_hex="#2E1B0C",
        noise_scale=14.0, bump_strength=0.18, bump_scale=75.0,
        rough_min=0.70, rough_max=0.92, ao_dist=0.14, ao_darken=0.50, ramp_lo=0.38, ramp_hi=0.64,
    )

    # 6. Door, Pallet Wood Grain, Cardboard & Crinkled Trash Bags
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_DoorForestGreen"),
        light_hex="#234233", dark_hex="#14261D",
        noise_scale=2.8, bump_strength=0.14, bump_scale=38.0,
        rough_min=0.54, rough_max=0.82, ao_dist=0.32, ao_darken=0.45, stretch_z=0.40, bottom_damp_z=0.85,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_PalletPineWood"),
        light_hex="#92754F", dark_hex="#4D3C27",
        noise_scale=5.2, bump_strength=0.24, bump_scale=42.0,
        rough_min=0.70, rough_max=0.92, ao_dist=0.32, ao_darken=0.44, stretch_z=0.18, bottom_damp_z=0.45,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_CardboardKraft"),
        light_hex="#825E3B", dark_hex="#4B3520",
        noise_scale=4.5, bump_strength=0.18, bump_scale=64.0,
        rough_min=0.76, rough_max=0.92, ao_dist=0.30, ao_darken=0.46, bottom_damp_z=0.25,
    )
    _wrap_grunge_ao_mat(
        bpy.data.materials.get("M02_TrashBagBlack"),
        light_hex="#1B1D22", dark_hex="#0C0D10",
        noise_scale=6.5, bump_strength=0.10, bump_scale=48.0,
        rough_min=0.36, rough_max=0.62, ao_dist=0.35, ao_darken=0.38,
    )


    # 7. Native Blender curb paper/cardboard/grit debris (`zero Sculta`)
    m_curb_paper = l02_color._make_flat_ao_mat("M03_CurbLitterPaper", "#9A978E")
    _wrap_grunge_ao_mat(
        m_curb_paper,
        light_hex="#9C9990", dark_hex="#56534C",
        noise_scale=10.0, bump_strength=0.14, bump_scale=52.0,
        rough_min=0.76, rough_max=0.92, ao_dist=0.16, ao_darken=0.52,
    )
    m_curb_grit = l02_color._make_flat_ao_mat("M03_CurbGritChip", "#3E4146")
    _wrap_grunge_ao_mat(
        m_curb_grit,
        light_hex="#464A50", dark_hex="#26282C",
        noise_scale=12.0, bump_strength=0.28, bump_scale=70.0,
        rough_min=0.74, rough_max=0.94, ao_dist=0.18, ao_darken=0.48,
    )
    _build_native_curb_litter(
        m_curb_paper,
        bpy.data.materials.get("M02_CardboardKraft"),
        m_curb_grit,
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
    # Crisp moody overcast sky matching t_08_8.jpg (`dirt, cracks & grime contrast cleanly without chalky washout`)
    bg.inputs["Color"].default_value = l01_model.hex_to_linear("#DDE2E8")
    bg.inputs["Strength"].default_value = 1.42
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    cam_col = l01_model.ensure_collection("CAM_Rig")
    for obj in list(cam_col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    sky_sun = bpy.data.lights.new("L03_OvercastSun", type="SUN")
    sky_sun.energy = 1.55
    sky_sun.angle = math.radians(38.0)
    sky_sun.color = (0.97, 0.98, 1.0)
    sky_sun.use_shadow = True
    sun_obj = bpy.data.objects.new("L03_OvercastSun", sky_sun)
    sun_obj.rotation_euler = Vector((0.26, 0.42, -0.87)).normalized().to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(sun_obj)

    # Continuous alley-to-cross-street sky fill (`same unified road lighting as Stage 2, zero band cutoff!`)
    sky_fill = bpy.data.lights.new("L03_SkySlitFill", type="AREA")
    sky_fill.shape = "RECTANGLE"
    sky_fill.size = 3.5
    sky_fill.size_y = 23.5
    sky_fill.energy = 640.0
    sky_fill.color = (0.94, 0.96, 1.0)
    sky_fill.use_shadow = True
    sky_obj = bpy.data.objects.new("L03_SkySlitFill", sky_fill)
    sky_obj.location = Vector((0.0, 11.5, 13.0))
    sky_obj.rotation_euler = (0.0, 0.0, 0.0)
    sky_obj.visible_glossy = False
    cam_col.objects.link(sky_obj)

    front_fill = bpy.data.lights.new("L03_FrontBounce", type="AREA")
    front_fill.shape = "RECTANGLE"
    front_fill.size = 2.8
    front_fill.size_y = 3.4
    front_fill.energy = 148.0
    front_fill.color = (0.93, 0.95, 0.98)
    front_fill.use_shadow = False
    front_obj = bpy.data.objects.new("L03_FrontBounce", front_fill)
    front_obj.location = Vector((0.1, -1.2, 2.0))
    front_obj.rotation_euler = Vector((-0.10, 1.0, -0.18)).normalized().to_track_quat("-Z", "Y").to_euler()
    front_obj.visible_glossy = False
    cam_col.objects.link(front_obj)

    # Dedicated Cross-Street Open-Sky Depth Bounce (`shines ONLY +Y onto distant opposite building so foreground alley stays deep & detached!`)
    rear_bounce = bpy.data.lights.new("L03_CrossStreetFacadeBounce", type="AREA")
    rear_bounce.shape = "RECTANGLE"
    rear_bounce.size = 6.5
    rear_bounce.size_y = 8.5
    rear_bounce.energy = 210.0
    rear_bounce.color = (0.95, 0.96, 1.0)
    rear_bounce.use_shadow = False
    rear_obj = bpy.data.objects.new("L03_CrossStreetFacadeBounce", rear_bounce)
    rear_obj.location = Vector((0.0, 18.8, 7.2))
    rear_obj.rotation_euler = Vector((0.0, 1.0, 0.14)).normalized().to_track_quat("-Z", "Y").to_euler()
    rear_obj.visible_glossy = False
    cam_col.objects.link(rear_obj)
