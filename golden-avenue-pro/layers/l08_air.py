"""Layer 08 — Morning Volumetric Depth Haze & Crepuscular Sun Shafts (`l08_air.py`).

Matches reference frame `f_24.5.png` (`8 Air · s2_shaft.py sun shafts · haze`) & `f_1.5.png` (Final Hook):
- **3D Atmospheric Canyon Depth Haze (`08_Air -> L08_AvenueAirVolume`):**
  Encloses the mid-to-far avenue corridor (`s ~ 32m..220m`, keeping `s < 32m` camera foreground crystal sharp)
  with subtle golden-morning `Principled Volume` aerial perspective (`Density ~ 0.0024`, `Anisotropy = 0.70`)
  plus dedicated forward-scattering light (`L08_AirHazeSun` linked exclusively to `08_Air`), lifting the
  under-overpass corridor and distant towers into misty golden morning depth.
- **Crepuscular Sun Shafts (`L08_AirCompositor`):**
  Computes exact camera screen-space position of the Stage 7 skyline-notch sun (`az=14.50 deg, el=16.80 deg`)
  at timestamp `t` and pairs Blender 5.3 `CompositorNodeGlare('Sun Beams')` (`Threshold=2.4, Strength=0.19`)
  with optical solar `Bloom` (`Threshold=3.4`) so translucent diagonal morning rays stream gracefully across
  `hero_gap_tower`, `L04/L05`, and the overpass without muddying foreground tarmac crispness.
"""

import math
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from avenue_math import avenue_to_world
from layers.l01_blockout import ensure_collection
from layers.l06_sky import _insert_map_range, _math_op
import layers.l06_sky as l06_sky
import layers.l07_sun as l07_sun


T_STAGE8_START = 23.30   # `hook(3.15) + sum(L1..L7 = 20.15)`


def _air_blend_factor(t: float, max_layer: int) -> float:
    """Smooth `[0..1]` fade-in at Stage 8 entry (`full 1.0 in Hook t<=3.15 or t>=23.9s`)."""
    if t <= 3.15 or max_layer > 8:
        return 1.0
    dt = max(0.0, t - T_STAGE8_START)
    u = max(0.0, min(1.0, dt / 0.65))
    return u * u * (3.0 - 2.0 * u)


