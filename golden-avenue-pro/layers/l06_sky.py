"""Layer 06 — Path-Traced 3D Volumetric Clouds, Sky Dome & Reflections (`l06_sky.py`).

Matches reference frame `f_15.5.png` (`6 Sky · sk_scene.py 3 cloud layers · path traced`):
- **Layer 1 (Upper Diagonal `/` Cirrus & Cobalt-Cerulean Dome):** Clean procedural sky dome with deep
  cerulean-cobalt zenith (`zero washed grey haze`) and feathered bright diagonal `/` cirrus streaks.
- **Layer 2 & Layer 3 (True 3D Path-Traced `Principled Volume` Clouds in `06_Sky_3DClouds`):**
  Real 3D volumetric cloud domains placed at `D ~ 370-420m` behind the skyline towers (`cam.clip_end = 1500m`),
  sculpted with domain-warped 10-lobe cauliflower 3D SDF + multi-octave FBM noise turbulence, `Anisotropy = 0.62`,
  and `cycles.volume_bounces = 3` multiple scattering. Illuminated exclusively via Blender 5.3 `light_linking`
  (`L06_CloudVolumeSun` + `L06_CloudSkyFill`) for genuine 3D volumetric self-shadowing (cool slate bellies vs
  radiant apricot-gold backlit edges) without casting premature shadows onto the Stage 6 avenue.
- **Stage 6 Street & Reflections:** Preserves under-overpass dusk continuity, skyline depth separation,
  matte-satin asphalt (`Roughness 0.34..0.62`, `Coat 0.03..0.20`), and calm `R02`/`R01` curtain glass.
"""

import math
import bpy
from mathutils import Vector

from avenue_math import avenue_to_world
from layers.l01_blockout import ensure_collection


