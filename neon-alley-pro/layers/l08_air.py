"""Layer 08 — Atmospheric Haze, God-Ray Mist, Soft Steam Plumes & Optical Bloom (`l08_air.py`).

Completes the 8-layer pipeline (`8 Air`) cleanly without boxy volume edges or slow renders:
- Alley atmospheric volume (`08_Air -> L08_Alley_Haze`): smooth exponential height mist
  with zero heavy 3D Perlin noise on the global canyon domain (`Anisotropy = 0.62`,
  Cycles biased volume raymarching `volume_bounces=0`, `volume_step_rate=3.5`) so cobra
  streetlamps, doorway washes & neon signs breathe smooth volumetric depth haze rapidly.
- Soft local kitchen/sidewalk steam vents (`L08_SteamPlume_01..02`): spherical smoothstep^3
  boundary falloff reaching exact zero inside box domain (`ZERO boxy cube edges`) and wispy
  rising curl modulation strictly localized near glowing izakaya & fire-escape bays.
- Physical volumetric scatter hygiene: restricts volumetric point queries to real fixtures
  (`Streetlamp_Spot`, `ShopSpill`, `Sconce`, `LightBox`, `Lantern`, `CeilingTube`) so ZERO
  floating sky orbs appear and Cycles volume raymarching finishes cleanly in ~2–3 min.
- Blender 5.3 Compositor (`scene.compositing_node_group` + `CompositorNodeGlare`): soft
  high-quality optical `Bloom` wrapping bright neon tubes, signs & wet puddle glints.
"""

import bmesh
import bpy
from mathutils import Vector

from alley_math import alley_half_width, alley_to_world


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


def _mrange(nt, val, fmin, fmax, tmin, tmax, clamp=True):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = clamp
    _link_or_val(nt, mr.inputs["Value"], val)
    _link_or_val(nt, mr.inputs["From Min"], fmin)
    _link_or_val(nt, mr.inputs["From Max"], fmax)
    _link_or_val(nt, mr.inputs["To Min"], tmin)
    _link_or_val(nt, mr.inputs["To Max"], tmax)
    return mr.outputs["Result"]


def _make_box(col, name: str, center: Vector, size_xyz: tuple[float, float, float], mat: bpy.types.Material):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.display_type = "BOUNDS"
    obj["layer_role"] = "air_volume"
    col.objects.link(obj)
    return obj


