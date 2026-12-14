"""Layer 07 — Morning Gap-Glow Sun Synced with 3D Volumetric Clouds & 30 m/s Straight Cloud Sweep (`l07_sun.py`).

Syncs cleanly onto Stage 6's approved `06_Sky_3DClouds` volumes (`V1..V3 backups preserved at *_backup_v*.py`):
- **Seamless 3D Cloud Continuity (`ZERO 2D cloud swap`):** Uses the exact Stage 6 `L06_Cloud_HeroCumulus` &
  `L06_Cloud_MidWisps` volumetric clouds, illuminating them directly via Blender 5.3 `light_linking` with
  `L07_CloudVolumeSun` aligned to the Stage 7 morning sun (`az=14.50 deg, el=16.80 deg`, `x~0.265, y~0.370`)
  so the real 3D cauliflower clouds transmit & back-scatter golden morning light cleanly with full dynamic range!
- **Tight Skyline-Notch Sun Peak (`No Milky Whiteout`):** Adds a crisp HDR burst strictly inside the `~5 deg`
  skyline gap (`L05 / left_flank_tower / hero_gap_tower`) paired with `CompositorNodeGlare('Bloom', Threshold=3.4)`
  so cobalt sky pockets & 3D cloud crevices stay sharp without whitewashing the sky.
- **Lifted Soft Morning Shadows & `30 m/s` Straight Sweep:** `L07_GoldenSun` excludes `06_Sky_3DClouds` via
  `light_linking` (`receiver/blocker collections`) so distant `L06` clouds never statically black out the road,
  while `L01..L05` street buildings & `L07_CloudShadowCaster` (`30 m/s` `t=17.5s -> t=21.5s`) cast straight shadows.
"""

import math
import bpy
from mathutils import Vector

from avenue_math import avenue_to_world
from layers.l01_blockout import ensure_collection
from layers.l06_sky import _dot_vec, _insert_map_range, _math_op, _mix_rgba
import layers.l06_sky as l06_sky


SUN_AZ_DEG = 14.50       # Morning notch between L05 & hero_gap_tower (`screen x~0.265`)
SUN_EL_DEG = 16.80       # Inside 3D cloud belt peeking behind skyline gap (`screen y~0.370`)
CLOUD_SPEED_MPS = 30.0   # Exact `30 m/s` straight cloud sweep matching `s2_event.py`
T_STAGE7_START = 16.80   # `hook(3.15) + sum(L1..L6 = 13.65)`
SHADOW_Y0_M = 122.0      # At `t=17.5s`: `y_edge=101m`; clears past camera before `t=21.0s`


def sun_direction_vector(az_deg: float = SUN_AZ_DEG, el_deg: float = SUN_EL_DEG) -> Vector:
    """Return unit vector pointing TOWARD the Stage 7 morning sun in world space."""
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    ce = math.cos(el)
    return Vector((math.sin(az) * ce, math.cos(az) * ce, math.sin(el))).normalized()


def _cloud_clear_factor(t: float, max_layer: int) -> float:
    """Progress `[0..1]` of the `30 m/s` cloud shadow clearing across the avenue."""
    if max_layer >= 8 or t <= 3.15:
        return 1.0
    dt = max(0.0, t - T_STAGE7_START)
    u = max(0.0, min(1.0, (dt - 0.3) / 3.4))
    return u * u * (3.0 - 2.0 * u)