def _mix_rgba(nt, blend_type: str, factor, col_a, col_b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    if isinstance(factor, (int, float)):
        m.inputs["Factor"].default_value = float(factor)
    else:
        nt.links.new(factor, m.inputs["Factor"])
    if isinstance(col_a, tuple):
        m.inputs["A"].default_value = col_a
    else:
        nt.links.new(col_a, m.inputs["A"])
    if isinstance(col_b, tuple):
        m.inputs["B"].default_value = col_b
    else:
        nt.links.new(col_b, m.inputs["B"])
    return m.outputs["Result"]


def _vec_math(nt, op: str, a, b=None):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = op
    if isinstance(a, (tuple, list)):
        n.inputs[0].default_value = tuple(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (tuple, list)):
            n.inputs[1].default_value = tuple(b)
        elif isinstance(b, (int, float)):
            n.inputs["Scale"].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs["Vector"] if "Vector" in n.outputs else n.outputs["Value"]


def _vec_len(nt, vec_sock):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = "LENGTH"
    nt.links.new(vec_sock, n.inputs[0])
    return n.outputs["Value"]


def _math_op(nt, op: str, a, b=None, clamp: bool = False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _dot_vec(nt, vec_sock, unit_xyz: tuple[float, float, float]):
    d = nt.nodes.new("ShaderNodeVectorMath")
    d.operation = "DOT_PRODUCT"
    d.inputs[1].default_value = unit_xyz
    nt.links.new(vec_sock, d.inputs[0])
    return d.outputs["Value"]


def _insert_map_range(nt, src_sock, in_min: float, in_max: float, out_min: float, out_max: float):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = in_min
    mr.inputs["From Max"].default_value = in_max
    mr.inputs["To Min"].default_value = out_min
    mr.inputs["To Max"].default_value = out_max
    nt.links.new(src_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _tint_material_albedo(mat: bpy.types.Material, mult_rgba: tuple[float, float, float, float]) -> None:
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    bc = bsdf.inputs.get("Base Color")
    if bc and bc.is_linked:
        tint = nt.nodes.new("ShaderNodeMix")
        tint.data_type = "RGBA"
        tint.blend_type = "MULTIPLY"
        tint.inputs["Factor"].default_value = 1.0
        nt.links.new(bc.links[0].from_socket, tint.inputs["A"])
        tint.inputs["B"].default_value = mult_rgba
        nt.links.new(tint.outputs["Result"], bc)


def _build_world_sky(cfg, max_layer: int = 6) -> None:
    """Build crisp cobalt-cerulean sky dome + Layer 1 diagonal cirrus (`3D cumulus float separately`)."""
    scene = bpy.context.scene
    world = bpy.data.worlds.get("AvenueWorld") or bpy.data.worlds.new("AvenueWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.56

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ray_dir = nt.nodes.new("ShaderNodeVectorMath")
    ray_dir.operation = "SCALE"
    ray_dir.inputs["Scale"].default_value = -1.0
    nt.links.new(geom.outputs["Incoming"], ray_dir.inputs[0])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ray_dir.outputs["Vector"], sep.inputs["Vector"])

    # Morning horizon scatter direction (`~18.0 deg`, warm sunset glow behind `hero_gap_tower` & `専用`)
    az_sun = math.radians(18.0)
    sun_vec = Vector((math.sin(az_sun), math.cos(az_sun), 0.16)).normalized()
    fwd_v = Vector((math.sin(math.radians(29.5)), math.cos(math.radians(29.5)), 0.0)).normalized()
    right_v = Vector((fwd_v.y, -fwd_v.x, 0.0)).normalized()

    dot_sun = _dot_vec(nt, ray_dir.outputs["Vector"], (sun_vec.x, sun_vec.y, sun_vec.z))
    sun_glow = _insert_map_range(nt, dot_sun, 0.72, 0.992, 0.0, 1.0)

    # 1. Clean Cobalt-Cerulean Sky Dome (high dynamic range backdrop behind 3D volumetric clouds)
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = sky_ramp.color_ramp
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.38, 0.36, 0.32, 1.0)
    cr.elements[1].position = 0.54
    cr.elements[1].color = (0.12, 0.27, 0.61, 1.0)
    e_lo = cr.elements.new(0.08)
    e_lo.color = (0.50, 0.64, 0.85, 1.0)
    e_mi = cr.elements.new(0.20)
    e_mi.color = (0.24, 0.45, 0.78, 1.0)
    e_hi = cr.elements.new(0.36)
    e_hi.color = (0.15, 0.32, 0.67, 1.0)
    nt.links.new(_math_op(nt, "MAXIMUM", sep.outputs["Z"], 0.0), sky_ramp.inputs["Fac"])

    hor_fade = _math_op(
        nt, "SUBTRACT", 1.0,
        _math_op(nt, "MULTIPLY", _math_op(nt, "MAXIMUM", sep.outputs["Z"], 0.0), 4.2, clamp=True),
        clamp=True,
    )
    mie_mask = _math_op(nt, "MULTIPLY", _math_op(nt, "POWER", sun_glow, 1.7), hor_fade)
    sky_col = _mix_rgba(nt, "ADD", mie_mask, sky_ramp.outputs["Color"], (0.76, 0.48, 0.20, 1.0))

    # 2. Cloud Layer 1 — Perspective-projected straight diagonal `/` Cirrus Plumes (`upper sky`)
    u_sky = _dot_vec(nt, ray_dir.outputs["Vector"], (right_v.x, right_v.y, 0.0))
    f_sky = _dot_vec(nt, ray_dir.outputs["Vector"], (fwd_v.x, fwd_v.y, 0.0))
    persp_d = _math_op(nt, "MAXIMUM", f_sky, 0.25)
    u_plane = _math_op(nt, "DIVIDE", u_sky, persp_d)
    v_plane = _math_op(nt, "DIVIDE", sep.outputs["Z"], persp_d)
    dome_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_plane, dome_uv.inputs["X"])
    nt.links.new(v_plane, dome_uv.inputs["Y"])

    map_c1 = nt.nodes.new("ShaderNodeMapping")
    map_c1.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(34.0))
    map_c1.inputs["Scale"].default_value = (0.85, 8.80, 1.0)
    map_c1.inputs["Location"].default_value = (0.18, 0.55, 0.0)
    nt.links.new(dome_uv.outputs["Vector"], map_c1.inputs["Vector"])

    n_c1 = nt.nodes.new("ShaderNodeTexNoise")
    n_c1.inputs["Scale"].default_value = 1.65
    n_c1.inputs["Detail"].default_value = 12.0
    n_c1.inputs["Roughness"].default_value = 0.56
    n_c1.inputs["Distortion"].default_value = 0.35
    nt.links.new(map_c1.outputs["Vector"], n_c1.inputs["Vector"])

    r_c1 = nt.nodes.new("ShaderNodeValToRGB")
    r_c1.color_ramp.elements[0].position = 0.55
    r_c1.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_c1.color_ramp.elements[1].position = 0.79
    r_c1.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(n_c1.outputs["Fac"], r_c1.inputs["Fac"])

    z_c1 = _insert_map_range(nt, sep.outputs["Z"], 0.16, 0.34, 0.0, 1.0)
    c1_alpha = _math_op(nt, "MULTIPLY", r_c1.outputs["Color"], z_c1, clamp=True)
    c1_tint = _mix_rgba(nt, "MIX", sun_glow, (0.98, 0.99, 1.04, 1.0), (1.42, 1.24, 1.00, 1.0))
    sky_col = _mix_rgba(nt, "MIX", c1_alpha, sky_col, c1_tint)

    # Under-overpass dusk continuity (`z < 0.075` stays dark urban mist behind bridge)
    under_bridge_sky = _insert_map_range(nt, sep.outputs["Z"], 0.025, 0.082, 0.0, 1.0)
    sky_col = _mix_rgba(nt, "MIX", under_bridge_sky, (0.10, 0.10, 0.12, 1.0), sky_col)

    nt.links.new(sky_col, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _build_3d_cloud_volume_material(
    mat_name: str,
    lobes: list[tuple[float, float, float, float, float, float]],
    density_scale: float = 0.24,
    warp_amp: float = 1.55,
    fine_amp: float = 0.68,
    noise_seed_offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Material:
    """Create a craggy, turbulent 3D SDF `Principled Volume` cloud material with carved cauliflower crevices."""
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Anisotropy"].default_value = 0.64
    if "Absorption Color" in pv.inputs:
        pv.inputs["Absorption Color"].default_value = (0.84, 0.87, 0.94, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    p_obj = tc.outputs["Object"]  # Normalized [-1, +1]^3 local bounding box coordinates

    # Subtle internal albedo shift (`0.98..0.74` avoids whiteout so bright backlit regions stay rich peach-gold!)
    sep_col = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p_obj, sep_col.inputs["Vector"])
    warm_zone = _insert_map_range(nt, sep_col.outputs["Z"], -0.45, 0.35, 1.0, 0.0)
    cloud_albedo = _mix_rgba(nt, "MIX", warm_zone, (0.90, 0.92, 0.97, 1.0), (0.98, 0.87, 0.74, 1.0))
    nt.links.new(cloud_albedo, pv.inputs["Color"])

    # High-amplitude 3D FBM domain warp breaks spherical silhouettes into craggy cauliflower turrets
    n_coarse = nt.nodes.new("ShaderNodeTexNoise")
    n_coarse.noise_dimensions = "3D"
    n_coarse.inputs["Scale"].default_value = 2.65
    n_coarse.inputs["Detail"].default_value = 10.0
    n_coarse.inputs["Roughness"].default_value = 0.65
    n_coarse.inputs["Distortion"].default_value = 0.35
    nt.links.new(_vec_math(nt, "ADD", p_obj, noise_seed_offset), n_coarse.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.noise_dimensions = "3D"
    n_fine.inputs["Scale"].default_value = 6.80
    n_fine.inputs["Detail"].default_value = 12.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(_vec_math(nt, "ADD", p_obj, (noise_seed_offset[0] + 7.3, 1.9, -3.1)), n_fine.inputs["Vector"])

    disp_c = _vec_math(nt, "SCALE", _vec_math(nt, "SUBTRACT", n_coarse.outputs["Color"], (0.5, 0.5, 0.5)), warp_amp)
    disp_f = _vec_math(nt, "SCALE", _vec_math(nt, "SUBTRACT", n_fine.outputs["Color"], (0.5, 0.5, 0.5)), fine_amp)
    p_warped = _vec_math(nt, "ADD", p_obj, _vec_math(nt, "ADD", disp_c, disp_f))

    # Multi-lobe turbulent 3D cloud core: `max_i(1 - ||(P_w - c_i) / r_i||)`
    max_sdf = None
    for cx, cy, cz, rx, ry, rz in lobes:
        delta = _vec_math(nt, "SUBTRACT", p_warped, (cx, cy, cz))
        scaled = _vec_math(nt, "MULTIPLY", delta, (1.0 / rx, 1.0 / ry, 1.0 / rz))
        dist = _vec_len(nt, scaled)
        lobe_val = _math_op(nt, "SUBTRACT", 1.0, dist, clamp=True)
        max_sdf = lobe_val if max_sdf is None else _math_op(nt, "MAXIMUM", max_sdf, lobe_val)

    # Secondary Worley/Voronoi cauliflower billow ridges + deep fractal erosion (`zero smooth fog balls!`)
    vor_puffs = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_puffs.voronoi_dimensions = "3D"
    vor_puffs.feature = "F1"
    vor_puffs.inputs["Scale"].default_value = 4.6
    nt.links.new(p_warped, vor_puffs.inputs["Vector"])

    n_erode = nt.nodes.new("ShaderNodeTexNoise")
    n_erode.noise_dimensions = "3D"
    n_erode.inputs["Scale"].default_value = 9.5
    n_erode.inputs["Detail"].default_value = 12.0
    n_erode.inputs["Roughness"].default_value = 0.74
    nt.links.new(p_warped, n_erode.inputs["Vector"])

    carve = _math_op(
        nt, "ADD",
        _math_op(nt, "MULTIPLY", vor_puffs.outputs["Distance"], 0.22),
        _math_op(nt, "MULTIPLY", _insert_map_range(nt, n_erode.outputs["Fac"], 0.32, 0.74, 0.0, 1.0), 0.34),
    )
    eroded_sdf = _math_op(nt, "SUBTRACT", max_sdf, carve, clamp=True)

    # Smooth taper inside cube boundary (`0.78..0.97 -> 1..0`)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p_obj, sep.inputs["Vector"])
    abs_x = _math_op(nt, "ABSOLUTE", sep.outputs["X"])
    abs_y = _math_op(nt, "ABSOLUTE", sep.outputs["Y"])
    abs_z = _math_op(nt, "ABSOLUTE", sep.outputs["Z"])
    max_axis = _math_op(nt, "MAXIMUM", abs_x, _math_op(nt, "MAXIMUM", abs_y, abs_z))
    box_fade = _insert_map_range(nt, max_axis, 0.78, 0.97, 1.0, 0.0)

    # Crisp outer edge + NON-UNIFORM 3D internal density ridges (gives deep internal sub-puff contrast in bright regions!)
    core_density = _insert_map_range(nt, eroded_sdf, 0.14, 0.34, 0.0, density_scale)
    n_internal = nt.nodes.new("ShaderNodeTexNoise")
    n_internal.noise_dimensions = "3D"
    n_internal.inputs["Scale"].default_value = 5.2
    n_internal.inputs["Detail"].default_value = 12.0
    n_internal.inputs["Roughness"].default_value = 0.68
    nt.links.new(p_warped, n_internal.inputs["Vector"])
    inner_mod = _insert_map_range(nt, n_internal.outputs["Fac"], 0.34, 0.72, 0.35, 1.0)
    sculpted_density = _math_op(nt, "MULTIPLY", core_density, inner_mod)
    final_density = _math_op(nt, "MULTIPLY", sculpted_density, box_fade)

    nt.links.new(final_density, pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_3d_clouds(cfg) -> bpy.types.Collection:
    """Create real 3D volumetric cloud clusters in `06_Sky_3DClouds` behind the skyline towers."""
    cloud_col = ensure_collection("06_Sky_3DClouds")
    for obj in list(cloud_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    cam = bpy.context.scene.camera
    if cam and cam.data:
        cam.data.clip_end = max(1500.0, cam.data.clip_end)

    cyc = bpy.context.scene.cycles
    cyc.volume_bounces = 3
    if hasattr(cyc, "volume_step_rate"):
        cyc.volume_step_rate = 1.25
    if hasattr(cyc, "volume_preview_step_rate"):
        cyc.volume_preview_step_rate = 1.25
    cyc.volume_max_steps = 256

    def _spawn_volume_domain(name: str, loc: tuple, rot_deg: tuple, scale: tuple, mat: bpy.types.Material):
        mesh_name = f"{name}_Mesh"
        old_m = bpy.data.meshes.get(mesh_name)
        if old_m:
            bpy.data.meshes.remove(old_m)
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=loc)
        ob = bpy.context.active_object
        ob.name = name
        ob.data.name = mesh_name
        ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        ob.scale = scale
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        cloud_col.objects.link(ob)
        ob.data.materials.append(mat)
        ob.visible_shadow = True
        return ob

    # 1. Layer 3 Hero Cumulus Massif (`arch from L05/left_flank_tower gap across hero_gap_tower up to 専用`)
    # Lowered Z center (`122m`, height `192m`) fills lower gap behind towers cleanly without empty seam!
    hero_lobes = [
        # Lower-left sunlit base peeking right behind L05 & left_flank_tower
        (-0.36, -0.06, -0.38, 0.34, 0.42, 0.32),
        (-0.16,  0.04, -0.24, 0.34, 0.44, 0.32),
        (-0.24, -0.10, -0.05, 0.28, 0.38, 0.26),
        # Central craggy cauliflower tower rising above `hero_gap_tower` left shoulder
        ( 0.02, -0.02,  0.02, 0.34, 0.46, 0.36),
        ( 0.14,  0.08,  0.22, 0.30, 0.40, 0.32),
        (-0.08,  0.10,  0.24, 0.24, 0.36, 0.24),
        # Upper-right shadowed slate-blue dome climbing behind `専用`
        ( 0.30,  0.02,  0.34, 0.32, 0.44, 0.32),
        ( 0.44, -0.06,  0.42, 0.26, 0.38, 0.26),
        ( 0.26, -0.12, -0.06, 0.26, 0.36, 0.26),
        # Foreground fragmented wisps & bottom pockets
        ( 0.04, -0.20, -0.34, 0.26, 0.34, 0.22),
        ( 0.18, -0.18,  0.12, 0.22, 0.32, 0.22),
    ]
    mat_hero = _build_3d_cloud_volume_material(
        "L06_Vol_HeroCumulus",
        lobes=hero_lobes,
        density_scale=0.22,
        warp_amp=1.55,
        fine_amp=0.68,
        noise_seed_offset=(1.2, 4.5, -2.1),
    )
    _spawn_volume_domain(
        "L06_Cloud_HeroCumulus",
        loc=(82.0, 368.0, 118.0),
        rot_deg=(0.0, 0.0, -24.0),
        scale=(128.0, 62.0, 96.0),
        mat=mat_hero,
    )

    # 2. Layer 2 Torn Mid-Sky 3D Cloud Fragments (only crisp delicate sunlit wisps near upper-right arch)
    wisp_lobes = [
        ( 0.06,  0.02,  0.10, 0.22, 0.32, 0.18),
        ( 0.34, -0.04,  0.24, 0.24, 0.34, 0.18),
        (-0.30,  0.06, -0.10, 0.20, 0.30, 0.16),
    ]
    mat_wisp = _build_3d_cloud_volume_material(
        "L06_Vol_MidWisps",
        lobes=wisp_lobes,
        density_scale=0.13,
        warp_amp=1.80,
        fine_amp=0.80,
        noise_seed_offset=(-6.4, 2.3, 5.7),
    )
    _spawn_volume_domain(
        "L06_Cloud_MidWisps",
        loc=(110.0, 336.0, 198.0),
        rot_deg=(0.0, 0.0, -24.0),
        scale=(115.0, 44.0, 48.0),
        mat=mat_wisp,
    )
    return cloud_col


def _tune_stage6_surface_response() -> None:
    """Calibrate Stage 6 glass glare, matte-satin road sheen, skyline depth & pole silhouettes."""
    for nm, mult, metal, r_val in (
        ("L03_Pole_Silver", (0.14, 0.13, 0.12, 1.0), 0.65, 0.34),
        ("L03_Rail_GalvSteel", (0.26, 0.22, 0.19, 1.0), 0.62, 0.30),
    ):
        mat = bpy.data.materials.get(nm)
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Roughness"].default_value = r_val
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.38
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.12
        _tint_material_albedo(mat, mult)

    for nm in ("L03_Skyline_WarmStone", "L03_Skyline_CoolSlate", "L03_Skyline_DarkSteel"):
        _tint_material_albedo(bpy.data.materials.get(nm), (0.72, 0.72, 0.75, 1.0))

    road = bpy.data.materials.get("L03_Road_Asphalt")
    if road and road.use_nodes:
        nt = road.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            r_inp = bsdf.inputs.get("Roughness")
            if r_inp and r_inp.is_linked:
                nt.links.new(_insert_map_range(nt, r_inp.links[0].from_socket, 0.22, 0.54, 0.34, 0.62), r_inp)
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.52
            c_inp = bsdf.inputs.get("Coat Weight")
            if c_inp and c_inp.is_linked:
                nt.links.new(_insert_map_range(nt, c_inp.links[0].from_socket, 0.10, 0.44, 0.03, 0.20), c_inp)
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.26

    r02 = bpy.data.materials.get("L03_R02_ForestGreen")
    if r02 and r02.use_nodes:
        nt = r02.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            if "Emission Strength" in bsdf.inputs:
                for l in list(bsdf.inputs["Emission Strength"].links):
                    nt.links.remove(l)
                bsdf.inputs["Emission Strength"].default_value = 0.0
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.68
            if "IOR" in bsdf.inputs:
                bsdf.inputs["IOR"].default_value = 1.54
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.055
            brick_node = next((n for n in nt.nodes if n.type == "TEX_BRICK"), None)
            if brick_node:
                nt.links.new(_insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.056, 0.54), bsdf.inputs["Roughness"])
                if "Metallic" in bsdf.inputs:
                    nt.links.new(_insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.24, 0.24), bsdf.inputs["Metallic"])
                if "Coat Weight" in bsdf.inputs:
                    nt.links.new(_insert_map_range(nt, brick_node.outputs["Fac"], 0.0, 1.0, 0.58, 0.08), bsdf.inputs["Coat Weight"])
            _tint_material_albedo(r02, (0.86, 0.80, 0.90, 1.0))

    r01_glass = bpy.data.materials.get("L03_Glass_DarkTint")
    if r01_glass and r01_glass.use_nodes:
        nt = r01_glass.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.058
            if "Metallic" in bsdf.inputs:
                bsdf.inputs["Metallic"].default_value = 0.06
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.65
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.48
                bsdf.inputs["Coat Roughness"].default_value = 0.045


def _setup_stage6_lights(cfg, cloud_col: bpy.types.Collection) -> None:
    col = ensure_collection("CAM_Rig")
    for obj in list(col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Soft Clouded Sunset Key (diffused through horizon clouds; zero hard Stage 7 street shadows)
    sun_data = bpy.data.lights.new("L06_CloudedSkyKey", type="SUN")
    sun_data.energy = 0.90
    sun_data.angle = 1.75
    sun_data.color = (1.0, 0.87, 0.70)
    sun_obj = bpy.data.objects.new("L06_CloudedSkyKey", sun_data)
    sun_obj.rotation_euler = Vector((0.36, 0.72, -0.35)).normalized().to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sun_obj)

    # 2. Cerulean Zenith Sky Portal (cool blue skylight onto canyon & top pavers)
    zen_data = bpy.data.lights.new("L06_SkyZenithPortal", type="AREA")
    zen_data.shape = "RECTANGLE"
    zen_data.size = 14.0
    zen_data.size_y = 85.0
    zen_data.energy = 15500.0
    zen_data.color = (0.76, 0.88, 1.0)
    zen_obj = bpy.data.objects.new("L06_SkyZenithPortal", zen_data)
    zen_obj.location = avenue_to_world(52.0, 0.0, 34.0, cfg)
    zen_obj.rotation_euler = (0.0, 0.0, -0.22)
    zen_obj.visible_glossy = False
    col.objects.link(zen_obj)

    # 3. Cool-Neutral Canyon Facade Fill
    bnc_data = bpy.data.lights.new("L06_CanyonSkyBounce", type="AREA")
    bnc_data.shape = "RECTANGLE"
    bnc_data.size = 9.0
    bnc_data.size_y = 78.0
    bnc_data.energy = 4000.0
    bnc_data.color = (0.86, 0.91, 1.0)
    if hasattr(bnc_data, "use_shadow"):
        bnc_data.use_shadow = False
    bnc_obj = bpy.data.objects.new("L06_CanyonSkyBounce", bnc_data)
    bnc_obj.location = avenue_to_world(48.0, 1.0, 5.2, cfg)
    bnc_obj.rotation_euler = (0.0, -0.60, -0.20)
    bnc_obj.visible_shadow = False
    bnc_obj.visible_glossy = False
    col.objects.link(bnc_obj)

    # 4. Warm Horizon Bounce (broad soft source above road corridor for warm satin road sheen)
    hor_data = bpy.data.lights.new("L06_HorizonGoldenBounce", type="AREA")
    hor_data.shape = "RECTANGLE"
    hor_data.size = 26.0
    hor_data.size_y = 16.0
    hor_data.energy = 17500.0
    hor_data.color = (1.0, 0.78, 0.45)
    hor_obj = bpy.data.objects.new("L06_HorizonGoldenBounce", hor_data)
    hor_obj.location = avenue_to_world(148.0, -3.5, 22.0, cfg)
    look_target = avenue_to_world(40.0, -2.0, 1.0, cfg)
    hor_obj.rotation_euler = (look_target - hor_obj.location).normalized().to_track_quat("-Z", "Y").to_euler()
    hor_obj.visible_glossy = True
    col.objects.link(hor_obj)

    # 5. Dedicated 3D Cloud Backlight Sun (`light_linking -> 06_Sky_3DClouds ONLY!`)
    # Calibrated apricot-gold backlight (`energy=14.5`, no whiteout wash) carves crisp internal cloud texture!
    csun_data = bpy.data.lights.new("L06_CloudVolumeSun", type="SUN")
    csun_data.energy = 14.5
    csun_data.angle = math.radians(2.2)
    csun_data.color = (1.0, 0.68, 0.32)
    csun_obj = bpy.data.objects.new("L06_CloudVolumeSun", csun_data)
    az_c, el_c = math.radians(18.5), math.radians(12.0)
    to_csun = Vector((math.sin(az_c) * math.cos(el_c), math.cos(az_c) * math.cos(el_c), math.sin(el_c))).normalized()
    csun_obj.rotation_euler = (-to_csun).to_track_quat("-Z", "Y").to_euler()
    csun_obj.light_linking.receiver_collection = cloud_col
    csun_obj.light_linking.blocker_collection = cloud_col
    col.objects.link(csun_obj)

    # 6. Overhead/Side Sky-Blue Ambient exclusively for `06_Sky_3DClouds` (`NO front camera flash!`)
    cfill_data = bpy.data.lights.new("L06_CloudSkyFill", type="SUN")
    cfill_data.energy = 1.05
    cfill_data.angle = math.radians(55.0)
    cfill_data.color = (0.54, 0.72, 1.0)
    cfill_obj = bpy.data.objects.new("L06_CloudSkyFill", cfill_data)
    cfill_obj.rotation_euler = Vector((-0.32, 0.35, -0.88)).normalized().to_track_quat("-Z", "Y").to_euler()
    cfill_obj.light_linking.receiver_collection = cloud_col
    col.objects.link(cfill_obj)


def setup(cfg, max_layer: int = 6, t: float = 15.5) -> dict:
    """Configure Stage 6 path-traced 3D volumetric clouds, sky dome, reflections & pole silhouettes."""
    _build_world_sky(cfg, max_layer=max_layer)
    cloud_col = _build_3d_clouds(cfg)
    _tune_stage6_surface_response()
    _setup_stage6_lights(cfg, cloud_col=cloud_col)
    bpy.context.scene.view_settings.exposure = 0.26
    return {"layer": 6, "cloud_layers": 3, "sky_mode": "path_traced_3d_volume_clouds"}
