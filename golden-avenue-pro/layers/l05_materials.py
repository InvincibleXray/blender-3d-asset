"""Layer 05 — Physical PBR Materials, Mirror Curtain Glass, Brushed Metals & Satin Asphalt (`l05_materials.py`).

Upgrades Stage 4 procedural textures (`04_Texture`) to full physically based surface response
matching reference frame `f_13.5.png` (`5 Materials`):
- `R02` (`L03_R02_ForestGreen`): luminous icy-mint architectural low-E mirror glass (`Roughness 0.018`,
  `Coat 1.0`, crisp opposite-facade reflections & dark charcoal mullions).
- `R01` / upper `L03_Glass_DarkTint`: double-pane architectural specular glazing (`Roughness 0.018`, `Coat 1.0`).
- Streetpoles, signals, guardrails (`L03_Pole_Silver`, `L03_Rail_GalvSteel`): true brushed metallic steel
  (`Metallic 0.84`, `Roughness 0.22`) catching dark canyon walls & bright sky rim highlights.
- Asphalt (`L03_Road_Asphalt`): satin sealed bitumen sheen along worn tire tracks (`Roughness 0.30..0.62`,
  pebble-broken subtle `Coat`) preserving razor-sharp mineral aggregate grit.
- Galvanized shutters, oiled cast-iron grates, honed stone pavers, glossy laminated acrylic signs & enamel props.
"""

import bpy


def _insert_map_range(nt: bpy.types.NodeTree, src_sock, in_min: float, in_max: float, out_min: float, out_max: float):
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


def _tint_base_color(nt: bpy.types.NodeTree, bsdf: bpy.types.Node, mult_rgba: tuple[float, float, float, float]) -> None:
    bc_inp = bsdf.inputs.get("Base Color")
    if not bc_inp:
        return
    if bc_inp.is_linked:
        src = bc_inp.links[0].from_socket
        tint = nt.nodes.new("ShaderNodeMix")
        tint.data_type = "RGBA"
        tint.blend_type = "MULTIPLY"
        tint.inputs["Factor"].default_value = 1.0
        nt.links.new(src, tint.inputs["A"])
        tint.inputs["B"].default_value = mult_rgba
        nt.links.new(tint.outputs["Result"], bc_inp)
    else:
        c = bc_inp.default_value
        bc_inp.default_value = (c[0] * mult_rgba[0], c[1] * mult_rgba[1], c[2] * mult_rgba[2], c[3])


