"""Layer 03 — Photorealistic Base Albedo Blocking, AO Contact Shading & Signage Decals (`03_Color`).

Built with the proven `neon-alley-pro` physically grounded shader architecture:
- Every material uses `hex_to_linear()` true photographic sRGB-to-linear tones
  and `ShaderNodeAmbientOcclusion` cavity darkening (`ao_dist`, `ao_darken`)
- Zero cartoon self-emission on signs (`emit_strength=0.0` so decals receive real soft sky shadows)
- Non-coplanar (`+4..12mm`) road markings, ochre curb tactile strip, and UV-mapped JP signage decals
"""

import os
import bmesh
import bpy
from mathutils import Matrix, Vector

from avenue_math import (
    avenue_arc_state,
    avenue_to_world,
    building_line_left,
    building_line_right,
    road_half_width,
    yaw_from_s,
)
from layers.l01_blockout import ensure_collection
from layers.l02_model import _add_curved_prism, _add_world_box_bm, _finalize_bm_obj


TEX_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")


def hex_to_linear(hex_str: str) -> tuple[float, float, float, float]:
    """Convert #RRGGBB hex string to Blender scene-linear RGBA tuple."""
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def srgb_to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


def _darken(rgba: tuple, factor: float) -> tuple:
    return (rgba[0] * factor, rgba[1] * factor, rgba[2] * factor, 1.0)


