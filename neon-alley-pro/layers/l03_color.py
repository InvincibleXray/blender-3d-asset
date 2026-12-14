"""Layer 03 — Architectural & Sign Color Blocking (`l03_color.py`).

Upgrades monochrome Layer 2 geometry with rich, high-contrast urban Japanese
color blocking across 60+ named semantic materials while preserving AO cavity depth
and clean daylight color evaluation (before procedural grime, PBR sheen, or neon glow).
"""

import bpy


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
    rgba: tuple,
    roughness: float = 0.80,
    specular: float = 0.28,
    ao_dist: float = 0.85,
    ao_darken: float = 0.66,
    metallic: float = 0.0,
) -> bpy.types.Material:
    """Create crisp color-blocked material with subtle AO cavity contact shading."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = ao_dist

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = _darken(rgba, ao_darken)
    mix.inputs["B"].default_value = rgba

    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_road_with_markings_mat(
    name: str,
    asphalt_rgba: tuple,
    stripe_rgba: tuple,
    roughness: float = 0.66,
    specular: float = 0.40,
) -> bpy.types.Material:
    """Paint crisp Japanese white shoulder lines (|u| ~ 0.82) & bend zebra crossing (v ~ 49..53m) via UVMap."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    # UVMap: u = lateral / half_width(s), v = distance s along alley in meters
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # 1. Inset Japanese white shoulder lines onto asphalt (|u| ~ 0.68..0.745 leaves clean dark gutter margin)
    abs_u = nt.nodes.new("ShaderNodeMath")
    abs_u.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_u.inputs[0])

    s_gt = nt.nodes.new("ShaderNodeMath")
    s_gt.operation = "GREATER_THAN"
    s_gt.inputs[1].default_value = 0.68
    nt.links.new(abs_u.outputs["Value"], s_gt.inputs[0])

    s_lt = nt.nodes.new("ShaderNodeMath")
    s_lt.operation = "LESS_THAN"
    s_lt.inputs[1].default_value = 0.745
    nt.links.new(abs_u.outputs["Value"], s_lt.inputs[0])

    band_u = nt.nodes.new("ShaderNodeMath")
    band_u.operation = "MULTIPLY"
    nt.links.new(s_gt.outputs["Value"], band_u.inputs[0])
    nt.links.new(s_lt.outputs["Value"], band_u.inputs[1])

    v_before_end = nt.nodes.new("ShaderNodeMath")
    v_before_end.operation = "LESS_THAN"
    v_before_end.inputs[1].default_value = 72.0
    nt.links.new(sep.outputs["Y"], v_before_end.inputs[0])

    paint_mask = nt.nodes.new("ShaderNodeMath")
    paint_mask.operation = "MULTIPLY"
    nt.links.new(band_u.outputs["Value"], paint_mask.inputs[0])
    nt.links.new(v_before_end.outputs["Value"], paint_mask.inputs[1])

    # Mix subtle AO asphalt base with clean white road paint
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = 0.70

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.inputs["A"].default_value = _darken(asphalt_rgba, 0.70)
    ao_mix.inputs["B"].default_value = asphalt_rgba
    nt.links.new(ao.outputs["AO"], ao_mix.inputs["Factor"])

    final_col = nt.nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.inputs["B"].default_value = stripe_rgba
    nt.links.new(paint_mask.outputs["Value"], final_col.inputs["Factor"])
    nt.links.new(ao_mix.outputs["Result"], final_col.inputs["A"])

    nt.links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_banded_sign_mat(name: str, band_defs: list[tuple[float, str]], roughness: float = 0.58) -> bpy.types.Material:
    """Split a tall blade sign vertically along local/object Z into crisp multi-color bands."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"

    n = len(band_defs)
    elems = ramp.color_ramp.elements
    while len(elems) < n:
        elems.new(0.5)
    for i, (pos, hx) in enumerate(band_defs):
        elems[i].position = pos
        elems[i].color = hex_to_linear(hx)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_crate_banded_mat(name: str, blue_hex: str, red_hex: str) -> bpy.types.Material:
    """Paint lower/upper stacked beer crates royal cobalt blue and middle crate red via Generated Z."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.58
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    c_blue = hex_to_linear(blue_hex)
    c_red = hex_to_linear(red_hex)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = c_blue
    el1 = ramp.color_ramp.elements.new(0.335)
    el1.color = c_red
    el2 = ramp.color_ramp.elements.new(0.665)
    el2.color = c_blue

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _assign_mat(obj: bpy.types.Object, slot_idx: int, mat: bpy.types.Material) -> None:
    if obj and slot_idx < len(obj.data.materials):
        obj.data.materials[slot_idx] = mat