def _upgrade_green_curtain_pbr(mat: bpy.types.Material) -> None:
    """R02 hero curtain wall: bright pale icy-mint low-E mirror glass (`f_13.5.png`) + matte charcoal mullions."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    _tint_base_color(nt, bsdf, (2.75, 3.25, 2.95, 1.0))

    brick_node = next((n for n in nt.nodes if n.type == "TEX_BRICK"), None)
    if brick_node:
        r_sock = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.042, 0.52)
        nt.links.new(r_sock, bsdf.inputs["Roughness"])
        if "Metallic" in bsdf.inputs:
            m_sock = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.42, 0.28)
            nt.links.new(m_sock, bsdf.inputs["Metallic"])
        if "Coat Weight" in bsdf.inputs:
            c_sock = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 1.0, 0.14)
            nt.links.new(c_sock, bsdf.inputs["Coat Weight"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.045
        bsdf.inputs["Metallic"].default_value = 0.42
        _set_coat(bsdf, weight=1.0, roughness=0.015, ior=1.95)

    # Subtle grazing pale mint low-E sky bounce on upper glass panes matching `f_13.5.png`
    if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        bsdf.inputs["Emission Color"].default_value = (0.34, 0.46, 0.40, 1.0)
        em_sock = _insert_map_range(nt, lw.outputs["Facing"], 0.25, 0.85, 0.02, 0.14)
        if brick_node:
            glass_only = _insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 0.5, 1.0, 0.0)
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(em_sock, mul.inputs[0])
            nt.links.new(glass_only, mul.inputs[1])
            nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
        else:
            nt.links.new(em_sock, bsdf.inputs["Emission Strength"])

    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.95
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.018
    if "Coat IOR" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.95
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 1.0


def _upgrade_asphalt_pbr(mat: bpy.types.Material) -> None:
    """Weathered slate-grey satin asphalt sheen along worn tire tracks (`0.22..0.54`) preserving crisp pebble grit."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    _tint_base_color(nt, bsdf, (2.10, 2.12, 2.16, 1.0))

    r_inp = bsdf.inputs.get("Roughness")
    if r_inp and r_inp.is_linked:
        old_r = r_inp.links[0].from_socket
        nt.links.new(_insert_map_range(nt, old_r, 0.54, 0.96, 0.22, 0.54), r_inp)
    else:
        bsdf.inputs["Roughness"].default_value = 0.34

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.78

    # Satin coat along tire lanes broken by pebble noise so road reflects cool sky sheen naturally
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pebble = nt.nodes.new("ShaderNodeTexNoise")
    pebble.inputs["Scale"].default_value = 34.0
    pebble.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], pebble.inputs["Vector"])

    if "Coat Weight" in bsdf.inputs:
        nt.links.new(_insert_map_range(nt, pebble.outputs["Fac"], 0.30, 0.72, 0.10, 0.44), bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.18


def _upgrade_metal_pbr(mat: bpy.types.Material, metallic: float, r_min: float, r_max: float, coat: float = 0.35, tint=None) -> None:
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return

    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.80
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.35

    r_inp = bsdf.inputs.get("Roughness")
    if r_inp and r_inp.is_linked:
        old_r = r_inp.links[0].from_socket
        nt.links.new(_insert_map_range(nt, old_r, 0.35, 0.85, r_min, r_max), r_inp)
    else:
        bsdf.inputs["Roughness"].default_value = 0.5 * (r_min + r_max)

    if tint is not None:
        _tint_base_color(nt, bsdf, tint)
    _set_coat(bsdf, weight=coat, roughness=0.08)


def _upgrade_glass_pbr(mat: bpy.types.Material, rough: float = 0.018, coat: float = 1.0, metallic: float = 0.16) -> None:
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.96
    _set_coat(bsdf, weight=coat, roughness=0.012, ior=1.75)


def _upgrade_marutoku_storefront(mat: bpy.types.Material) -> None:
    """Refine `L03_Glass_Storefront` into fine miniature supermarket aisles behind glossy store glass (`f_13.5.png`)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    for n in nt.nodes:
        if n.type == "TEX_BRICK":
            n.inputs["Scale"].default_value = 2.25
            n.inputs["Brick Width"].default_value = 0.11
            n.inputs["Row Height"].default_value = 0.20
            n.inputs["Mortar Size"].default_value = 0.018
            n.inputs["Mortar"].default_value = (0.12, 0.12, 0.13, 1.0)
        elif n.type == "TEX_VORONOI":
            n.inputs["Scale"].default_value = 19.5

    _tint_base_color(nt, bsdf, (0.64, 0.64, 0.64, 1.0))
    _upgrade_glass_pbr(mat, rough=0.022, coat=1.0, metallic=0.06)
    if "Emission Strength" in bsdf.inputs and bsdf.inputs["Emission Strength"].is_linked:
        src_em = bsdf.inputs["Emission Strength"].links[0].from_socket
        if src_em.node.type == "MATH":
            src_em.node.inputs[1].default_value = 0.10


def apply(cfg) -> dict:
    """Apply Layer 05 physical PBR material response across all Stage 3/4 `L03_*` materials."""
    upgraded = 0

    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.name.startswith("L03_"):
            continue
        nm = mat.name
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue

        if nm == "L03_R02_ForestGreen":
            _upgrade_green_curtain_pbr(mat)
            upgraded += 1
        elif nm == "L03_Road_Asphalt":
            _upgrade_asphalt_pbr(mat)
            upgraded += 1
        elif nm == "L03_Glass_DarkTint":
            _upgrade_glass_pbr(mat, rough=0.018, coat=1.0, metallic=0.16)
            upgraded += 1
        elif nm == "L03_Glass_Storefront":
            _upgrade_marutoku_storefront(mat)
            upgraded += 1
        elif nm in ("L03_Shop_ActiveCafe", "L03_Vending_Showcase"):
            if nm == "L03_Shop_ActiveCafe":
                _tint_base_color(mat.node_tree, bsdf, (1.35, 1.28, 1.18, 1.0))
            _upgrade_glass_pbr(mat, rough=0.022, coat=0.95, metallic=0.05)
            upgraded += 1
        elif nm == "L03_Pole_Silver":
            _upgrade_metal_pbr(mat, metallic=0.66, r_min=0.22, r_max=0.30, coat=0.45, tint=(1.22, 1.12, 1.02, 1.0))
            upgraded += 1
        elif nm == "L03_SubPole_Chrome":
            _upgrade_metal_pbr(mat, metallic=0.78, r_min=0.16, r_max=0.24, coat=0.55, tint=(1.46, 1.48, 1.52, 1.0))
            upgraded += 1
        elif nm == "L03_Rail_GalvSteel":
            _upgrade_metal_pbr(mat, metallic=0.60, r_min=0.22, r_max=0.32, coat=0.48, tint=(2.55, 2.02, 1.58, 1.0))
            upgraded += 1
        elif nm == "L03_Iron_Cast":
            _upgrade_metal_pbr(mat, metallic=0.68, r_min=0.24, r_max=0.34, coat=0.36, tint=(2.35, 2.35, 2.38, 1.0))
            upgraded += 1
        elif nm == "L03_Shop_R02_Facade":
            _upgrade_metal_pbr(mat, metallic=0.45, r_min=0.22, r_max=0.32, coat=0.52, tint=(1.95, 1.98, 2.02, 1.0))
            upgraded += 1
        elif nm == "L03_Shutter_Metal":
            _upgrade_metal_pbr(mat, metallic=0.60, r_min=0.24, r_max=0.36, coat=0.48, tint=(1.28, 1.30, 1.32, 1.0))
            upgraded += 1
        elif nm == "L03_R03_GroundWood":
            _tint_base_color(mat.node_tree, bsdf, (1.35, 1.24, 1.14, 1.0))
            bsdf.inputs["Roughness"].default_value = 0.36
            _set_coat(bsdf, weight=0.38, roughness=0.14)
            upgraded += 1
        elif nm in ("L03_R01_Charcoal", "L03_Skyline_DarkSteel"):
            _upgrade_metal_pbr(mat, metallic=0.65, r_min=0.22, r_max=0.32, coat=0.45, tint=(1.35, 1.38, 1.42, 1.0))
            upgraded += 1
        elif nm in ("L03_Skyline_WarmStone", "L03_Skyline_CoolSlate", "L03_R_SandTaupe"):
            brick_node = next((n for n in mat.node_tree.nodes if n.type == "TEX_BRICK"), None)
            if brick_node:
                mat.node_tree.links.new(_insert_map_range(mat.node_tree, brick_node.outputs["Fac"], 0.0, 1.0, 0.03, 0.78), bsdf.inputs["Roughness"])
                if "Coat Weight" in bsdf.inputs:
                    mat.node_tree.links.new(_insert_map_range(mat.node_tree, brick_node.outputs["Fac"], 0.0, 1.0, 0.85, 0.0), bsdf.inputs["Coat Weight"])
            upgraded += 1
        elif nm.startswith("L03_Paver_") or nm in ("L03_Sidewalk_Base", "L03_Curb_Granite"):
            _tint_base_color(mat.node_tree, bsdf, (1.42, 1.39, 1.34, 1.0))
            bsdf.inputs["Roughness"].default_value = 0.50 if nm != "L03_Curb_Granite" else 0.46
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.54
            upgraded += 1
        elif nm in ("L03_RoadPaint_Yellow", "L03_RoadPaint_White", "L03_Tactile_Ochre"):
            bsdf.inputs["Roughness"].default_value = 0.48 if nm != "L03_Tactile_Ochre" else 0.64
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.45
            upgraded += 1
        elif nm.startswith("L03_Tex_") or nm.startswith("L03_Sign_") or nm.startswith("L03_Decal_") or nm.startswith("L03_Accent_") or nm in ("L03_Signal_Red", "L03_Signal_Green", "L03_Lamp_Diffuser"):
            _tint_base_color(mat.node_tree, bsdf, (1.28, 1.28, 1.28, 1.0))
            bsdf.inputs["Roughness"].default_value = 0.12
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.80
            _set_coat(bsdf, weight=0.92, roughness=0.035, ior=1.54)
            if (nm == "L03_Tex_Marutoku" or nm.startswith("L03_Decal_Blade_")) and "Emission Color" in bsdf.inputs:
                bc_inp = bsdf.inputs.get("Base Color")
                if bc_inp and bc_inp.is_linked:
                    mat.node_tree.links.new(bc_inp.links[0].from_socket, bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = 0.08
            upgraded += 1
        elif nm in ("L03_Vending_Blue", "L03_Vending_White", "L03_Cone_Orange", "L03_Awning_Crimson") or nm.startswith("L03_Crate_"):
            _tint_base_color(mat.node_tree, bsdf, (1.28, 1.28, 1.28, 1.0))
            bsdf.inputs["Metallic"].default_value = 0.28 if nm.startswith("L03_Vending_") else 0.05
            bsdf.inputs["Roughness"].default_value = 0.18
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.74
            _set_coat(bsdf, weight=0.85, roughness=0.05)
            upgraded += 1
        else:
            # Remaining concrete facades (`R03`, `R04`, `R05`, `L01..L05`, `Overpass`)
            bsdf.inputs["Roughness"].default_value = 0.74
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.36
            upgraded += 1

    return {"layer": 5, "pbr_materials_upgraded": upgraded}