def _make_ao_color_mat(
    name: str,
    rgba_or_hex,
    rough: float = 0.80,
    specular: float = 0.30,
    ao_dist: float = 0.90,
    ao_darken: float = 0.62,
    metallic: float = 0.0,
    emit_strength: float = 0.0,
) -> bpy.types.Material:
    """Create realistic PBR-grounded albedo material with Ambient Occlusion contact shading."""
    rgba = hex_to_linear(rgba_or_hex) if isinstance(rgba_or_hex, str) else rgba_or_hex
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = ao_dist

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.94
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = _darken(rgba, ao_darken)
    mix.inputs["B"].default_value = rgba

    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    if emit_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_tex_mat(name: str, tex_filename: str, rough: float = 0.56, val_mult: float = 0.86) -> bpy.types.Material:
    """Photoreal painted sign shader with HSV value balance + Ambient Occlusion contact shading (0 fake glow)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.36

    tex_path = os.path.join(TEX_DIR, tex_filename)
    if os.path.exists(tex_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(tex_path, check_existing=True)
        tex.image = img

        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.90
        hsv.inputs["Value"].default_value = val_mult
        nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 0.65

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.05
        ramp.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1.0)
        ramp.color_ramp.elements[1].position = 0.90
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])

        ao_mul = nt.nodes.new("ShaderNodeMix")
        ao_mul.data_type = "RGBA"
        ao_mul.blend_type = "MULTIPLY"
        ao_mul.inputs["Factor"].default_value = 1.0
        nt.links.new(hsv.outputs["Color"], ao_mul.inputs["A"])
        nt.links.new(ramp.outputs["Color"], ao_mul.inputs["B"])
        nt.links.new(ao_mul.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = hex_to_linear("#883028")

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _set_single_mat(obj_name: str, mat: bpy.types.Material) -> None:
    obj = bpy.data.objects.get(obj_name)
    if obj and obj.type == "MESH":
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def _build_s_lut(cfg) -> list[tuple[float, float, float, float, float]]:
    import math
    lut = []
    for si in range(int(cfg.avenue_length) + 30):
        s = float(si)
        cx, cy, th = avenue_arc_state(s, cfg)
        lut.append((s, cx, cy, math.cos(th), -math.sin(th)))
    return lut


def _world_to_s_lat(p: Vector, lut: list[tuple[float, float, float, float, float]]) -> tuple[float, float]:
    best_s, best_lat, best_d2 = 0.0, 0.0, 1e18
    for s, cx, cy, rnx, rny in lut:
        dx = p.x - cx
        dy = p.y - cy
        d2 = dx * dx + dy * dy
        if d2 < best_d2:
            best_d2 = d2
            best_s = s
            best_lat = dx * rnx + dy * rny
    return best_s, best_lat


def _add_uv_decal_quad(bm, uv_layer, p_bl: Vector, p_br: Vector, p_tr: Vector, p_tl: Vector, thick_vec: Vector):
    v_bl = bm.verts.new(p_bl)
    v_br = bm.verts.new(p_br)
    v_tr = bm.verts.new(p_tr)
    v_tl = bm.verts.new(p_tl)
    b_bl = bm.verts.new(p_bl + thick_vec)
    b_br = bm.verts.new(p_br + thick_vec)
    b_tr = bm.verts.new(p_tr + thick_vec)
    b_tl = bm.verts.new(p_tl + thick_vec)

    f_front = bm.faces.new((v_bl, v_br, v_tr, v_tl))
    for loop, uv in zip(f_front.loops, ((0.01, 0.01), (0.99, 0.01), (0.99, 0.99), (0.01, 0.99))):
        loop[uv_layer].uv = uv

    for sf in (
        bm.faces.new((b_bl, b_tl, b_tr, b_br)),
        bm.faces.new((v_bl, b_bl, b_br, v_br)),
        bm.faces.new((v_tl, v_tr, b_tr, b_tl)),
        bm.faces.new((v_bl, v_tl, b_tl, b_bl)),
        bm.faces.new((v_br, b_br, b_tr, v_tr)),
    ):
        for loop in sf.loops:
            loop[uv_layer].uv = (0.02, 0.02)


def _create_uv_decal_obj(col, name: str, mat: bpy.types.Material, build_fn) -> bpy.types.Object:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    build_fn(bm, uv_layer)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj["layer_role"] = "sign_decal"
    col.objects.link(obj)
    return obj


def build(cfg) -> dict:
    col = ensure_collection("03_Color")
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    bhw_l = building_line_left(cfg)
    bhw_r = building_line_right(cfg)
    rhw = road_half_width(cfg)
    lut = _build_s_lut(cfg)

    # ------------------------------------------------------------------
    # 1. Photographic `hex_to_linear` + Ambient Occlusion Palette (`f_7.5.png`)
    # ------------------------------------------------------------------
    m_road = _make_ao_color_mat("L03_Road_Asphalt", "#26292E", rough=0.82, specular=0.25, ao_dist=0.75, ao_darken=0.58)
    m_curb = _make_ao_color_mat("L03_Curb_Granite", "#2C2E32", rough=0.88, specular=0.14, ao_dist=0.45, ao_darken=0.62)
    m_walk_base = _make_ao_color_mat("L03_Sidewalk_Base", "#464749", rough=0.88, specular=0.16, ao_dist=0.28, ao_darken=0.52)
    m_rail = _make_ao_color_mat("L03_Rail_GalvSteel", "#56595E", rough=0.68, specular=0.22, metallic=0.25, ao_dist=0.50, ao_darken=0.58)
    m_overpass = _make_ao_color_mat("L03_Overpass_Concrete", "#686B71", rough=0.82, specular=0.24, ao_dist=1.10, ao_darken=0.62)
    m_overpass_pier = _make_ao_color_mat("L03_Overpass_Pier", "#3E4147", rough=0.84, specular=0.24, ao_dist=1.00, ao_darken=0.58)

    # Architectural Building Concrete/Metal Albedos
    m_r01_charcoal = _make_ao_color_mat("L03_R01_Charcoal", "#1D2026", rough=0.64, specular=0.40, ao_dist=0.80, ao_darken=0.54)
    m_r02_green = _make_ao_color_mat("L03_R02_ForestGreen", "#283C31", rough=0.78, specular=0.24, ao_dist=1.10, ao_darken=0.58)
    m_r03_cream = _make_ao_color_mat("L03_R03_WarmCream", "#9FA19C", rough=0.82, specular=0.22, ao_dist=1.20, ao_darken=0.58)
    m_r03_wood = _make_ao_color_mat("L03_R03_GroundWood", "#5A4032", rough=0.72, specular=0.28, ao_dist=0.85, ao_darken=0.56)
    m_r04_navy = _make_ao_color_mat("L03_R04_NavySlate", "#4F5B6B", rough=0.76, specular=0.28, ao_dist=1.10, ao_darken=0.60)
    m_r05_terra = _make_ao_color_mat("L03_R05_Terracotta", "#6C372B", rough=0.84, specular=0.20, ao_dist=1.00, ao_darken=0.58)
    m_r_post = _make_ao_color_mat("L03_R_SandTaupe", "#6E6A63", rough=0.82, specular=0.24, ao_dist=1.00, ao_darken=0.60)

    # Left Canyon Airy Warm/Neutral Concrete (matches `f_7.5.png`)
    m_l01_beige = _make_ao_color_mat("L03_L01_WarmBeige", "#999B97", rough=0.82, specular=0.22, ao_dist=1.10, ao_darken=0.60)
    m_l02_grey = _make_ao_color_mat("L03_L02_CoolConcrete", "#8D9094", rough=0.82, specular=0.22, ao_dist=1.10, ao_darken=0.60)
    m_l03_bluegrey = _make_ao_color_mat("L03_L03_SteelBlue", "#6E7580", rough=0.80, specular=0.24, ao_dist=1.10, ao_darken=0.60)
    m_l04_taupe = _make_ao_color_mat("L03_L04_WarmTaupe", "#857F77", rough=0.82, specular=0.22, ao_dist=1.10, ao_darken=0.60)
    m_l05_sage = _make_ao_color_mat("L03_L05_SageSlate", "#6E7572", rough=0.82, specular=0.22, ao_dist=1.00, ao_darken=0.60)
    m_awning_red = _make_ao_color_mat("L03_Awning_Crimson", "#721D1B", rough=0.74, specular=0.26, ao_dist=0.70, ao_darken=0.56)

    m_sky_hero = _make_ao_color_mat("L03_Skyline_DarkSteel", "#282C33", rough=0.68, specular=0.38, ao_dist=1.40, ao_darken=0.58)
    m_sky_warm = _make_ao_color_mat("L03_Skyline_WarmStone", "#6E6A63", rough=0.82, specular=0.22, ao_dist=1.40, ao_darken=0.62)
    m_sky_cool = _make_ao_color_mat("L03_Skyline_CoolSlate", "#585E68", rough=0.82, specular=0.22, ao_dist=1.40, ao_darken=0.62)

    # Glass (catches natural sky dome reflection), Soft-Grout Pavers, Trims & Street Paint
    m_glass_dark = _make_ao_color_mat("L03_Glass_DarkTint", "#2B343B", rough=0.14, specular=0.62, ao_dist=0.60, ao_darken=0.65)
    m_glass_gf = _make_ao_color_mat("L03_Glass_Storefront", "#7E776B", rough=0.14, specular=0.65, ao_dist=0.65, ao_darken=0.62)
    m_shutter_gf = _make_ao_color_mat("L03_Shutter_Metal", "#5C5F65", rough=0.46, specular=0.45, metallic=0.28, ao_dist=0.65, ao_darken=0.58)
    m_shop_r02 = _make_ao_color_mat("L03_Shop_R02_Facade", "#7A7D82", rough=0.45, specular=0.42, metallic=0.12, ao_dist=0.55, ao_darken=0.52)
    m_shop_active = _make_ao_color_mat("L03_Shop_ActiveCafe", "#463B34", rough=0.14, specular=0.65, ao_dist=0.55, ao_darken=0.55)
    m_vending_front = _make_ao_color_mat("L03_Vending_Showcase", "#94B8D4", rough=0.08, specular=0.78, ao_dist=0.40, ao_darken=0.60, emit_strength=0.40)
    m_vending_blue = _make_ao_color_mat("L03_Vending_Blue", "#285A98", rough=0.38, specular=0.45, metallic=0.15, ao_dist=0.45, ao_darken=0.55)
    m_vending_white = _make_ao_color_mat("L03_Vending_White", "#CFD4DA", rough=0.40, specular=0.42, metallic=0.10, ao_dist=0.45, ao_darken=0.55)
    m_grass = _make_ao_color_mat("L03_Curb_GrassGreen", "#435C2B", rough=0.86, specular=0.18, ao_dist=0.25, ao_darken=0.58)
    m_neon_pink = _make_ao_color_mat("L03_Accent_Magenta", "#CF2D7E", rough=0.36, specular=0.45, ao_dist=0.40, ao_darken=0.74, emit_strength=0.06)
    m_neon_green = _make_ao_color_mat("L03_Accent_LimeGreen", "#7AC42C", rough=0.36, specular=0.45, ao_dist=0.40, ao_darken=0.74, emit_strength=0.06)

    paver_mats = [
        _make_ao_color_mat("L03_Paver_Slate", "#48494B", rough=0.86, specular=0.18, ao_dist=0.18, ao_darken=0.52),
        _make_ao_color_mat("L03_Paver_WarmAsh", "#4D4C4A", rough=0.86, specular=0.18, ao_dist=0.18, ao_darken=0.52),
        _make_ao_color_mat("L03_Paver_Charcoal", "#424345", rough=0.88, specular=0.16, ao_dist=0.18, ao_darken=0.52),
        _make_ao_color_mat("L03_Paver_LightStone", "#52514E", rough=0.84, specular=0.18, ao_dist=0.18, ao_darken=0.52),
    ]
    crate_mats = [
        _make_ao_color_mat("L03_Crate_MutedRed", "#964236", rough=0.72, specular=0.26, ao_dist=0.35, ao_darken=0.58),
        _make_ao_color_mat("L03_Crate_MutedCream", "#9B8E74", rough=0.74, specular=0.24, ao_dist=0.35, ao_darken=0.58),
        _make_ao_color_mat("L03_Crate_MutedBlue", "#425E7C", rough=0.72, specular=0.26, ao_dist=0.35, ao_darken=0.58),
        _make_ao_color_mat("L03_Crate_MutedOlive", "#5E6D46", rough=0.74, specular=0.24, ao_dist=0.35, ao_darken=0.58),
    ]

    m_paint_yellow = _make_ao_color_mat("L03_RoadPaint_Yellow", "#8E6320", rough=0.78, specular=0.22, ao_dist=0.40, ao_darken=0.65)
    m_paint_white = _make_ao_color_mat("L03_RoadPaint_White", "#7E8186", rough=0.80, specular=0.20, ao_dist=0.40, ao_darken=0.65)
    m_tactile_gold = _make_ao_color_mat("L03_Tactile_Ochre", "#724D30", rough=0.90, specular=0.12, ao_dist=0.30, ao_darken=0.54)
    m_cone_orange = _make_ao_color_mat("L03_Cone_Orange", "#B8471E", rough=0.52, specular=0.38, ao_dist=0.45, ao_darken=0.54)

    m_pole_silver = _make_ao_color_mat("L03_Pole_Silver", "#9EA2A8", rough=0.42, specular=0.45, metallic=0.14, ao_dist=0.60, ao_darken=0.55)
    m_subpole_chrome = _make_ao_color_mat("L03_SubPole_Chrome", "#C8CCD2", rough=0.28, specular=0.65, metallic=0.45, ao_dist=0.40, ao_darken=0.50)
    m_lamp_lens = _make_ao_color_mat("L03_Lamp_Diffuser", "#E4E8EE", rough=0.20, specular=0.65, ao_dist=0.20, ao_darken=0.50, emit_strength=0.12)
    m_iron_dark = _make_ao_color_mat("L03_Iron_Cast", "#1E2023", rough=0.76, specular=0.28, metallic=0.12, ao_dist=0.45, ao_darken=0.52)
    m_sig_red = _make_ao_color_mat("L03_Signal_Red", "#B8261E", rough=0.28, specular=0.45, ao_dist=0.20, ao_darken=0.60, emit_strength=0.18)
    m_sig_green = _make_ao_color_mat("L03_Signal_Green", "#1E9C55", rough=0.28, specular=0.45, ao_dist=0.20, ao_darken=0.60, emit_strength=0.18)

    m_sign_red = _make_ao_color_mat("L03_Sign_Red", "#961E1A", rough=0.56, specular=0.34, ao_dist=0.55, ao_darken=0.58)
    m_sign_yellow = _make_ao_color_mat("L03_Sign_Yellow", "#B58D2E", rough=0.58, specular=0.32, ao_dist=0.55, ao_darken=0.58)
    m_sign_blue = _make_ao_color_mat("L03_Sign_Blue", "#22468A", rough=0.56, specular=0.34, ao_dist=0.55, ao_darken=0.58)
    m_sign_purple = _make_ao_color_mat("L03_Sign_Purple", "#5E2672", rough=0.58, specular=0.32, ao_dist=0.55, ao_darken=0.58)
    m_sign_white = _make_ao_color_mat("L03_Sign_White", "#AEB2B8", rough=0.60, specular=0.30, ao_dist=0.65, ao_darken=0.62)

    # ------------------------------------------------------------------
    # 2. Colorize Existing `01_Blockout` Massing Objects
    # ------------------------------------------------------------------
    _set_single_mat("L01_Road_Surface", m_road)
    _set_single_mat("L01_FarHorizonGround", m_road)
    _set_single_mat("L01_Curb_Left", m_curb)
    _set_single_mat("L01_Curb_Right", m_curb)
    _set_single_mat("L01_Sidewalk_Left", m_walk_base)
    _set_single_mat("L01_Sidewalk_Right", m_walk_base)
    _set_single_mat("L01_Center_Median", m_curb)
    _set_single_mat("L01_Refuge_Median", m_curb)
    _set_single_mat("L01_Guardrail_Left", m_rail)
    _set_single_mat("L01_Guardrail_Right", m_rail)
    _set_single_mat("L01_Median_Guardrail", m_rail)
    _set_single_mat("L01_Median_Bollard", m_sign_yellow)
    _set_single_mat("L01_Overpass_Deck", m_overpass)
    _set_single_mat("L01_Overpass_Pier_M", m_overpass_pier)
    _set_single_mat("L01_Overpass_Pier_R", m_overpass_pier)

    left_mats = [m_l01_beige, m_l02_grey, m_l03_bluegrey, m_l04_taupe, m_l05_sage, m_l02_grey, m_l04_taupe]
    for idx in range(1, len(cfg.left_lots) + 1):
        lm = left_mats[(idx - 1) % len(left_mats)]
        _set_single_mat(f"L01_L{idx:02d}_Main", lm)
        _set_single_mat(f"L01_L{idx:02d}_Crown", lm)

    right_mats = [m_r01_charcoal, m_r02_green, m_r03_cream, m_r04_navy, m_r05_terra, m_r_post, m_r03_cream, m_r04_navy, m_r_post]
    for idx in range(1, len(cfg.right_lots) + 1):
        rm = right_mats[(idx - 1) % len(right_mats)]
        _set_single_mat(f"L01_R{idx:02d}_Main", rm)
        _set_single_mat(f"L01_R{idx:02d}_Crown", rm)

    for idx, (_, _, _, _, _, _, rtag) in enumerate(cfg.skyline_towers, start=1):
        sm = m_sky_hero if idx == 1 else (m_sky_warm if idx % 2 == 0 else m_sky_cool)
        _set_single_mat(f"L01_Skyline_{idx:02d}_{rtag}", sm)

    # ------------------------------------------------------------------
    # 3. Assign Multi-Slot Realistic Colors Across `02_Model` Meshes
    # ------------------------------------------------------------------
    ob_glass = bpy.data.objects.get("L02_Facade_WindowGlass")
    if ob_glass:
        ob_glass.data.materials.clear()
        for m in (m_glass_dark, m_glass_gf, m_sig_green, m_sig_red, m_shutter_gf, m_shop_r02, m_shop_active, m_vending_front):
            ob_glass.data.materials.append(m)
        for poly in ob_glass.data.polygons:
            c = poly.center
            if 5.0 < c.z < 7.0:
                s, lat = _world_to_s_lat(c, lut)
                if -5.5 < lat < 6.5 and 48.0 < s < 86.0:
                    poly.material_index = 2 if s > 55.0 else 3
                else:
                    poly.material_index = 0
            elif c.z < 4.0:
                s, lat = _world_to_s_lat(c, lut)
                if c.z < 2.2 and (
                    (lat > 0.0 and lat < bhw_r + 0.55 and (54.0 <= s <= 55.6 or 65.7 <= s <= 67.3))
                    or (lat < 0.0 and abs(lat) < bhw_l - 0.45 and 42.7 <= s <= 44.3)
                ):
                    poly.material_index = 7
                elif lat > 0.0 and s < 39.6:
                    poly.material_index = 1
                elif lat > 0.0 and 39.6 <= s < 42.3:
                    poly.material_index = 5
                elif lat > 0.0 and 42.3 <= s < 47.4:
                    poly.material_index = 0
                elif s < 86.0 and ((lat > 0.0 and int(s / 4.2) % 2 == 0) or (lat < 0.0 and int(s / 5.0) % 2 == 0)):
                    poly.material_index = 6
                else:
                    poly.material_index = 4
            else:
                poly.material_index = 0

    ob_trim = bpy.data.objects.get("L02_Facade_ConcreteTrim")
    if ob_trim:
        trim_palette = [
            m_l01_beige, m_l02_grey, m_l03_bluegrey, m_l04_taupe, m_l05_sage,
            m_r01_charcoal, m_r02_green, m_r03_cream, m_r03_wood, m_r04_navy,
            m_r05_terra, m_r_post, m_awning_red, m_sky_hero, m_overpass, m_iron_dark,
            m_vending_blue, m_vending_white, m_pole_silver
        ]
        ob_trim.data.materials.clear()
        for m in trim_palette:
            ob_trim.data.materials.append(m)
        for poly in ob_trim.data.polygons:
            c = poly.center
            if c.z < 0.05:
                poly.material_index = 15
                continue
            s, lat = _world_to_s_lat(c, lut)
            if c.z < 2.2 and ((54.1 <= s <= 55.5 and lat > 0.0) or (42.8 <= s <= 44.2 and lat < 0.0)):
                poly.material_index = 16
                continue
            if c.z < 2.2 and 65.8 <= s <= 67.2 and lat > 0.0:
                poly.material_index = 17
                continue
            if 2.3 <= c.z <= 5.3 and (
                (lat > 0.0 and ((42.6 <= s <= 43.8 and c.z > 4.4) or (c.z < 3.2 and (48.4 <= s <= 49.6 or 55.9 <= s <= 57.1))))
                or (lat < 0.0 and c.z < 3.2 and (34.6 <= s <= 35.8 or 50.4 <= s <= 51.6 or 62.4 <= s <= 63.6))
            ):
                poly.material_index = 18
                continue
            if 107.0 <= s <= 114.0 and -(bhw_l + 0.5) < lat < (bhw_r + 0.5):
                poly.material_index = 14
            elif s >= 165.0:
                poly.material_index = 13
            elif lat < 0.0:
                if 3.65 <= c.z <= 4.30 and s < 84.0:
                    poly.material_index = 12
                elif s < 47.5:
                    poly.material_index = 0
                elif s < 58.0:
                    poly.material_index = 1
                elif s < 70.5:
                    poly.material_index = 2
                elif s < 84.0:
                    poly.material_index = 3
                else:
                    poly.material_index = 4
            else:
                if s < 39.6:
                    poly.material_index = 5
                elif s < 47.4:
                    poly.material_index = 6
                elif s < 59.0 and lat < bhw_r + 1.4:
                    poly.material_index = 8 if c.z < 4.3 else 7
                elif s < 70.3:
                    poly.material_index = 9
                elif s < 83.0:
                    poly.material_index = 10
                else:
                    poly.material_index = 11

    ob_rail = bpy.data.objects.get("L02_Metal_Rails_Curtain")
    if ob_rail:
        rail_palette = [m_rail, m_grass, m_neon_green, crate_mats[0], crate_mats[1], crate_mats[2], crate_mats[3], m_neon_pink, m_iron_dark]
        ob_rail.data.materials.clear()
        for m in rail_palette:
            ob_rail.data.materials.append(m)
        for poly in ob_rail.data.polygons:
            c = poly.center
            if c.z > 7.6:
                s, lat = _world_to_s_lat(c, lut)
                if abs(lat) < bhw_r - 0.15:
                    poly.material_index = 8
                    continue
            if 0.14 < c.z < 0.34 and abs(c.x) < 13.0 and abs(c.y) < 42.0:
                s, lat = _world_to_s_lat(c, lut)
                if abs(abs(lat) - (rhw + 0.165)) < 0.07:
                    poly.material_index = 1
                    continue
            if c.z < 1.50 and c.x > 5.0 and 29.0 < c.y < 39.0:
                ci = int(abs(c.y * 3.0)) % 4
                poly.material_index = 3 + ci
            elif c.z > 26.0 and c.x > 8.0 and 38.0 < c.y < 40.0:
                poly.material_index = 7
            elif c.z > 5.65 and c.x > 8.0 and 38.0 < c.y < 40.0:
                poly.material_index = 2
            else:
                poly.material_index = 0

    ob_paver = bpy.data.objects.get("L02_Sidewalk_Pavers")
    if ob_paver:
        ob_paver.data.materials.clear()
        for m in paver_mats:
            ob_paver.data.materials.append(m)
        for poly in ob_paver.data.polygons:
            c = poly.center
            h = (int(round(c.x * 9.3)) * 73856093) ^ (int(round(c.y * 9.3)) * 19349663)
            poly.material_index = abs(h) % len(paver_mats)

    ob_pole = bpy.data.objects.get("L02_Cantilever_StreetPoles")
    if ob_pole:
        ob_pole.data.materials.clear()
        for m in (m_pole_silver, m_iron_dark, m_lamp_lens, m_subpole_chrome):
            ob_pole.data.materials.append(m)
        for poly in ob_pole.data.polygons:
            c = poly.center
            if c.z > 5.4 and poly.normal.z < -0.75:
                poly.material_index = 2
            elif c.z < 3.45:
                s, lat = _world_to_s_lat(c, lut)
                if 51.0 <= s <= 53.0 and -8.15 < lat < -7.70:
                    poly.material_index = 3
                elif c.z < 0.05 or (c.z < 1.1 and c.x > 0.0 and abs(c.y) > 46.0):
                    poly.material_index = 1
                else:
                    poly.material_index = 0
            else:
                poly.material_index = 0

    ob_sign = bpy.data.objects.get("L02_Blade_Signboards")
    if ob_sign:
        sign_pal = [m_sign_red, m_sign_yellow, m_sign_blue, m_sign_purple, m_sign_white, m_iron_dark]
        ob_sign.data.materials.clear()
        for m in sign_pal:
            ob_sign.data.materials.append(m)
        for poly in ob_sign.data.polygons:
            c = poly.center
            s, lat = _world_to_s_lat(c, lut)
            if c.z < 1.35:
                poly.material_index = 4
            elif c.z < 5.7 and lat > 0.0:
                poly.material_index = 0
            elif c.z > 6.5 and -6.0 < lat < -2.0:
                poly.material_index = 4
            elif c.z < 4.0 and lat < -6.5:
                poly.material_index = 4 if c.z < 2.8 else 1
            elif lat < 0.0:
                if s < 44.0:
                    poly.material_index = 1
                elif s < 56.0:
                    poly.material_index = 2
                elif s < 68.0:
                    poly.material_index = 2
                else:
                    poly.material_index = 3
            else:
                if s < 47.0:
                    poly.material_index = 5
                elif s < 54.0:
                    poly.material_index = 0
                elif s < 60.0:
                    poly.material_index = 1
                else:
                    poly.material_index = 5

    # ------------------------------------------------------------------
    # 4. New Layer 3 Scene Elements (`03_Color` collection)
    # ------------------------------------------------------------------
    bm_yel = bmesh.new()
    for ylat in (-2.25, -1.92):
        _add_curved_prism(bm_yel, cfg, 18.0, 61.5, ylat - 0.065, ylat + 0.065, -0.014, 0.007, step_m=3.0)
        _add_curved_prism(bm_yel, cfg, 68.5, 145.0, ylat - 0.065, ylat + 0.065, -0.014, 0.007, step_m=4.0)
    _finalize_bm_obj(col, bm_yel, "L03_RoadLines_Yellow", m_paint_yellow, "road_paint_yellow")

    bm_wht = bmesh.new()
    ds_lane = 18.0
    while ds_lane < 140.0:
        if not (59.0 <= ds_lane <= 68.0):
            _add_curved_prism(bm_wht, cfg, ds_lane, ds_lane + 3.2, -5.02, -4.88, -0.012, 0.006, step_m=1.6)
            _add_curved_prism(bm_wht, cfg, ds_lane, ds_lane + 3.2, +4.28, +4.42, -0.012, 0.006, step_m=1.6)
        ds_lane += 7.4
    for zs0, zs1 in ((62.5, 65.8), (94.0, 97.2)):
        lat_z = -(rhw - 1.1)
        while lat_z < (rhw - 1.1):
            if abs(lat_z - 1.05) > 0.75:
                _add_curved_prism(bm_wht, cfg, zs0, zs1, lat_z - 0.22, lat_z + 0.22, -0.018, 0.010, step_m=1.5)
            lat_z += 0.90
        _add_curved_prism(bm_wht, cfg, zs0 - 2.3, zs0 - 1.95, -(rhw - 0.8), 0.2, -0.020, 0.012, step_m=2.0)
    _finalize_bm_obj(col, bm_wht, "L03_RoadLines_White", m_paint_white, "road_paint_white")

    bm_tac = bmesh.new()
    _add_curved_prism(bm_tac, cfg, 22.05, 56.05, rhw + 0.155, rhw + 0.195, cfg.curb_height_m + 0.002, cfg.curb_height_m + 0.013, step_m=3.0)
    _add_curved_prism(bm_tac, cfg, 22.05, 56.05, -(rhw + 0.195), -(rhw + 0.155), cfg.curb_height_m + 0.002, cfg.curb_height_m + 0.013, step_m=3.0)
    _finalize_bm_obj(col, bm_tac, "L03_Curb_TactileStrip", m_tactile_gold, "curb_tactile")

    bm_pink = bmesh.new()
    lat_r01 = bhw_r + 0.03
    _add_curved_prism(bm_pink, cfg, 24.0, 38.70, lat_r01 - 0.26, lat_r01 + 0.055, 18.05, 18.25, step_m=3.0)
    _finalize_bm_obj(col, bm_pink, "L03_R01_MagentaTrim", m_neon_pink, "accent_trim")

    bm_gtw = bmesh.new()
    t_s, t_lat, t_sx, t_sy, t_h, _, _ = cfg.skyline_towers[0]
    t_yaw = yaw_from_s(t_s, cfg) - 0.12
    for fz in range(10, int(t_h) - 2, 3):
        p_win = avenue_to_world(t_s, t_lat, float(fz), cfg) + (Matrix.Rotation(t_yaw, 4, "Z") @ Vector((0.0, -t_sy * 0.5 - 0.06, 0.0)))
        _add_world_box_bm(bm_gtw, p_win, (t_sx * 0.90, 0.20, 0.65), yaw_rad=t_yaw)
    _finalize_bm_obj(col, bm_gtw, "L03_GapTower_Windows", m_sign_white, "skyline_windows")

    bm_cones = bmesh.new()
    for cs, clat in ((40.5, -(bhw_l - 0.45)), (56.2, +(rhw + 0.85)), (60.8, +(rhw + 0.85))):
        cp = avenue_to_world(cs, clat, cfg.curb_height_m + 0.26, cfg)
        res = bmesh.ops.create_cone(bm_cones, cap_ends=True, cap_tris=False, segments=12, radius1=0.16, radius2=0.035, depth=0.56)
        for v in res["verts"]:
            v.co += cp
    _finalize_bm_obj(col, bm_cones, "L03_Street_Cones", m_cone_orange, "street_cones")

    created = 6

    def _build_marutoku(bm, uvl):
        s_left, s_right = 38.6, 33.2
        lat_d = (bhw_r + 0.03) - 0.538
        z_a, z_b = 4.06, 5.52
        p_bl = avenue_to_world(s_left, lat_d, z_a, cfg)
        p_br = avenue_to_world(s_right, lat_d, z_a, cfg)
        p_tr = avenue_to_world(s_right, lat_d, z_b, cfg)
        p_tl = avenue_to_world(s_left, lat_d, z_b, cfg)
        _add_uv_decal_quad(bm, uvl, p_bl, p_br, p_tr, p_tl, Vector((0.035, 0.0, 0.0)))

    _create_uv_decal_obj(col, "L03_Decal_Marutoku", _make_tex_mat("L03_Tex_Marutoku", "marutoku_marquee.png", val_mult=0.80), _build_marutoku)
    created += 1

    def _build_bus_decal(bm, uvl):
        gs = 36.0
        yaw_g = yaw_from_s(gs, cfg)
        rot_g = Matrix.Rotation(yaw_g, 4, "Z")
        ctr = avenue_to_world(gs - 0.056, -3.95, 8.20, cfg)
        hw, hh = 0.77, 1.13
        p_bl = ctr + (rot_g @ Vector((-hw, 0.0, -hh)))
        p_br = ctr + (rot_g @ Vector((+hw, 0.0, -hh)))
        p_tr = ctr + (rot_g @ Vector((+hw, 0.0, +hh)))
        p_tl = ctr + (rot_g @ Vector((-hw, 0.0, +hh)))
        _add_uv_decal_quad(bm, uvl, p_bl, p_br, p_tr, p_tl, rot_g @ Vector((0.0, 0.032, 0.0)))

    _create_uv_decal_obj(col, "L03_Decal_BusRoute", _make_tex_mat("L03_Tex_BusRoute", "bus_route_sign.png", val_mult=0.85), _build_bus_decal)
    created += 1

    def _build_ped_decal(bm, uvl):
        gs = 52.00
        yaw_g = yaw_from_s(gs, cfg)
        rot_g = Matrix.Rotation(yaw_g, 4, "Z")
        ctr = avenue_to_world(gs, -7.93, 3.15, cfg) + (rot_g @ Vector((0.0, -0.042, 0.0)))
        hw = 0.28
        p_bl = ctr + (rot_g @ Vector((-hw, 0.0, -hw)))
        p_br = ctr + (rot_g @ Vector((+hw, 0.0, -hw)))
        p_tr = ctr + (rot_g @ Vector((+hw, 0.0, +hw)))
        p_tl = ctr + (rot_g @ Vector((-hw, 0.0, +hw)))
        _add_uv_decal_quad(bm, uvl, p_bl, p_br, p_tr, p_tl, rot_g @ Vector((0.0, 0.030, 0.0)))

    _create_uv_decal_obj(col, "L03_Decal_PedSign", _make_tex_mat("L03_Tex_PedSign", "ped_circle_sign.png", val_mult=0.82), _build_ped_decal)
    created += 1

    def _build_tsuugaku_decal(bm, uvl):
        gs = 52.00
        yaw_g = yaw_from_s(gs, cfg)
        rot_g = Matrix.Rotation(yaw_g, 4, "Z")
        ctr = avenue_to_world(gs, -7.93, 2.38, cfg) + (rot_g @ Vector((0.0, -0.056, 0.0)))
        hw, hh = 0.13, 0.275
        p_bl = ctr + (rot_g @ Vector((-hw, 0.0, -hh)))
        p_br = ctr + (rot_g @ Vector((+hw, 0.0, -hh)))
        p_tr = ctr + (rot_g @ Vector((+hw, 0.0, +hh)))
        p_tl = ctr + (rot_g @ Vector((-hw, 0.0, +hh)))
        _add_uv_decal_quad(bm, uvl, p_bl, p_br, p_tr, p_tl, rot_g @ Vector((0.0, 0.025, 0.0)))

    _create_uv_decal_obj(col, "L03_Decal_Tsuugakuro", _make_tex_mat("L03_Tex_Tsuugakuro", "tsuugakuro_sign.png", val_mult=0.90), _build_tsuugaku_decal)
    created += 1

    blade_decals = [
        ("L03_Decal_Blade_Yellow", "blade_yellow_left.png", -1, 0.00, 36.8, 0.22, 0.98, 6.2, 15.8),
        ("L03_Decal_Blade_Blue",   "blade_blue_left.png",   -1, 0.90, 50.2, 0.18, 0.85, 5.8, 13.0),
        ("L03_Decal_Blade_Cyan",   "blade_cyan.png",        -1, 0.05, 62.4, 0.18, 0.90, 6.4, 14.2),
        ("L03_Decal_Blade_WhiteL", "blade_left_white.png",  -1, 0.95, 74.8, 0.18, 0.82, 6.2, 12.6),
        ("L03_Decal_Blade_AmberL", "blade_left_amber.png",  -1, 0.25, 88.2, 0.16, 0.78, 6.0, 11.4),
        ("L03_Decal_Blade_R02",    "blade_r02_slate.png",   +1, 1.05, 43.2, 0.20, 0.88, 6.6, 15.0),
        ("L03_Decal_Blade_Gymco",  "blade_red_gymco.png",   +1, 0.15, 50.6, 0.18, 0.85, 6.2, 12.6),
        ("L03_Decal_Blade_Gold",   "blade_gold.png",        +1, 0.15, 57.2, 0.18, 0.82, 7.4, 13.8),
        ("L03_Decal_Blade_Bar",    "blade_black.png",       +1, 2.40, 62.5, 0.18, 0.82, 9.2, 16.2),
        ("L03_Decal_Blade_SlateR", "blade_right_slate.png", +1, 0.40, 74.5, 0.18, 0.78, 6.4, 12.4),
    ]
    for dname, tex_f, s_sign, sb, sc, sth, w_out, zb, zt in blade_decals:
        d_str = -s_sign
        lat_wall = s_sign * ((bhw_l if s_sign < 0 else bhw_r) + sb + 0.03)
        la = lat_wall + 0.25 * d_str
        lb = lat_wall + (w_out + 0.19) * d_str
        l_min, l_max = min(la, lb), max(la, lb)
        sf = sc - sth * 0.5 - 0.015
        tang_dir = (avenue_to_world(sc + 0.5, 0.0, 0.0, cfg) - avenue_to_world(sc - 0.5, 0.0, 0.0, cfg)).normalized()

        def _mk_blade_fn(l0=l_min, l1=l_max, z0=zb + 0.08, z1=zt - 0.08, s_f=sf, tv=tang_dir * 0.035):
            def _fn(bm, uvl):
                p_bl = avenue_to_world(s_f, l0, z0, cfg)
                p_br = avenue_to_world(s_f, l1, z0, cfg)
                p_tr = avenue_to_world(s_f, l1, z1, cfg)
                p_tl = avenue_to_world(s_f, l0, z1, cfg)
                _add_uv_decal_quad(bm, uvl, p_bl, p_br, p_tr, p_tl, tv)
            return _fn

        _create_uv_decal_obj(col, dname, _make_tex_mat(dname + "_Mat", tex_f, val_mult=0.92), _mk_blade_fn())
        created += 1

    return {"collection": col.name, "object_count": created, "textures": 14}
