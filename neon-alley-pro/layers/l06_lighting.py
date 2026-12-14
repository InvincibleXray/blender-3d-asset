"""Layer 06 — Night Atmosphere, Saturated Neon Tubes, Streetlamps & Scene Fixtures (`l06_lighting.py`).

Transitions the alley into moody, high-contrast Japanese neon night where every
light belongs to an object in the scene:
- Saturated Neon Rims (`_Rim`): pure chroma neon (`Strength ~ 4.8..6.0`) with subtle core
  instead of AgX white washout; crisp violet BAR, cyan PUB, magenta/gold trims.
- Dark Cabinets (`BAR`, `PUB`, `CLUB`, `GAME`, `S03/S06` black bands): stay matte-satin pitch dark
  with reduced glare coat so intense saturated neon lettering (`Strength ~ 4.6`) pops crisply.
- Acrylic Lightboxes (`CAFE`, `焼鳥`, `喫茶/占い/HOTEL`, `居酒屋`): balanced (`1.2..2.2`) so rich
  hue stays intact under AgX Punchy night exposure (`-0.12`).
- Streetlamp Spots: tight localized night pools (`380..480W`) keeping dark asphalt moody.
- Upper 2F-5F Apartment Windows: Voronoi uniform per-room mask lighting ~32% warm amber &
  cool evening rooms with curtain gradients behind crisp dark neon mirror panes.
- Left Shopfront Glass & Far Bend: moody dark espresso interior shelf silhouettes behind
  mirror glass + warm storefront spills softly illuminating the far alley curve.
"""

import bpy

from alley_math import alley_half_width, alley_to_world, alley_yaw