def _build_air_volume_material(air_blend: float) -> bpy.types.Material:
    """Build subtle golden-morning depth haze material for `L08_AvenueAirVolume`."""
    mat = bpy.data.materials.get("L08_Vol_AvenueAir") or bpy.data.materials.new("L08_Vol_AvenueAir")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.94, 0.88, 0.78, 1.0)
    pv.inputs["Anisotropy"].default_value = 0.68
    if "Absorption Color" in pv.inputs:
        pv.inputs["Absorption Color"].default_value = (0.92, 0.90, 0.88, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Subtle under-bridge & far horizon haze only (`s > 98m`): preserves 100% crisp mid-canyon & dark tower!
    dist_fade = _insert_map_range(nt, sep.outputs["Y"], -0.88, -0.35, 0.0, 1.0)
    far_fade = _insert_map_range(nt, sep.outputs["Y"], 0.72, 0.98, 1.0, 0.0)
    side_fade = _insert_map_range(nt, _math_op(nt, "ABSOLUTE", sep.outputs["X"]), 0.72, 0.98, 1.0, 0.0)
    height_fade = _insert_map_range(nt, sep.outputs["Z"], -0.95, 0.25, 1.0, 0.05)

    n_mist = nt.nodes.new("ShaderNodeTexNoise")
    n_mist.noise_dimensions = "3D"
    n_mist.inputs["Scale"].default_value = 2.6
    n_mist.inputs["Detail"].default_value = 4.0
    n_mist.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_mist.inputs["Vector"])
    mist_var = _insert_map_range(nt, n_mist.outputs["Fac"], 0.25, 0.75, 0.72, 1.15)

    mask = _math_op(nt, "MULTIPLY", dist_fade, far_fade)
    mask = _math_op(nt, "MULTIPLY", mask, side_fade)
    mask = _math_op(nt, "MULTIPLY", mask, height_fade)
    mask = _math_op(nt, "MULTIPLY", mask, mist_var)

    # Whisper-delicate ("bahut bareek") under-overpass morning depth (`0.00038`) — zero milky city wash!
    base_density = 0.00038 * air_blend
    final_density = _math_op(nt, "MULTIPLY", mask, base_density)

    nt.links.new(final_density, pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_air_domain(cfg, air_blend: float) -> bpy.types.Collection:
    """Place clean manifold `L08_AvenueAirVolume` over the mid-to-far avenue (`s = 32..220m`)."""
    air_col = ensure_collection("08_Air")
    for obj in list(air_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mesh_name = "L08_AvenueAirVolume_Mesh"
    old_m = bpy.data.meshes.get(mesh_name)
    if old_m:
        bpy.data.meshes.remove(old_m)

    center = avenue_to_world(162.0, 0.0, 14.0, cfg)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=center)
    ob = bpy.context.active_object
    ob.name = "L08_AvenueAirVolume"
    ob.data.name = mesh_name
    ob.rotation_euler = (0.0, 0.0, math.radians(-22.0))
    ob.scale = (34.0, 62.0, 16.0)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    air_col.objects.link(ob)

    mat = _build_air_volume_material(air_blend=air_blend)
    ob.data.materials.append(mat)
    ob.visible_shadow = False

    # Link dedicated forward-scattering morning sun + invisible skyline shaft gobos exclusively to `08_Air`
    cam_col = ensure_collection("CAM_Rig")
    for old_l in list(cam_col.objects):
        if old_l.type == "LIGHT" and old_l.name == "L08_AirHazeSun":
            bpy.data.objects.remove(old_l, do_unlink=True)

    s_vec = l07_sun.sun_direction_vector()
    # Real 3D volumetric crepuscular ray-splitters (`hovering along sun path into mist; camera-invisible!`)
    gobo_col = bpy.data.collections.get("L08_LL_ShaftBlockers") or bpy.data.collections.new("L08_LL_ShaftBlockers")
    for ob_g in list(gobo_col.objects):
        gobo_col.objects.unlink(ob_g)
    for idx_g, (s_g, lat_g, z_g, w_g, h_g) in enumerate((
        (168.0, -7.2, 20.0, 3.2, 34.0),
        (168.0, -2.5, 22.0, 2.8, 34.0),
        (168.0, +2.0, 21.0, 3.2, 34.0),
        (168.0, +6.5, 21.0, 3.4, 34.0),
    )):
        gname = f"L08_ShaftGobo_{idx_g}"
        old_go = bpy.data.objects.get(gname)
        if old_go:
            bpy.data.objects.remove(old_go, do_unlink=True)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=avenue_to_world(s_g, lat_g, z_g, cfg))
        gob = bpy.context.active_object
        gob.name = gname
        gob.scale = (w_g, 1.5, h_g)
        gob.rotation_euler = (0.0, 0.0, math.radians(-22.0))
        for c in list(gob.users_collection):
            c.objects.unlink(gob)
        air_col.objects.link(gob)
        gob.visible_camera = False
        gob.visible_diffuse = False
        gob.visible_glossy = False
        gob.visible_transmission = False
        gob.visible_volume_scatter = False
        gob.visible_shadow = True
        gobo_col.objects.link(gob)

    hsun_data = bpy.data.lights.new("L08_AirHazeSun", type="SUN")
    hsun_data.energy = 6.5 * air_blend
    hsun_data.angle = math.radians(1.1)
    hsun_data.color = (1.0, 0.74, 0.36)
    hsun_obj = bpy.data.objects.new("L08_AirHazeSun", hsun_data)
    hsun_obj.rotation_euler = (-s_vec).to_track_quat("-Z", "Y").to_euler()
    hsun_obj.light_linking.receiver_collection = air_col
    hsun_obj.light_linking.blocker_collection = gobo_col
    cam_col.objects.link(hsun_obj)
    return air_col


def _compute_sun_screen_pos() -> tuple[float, float]:
    """Return normalized Blender compositor UV `(x, y)` for Stage 7/8 morning sun direction."""
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        return (0.265, 0.630)
    s_vec = l07_sun.sun_direction_vector()
    far_pt = cam.matrix_world.translation + s_vec * 320.0
    sc = world_to_camera_view(scene, cam, far_pt)
    return (max(0.05, min(0.95, float(sc.x))), max(0.05, min(0.95, float(sc.y))))