def _upgrade_world_for_sun(cfg, t: float, max_layer: int) -> None:
    """Keep Stage 6 cobalt sky + diagonal cirrus intact; add tight HDR sun burst behind 3D clouds."""
    world = bpy.context.scene.world
    if not world or not world.use_nodes:
        return
    nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if not bg:
        return

    clear = _cloud_clear_factor(t, max_layer)
    bg.inputs["Strength"].default_value = 1.56 + 0.04 * clear

    col_inp = bg.inputs["Color"]
    if not col_inp.is_linked:
        return
    prev_sky = col_inp.links[0].from_socket

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ray_dir = nt.nodes.new("ShaderNodeVectorMath")
    ray_dir.operation = "SCALE"
    ray_dir.inputs["Scale"].default_value = -1.0
    nt.links.new(geom.outputs["Incoming"], ray_dir.inputs[0])

    s_vec = sun_direction_vector()
    dot_sun = _dot_vec(nt, ray_dir.outputs["Vector"], (s_vec.x, s_vec.y, s_vec.z))

    # Tight skyline-gap solar radiance (`NO 29-deg whiteout wash` — preserves Stage 6 sky blue & 3D clouds!)
    warm_aureole = _math_op(nt, "POWER", _insert_map_range(nt, dot_sun, 0.960, 0.9992, 0.0, 1.0), 2.8)
    gap_burst = _math_op(nt, "POWER", _insert_map_range(nt, dot_sun, 0.9935, 0.99992, 0.0, 1.0), 1.8)

    # Camera rays see crisp high-HDR peak behind the 3D cumulus notch for natural Bloom light-wrap
    lp = nt.nodes.new("ShaderNodeLightPath")
    cam_hdr = _math_op(nt, "ADD", _math_op(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], 5.5 + 8.5 * clear), 1.2)
    burst_driver = _math_op(nt, "MULTIPLY", gap_burst, cam_hdr)

    sky_with_aura = _mix_rgba(
        nt, "ADD", warm_aureole, prev_sky,
        (0.55 + 0.45 * clear, 0.32 + 0.24 * clear, 0.08 + 0.06 * clear, 1.0),
    )
    sky_final = _mix_rgba(nt, "ADD", burst_driver, sky_with_aura, (1.0, 0.80, 0.44, 1.0))
    nt.links.new(sky_final, col_inp)


def _setup_stage7_compositor(clear: float) -> None:
    """Subtle optical Bloom triggered strictly by HDR > 3.4 sun peek (`zero milky cloud/road haze`)."""
    scene = bpy.context.scene
    ng_name = "L07_SunCompositor"
    ng = bpy.data.node_groups.get(ng_name)
    if ng:
        bpy.data.node_groups.remove(ng, do_unlink=True)
    ng = bpy.data.node_groups.new(ng_name, "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 3.4
    glare.inputs["Smoothness"].default_value = 0.28
    glare.inputs["Clamp"].default_value = False
    glare.inputs["Maximum"].default_value = 20.0
    glare.inputs["Strength"].default_value = 0.08 + 0.24 * clear
    glare.inputs["Saturation"].default_value = 1.10
    glare.inputs["Tint"].default_value = (1.0, 0.88, 0.64, 1.0)
    glare.inputs["Size"].default_value = 0.46

    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], out.inputs["Image"])

    scene.use_nodes = True
    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = ng


def _build_light_link_group(name: str, col_names: list[str], extra_objs: list[bpy.types.Object] | None = None) -> bpy.types.Collection:
    """Create/refresh an internal collection datablock for Cycles light linking."""
    ll_col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for c in list(ll_col.children):
        ll_col.children.unlink(c)
    for o in list(ll_col.objects):
        ll_col.objects.unlink(o)
    for cname in col_names:
        c = bpy.data.collections.get(cname)
        if c:
            ll_col.children.link(c)
    if extra_objs:
        for ob in extra_objs:
            if ob:
                ll_col.objects.link(ob)
    return ll_col