def _hex_to_lin(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def s2l(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (s2l(r), s2l(g), s2l(b), 1.0)


def _luma(rgba: tuple) -> float:
    return 0.2126 * rgba[0] + 0.7152 * rgba[1] + 0.0722 * rgba[2]


def _set_bsdf_emission(bsdf: bpy.types.Node, color_or_sock, strength_or_sock) -> None:
    em_col = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    em_str = bsdf.inputs.get("Emission Strength")
    if em_col:
        if isinstance(color_or_sock, tuple):
            em_col.default_value = color_or_sock
        else:
            bsdf.id_data.links.new(color_or_sock, em_col)
    if em_str:
        if isinstance(strength_or_sock, (int, float)):
            em_str.default_value = float(strength_or_sock)
        else:
            bsdf.id_data.links.new(strength_or_sock, em_str)


def _upgrade_neon_rim(mat: bpy.types.Material, hex_col: str, strength: float = 3.6) -> None:
    """Keep neon rim tubes rich in saturated chroma (`violet`, `cyan`, `pink`) without blowing to white in AgX."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base_rgba = _hex_to_lin(hex_col)
    # Minimal core lift (6%) keeps violet/cyan rims intensely saturated instead of clipping white
    core = (
        min(1.0, base_rgba[0] * 0.94 + 0.06),
        min(1.0, base_rgba[1] * 0.94 + 0.06),
        min(1.0, base_rgba[2] * 0.94 + 0.06),
        1.0,
    )

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(lw.outputs["Facing"], mix.inputs["Factor"])
    mix.inputs["A"].default_value = core
    mix.inputs["B"].default_value = base_rgba

    _set_bsdf_emission(bsdf, mix.outputs["Result"], strength)


def _upgrade_sign_face(mat: bpy.types.Material, sid: str, bg_hex: str) -> None:
    """Keep black cabinets dark satin (zero glare blotch) while balancing colored lightboxes to prevent AgX white washout."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    bc_inp = bsdf.inputs.get("Base Color")
    bc_sock = bc_inp.links[0].from_socket if (bc_inp and bc_inp.is_linked) else None

    if sid in ("S03", "S06", "S08"):
        ramp_band = next((n for n in nt.nodes if n.type == "VALTORGB" and n.color_ramp.interpolation == "CONSTANT"), None)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

        em_ramp = nt.nodes.new("ShaderNodeValToRGB")
        em_ramp.color_ramp.interpolation = "CONSTANT"
        if sid == "S03":
            em_ramp.color_ramp.elements[0].position = 0.0
            em_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            em_ramp.color_ramp.elements[1].position = 0.30
            em_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            strength_val = 1.55
        elif sid == "S06":
            elems = em_ramp.color_ramp.elements
            elems[0].position = 0.0
            elems[0].color = (1.0, 1.0, 1.0, 1.0)
            elems[1].position = 0.342
            elems[1].color = (0.0, 0.0, 0.0, 1.0)
            e2 = elems.new(0.418)
            e2.color = (1.0, 1.0, 1.0, 1.0)
            strength_val = 1.65
        else:
            em_ramp.color_ramp.elements[0].position = 0.0
            em_ramp.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
            em_ramp.color_ramp.elements[1].position = 0.245
            em_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            strength_val = 1.50

        nt.links.new(sep.outputs["Z"], em_ramp.inputs["Fac"])
        mult_s = nt.nodes.new("ShaderNodeMath")
        mult_s.operation = "MULTIPLY"
        mult_s.inputs[1].default_value = strength_val
        nt.links.new(em_ramp.outputs["Color"], mult_s.inputs[0])

        src_col = ramp_band.outputs["Color"] if ramp_band else (bc_sock or _hex_to_lin(bg_hex))
        _set_bsdf_emission(bsdf, src_col, mult_s.outputs["Value"])
        return

    bg_lin = _hex_to_lin(bg_hex)
    lum = _luma(bg_lin)
    if lum < 0.035:
        # Dark neon boxes (`BAR`, `PUB`, `GAME`, `CLUB`): matte obsidian night surface prevents nearby neon sign spill turning P maroon
        bc_inp = bsdf.inputs.get("Base Color")
        if bc_inp:
            for lnk in list(bc_inp.links):
                nt.links.remove(lnk)
            bc_inp.default_value = (0.004, 0.005, 0.008, 1.0)
        _set_bsdf_emission(bsdf, (0.0, 0.0, 0.0, 1.0), 0.0)
        bsdf.inputs["Roughness"].default_value = 0.78
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.05
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.0
    else:
        # Balanced acrylic lightbox glow preserving rich color chroma (`CAFE`/`焼鳥` warm ivory at 2.1, colored boxes 1.3..1.55)
        strength = 2.15 if lum > 0.45 else 1.45
        _set_bsdf_emission(bsdf, bc_sock or bg_lin, strength)


def _upgrade_sign_text(mat: bpy.types.Material, sid: str, bg_hex: str, border_hex: str, text_hex: str) -> None:
    """Keep neon sign lettering saturated & crisp (`violet BAR`, `cyan PUB`, `ivory S08`, `silhouette CAFE`)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    txt_lin = _hex_to_lin(text_hex)
    bg_lin = _hex_to_lin(bg_hex)
    brd_lin = _hex_to_lin(border_hex)
    txt_lum = _luma(txt_lin)
    bg_lum = _luma(bg_lin)

    if txt_lum < 0.08:
        _set_bsdf_emission(bsdf, (0.0, 0.0, 0.0, 1.0), 0.0)
    elif bg_lum < 0.04:
        # Dark cabinet neon gas tubes: kill glossy coat & specular so neighboring red signs never tint P in PUB orange!
        bc_inp = bsdf.inputs.get("Base Color")
        if bc_inp:
            for lnk in list(bc_inp.links):
                nt.links.remove(lnk)
            bc_inp.default_value = (0.01, 0.01, 0.01, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.05
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.0

        glow_col = (
            min(1.0, 0.78 * brd_lin[0] + 0.22 * txt_lin[0]),
            min(1.0, 0.78 * brd_lin[1] + 0.22 * txt_lin[1]),
            min(1.0, 0.78 * brd_lin[2] + 0.22 * txt_lin[2]),
            1.0,
        )
        _set_bsdf_emission(bsdf, glow_col, 3.2)
    else:
        # White/cream letters over glowing colored boxes
        _set_bsdf_emission(bsdf, txt_lin, 3.3)


def _upgrade_apartment_windows_night(mat: bpy.types.Material) -> None:
    """Use uniform Voronoi per-room hashing so ~32% of 2F-5F rooms glow warm amber/cool TV behind dark glass."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Discrete window room coordinates (every ~1.8m horizontally x ~3.1m vertically)
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])

    div_x = nt.nodes.new("ShaderNodeMath")
    div_x.operation = "DIVIDE"
    div_x.inputs[1].default_value = 1.75
    nt.links.new(add_xy.outputs["Value"], div_x.inputs[0])

    div_z = nt.nodes.new("ShaderNodeMath")
    div_z.operation = "DIVIDE"
    div_z.inputs[1].default_value = 3.10
    nt.links.new(sep.outputs["Z"], div_z.inputs[0])

    fl_x = nt.nodes.new("ShaderNodeMath")
    fl_x.operation = "FLOOR"
    nt.links.new(div_x.outputs["Value"], fl_x.inputs[0])

    fl_z = nt.nodes.new("ShaderNodeMath")
    fl_z.operation = "FLOOR"
    nt.links.new(div_z.outputs["Value"], fl_z.inputs[0])

    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_off = nt.nodes.new("ShaderNodeMath")
    obj_off.operation = "MULTIPLY"
    obj_off.inputs[1].default_value = 19.3
    nt.links.new(obj_info.outputs["Random"], obj_off.inputs[0])

    # Offset slightly by +0.5 so each integer falls dead-center inside its Voronoi cell
    cell_x = nt.nodes.new("ShaderNodeMath")
    cell_x.operation = "ADD"
    cell_x.inputs[1].default_value = 0.5
    nt.links.new(fl_x.outputs["Value"], cell_x.inputs[0])

    cell_y = nt.nodes.new("ShaderNodeMath")
    cell_y.operation = "ADD"
    cell_y.inputs[1].default_value = 0.5
    nt.links.new(fl_z.outputs["Value"], cell_y.inputs[0])

    cell_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(cell_x.outputs["Value"], cell_vec.inputs["X"])
    nt.links.new(cell_y.outputs["Value"], cell_vec.inputs["Y"])
    nt.links.new(obj_off.outputs["Value"], cell_vec.inputs["Z"])

    # Voronoi Color is uniformly distributed [0..1] per room cell!
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "3D"
    vor.inputs["Scale"].default_value = 1.0
    vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(cell_vec.outputs["Vector"], vor.inputs["Vector"])

    sep_col = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep_col.inputs["Color"])

    wave = next((n for n in nt.nodes if n.type == "TEX_WAVE"), None)

    room_col = nt.nodes.new("ShaderNodeValToRGB")
    room_col.color_ramp.interpolation = "CONSTANT"
    elems = room_col.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.0, 0.0, 0.0, 1.0)
    elems[1].position = 0.40
    elems[1].color = (0.38, 0.66, 1.00, 1.0)
    e2 = elems.new(0.54)
    e2.color = (1.00, 0.58, 0.20, 1.0)
    nt.links.new(sep_col.outputs["Red"], room_col.inputs["Fac"])

    em_mask = nt.nodes.new("ShaderNodeValToRGB")
    em_mask.color_ramp.interpolation = "CONSTANT"
    em_mask.color_ramp.elements[0].position = 0.0
    em_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    em_mask.color_ramp.elements[1].position = 0.40
    em_mask.color_ramp.elements[1].color = (3.9, 3.9, 3.9, 1.0)
    nt.links.new(sep_col.outputs["Red"], em_mask.inputs["Fac"])

    # Soft curtain drape contrast across lit windows (prevents flat solid squares while keeping rooms clearly lit!)
    if wave:
        curtain = nt.nodes.new("ShaderNodeMapRange")
        curtain.inputs["From Min"].default_value = 0.0
        curtain.inputs["From Max"].default_value = 1.0
        curtain.inputs["To Min"].default_value = 0.55
        curtain.inputs["To Max"].default_value = 1.15
        nt.links.new(wave.outputs["Fac"], curtain.inputs["Value"])

        em_mod = nt.nodes.new("ShaderNodeMath")
        em_mod.operation = "MULTIPLY"
        nt.links.new(em_mask.outputs["Color"], em_mod.inputs[0])
        nt.links.new(curtain.outputs["Result"], em_mod.inputs[1])
        em_out_sock = em_mod.outputs["Value"]
    else:
        em_out_sock = em_mask.outputs["Color"]

    # Unlink Layer 5 bright daylight Base Color ramp so unlit panes become crisp dark midnight mirrors
    bc_inp = bsdf.inputs.get("Base Color")
    if bc_inp:
        for lnk in list(bc_inp.links):
            nt.links.remove(lnk)
        bc_inp.default_value = (0.006, 0.010, 0.020, 1.0)
    _set_bsdf_emission(bsdf, room_col.outputs["Color"], em_out_sock)