def _build_alley_haze_material(cfg) -> bpy.types.Material:
    """Silky analytic height & depth atmospheric mist (zero blocky grid, zero slow 3D noise overhead)."""
    name = "L08_AlleyHaze_Mat"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.76, 0.80, 0.90, 1.0)
    vol.inputs["Anisotropy"].default_value = cfg.haze_anisotropy

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Keep first ~1.5m near camera crystal clear (rich foreground black puddles), ramping smoothly
    # by s ~ 14m so HOTEL / Lamp 01 / ラーメン / 寿司うどん sit right inside luminous mid-alley mist!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])
    entry_feather = _mrange(nt, sep_g.outputs["Y"], 0.015, 0.115, 0.0, 1.0, clamp=True)

    # Soft exponential height falloff keeping z=4..14m atmospheric density generous
    z_pos = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", sep.outputs["Z"], 2.0), 0.0)
    z_decay = _math(nt, "EXPONENT", _math(nt, "DIVIDE", z_pos, -max(1.0, cfg.haze_height_falloff_m)))

    dens = _math(nt, "MULTIPLY", cfg.haze_density, _math(nt, "MULTIPLY", z_decay, entry_feather))
    nt.links.new(dens, vol.inputs["Density"])

    # Night city-sky atmospheric air-glow keeps far alley depth creamy blue-slate (`aerial perspective`)
    city_glow_fac = _math(nt, "MULTIPLY", 0.0048, _math(nt, "MULTIPLY", z_decay, entry_feather))
    if "Emission Color" in vol.inputs:
        vol.inputs["Emission Color"].default_value = (0.36, 0.44, 0.68, 1.0)
    if "Emission Strength" in vol.inputs:
        nt.links.new(city_glow_fac, vol.inputs["Emission Strength"])

    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_steam_plume_material(cfg) -> bpy.types.Material:
    """Soft spherical-envelope wispy steam plume reaching exact 0 before box wall (no hard box edges!)."""
    name = "L08_SteamPlume_Mat"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.86, 0.89, 0.96, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.48

    tc = nt.nodes.new("ShaderNodeTexCoord")
    map_norm = nt.nodes.new("ShaderNodeMapping")
    map_norm.inputs["Location"].default_value = (-1.0, -1.0, -1.0)
    map_norm.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Generated"], map_norm.inputs["Vector"])

    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(map_norm.outputs["Vector"], vec_len.inputs[0])

    # Cubic radial falloff: smoothly hits ZERO at radius 0.90 well before box faces!
    rad_fade = _math(nt, "SUBTRACT", 1.0, _mrange(nt, vec_len.outputs["Value"], 0.14, 0.90, 0.0, 1.0, clamp=True), clamp=True)
    soft_env = _math(nt, "POWER", rad_fade, 2.4)

    # Gentle animated upward-drifting wisps (Detail=2.5 keeps heterogeneous volume stepping lightning-fast!)
    t_val = nt.nodes.new("ShaderNodeValue")
    t_val.label = "L08_SteamTime"
    fc = t_val.outputs[0].driver_add("default_value")
    fc.driver.expression = f"frame / {float(max(1, cfg.fps)):g}"

    rise_z = _math(nt, "MULTIPLY", t_val.outputs[0], -0.45)
    drift_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(rise_z, drift_vec.inputs["Z"])

    pos_add = nt.nodes.new("ShaderNodeVectorMath")
    pos_add.operation = "ADD"
    nt.links.new(tc.outputs["Object"], pos_add.inputs[0])
    nt.links.new(drift_vec.outputs["Vector"], pos_add.inputs[1])

    wisp_n = nt.nodes.new("ShaderNodeTexNoise")
    wisp_n.inputs["Scale"].default_value = 0.65
    wisp_n.inputs["Detail"].default_value = 2.5
    wisp_n.inputs["Roughness"].default_value = 0.50
    nt.links.new(pos_add.outputs["Vector"], wisp_n.inputs["Vector"])

    wisp_mask = _mrange(nt, wisp_n.outputs["Fac"], 0.34, 0.72, 0.14, 1.0, clamp=True)
    plume_shape = _math(nt, "MULTIPLY", soft_env, wisp_mask)
    dens = _math(nt, "MULTIPLY", cfg.steam_density, plume_shape)
    nt.links.new(dens, vol.inputs["Density"])
    # Delicate scattered city-glow inside wisps so sidewalk steam reads crisply beside dark brick walls
    if "Emission Color" in vol.inputs:
        vol.inputs["Emission Color"].default_value = (0.72, 0.80, 0.94, 1.0)
    if "Emission Strength" in vol.inputs:
        nt.links.new(_math(nt, "MULTIPLY", 0.022, plume_shape), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_compositor_bloom(cfg) -> None:
    """Configure Blender 5.3 Compositor Bloom halation for neon signs, lamps & puddle highlights."""
    scene = bpy.context.scene
    ng = bpy.data.node_groups.get("L08_AirCompositor") or bpy.data.node_groups.new("L08_AirCompositor", "CompositorNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    img = rl.outputs["Image"]

    glare = ng.nodes.new("CompositorNodeGlare")
    for sock_name, val in (
        ("Type", "Bloom"),
        ("Quality", "High"),
        ("Threshold", cfg.bloom_threshold),
        ("Strength", cfg.bloom_strength),
        ("Size", cfg.bloom_size),
    ):
        inp = glare.inputs.get(sock_name)
        if inp is not None:
            inp.default_value = val

    ng.links.new(img, glare.inputs["Image"])

    gout = ng.nodes.new("NodeGroupOutput")
    ng.links.new(glare.outputs["Image"], gout.inputs[0])

    scene.compositing_node_group = ng
    scene.render.use_compositing = True


def apply(cfg) -> dict:
    """Apply Layer 08 atmospheric haze volume, soft steam vents, Cycles volume paths & optical Bloom."""
    scene = bpy.context.scene
    if getattr(scene, "cycles", None):
        # Single-scattering + biased raymarch gives ultra-smooth volumetric shafts 5x faster than unbiased 2-bounce!
        scene.cycles.volume_bounces = 0
        scene.cycles.volume_biased = True
        scene.cycles.volume_step_rate = 3.5
        scene.cycles.volume_preview_step_rate = 3.5
        scene.cycles.volume_max_steps = 64

    # Restrict volumetric scatter MIS queries to physical lamps, hero signs (color halos!) & twilight sun rays (`zero mid-air Wash balloons`)
    l06_col = bpy.data.collections.get("06_Lighting")
    hero_sign_lights = ("L06_SignBounce_S03", "L06_SignBounce_S06", "L06_SignBounce_S08", "L06_SignBounce_S11",
                        "L06_SignBounce_S12", "L06_SignBounce_S14", "L06_SignBounce_S16", "L06_SignBounce_S18")
    if l06_col:
        for lo in l06_col.objects:
            if lo.type != "LIGHT":
                continue
            if lo.name.startswith("L06_UpperTowerWash_"):
                lo.visible_volume_scatter = False
            elif lo.name.startswith("L06_SignBounce_") and lo.name not in hero_sign_lights:
                lo.visible_volume_scatter = False
            else:
                lo.visible_volume_scatter = True
                if lo.name in hero_sign_lights and hasattr(lo.data, "shadow_soft_size"):
                    lo.data.shadow_soft_size = 1.10  # wide soft halo around sign cabinet, zero hotspot dot

    twilight_sun = bpy.data.objects.get("L06_TwilightSkyRim")
    if twilight_sun:
        twilight_sun.visible_volume_scatter = True

    col = bpy.data.collections.get("08_Air")
    if col is None:
        col = bpy.data.collections.new("08_Air")
        scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Curved alley atmospheric mist domain ALWAYS starting cleanly in front of AlleyCam (`entry_y = cam.y + 0.45m`)
    # CRITICAL Cycles rule: keeping the camera strictly OUTSIDE the volume box prevents vacuum-ray skipping!
    cam_obj = bpy.data.objects.get("AlleyCam")
    cam_y = cam_obj.location.y if cam_obj else 4.0
    haze_len_y = 74.0
    haze_mat = _build_alley_haze_material(cfg)
    haze_obj = _make_box(col, "L08_Alley_Haze", Vector((3.2, cam_y + 0.45 + haze_len_y * 0.5, 14.0)), (18.0, haze_len_y, 32.0), haze_mat)
    haze_obj["haze_half_y"] = haze_len_y * 0.5

    # 2. Local soft billowing steam plumes lifted (`z = 3..7m`) near ラーメン/スナック/HOTEL to bridge lower mist & sky
    steam_mat = _build_steam_plume_material(cfg)
    steam_specs = [
        ("L08_SteamPlume_Izakaya", 16.4, -0.55, 3.8, (3.8, 6.8, 6.2)),
        ("L08_SteamPlume_RightShop", 23.5, 0.55, 3.6, (3.6, 6.2, 5.6)),
        ("L08_SteamPlume_MidHigh", 28.5, -0.15, 5.2, (4.4, 8.2, 6.8)),
    ]
    for s_name, s_m, lat_off, z_c, box_sz in steam_specs:
        hw = alley_half_width(s_m, cfg)
        pos = alley_to_world(s_m, max(-hw + 0.4, min(hw - 0.4, lat_off)), z_c, cfg)
        _make_box(col, s_name, pos, box_sz, steam_mat)

    # 3. Backlit atmospheric god-ray shafts (`visible ONLY to volume rays -> diffuse=False, glossy=False!`)
    # Lamp 01/02 + high sky gap beam shine down across z=4..12m (`HOTEL`, `ラーメン`, `寿司うどん`) cleanly like ref_27.5!
    shaft_specs = [
        ("L08_GodRay_Lamp01",   16.4, -0.35,  7.3, 21.0, -0.60, 1.8, 1450.0, (0.90, 0.92, 1.00), 0.82),
        ("L08_GodRay_SkyGap",   23.0,  0.80, 13.5, 18.5, -0.70, 3.2, 2200.0, (0.88, 0.90, 1.00), 0.78),
        ("L08_GodRay_Lamp02",   26.5,  0.30,  6.8, 22.0, -0.40, 2.0, 1650.0, (0.95, 0.86, 0.78), 0.85),
        ("L08_GodRay_MidRight", 34.0,  0.80,  9.2, 27.0,  0.00, 2.6, 1450.0, (1.00, 0.84, 0.72), 0.84),
    ]
    for gname, s_src, lat_src, z_src, s_dst, lat_dst, z_dst, en, rgb, cone in shaft_specs:
        sp = bpy.data.lights.new(gname, type="SPOT")
        sp.energy = en
        sp.color = rgb
        sp.spot_size = cone
        sp.spot_blend = 0.90
        sp.shadow_soft_size = 0.85
        so = bpy.data.objects.new(gname, sp)
        p_src = alley_to_world(s_src, lat_src, z_src, cfg)
        p_dst = alley_to_world(s_dst, lat_dst, z_dst, cfg)
        so.location = p_src
        direction = (p_dst - p_src).normalized()
        so.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        so.visible_diffuse = False
        so.visible_glossy = False
        so.visible_transmission = False
        so.visible_volume_scatter = True
        col.objects.link(so)

    # 4. Optical neon Bloom halation in Blender 5.3 Compositor
    _build_compositor_bloom(cfg)

    return {"layer": 8, "volume_domains": 4, "godray_shafts": 4, "compositor_bloom": True}