def _setup_stage7_lights(cfg, t: float, max_layer: int, cloud_caster: bpy.types.Object | None) -> None:
    """Morning Sun + lifted canyon shadows + synchronized `06_Sky_3DClouds` volumetric sun."""
    col = ensure_collection("CAM_Rig")
    for obj in list(col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    clear = _cloud_clear_factor(t, max_layer)
    s_vec = sun_direction_vector()

    street_recv = _build_light_link_group("L07_LL_StreetReceivers", ["01_Blockout", "02_Model", "03_Color"])
    street_block = _build_light_link_group(
        "L07_LL_StreetBlockers",
        ["01_Blockout", "02_Model", "03_Color"],
        extra_objs=[cloud_caster] if cloud_caster else None,
    )

    # 1. Early-Morning Golden Sun (`az=14.50 deg, el=16.80 deg`, isolated from `06_Sky_3DClouds` so distant
    # Stage 6 sky clouds don't cast static shadows across the sunlit street while `L07_CloudShadowCaster` does!)
    sun_data = bpy.data.lights.new("L07_GoldenSun", type="SUN")
    sun_data.energy = 5.45
    sun_data.angle = math.radians(1.45)
    sun_data.color = (1.0, 0.65, 0.25)
    sun_obj = bpy.data.objects.new("L07_GoldenSun", sun_data)
    sun_obj.rotation_euler = (-s_vec).to_track_quat("-Z", "Y").to_euler()
    sun_obj.light_linking.receiver_collection = street_recv
    sun_obj.light_linking.blocker_collection = street_block
    col.objects.link(sun_obj)

    # 2. Synchronized 3D Cloud Sun (`06_Sky_3DClouds` ONLY — back-scatters real morning gold through 3D puffs!)
    cloud_col = bpy.data.collections.get("06_Sky_3DClouds")
    if cloud_col:
        csun_data = bpy.data.lights.new("L07_CloudVolumeSun", type="SUN")
        csun_data.energy = 14.5 + 4.5 * clear
        csun_data.angle = math.radians(2.2)
        csun_data.color = (1.0, 0.70, 0.34)
        csun_obj = bpy.data.objects.new("L07_CloudVolumeSun", csun_data)
        csun_obj.rotation_euler = (-s_vec).to_track_quat("-Z", "Y").to_euler()
        csun_obj.light_linking.receiver_collection = cloud_col
        csun_obj.light_linking.blocker_collection = cloud_col
        col.objects.link(csun_obj)

        cfill_data = bpy.data.lights.new("L07_CloudSkyFill", type="SUN")
        cfill_data.energy = 1.05
        cfill_data.angle = math.radians(55.0)
        cfill_data.color = (0.54, 0.72, 1.0)
        cfill_obj = bpy.data.objects.new("L07_CloudSkyFill", cfill_data)
        cfill_obj.rotation_euler = Vector((-0.32, 0.35, -0.88)).normalized().to_track_quat("-Z", "Y").to_euler()
        cfill_obj.light_linking.receiver_collection = cloud_col
        col.objects.link(cfill_obj)

    # 3. Lifted Morning Skylight Portal
    zen_data = bpy.data.lights.new("L07_SkyZenithPortal", type="AREA")
    zen_data.shape = "RECTANGLE"
    zen_data.size = 16.0
    zen_data.size_y = 95.0
    zen_data.energy = 19500.0
    zen_data.color = (0.64, 0.81, 1.0)
    zen_obj = bpy.data.objects.new("L07_SkyZenithPortal", zen_data)
    zen_obj.location = avenue_to_world(54.0, 0.0, 34.0, cfg)
    zen_obj.rotation_euler = (0.0, 0.0, -0.22)
    zen_obj.visible_glossy = False
    col.objects.link(zen_obj)

    # 4. Soft Lifted Morning Canyon Fill (`lifts L01..L05, left sidewalk pavers & guardrails cleanly`)
    cyn_data = bpy.data.lights.new("L07_ShadowFill", type="AREA")
    cyn_data.shape = "RECTANGLE"
    cyn_data.size = 15.0
    cyn_data.size_y = 95.0
    cyn_data.energy = 8600.0
    cyn_data.color = (0.78, 0.88, 1.0)
    if hasattr(cyn_data, "use_shadow"):
        cyn_data.use_shadow = False
    cyn_obj = bpy.data.objects.new("L07_ShadowFill", cyn_data)
    cyn_obj.location = avenue_to_world(42.0, 1.0, 6.5, cfg)
    cyn_obj.rotation_euler = (0.0, -0.42, -0.20)
    cyn_obj.visible_shadow = False
    cyn_obj.visible_glossy = False
    col.objects.link(cyn_obj)

    # 5. Distant Skyline Morning Air Lift (`keeps background towers soft slate, zero pitch-black cutouts`)
    sky_lift_data = bpy.data.lights.new("L07_SkylineDepthHaze", type="AREA")
    sky_lift_data.shape = "RECTANGLE"
    sky_lift_data.size = 55.0
    sky_lift_data.size_y = 35.0
    sky_lift_data.energy = 8500.0
    sky_lift_data.color = (0.74, 0.82, 0.96)
    if hasattr(sky_lift_data, "use_shadow"):
        sky_lift_data.use_shadow = False
    sky_lift_obj = bpy.data.objects.new("L07_SkylineDepthHaze", sky_lift_data)
    sky_lift_obj.location = avenue_to_world(115.0, -2.0, 18.0, cfg)
    sky_target = avenue_to_world(195.0, -4.0, 24.0, cfg)
    sky_lift_obj.rotation_euler = (sky_target - sky_lift_obj.location).normalized().to_track_quat("-Z", "Y").to_euler()
    sky_lift_obj.visible_shadow = False
    sky_lift_obj.visible_glossy = False
    col.objects.link(sky_lift_obj)

    # 6. Warm Sunlit Pavement Bounce
    bnc_data = bpy.data.lights.new("L07_StreetGoldBounce", type="AREA")
    bnc_data.shape = "RECTANGLE"
    bnc_data.size = 12.0
    bnc_data.size_y = 75.0
    bnc_data.energy = 1400.0 + 3600.0 * clear
    bnc_data.color = (1.0, 0.82, 0.56)
    if hasattr(bnc_data, "use_shadow"):
        bnc_data.use_shadow = False
    bnc_obj = bpy.data.objects.new("L07_StreetGoldBounce", bnc_data)
    bnc_obj.location = avenue_to_world(52.0, 0.0, 1.0, cfg)
    bnc_obj.rotation_euler = Vector((-0.25, 0.0, 1.0)).normalized().to_track_quat("-Z", "Y").to_euler()
    bnc_obj.visible_shadow = False
    bnc_obj.visible_glossy = False
    col.objects.link(bnc_obj)

    # 7. Warm Curve Rim illuminating `R04` brick flank cleanly beside `R03`
    if clear > 0.1:
        rim_data = bpy.data.lights.new("L07_CurveGoldRim", type="AREA")
        rim_data.shape = "RECTANGLE"
        rim_data.size = 14.0
        rim_data.size_y = 30.0
        rim_data.energy = 3800.0 * clear
        rim_data.color = (1.0, 0.68, 0.28)
        if hasattr(rim_data, "use_shadow"):
            rim_data.use_shadow = False
        rim_obj = bpy.data.objects.new("L07_CurveGoldRim", rim_data)
        rim_obj.location = avenue_to_world(72.0, -4.0, 5.0, cfg)
        rim_target = avenue_to_world(88.0, +10.0, 11.0, cfg)
        rim_obj.rotation_euler = (rim_target - rim_obj.location).normalized().to_track_quat("-Z", "Y").to_euler()
        rim_obj.visible_shadow = False
        rim_obj.visible_glossy = False
        col.objects.link(rim_obj)

    # 8. Smooth Stage 6 Horizon Sheen fade-out at Stage 7 entrance (`t=17.5s`)
    if clear < 0.99:
        hor_data = bpy.data.lights.new("L07_CloudedHorizonBounce", type="AREA")
        hor_data.shape = "RECTANGLE"
        hor_data.size = 26.0
        hor_data.size_y = 16.0
        hor_data.energy = 14000.0 * (1.0 - clear)
        hor_data.color = (1.0, 0.82, 0.54)
        hor_obj = bpy.data.objects.new("L07_CloudedHorizonBounce", hor_data)
        hor_obj.location = avenue_to_world(148.0, -3.5, 22.0, cfg)
        look_target = avenue_to_world(40.0, -2.0, 1.0, cfg)
        hor_obj.rotation_euler = (look_target - hor_obj.location).normalized().to_track_quat("-Z", "Y").to_euler()
        hor_obj.visible_glossy = True
        col.objects.link(hor_obj)


def _setup_cloud_shadow_caster(cfg, t: float, max_layer: int) -> tuple[bpy.types.Object | None, dict]:
    """Create straight `30 m/s` sweeping overhead cloud shadow (`t=17.5s` shaded -> `t=21.5s` clear!)."""
    obj_name = "L07_CloudShadowCaster"
    old = bpy.data.objects.get(obj_name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_mesh = bpy.data.meshes.get(obj_name)
    if old_mesh and old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)

    dt = t - T_STAGE7_START
    y_edge = SHADOW_Y0_M - CLOUD_SPEED_MPS * dt
    if max_layer >= 8 or t <= 3.15 or y_edge < 0.0:
        return None, {"cloud_shadow_active": False, "y_edge_m": round(y_edge, 2)}

    s_vec = sun_direction_vector()
    anchor = Vector((4.0, 56.0, 0.0)) + s_vec * 85.0
    right_u = s_vec.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up_v = right_u.cross(s_vec).normalized()

    hw, hh = 120.0, 90.0
    verts = [
        anchor - right_u * hw - up_v * hh,
        anchor + right_u * hw - up_v * hh,
        anchor + right_u * hw + up_v * hh,
        anchor - right_u * hw + up_v * hh,
    ]
    mesh = bpy.data.meshes.new(obj_name)
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()

    col = ensure_collection("CAM_Rig")
    obj = bpy.data.objects.new(obj_name, mesh)
    col.objects.link(obj)
    obj.visible_camera = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    obj.visible_volume_scatter = False
    obj.visible_shadow = True

    mat = bpy.data.materials.get("L07_CloudShadowMat") or bpy.data.materials.new("L07_CloudShadowMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    blocker = nt.nodes.new("ShaderNodeBsdfDiffuse")
    blocker.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    slope_y = s_vec.y / max(0.02, s_vec.z)
    slope_x = s_vec.x / max(0.02, s_vec.z)
    ground_y = _math_op(nt, "SUBTRACT", sep.outputs["Y"], _math_op(nt, "MULTIPLY", sep.outputs["Z"], slope_y))
    ground_x = _math_op(nt, "SUBTRACT", sep.outputs["X"], _math_op(nt, "MULTIPLY", sep.outputs["Z"], slope_x))

    g_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(_math_op(nt, "MULTIPLY", ground_x, 0.03), g_vec.inputs["X"])
    nt.links.new(_math_op(nt, "MULTIPLY", _math_op(nt, "SUBTRACT", ground_y, y_edge), 0.03), g_vec.inputs["Y"])

    n_edge = nt.nodes.new("ShaderNodeTexNoise")
    n_edge.inputs["Scale"].default_value = 1.5
    n_edge.inputs["Detail"].default_value = 5.0
    nt.links.new(g_vec.outputs["Vector"], n_edge.inputs["Vector"])

    front = _math_op(
        nt, "ADD",
        _math_op(
            nt, "SUBTRACT",
            _math_op(nt, "ADD", ground_y, _math_op(nt, "MULTIPLY", ground_x, 0.35)),
            y_edge,
        ),
        _math_op(nt, "MULTIPLY", _math_op(nt, "SUBTRACT", n_edge.outputs["Fac"], 0.5), 6.0),
    )
    sunlit_mask = _insert_map_range(nt, front, -4.5, 4.5, 0.0, 1.0)
    nt.links.new(sunlit_mask, mix_sh.inputs["Fac"])
    nt.links.new(blocker.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    obj.data.materials.append(mat)
    return obj, {"cloud_shadow_active": True, "y_edge_m": round(y_edge, 2)}


def _tune_stage7_surface_response(clear: float = 1.0) -> None:
    """Calibrate warm morning tarmac pebble sparkle & dark cast-iron storm drains."""
    iron = bpy.data.materials.get("L03_Iron_Cast")
    if iron and iron.use_nodes and clear > 0.2:
        nt_i = iron.node_tree
        bsdf_i = next((n for n in nt_i.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_i:
            l06_sky._tint_material_albedo(iron, (0.24, 0.24, 0.28, 1.0))
            if "Metallic" in bsdf_i.inputs:
                bsdf_i.inputs["Metallic"].default_value = 0.28
            if "Roughness" in bsdf_i.inputs:
                bsdf_i.inputs["Roughness"].default_value = 0.68
            if "Specular IOR Level" in bsdf_i.inputs:
                bsdf_i.inputs["Specular IOR Level"].default_value = 0.14
            if "Coat Weight" in bsdf_i.inputs:
                bsdf_i.inputs["Coat Weight"].default_value = 0.0

    paint_w = bpy.data.materials.get("L03_RoadPaint_White")
    if paint_w and paint_w.use_nodes and clear > 0.2:
        l06_sky._tint_material_albedo(paint_w, (0.76, 0.72, 0.65, 1.0))
        bsdf_pw = next((n for n in paint_w.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_pw:
            if "Roughness" in bsdf_pw.inputs:
                bsdf_pw.inputs["Roughness"].default_value = 0.56
            if "Coat Weight" in bsdf_pw.inputs:
                bsdf_pw.inputs["Coat Weight"].default_value = 0.0

    road = bpy.data.materials.get("L03_Road_Asphalt")
    if road and road.use_nodes:
        nt = road.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            tint_r = 1.0 + 0.07 * clear
            tint_g = 1.0 - 0.05 * clear
            tint_b = 1.0 - 0.22 * clear
            l06_sky._tint_material_albedo(road, (tint_r, tint_g, tint_b, 1.0))
            if clear > 0.3:
                for n in nt.nodes:
                    if n.type == "TEX_VORONOI" and abs(n.inputs["Scale"].default_value - 40.0) < 5.0:
                        n.inputs["Scale"].default_value = 140.0
                    elif n.type == "TEX_NOISE" and abs(n.inputs["Scale"].default_value - 20.0) < 4.0:
                        n.inputs["Scale"].default_value = 88.0
                    elif n.type == "TEX_NOISE" and abs(n.inputs["Scale"].default_value - 34.0) < 4.0:
                        n.inputs["Scale"].default_value = 118.0
            r_inp = bsdf.inputs.get("Roughness")
            if r_inp and r_inp.is_linked:
                r_lo = 0.34 + 0.04 * clear
                r_hi = 0.62 + 0.04 * clear
                nt.links.new(_insert_map_range(nt, r_inp.links[0].from_socket, 0.34, 0.62, r_lo, r_hi), r_inp)
            for n in nt.nodes:
                if n.type == "BUMP":
                    n.inputs["Distance"].default_value = 0.028 + 0.007 * clear
            c_inp = bsdf.inputs.get("Coat Weight")
            c_lo = 0.03 * (1.0 - clear)
            c_hi = 0.16 * (1.0 - clear)
            if c_inp and c_inp.is_linked:
                nt.links.new(_insert_map_range(nt, c_inp.links[0].from_socket, 0.0, 1.0, c_lo, c_hi), c_inp)
            elif c_inp:
                c_inp.default_value = 0.0
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.36
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.48 - 0.20 * clear


def _diagnose_sun_sightline(cfg) -> dict:
    """Verify morning beam clearance across the street canyon (`excluding >180m backdrop & 3D sky clouds`)."""
    hidden = []
    for o in bpy.data.objects:
        if "Skyline" in o.name or "GapTower" in o.name or "Cloud" in o.name:
            if not o.hide_viewport:
                o.hide_viewport = True
                hidden.append(o)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    s_vec = sun_direction_vector()
    hits = {}
    lit_count = 0
    targets = (
        ("road_30_c", (30.0, 0.0, 0.15)),
        ("road_42_c", (42.0, 0.0, 0.15)),
        ("road_55_c", (55.0, 0.0, 0.15)),
        ("road_72_c", (72.0, 0.0, 0.15)),
        ("R03_wall", (60.0, +8.2, 8.0)),
        ("R04_wall", (88.0, +8.2, 8.0)),
    )
    for label, (s_m, lat_m, z_m) in targets:
        orig = avenue_to_world(s_m, lat_m, z_m, cfg) + s_vec * 0.5
        hit, loc, _nrm, _idx, obj, _mat = bpy.context.scene.ray_cast(depsgraph, orig, s_vec, distance=320.0)
        if not hit:
            hits[label] = "CLEAR_SKY"
            lit_count += 1
        else:
            hits[label] = f"BLOCKED({obj.name}@{int((loc - orig).length)}m)"
    for o in hidden:
        o.hide_viewport = False
    bpy.context.view_layer.update()
    return {"lit_samples": f"{lit_count}/{len(targets)}", "rays": hits}


def setup(cfg, max_layer: int = 7, t: float = 21.5) -> dict:
    """Configure Stage 7 Morning Gap-Glow Sun synced onto Stage 6's `06_Sky_3DClouds` volumes."""
    if max_layer == 6:
        return l06_sky.setup(cfg, max_layer=max_layer, t=t)

    for bg_obj in bpy.data.objects:
        if "Skyline" in bg_obj.name or "GapTower" in bg_obj.name:
            bg_obj.visible_shadow = False

    clear = _cloud_clear_factor(t, max_layer)
    _upgrade_world_for_sun(cfg, t=t, max_layer=max_layer)
    _setup_stage7_compositor(clear=clear)
    cloud_caster, shadow_info = _setup_cloud_shadow_caster(cfg, t=t, max_layer=max_layer)
    _setup_stage7_lights(cfg, t=t, max_layer=max_layer, cloud_caster=cloud_caster)
    _tune_stage7_surface_response(clear=clear)
    diag = _diagnose_sun_sightline(cfg)

    bpy.context.scene.view_settings.exposure = 0.22 + 0.02 * clear
    return {
        "layer": 7,
        "sun_az_deg": SUN_AZ_DEG,
        "sun_el_deg": SUN_EL_DEG,
        "cloud_speed_mps": CLOUD_SPEED_MPS,
        **shadow_info,
        **diag,
    }
