"""Layer 05 — Physical PBR Materials, Brushed Metals, Gloss Clear-Coat & Fresnel Glass (`l05_materials.py`).

Upgrades Layer 04 textured surfaces with unmistakable physical material response
visible at phone size on the same frame:
- Shopfront glass: dark cozy interior gradient with soft horizontal shelf bands behind
  crisp grazing Fresnel overcast sky reflection + low-roughness clear-coat (ZERO probes/glitch cells).
- Upper 2F-5F windows: crisp architectural mirror glass catching overcast sky reflection
  contrast over subtle deep curtain depth.
- Corrugated steel shutters: bright brushed galvanized silver-aluminum steel (Metallic ~ 0.54
  preserving crisp bright silver slats inside dark canyon overhangs) with clear specular ribs.
- Asphalt road: natural satin tarmac sheen (Roughness ~ 0.46..0.68 driven by Layer 4 grain &
  tire tracks, keeping coarse aggregate & tire ruts razor-crisp without plastic washout).
- Cast-iron manholes/grates, galvanized balcony pickets, glazed ceramic alcove tiles,
  candy-red metallic bike, glossy acrylic signboards & glass neon rim tubes.
"""

import bpy


def _insert_map_range(nt: bpy.types.NodeTree, src_sock, in_min, in_max, out_min, out_max):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = in_min
    mr.inputs["From Max"].default_value = in_max
    mr.inputs["To Min"].default_value = out_min
    mr.inputs["To Max"].default_value = out_max
    nt.links.new(src_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _set_coat(bsdf: bpy.types.Node, weight: float = 0.5, roughness: float = 0.08, ior: float = 1.5) -> None:
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = weight
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = roughness
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = ior


def _upgrade_fake_interior_glass(mat: bpy.types.Material, is_shopfront: bool = True) -> None:
    """Crisp reflective architectural glass blending soft interior bands with bright Fresnel sky sheen."""
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # 1. Soft dark interior gradient + subtle horizontal shelf (shop) or vertical curtain (apt) bands
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z" if is_shopfront else "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.45 if is_shopfront else 2.4
    wave.inputs["Distortion"].default_value = 0.30
    wave.inputs["Detail"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    band_ramp = nt.nodes.new("ShaderNodeValToRGB")
    if is_shopfront:
        band_ramp.color_ramp.elements[0].position = 0.18
        band_ramp.color_ramp.elements[0].color = (0.012, 0.008, 0.006, 1.0)
        band_ramp.color_ramp.elements[1].position = 0.85
        band_ramp.color_ramp.elements[1].color = (0.11, 0.068, 0.032, 1.0)
    else:
        band_ramp.color_ramp.elements[0].position = 0.15
        band_ramp.color_ramp.elements[0].color = (0.008, 0.012, 0.020, 1.0)
        band_ramp.color_ramp.elements[1].position = 0.85
        band_ramp.color_ramp.elements[1].color = (0.048, 0.062, 0.088, 1.0)
    nt.links.new(wave.outputs["Fac"], band_ramp.inputs["Fac"])

    # 2. Architectural overcast sky reflection sheen across grazing glass angles (visible even in narrow dark canyon!)
    sky_noise = nt.nodes.new("ShaderNodeTexNoise")
    sky_noise.inputs["Scale"].default_value = 2.6
    sky_noise.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Incoming"], sky_noise.inputs["Vector"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.28
    sky_ramp.color_ramp.elements[0].color = (0.18, 0.24, 0.32, 1.0)
    sky_ramp.color_ramp.elements[1].position = 0.72
    sky_ramp.color_ramp.elements[1].color = (0.58, 0.66, 0.76, 1.0)
    nt.links.new(sky_noise.outputs["Fac"], sky_ramp.inputs["Fac"])

    # Fresnel angle factor: center looks dark cozy interior; grazing views reflect bright cool overcast sky
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.46 if is_shopfront else 0.56

    fresnel_boost = _insert_map_range(nt, lw.outputs["Facing"], 0.18, 0.82, 0.08, 0.88)

    glass_mix = nt.nodes.new("ShaderNodeMix")
    glass_mix.data_type = "RGBA"
    nt.links.new(fresnel_boost, glass_mix.inputs["Factor"])
    nt.links.new(band_ramp.outputs["Color"], glass_mix.inputs["A"])
    nt.links.new(sky_ramp.outputs["Color"], glass_mix.inputs["B"])

    nt.links.new(glass_mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Sharp glass reflection layer + architectural low-E clear-coat
    bsdf.inputs["Metallic"].default_value = 0.42 if is_shopfront else 0.55
    bsdf.inputs["Roughness"].default_value = 0.035 if is_shopfront else 0.025
    bsdf.inputs["IOR"].default_value = 1.75
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.95
    _set_coat(bsdf, weight=1.0, roughness=0.015, ior=1.80)

    # Subtle reflective emission sheen along grazing window reflections (simulates daylight sky bounce cleanly)
    if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        nt.links.new(sky_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        em_str = _insert_map_range(nt, lw.outputs["Facing"], 0.24, 0.85, 0.04 if is_shopfront else 0.08, 0.42)
        nt.links.new(em_str, bsdf.inputs["Emission Strength"])

    soft_noise = nt.nodes.new("ShaderNodeTexNoise")
    soft_noise.inputs["Scale"].default_value = 1.5
    soft_noise.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], soft_noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.022
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(soft_noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _upgrade_road_materials(mat: bpy.types.Material) -> None:
    """Add natural satin tarmac sheen (Roughness ~ 0.46..0.72) preserving crisp aggregate grain & tire ruts."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    r_inp = bsdf.inputs.get("Roughness")
    if r_inp and r_inp.is_linked:
        old_r = r_inp.links[0].from_socket
        # Map tire-track smooth vs coarse tarmac roughness (`0.34..0.58` keeps aggregate crisp while reflecting natural sky sheen)
        new_r = _insert_map_range(nt, old_r, 0.58, 0.86, 0.34, 0.58)
        nt.links.new(new_r, r_inp)
    else:
        bsdf.inputs["Roughness"].default_value = 0.44

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.68

    # Subtle satin Coat along worn center/tire tracks broken by fine tarmac aggregate (zero uniform plastic stripe!)
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    abs_u = nt.nodes.new("ShaderNodeMath")
    abs_u.operation = "ABSOLUTE"
    nt.links.new(sep_uv.outputs["X"], abs_u.inputs[0])

    pebble_break = nt.nodes.new("ShaderNodeTexNoise")
    pebble_break.noise_dimensions = "2D"
    pebble_break.inputs["Scale"].default_value = 45.0
    pebble_break.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["UV"], pebble_break.inputs["Vector"])

    coat_band = _insert_map_range(nt, abs_u.outputs["Value"], 0.14, 0.66, 0.28, 0.0)
    coat_fac = nt.nodes.new("ShaderNodeMath")
    coat_fac.operation = "MULTIPLY"
    nt.links.new(coat_band, coat_fac.inputs[0])
    nt.links.new(_insert_map_range(nt, pebble_break.outputs["Fac"], 0.30, 0.72, 0.45, 1.0), coat_fac.inputs[1])

    if "Coat Weight" in bsdf.inputs:
        nt.links.new(coat_fac.outputs["Value"], bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.28


def _upgrade_shutter_metal(mat: bpy.types.Material) -> None:
    """Turn closed corrugated shutters into bright brushed silver galvanized steel catching clean highlights."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    # Satin anodized/galvanized steel (Metallic 0.42 + crisp 1.28 silver lift keeps recessed shutters bright brushed metal!)
    bsdf.inputs["Metallic"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.82
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.55
    _set_coat(bsdf, weight=0.62, roughness=0.09)

    r_inp = bsdf.inputs.get("Roughness")
    if r_inp and r_inp.is_linked:
        old_r = r_inp.links[0].from_socket
        new_r = _insert_map_range(nt, old_r, 0.48, 0.78, 0.16, 0.34)
        nt.links.new(new_r, r_inp)
    else:
        bsdf.inputs["Roughness"].default_value = 0.24

    bc_inp = bsdf.inputs.get("Base Color")
    if bc_inp and bc_inp.is_linked:
        src = bc_inp.links[0].from_socket
        tint = nt.nodes.new("ShaderNodeMix")
        tint.data_type = "RGBA"
        tint.blend_type = "MULTIPLY"
        tint.inputs["Factor"].default_value = 1.0
        nt.links.new(src, tint.inputs["A"])
        tint.inputs["B"].default_value = (1.28, 1.30, 1.34, 1.0)
        nt.links.new(tint.outputs["Result"], bc_inp)


def _upgrade_facade_materials(mat: bpy.types.Material, is_alcove: bool) -> None:
    """Give ceramic alcove tiles glazed sheen vs rough grout, and subtle satin mineral bounce on walls."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    brick_node = next((n for n in nt.nodes if n.type == "TEX_BRICK"), None)
    if brick_node and is_alcove:
        r_tile = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.16, 0.88)
        nt.links.new(r_tile, bsdf.inputs["Roughness"])
        if "Coat Weight" in bsdf.inputs:
            c_tile = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.75, 0.0)
            nt.links.new(c_tile, bsdf.inputs["Coat Weight"])
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.08
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.65
    elif brick_node:
        r_wall = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.62, 0.94)
        nt.links.new(r_wall, bsdf.inputs["Roughness"])
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.36


def apply(cfg) -> dict:
    """Apply Layer 05 physical PBR, brushed metallic, clear-coat & Fresnel glass shaders."""
    upgraded = 0

    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.name.startswith("L03_"):
            continue
        name = mat.name

        if name == "L03_ShopGlass_Warm":
            _upgrade_fake_interior_glass(mat, is_shopfront=True)
            upgraded += 1
        elif name == "L03_WindowGlass_Tint":
            _upgrade_fake_interior_glass(mat, is_shopfront=False)
            upgraded += 1
        elif name == "L03_Road_Asphalt":
            _upgrade_road_materials(mat)
            upgraded += 1
        elif name == "L03_Shutter_Steel":
            _upgrade_shutter_metal(mat)
            upgraded += 1
        elif name.startswith("L03_Facade_"):
            _upgrade_facade_materials(mat, is_alcove=("_Alcove" in name))
            upgraded += 1
        else:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue

            if name == "L03_Metal_Dark":
                bsdf.inputs["Metallic"].default_value = 0.72
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.72
                r_inp = bsdf.inputs.get("Roughness")
                if r_inp and r_inp.is_linked:
                    new_r = _insert_map_range(mat.node_tree, r_inp.links[0].from_socket, 0.42, 0.74, 0.20, 0.36)
                    mat.node_tree.links.new(new_r, r_inp)
                else:
                    bsdf.inputs["Roughness"].default_value = 0.26
                bc_inp = bsdf.inputs.get("Base Color")
                if bc_inp and bc_inp.is_linked:
                    tint = mat.node_tree.nodes.new("ShaderNodeMix")
                    tint.data_type = "RGBA"
                    tint.blend_type = "MULTIPLY"
                    tint.inputs["Factor"].default_value = 1.0
                    mat.node_tree.links.new(bc_inp.links[0].from_socket, tint.inputs["A"])
                    tint.inputs["B"].default_value = (1.55, 1.58, 1.64, 1.0)
                    mat.node_tree.links.new(tint.outputs["Result"], bc_inp)
                _set_coat(bsdf, weight=0.35, roughness=0.14)
                upgraded += 1

            elif name in ("L03_UtilityPole_Dark", "L03_WindowFrame_Charcoal"):
                bsdf.inputs["Metallic"].default_value = 0.65
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.58
                r_inp = bsdf.inputs.get("Roughness")
                if r_inp and r_inp.is_linked:
                    new_r = _insert_map_range(mat.node_tree, r_inp.links[0].from_socket, 0.42, 0.74, 0.26, 0.46)
                    mat.node_tree.links.new(new_r, r_inp)
                upgraded += 1

            elif name == "L03_AC_Shell":
                bsdf.inputs["Metallic"].default_value = 0.28
                bsdf.inputs["Roughness"].default_value = 0.26
                _set_coat(bsdf, weight=0.65, roughness=0.12)
                upgraded += 1

            elif name == "L03_Sign_CabinetDark":
                bsdf.inputs["Metallic"].default_value = 0.74
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.62
                _set_coat(bsdf, weight=0.35, roughness=0.16)
                upgraded += 1

            elif name.endswith("_Face") or name.endswith("_FaceBand"):
                bsdf.inputs["Roughness"].default_value = 0.16
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.72
                _set_coat(bsdf, weight=0.90, roughness=0.06, ior=1.50)
                upgraded += 1

            elif name.endswith("_Rim"):
                bsdf.inputs["Roughness"].default_value = 0.08
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.85
                _set_coat(bsdf, weight=1.0, roughness=0.03, ior=1.52)
                upgraded += 1

            elif name.endswith("_Text") or name == "L03_AFrame_WhiteTxt":
                bsdf.inputs["Roughness"].default_value = 0.22
                _set_coat(bsdf, weight=0.65, roughness=0.08)
                upgraded += 1

            elif name == "L03_Bike_CrimsonFrame":
                bsdf.inputs["Metallic"].default_value = 0.58
                bsdf.inputs["Roughness"].default_value = 0.16
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.78
                _set_coat(bsdf, weight=0.95, roughness=0.05)
                upgraded += 1

            elif name in ("L03_Crates_KirinBlueRed", "L03_Bin_MunicipBlue", "L03_Bin_DarkGreen", "L03_Cone_Orange"):
                r_inp = bsdf.inputs.get("Roughness")
                if r_inp and r_inp.is_linked:
                    new_r = _insert_map_range(mat.node_tree, r_inp.links[0].from_socket, 0.42, 0.74, 0.22, 0.42)
                    mat.node_tree.links.new(new_r, r_inp)
                _set_coat(bsdf, weight=0.45, roughness=0.14)
                upgraded += 1

            elif name == "L03_Curb_Concrete":
                bsdf.inputs["Roughness"].default_value = 0.62
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.42
                upgraded += 1

    return {"layer": 5, "pbr_materials": upgraded}