def _upgrade_shopfront_glass_night(mat: bpy.types.Material) -> None:
    """Make ground shopfront glass show deep moody interior shelf bands behind glossy mirror reflections."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Horizontal shelves / booth shadows inside shop (`Wave Z` darkened low base -> focused warm interior glow!)
    wave = next((n for n in nt.nodes if n.type == "TEX_WAVE"), None)
    lw = next((n for n in nt.nodes if n.type == "LAYER_WEIGHT"), None)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.04, 0.015, 0.004, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (1.0, 0.46, 0.14, 1.0)
    if wave:
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    # Unlink bright daylight Base Color wash so ground shop glass reads dark espresso behind mirror clearcoat
    bc_inp = bsdf.inputs.get("Base Color")
    if bc_inp:
        for lnk in list(bc_inp.links):
            nt.links.remove(lnk)
        bc_inp.default_value = (0.014, 0.008, 0.004, 1.0)
    # Lower overall interior intensity (0.35..1.65) so shop door reads as glossy glass with deep warm depth, not beige wall!
    if lw:
        em_str = nt.nodes.new("ShaderNodeMapRange")
        em_str.clamp = True
        em_str.inputs["From Min"].default_value = 0.15
        em_str.inputs["From Max"].default_value = 0.85
        em_str.inputs["To Min"].default_value = 1.75
        em_str.inputs["To Max"].default_value = 0.35
        nt.links.new(lw.outputs["Facing"], em_str.inputs["Value"])
        _set_bsdf_emission(bsdf, ramp.outputs["Color"], em_str.outputs["Result"])
    else:
        _set_bsdf_emission(bsdf, ramp.outputs["Color"], 1.35)


def _find_wall_lat(s: float, side: str, cfg) -> float:
    hw = alley_half_width(s, cfg)
    lots = cfg.left_lots if side == "L" else cfg.right_lots
    for lot in lots:
        if lot[0] <= s <= lot[1]:
            return hw + lot[3]
    return hw


def _spawn_scene_lights(cfg) -> int:
    """Create localized night fixture lights anchored strictly to streetlamps, signs, shop doors & bend corner."""
    col = bpy.data.collections.get("06_Lighting")
    if col is None:
        col = bpy.data.collections.new("06_Lighting")
        bpy.context.scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    count = 0

    # 1. Four visible Gooseneck Cobra Streetlamps cascading from foreground sky corridor into bend
    lamp_specs = [
        ("L", 16.4, 7.22, 1.48, 245.0, 1.10),
        ("R", 26.5, 6.65, 1.25, 340.0, 1.22),
        ("L", 37.5, 6.45, 1.15, 420.0, 1.28),
        ("R", 50.5, 6.15, 1.10, 480.0, 1.38),
    ]
    for li, (side, s_m, arm_z, reach, energy, cone) in enumerate(lamp_specs, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        head_lat = sign_x * wall_lat + inward * (reach + 0.14)

        sp = bpy.data.lights.new(f"L06_Streetlamp_Spot_{li:02d}", type="SPOT")
        sp.energy = energy
        sp.color = (0.95, 0.94, 1.0)
        sp.spot_size = cone
        sp.spot_blend = 0.80
        sp.shadow_soft_size = 0.32
        so = bpy.data.objects.new(f"L06_Streetlamp_Spot_{li:02d}", sp)
        so.location = alley_to_world(s_m, head_lat, arm_z + 0.22, cfg)
        so.rotation_euler = (0.04, 0.0, alley_yaw(s_m, cfg))
        col.objects.link(so)
        count += 1

    # 2. Richer Colored Neon Sign Spill Lights (`S01..S30` bathing adjacent bricks, balconies & shutters in neon!)
    for sdef in cfg.signs:
        sid, side, s_m, z_c, w_across, h_tall, thick, kind, _lines, bg_hex, border_hex, _txt = sdef
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        gap = 0.60 if sid in ("S03", "S24", "S25", "S26", "S27", "S28", "S29") else (0.48 if sid in ("S08", "S12") else (0.36 if sid == "S13" else 0.24))
        lat = sign_x * wall_lat + inward * ((gap + w_across * 0.5) if kind == "blade" else (thick + 0.24))

        bg_lin = _hex_to_lin(bg_hex)
        brd_lin = _hex_to_lin(border_hex)
        spill_col = brd_lin[:3] if _luma(bg_lin) < 0.04 else (
            0.55 * bg_lin[0] + 0.45 * brd_lin[0],
            0.55 * bg_lin[1] + 0.45 * brd_lin[1],
            0.55 * bg_lin[2] + 0.45 * brd_lin[2],
        )

        pt = bpy.data.lights.new(f"L06_SignBounce_{sid}", type="POINT")
        if kind == "wall":
            pt.energy = 85.0
        elif sid == "S06":
            pt.energy = 32.0
        elif s_m >= 38.0:
            pt.energy = 110.0
        else:
            pt.energy = 72.0 if sid in ("S03", "S04", "S08", "S11", "S12") else 56.0
        pt.color = spill_col
        pt.shadow_soft_size = 0.80
        po = bpy.data.objects.new(f"L06_SignBounce_{sid}", pt)
        po.location = alley_to_world(s_m, lat, z_c + (1.0 if sid == "S06" else 0.0), cfg)
        col.objects.link(po)
        count += 1

    # 3. Localized Cozy Doorway Spills, `COFFEE` Awning LED & Far Bend Pocket Storefront Glow
    shop_spills = [
        ("L01_Door", "L", 4.2, 1.85, 95.0, (1.0, 0.68, 0.36)),
        ("L03_IzakayaGlass", "L", 19.0, 1.95, 130.0, (1.0, 0.62, 0.28)),
        ("R02_CoffeeAwning", "R", 11.1, 2.38, 175.0, (1.0, 0.72, 0.42)),
        ("R04_ShopGlass", "R", 26.3, 1.90, 145.0, (1.0, 0.66, 0.32)),
        ("BendLeft_Shop", "L", 50.5, 2.20, 280.0, (1.0, 0.58, 0.30)),
        ("BendRight_Street", "R", 57.5, 2.60, 440.0, (1.0, 0.66, 0.44)),
        ("BendFar_Mouth", "R", 63.2, 3.00, 520.0, (1.0, 0.62, 0.38)),
    ]
    for label, side, s_m, z_m, energy, col_rgb in shop_spills:
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        lat = sign_x * wall_lat + inward * 0.48
        ar = bpy.data.lights.new(f"L06_ShopSpill_{label}", type="AREA")
        ar.shape = "RECTANGLE"
        ar.size = 0.60
        ar.size_y = 2.4
        ar.energy = energy
        ar.color = col_rgb
        ao = bpy.data.objects.new(f"L06_ShopSpill_{label}", ar)
        ao.location = alley_to_world(s_m, lat, z_m, cfg)
        tilt_x = 0.25 if side == "L" else -0.25
        ao.rotation_euler = (0.0, tilt_x, alley_yaw(s_m, cfg))
        col.objects.link(ao)
        count += 1

    # 4. Hanging Paper Lantern + Illuminated Sidewalk Stands + Exterior Pier Sconce Lanterns
    pt_l = bpy.data.lights.new("L06_Lantern_Warm", type="POINT")
    pt_l.energy = 150.0
    pt_l.color = (1.0, 0.56, 0.22)
    pt_l.shadow_soft_size = 0.25
    lo = bpy.data.objects.new("L06_Lantern_Warm", pt_l)
    lo.location = alley_to_world(5.8, -1.62, 2.65, cfg)
    col.objects.link(lo)
    count += 1

    for lbi, (s_m, side) in enumerate([(17.20, "L"), (23.80, "R"), (33.60, "L")], start=1):
        sign_x = -1.0 if side == "L" else 1.0
        hw = alley_half_width(s_m, cfg)
        lat = sign_x * (hw - 0.36)
        pt_b = bpy.data.lights.new(f"L06_LightBox_{lbi:02d}", type="POINT")
        pt_b.energy = 105.0 if lbi == 3 else 68.0
        pt_b.color = (1.0, 0.30, 0.14)
        pt_b.shadow_soft_size = 0.40
        bo = bpy.data.objects.new(f"L06_LightBox_{lbi:02d}", pt_b)
        bo.location = alley_to_world(s_m, lat, 0.50, cfg)
        col.objects.link(bo)
        count += 1

    for sci, (s_m, side, z_sc) in enumerate([
        (15.05, "L", 2.42), (15.05, "R", 2.42), (22.55, "L", 2.45),
        (30.35, "R", 2.42), (30.85, "L", 2.45), (38.05, "L", 2.45),
        (38.05, "R", 2.42), (45.95, "L", 2.45),
    ], start=1):
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        pt_s = bpy.data.lights.new(f"L06_Sconce_{sci:02d}", type="POINT")
        pt_s.energy = 48.0 if sci <= 2 else 82.0
        pt_s.color = (1.0, 0.72, 0.42)
        pt_s.shadow_soft_size = 0.28
        so_pt = bpy.data.objects.new(f"L06_Sconce_{sci:02d}", pt_s)
        so_pt.location = alley_to_world(s_m, sign_x * wall_lat + inward * 0.22, z_sc, cfg)
        col.objects.link(so_pt)
        count += 1

    # 5. Recessed Under-Balcony Shopfront Tube Lights (`Lot 4L s=26.7, Lot 5L s=34.4`) illuminating mid-left shutters cleanly
    for ti, s_m in enumerate((26.7, 34.4), start=1):
        wall_lat = _find_wall_lat(s_m, "L", cfg)
        lat_tube = -(wall_lat + 0.14)
        ar_t = bpy.data.lights.new(f"L06_CeilingTube_{ti:02d}", type="AREA")
        ar_t.shape = "RECTANGLE"
        ar_t.size = 0.18
        ar_t.size_y = 1.45
        ar_t.energy = 195.0
        ar_t.color = (1.0, 0.84, 0.64)
        at_o = bpy.data.objects.new(f"L06_CeilingTube_{ti:02d}", ar_t)
        at_o.location = alley_to_world(s_m, lat_tube, 3.12, cfg)
        at_o.rotation_euler = (0.0, 0.18, alley_yaw(s_m, cfg))
        col.objects.link(at_o)
        count += 1

    # 6. Upper Tower 3F-6F Facade Washers (upward neon sky-scatter + dusk sky separation on tall L06/L07/L08/R05 blocks!)
    upper_washes = [
        (23.0, -0.8, 9.6, 130.0, (0.78, 0.68, 1.00)),
        (29.0,  0.8, 9.8, 130.0, (0.62, 0.85, 1.00)),
        (29.2,  0.6, 15.2, 135.0, (0.68, 0.80, 1.00)),
        (36.0, -0.7, 10.2, 145.0, (1.00, 0.72, 0.56)),
        (43.0,  0.6, 10.0, 140.0, (0.95, 0.68, 0.92)),
        (45.6, -0.2, 16.4, 165.0, (0.66, 0.76, 1.00)),
        (53.4,  0.1, 19.6, 185.0, (0.68, 0.78, 1.00)),
    ]
    for ui, (s_m, lat_m, z_u, en_u, col_u) in enumerate(upper_washes, start=1):
        pt_u = bpy.data.lights.new(f"L06_UpperTowerWash_{ui:02d}", type="POINT")
        pt_u.energy = en_u
        pt_u.color = col_u
        pt_u.shadow_soft_size = 1.4
        uo = bpy.data.objects.new(f"L06_UpperTowerWash_{ui:02d}", pt_u)
        uo.location = alley_to_world(s_m, lat_m, z_u, cfg)
        col.objects.link(uo)
        count += 1

    return count


def apply(cfg) -> dict:
    """Apply Layer 06 neon tube emission, streetlamp luminaires & shopfront night lighting."""
    emissive_mats = 0
    sign_lookup = {s[0]: s for s in cfg.signs}

    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.name.startswith("L03_"):
            continue
        name = mat.name

        if name == "L03_Streetlamp_Lens":
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                _set_bsdf_emission(bsdf, (1.0, 0.95, 0.86, 1.0), 18.0)
                emissive_mats += 1
        elif name == "L03_Prop_LightStand":
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                _set_bsdf_emission(bsdf, (1.0, 0.16, 0.05, 1.0), 2.5)
                emissive_mats += 1
        elif name == "L03_WallSconce_Glass":
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                _set_bsdf_emission(bsdf, (1.0, 0.76, 0.44, 1.0), 9.5)
                emissive_mats += 1
        elif name == "L03_Lantern_Paper":
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                _set_bsdf_emission(bsdf, (1.0, 0.56, 0.24, 1.0), 9.0)
                emissive_mats += 1
        elif name == "L03_ShopGlass_Warm":
            _upgrade_shopfront_glass_night(mat)
            emissive_mats += 1
        elif name == "L03_WindowGlass_Tint":
            _upgrade_apartment_windows_night(mat)
            emissive_mats += 1
        elif name.startswith("L03_Sign_S"):
            parts = name.split("_")
            sid = parts[2] if len(parts) >= 4 else ""
            if sid not in sign_lookup:
                continue
            _, _, _, _, _, _, _, _, _, bg_hex, border_hex, text_hex = sign_lookup[sid]
            if name.endswith("_Rim"):
                _upgrade_neon_rim(mat, border_hex, strength=3.6 if sid in ("S04", "S07", "S18", "S19", "S20") else 4.2)
                emissive_mats += 1
            elif name.endswith("_Face") or name.endswith("_FaceBand"):
                _upgrade_sign_face(mat, sid, bg_hex)
                emissive_mats += 1
            elif name.endswith("_Text"):
                _upgrade_sign_text(mat, sid, bg_hex, border_hex, text_hex)
                emissive_mats += 1

    light_count = _spawn_scene_lights(cfg)
    return {"layer": 6, "emissive_materials": emissive_mats, "scene_lights": light_count}