def _setup_stage8_compositor(air_blend: float) -> tuple[float, float]:
    """Optical solar gap Bloom (`no radial Sun Beams streak across right glass walls`)."""
    scene = bpy.context.scene
    sun_x, sun_y = _compute_sun_screen_pos()

    ng_name = "L08_AirCompositor"
    ng = bpy.data.node_groups.get(ng_name)
    if ng:
        bpy.data.node_groups.remove(ng, do_unlink=True)
    ng = bpy.data.node_groups.new(ng_name, "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")

    bloom = ng.nodes.new("CompositorNodeGlare")
    bloom.inputs["Type"].default_value = "Bloom"
    bloom.inputs["Quality"].default_value = "High"
    bloom.inputs["Threshold"].default_value = 3.20
    bloom.inputs["Smoothness"].default_value = 0.32
    bloom.inputs["Clamp"].default_value = False
    bloom.inputs["Maximum"].default_value = 20.0
    bloom.inputs["Strength"].default_value = 0.32
    bloom.inputs["Saturation"].default_value = 1.10
    bloom.inputs["Tint"].default_value = (1.0, 0.88, 0.64, 1.0)
    bloom.inputs["Size"].default_value = 0.52

    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], bloom.inputs["Image"])
    ng.links.new(bloom.outputs["Image"], out.inputs["Image"])

    scene.use_nodes = True
    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = ng
    return (round(sun_x, 3), round(sun_y, 3))


def _tune_stage8_surface_contrast() -> None:
    """Ground foreground pavers, boost sparkling road micro-pebbles, and enrich pedestrian sign yellow."""
    for p_name, tint in (
        ("L03_Paver_LightStone", (0.56, 0.58, 0.62, 1.0)),
        ("L03_Paver_WarmAsh", (0.58, 0.59, 0.62, 1.0)),
        ("L03_Paver_Slate", (0.66, 0.68, 0.72, 1.0)),
        ("L03_Sidewalk_Base", (0.58, 0.60, 0.64, 1.0)),
    ):
        pmat = bpy.data.materials.get(p_name)
        if pmat and pmat.use_nodes:
            l06_sky._tint_material_albedo(pmat, tint)

    ped = bpy.data.materials.get("L03_Tex_PedSign")
    if ped and ped.use_nodes:
        nt_p = ped.node_tree
        bsdf_p = next((n for n in nt_p.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_p and bsdf_p.inputs["Base Color"].is_linked:
            hsv = nt_p.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 1.28
            hsv.inputs["Value"].default_value = 1.02
            nt_p.links.new(bsdf_p.inputs["Base Color"].links[0].from_socket, hsv.inputs["Color"])
            nt_p.links.new(hsv.outputs["Color"], bsdf_p.inputs["Base Color"])

    road = bpy.data.materials.get("L03_Road_Asphalt")
    if road and road.use_nodes:
        nt = road.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            l06_sky._tint_material_albedo(road, (0.76, 0.77, 0.80, 1.0))
            for n in nt.nodes:
                if n.type == "TEX_VORONOI":
                    n.inputs["Scale"].default_value = 165.0
                elif n.type == "TEX_NOISE" and n.inputs["Scale"].default_value > 70.0:
                    n.inputs["Scale"].default_value = 115.0
                elif n.type == "BUMP":
                    n.inputs["Distance"].default_value = 0.044
            r_inp = bsdf.inputs.get("Roughness")
            if r_inp and r_inp.is_linked:
                nt.links.new(_insert_map_range(nt, r_inp.links[0].from_socket, 0.34, 0.66, 0.25, 0.64), r_inp)
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.46


def setup(cfg, max_layer: int = 8, t: float = 24.5) -> dict:
    """Configure Stage 8 morning atmospheric canyon haze & genuine 3D volumetric sun shafts."""
    if max_layer < 8:
        return {}

    air_blend = _air_blend_factor(t, max_layer)
    _build_air_domain(cfg, air_blend=air_blend)
    _tune_stage8_surface_contrast()
    sun_uv = _setup_stage8_compositor(air_blend=air_blend)

    bpy.context.scene.view_settings.exposure = 0.22
    return {
        "layer": 8,
        "air_blend": round(air_blend, 2),
        "sun_screen_uv": list(sun_uv),
        "haze_volume": "L08_AvenueAirVolume",
        "sun_shafts": "3D_Volumetric_Haze_Gobo+Bloom",
    }