def apply(cfg) -> dict:
    """Apply Layer 03 color blocking across all Blockout & Model objects."""
    assigned_mats = set()

    # 1. Road (rich matte charcoal asphalt + crisp white shoulder stripes & zebra crossing), Curbs & Bright T-junction
    mat_road = _make_road_with_markings_mat(
        "L03_Road_Asphalt",
        hex_to_linear(cfg.color_road_hex),
        hex_to_linear("#F5F7FC"),
        roughness=0.76,
        specular=0.25,
    )
    mat_curb = _make_ao_color_mat(
        "L03_Curb_Concrete", hex_to_linear(cfg.color_curb_hex),
        roughness=0.74, specular=0.30, ao_dist=0.55, ao_darken=0.76,
    )
    mat_back = _make_ao_color_mat(
        "L03_BackCurve_Building", hex_to_linear("#A6ABB6"),
        roughness=0.80, ao_dist=0.9, ao_darken=0.75,
    )

    col_b = bpy.data.collections.get("01_Blockout")
    if col_b:
        pal = cfg.color_building_palette_hex
        for obj in col_b.objects:
            if obj.type != "MESH":
                continue
            name = obj.name
            if name == "L01_AlleyRoad":
                _assign_mat(obj, 0, mat_road)
                assigned_mats.add(mat_road.name)
            elif name.startswith("L01_Curb"):
                _assign_mat(obj, 0, mat_curb)
                assigned_mats.add(mat_curb.name)
            elif name.startswith("L01_CurveBack"):
                _assign_mat(obj, 0, mat_back)
                assigned_mats.add(mat_back.name)
            elif name.startswith("L01_"):
                # Parse L01_L02_PierFront -> side L/R + lot idx 02
                parts = name.split("_")
                tag = parts[1] if len(parts) > 1 else "L01"
                side_off = 0 if tag.startswith("L") else 3
                lot_num = int(tag[1:]) if len(tag) > 1 and tag[1:].isdigit() else 1
                role = obj.get("layer_role", "wall")
                p_idx = (lot_num - 1 + side_off) % len(pal)
                base_col = hex_to_linear(pal[p_idx])

                if role == "upper_cantilever":
                    # Contrast upper setback slightly darker or lighter architectural shift
                    alt_col = hex_to_linear(pal[(p_idx + 2) % len(pal)])
                    m = _make_ao_color_mat(f"L03_Facade_{tag}_Upper", alt_col, roughness=0.82, ao_dist=1.0)
                elif role == "shop_alcove":
                    # Readable shaded ground bay tint (keeps storefronts clear before lighting stage)
                    m = _make_ao_color_mat(f"L03_Facade_{tag}_Alcove", _darken(base_col, 0.88), roughness=0.84, ao_dist=0.80, ao_darken=0.76)
                elif role == "story_ledge":
                    m = _make_ao_color_mat(f"L03_Facade_{tag}_Ledge", hex_to_linear("#969CA6"), roughness=0.74, ao_dist=0.7, ao_darken=0.70)
                elif role == "roof_pent":
                    m = _make_ao_color_mat(f"L03_Facade_{tag}_Pent", hex_to_linear("#5B616C"), roughness=0.84, ao_dist=0.9, ao_darken=0.68)
                else:
                    m = _make_ao_color_mat(f"L03_Facade_{tag}_Main", base_col, roughness=0.80, ao_dist=0.95, ao_darken=0.68)

                _assign_mat(obj, 0, m)
                assigned_mats.add(m.name)

    # 2. Architectural trims, balconies, shutters, awnings, windows, AC, fire escape (Color layer = readable matte/satin colors; PBR metals come in Layer 5)
    m_frame = _make_ao_color_mat("L03_WindowFrame_Charcoal", hex_to_linear(cfg.color_window_frame_hex), roughness=0.65, ao_dist=0.45, ao_darken=0.75)
    m_glass = _make_ao_color_mat("L03_WindowGlass_Tint", hex_to_linear(cfg.color_window_glass_hex), roughness=0.28, specular=0.70, ao_dist=0.35, ao_darken=0.80)
    m_glass_warm = _make_ao_color_mat("L03_ShopGlass_Warm", hex_to_linear("#6E4F34"), roughness=0.35, specular=0.65, ao_dist=0.35, ao_darken=0.80)
    m_sill = _make_ao_color_mat("L03_ArchTrim_Concrete", hex_to_linear("#8D939E"), roughness=0.75, ao_dist=0.55, ao_darken=0.74)
    m_metal = _make_ao_color_mat("L03_Metal_Dark", hex_to_linear(cfg.color_balcony_rail_hex), roughness=0.58, metallic=0.10, ao_dist=0.40, ao_darken=0.76)
    m_shutter = _make_ao_color_mat("L03_Shutter_Steel", hex_to_linear(cfg.color_shutter_hex), roughness=0.62, metallic=0.05, ao_dist=0.45, ao_darken=0.78)
    m_awn_l = _make_ao_color_mat("L03_Awning_WineL", hex_to_linear(cfg.color_awning_left_hex), roughness=0.86, ao_dist=0.5, ao_darken=0.76)
    m_awn_r = _make_ao_color_mat("L03_Awning_CoffeeR", hex_to_linear(cfg.color_awning_right_hex), roughness=0.86, ao_dist=0.5, ao_darken=0.76)
    m_ac_body = _make_ao_color_mat("L03_AC_Shell", hex_to_linear("#CDD0D6"), roughness=0.58, ao_dist=0.45, ao_darken=0.78)
    m_cable = _make_ao_color_mat("L03_Cable_Black", hex_to_linear("#0D0F14"), roughness=0.62, ao_dist=0.2, ao_darken=0.78)
    m_pole = _make_ao_color_mat("L03_UtilityPole_Dark", hex_to_linear("#262B34"), roughness=0.68, metallic=0.08, ao_dist=0.5, ao_darken=0.70)
    m_crates = _make_crate_banded_mat("L03_Crates_KirinBlueRed", cfg.color_crate_blue_hex, cfg.color_crate_red_hex)
    m_bike_frame = _make_ao_color_mat("L03_Bike_CrimsonFrame", hex_to_linear(cfg.color_bike_frame_hex), roughness=0.35, metallic=0.16, specular=0.60, ao_dist=0.35, ao_darken=0.78)
    m_bike_tire = _make_ao_color_mat("L03_Bike_DarkRubber", hex_to_linear("#121418"), roughness=0.72, ao_dist=0.3, ao_darken=0.78)
    m_lantern = _make_ao_color_mat("L03_Lantern_Paper", hex_to_linear(cfg.color_lantern_hex), roughness=0.82, ao_dist=0.3, ao_darken=0.82)
    m_sign_cab = _make_ao_color_mat("L03_Sign_CabinetDark", hex_to_linear("#0E1118"), roughness=0.62, metallic=0.08, specular=0.26, ao_dist=0.4, ao_darken=0.72)
    m_aframe_txt = _make_ao_color_mat("L03_AFrame_WhiteTxt", hex_to_linear("#FAFBFD"), roughness=0.38, ao_dist=0.05, ao_darken=0.98)

    for m in (
        m_frame, m_glass, m_glass_warm, m_sill, m_metal, m_shutter,
        m_awn_l, m_awn_r, m_ac_body, m_cable, m_pole, m_crates,
        m_bike_frame, m_bike_tire, m_lantern, m_sign_cab, m_aframe_txt,
    ):
        assigned_mats.add(m.name)

    col_arch = bpy.data.collections.get("02_Architecture")
    if col_arch:
        for obj in col_arch.objects:
            role = obj.get("layer_role", "")
            if role == "windows":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_glass)
                _assign_mat(obj, 2, m_sill)
            elif role == "balcony":
                _assign_mat(obj, 0, m_sill)
                _assign_mat(obj, 1, m_metal)
            elif role == "storefront":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_glass_warm)
                _assign_mat(obj, 2, m_awn_l if "_L" in obj.name else m_awn_r)
            elif role == "shutter":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_shutter)
                if len(obj.data.materials) >= 3:
                    _assign_mat(obj, 2, m_awn_r)
            elif role == "wall_utilities":
                _assign_mat(obj, 0, m_ac_body)
                _assign_mat(obj, 1, m_metal)
            elif role == "fire_escape":
                _assign_mat(obj, 0, m_metal)
                _assign_mat(obj, 1, m_frame)
            elif role == "aframe_text":
                _assign_mat(obj, 0, m_aframe_txt)

    col_util = bpy.data.collections.get("02_Utilities")
    if col_util:
        for obj in col_util.objects:
            role = obj.get("layer_role", "")
            if role == "cables":
                _assign_mat(obj, 0, m_cable)
            elif role == "pole":
                _assign_mat(obj, 0, m_pole)
                _assign_mat(obj, 1, m_sill)
            elif role == "streetlamp":
                _assign_mat(obj, 0, m_metal)
                _assign_mat(obj, 1, _make_ao_color_mat("L03_Streetlamp_Lens", hex_to_linear("#DCE2EA"), roughness=0.4))
            elif role == "end_storefront":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_glass_warm)
                _assign_mat(obj, 2, m_awn_r)
                assigned_mats.add("L03_EndStorefront")

    m_cone_orange = _make_ao_color_mat("L03_Cone_Orange", hex_to_linear("#FF5512"), roughness=0.48, specular=0.32, ao_dist=0.35, ao_darken=0.78)
    m_cone_collar = _make_ao_color_mat("L03_Cone_ReflectWhite", hex_to_linear("#F5F7FA"), roughness=0.38, ao_dist=0.2, ao_darken=0.88)
    m_bin_blue = _make_ao_color_mat("L03_Bin_MunicipBlue", hex_to_linear("#194EB8"), roughness=0.52, specular=0.30, ao_dist=0.45, ao_darken=0.74)
    m_bin_dark = _make_ao_color_mat("L03_Bin_DarkGreen", hex_to_linear("#1E543E"), roughness=0.56, specular=0.28, ao_dist=0.45, ao_darken=0.74)
    m_lightstand = _make_ao_color_mat("L03_Prop_LightStand", hex_to_linear("#F05232"), roughness=0.38, specular=0.48, ao_dist=0.2, ao_darken=0.92)
    m_sconce = _make_ao_color_mat("L03_WallSconce_Glass", hex_to_linear("#FFE8C4"), roughness=0.32, specular=0.50, ao_dist=0.1, ao_darken=0.95)
    assigned_mats.add(m_lightstand.name)
    assigned_mats.add(m_sconce.name)

    col_props = bpy.data.collections.get("02_Street_Props")
    if col_props:
        for obj in col_props.objects:
            role = obj.get("layer_role", "")
            if role == "crates":
                _assign_mat(obj, 0, m_crates)
            elif role == "bicycle":
                _assign_mat(obj, 0, m_bike_frame)
                _assign_mat(obj, 1, m_bike_tire)
            elif role in ("road_grate", "manhole"):
                _assign_mat(obj, 0, m_metal)
                _assign_mat(obj, 1, m_pole)
            elif role == "lantern":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_lantern)
            elif role == "light_stand":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_lightstand)
            elif role == "wall_sconce":
                _assign_mat(obj, 0, m_frame)
                _assign_mat(obj, 1, m_sconce)
            elif role == "aframe":
                _assign_mat(obj, 0, m_frame)
            elif role == "aframe_text":
                _assign_mat(obj, 0, m_aframe_txt)
            elif role == "cone":
                _assign_mat(obj, 0, m_cone_orange)
                _assign_mat(obj, 1, m_cone_collar)
            elif role == "trash_bin_0":
                _assign_mat(obj, 0, m_bin_blue)
                _assign_mat(obj, 1, m_frame)
            elif role == "trash_bin_1":
                _assign_mat(obj, 0, m_bin_dark)
                _assign_mat(obj, 1, m_frame)

    # 3. Signage (`CFG.signs` driven: vivid sign faces, deep black bands, saturated borders; Z=0 bottom -> Z=1 top)
    multi_bands = {
        "S03": [(0.0, "#0A0C12"), (0.30, "#EE3B92")],
        "S06": [(0.0, "#EB2B1C"), (0.342, "#0A0C12"), (0.418, "#1648B2"), (0.740, "#EB2B1C")],
        "S08": [(0.0, "#5A29A8"), (0.245, "#1692EE"), (0.58, "#E63E16")],
    }
    sign_lookup = {s[0]: s for s in cfg.signs}
    col_signs = bpy.data.collections.get("02_Signage")
    if col_signs:
        for obj in col_signs.objects:
            name = obj.name
            # Parse L02_Sign_S03_Body or L02_Sign_S03_TextF
            parts = name.split("_")
            sid = parts[2] if len(parts) >= 4 else None
            if sid not in sign_lookup:
                continue
            _, _, _, _, _, _, _, _, _, bg_hex, border_hex, text_hex = sign_lookup[sid]
            if name.endswith("_Body"):
                _assign_mat(obj, 0, m_sign_cab)
                if sid in multi_bands:
                    m_face = _make_banded_sign_mat(f"L03_Sign_{sid}_FaceBand", multi_bands[sid])
                else:
                    m_face = _make_ao_color_mat(f"L03_Sign_{sid}_Face", hex_to_linear(bg_hex), roughness=0.58, specular=0.22, ao_dist=0.25, ao_darken=0.86)
                m_rim = _make_ao_color_mat(f"L03_Sign_{sid}_Rim", hex_to_linear(border_hex), roughness=0.35, specular=0.45, ao_dist=0.15, ao_darken=0.92)
                _assign_mat(obj, 1, m_face)
                _assign_mat(obj, 2, m_rim)
                assigned_mats.add(m_face.name)
                assigned_mats.add(m_rim.name)
            elif "_Text" in name:
                # Zero AO darkening on 3D extruded letters so kanji and signage text pop cleanly
                m_txt = _make_ao_color_mat(f"L03_Sign_{sid}_Text", hex_to_linear(text_hex), roughness=0.36, specular=0.35, ao_dist=0.05, ao_darken=0.98)
                _assign_mat(obj, 0, m_txt)
                assigned_mats.add(m_txt.name)

    return {"layer": 3, "colored_materials": len(assigned_mats)}
