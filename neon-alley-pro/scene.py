"""Master scene orchestrator for neon-alley-pro (curved street + set_state(layer, t)).

Usage via Blender 5.3:
  python .../run_in_blender.py scene.py -- --layer 1 --t 4.5 --preview
"""

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILLS_QA_DIR = r"C:\Users\A\AgentSkillsLibrary\blender\blender-asset-qa\scripts"
for p in (PROJECT_DIR, SKILLS_QA_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import CFG  # noqa: E402
from alley_math import alley_center_x, alley_to_world  # noqa: E402
from layers import l01_blockout, l02_model, l03_color, l04_texture, l05_materials, l06_lighting, l07_weather, l08_air  # noqa: E402
import qa_check  # noqa: E402


def _reset_empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _setup_world_clay(max_layer: int = 1):
    scene = bpy.context.scene
    world = bpy.data.worlds.get("AlleyWorld") or bpy.data.worlds.new("AlleyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if max_layer >= 6:
        # Luminous early-night plum-indigo twilight sky silhouetting rooftops, cables & upper 3F-6F facades cleanly
        bg.inputs["Strength"].default_value = 1.65
    else:
        bg.inputs["Strength"].default_value = 2.45 if max_layer >= 3 else 1.25

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[1].position = 0.70
    if max_layer >= 6:
        ramp.color_ramp.elements[0].color = (0.28, 0.14, 0.21, 1.0)
        ramp.color_ramp.elements[1].color = (0.095, 0.080, 0.165, 1.0)
    else:
        ramp.color_ramp.elements[0].color = (0.76, 0.81, 0.88, 1.0) if max_layer >= 3 else CFG.clay_sky_horizon_rgba
        ramp.color_ramp.elements[1].color = (0.90, 0.94, 0.99, 1.0) if max_layer >= 3 else CFG.clay_sky_zenith_rgba

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    if max_layer >= 5:
        # Soft procedural overcast cloud streaks so reflective glass, brushed steel shutters & satin road catch realistic contrast
        clouds = nt.nodes.new("ShaderNodeTexNoise")
        clouds.inputs["Scale"].default_value = 3.6
        clouds.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Generated"], clouds.inputs["Vector"])

        cloud_ramp = nt.nodes.new("ShaderNodeValToRGB")
        cloud_ramp.color_ramp.elements[0].position = 0.28
        cloud_ramp.color_ramp.elements[0].color = (0.72, 0.76, 0.84, 1.0)
        cloud_ramp.color_ramp.elements[1].position = 0.72
        cloud_ramp.color_ramp.elements[1].color = (1.28, 1.30, 1.32, 1.0)
        nt.links.new(clouds.outputs["Fac"], cloud_ramp.inputs["Fac"])

        sky_mix = nt.nodes.new("ShaderNodeMix")
        sky_mix.data_type = "RGBA"
        sky_mix.blend_type = "MULTIPLY"
        sky_mix.inputs["Factor"].default_value = 0.85
        nt.links.new(ramp.outputs["Color"], sky_mix.inputs["A"])
        nt.links.new(cloud_ramp.outputs["Color"], sky_mix.inputs["B"])
        nt.links.new(sky_mix.outputs["Result"], bg.inputs["Color"])
    else:
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _setup_clay_lights(max_layer: int = 1):
    col = l01_blockout.ensure_collection("CAM_Rig")
    for obj in list(col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    if max_layer >= 6:
        # Night scene: physical fixtures + canyon-aligned cool dusk skylight grazing upper 4F-6F tower faces & roofs cleanly
        twilight_sun = bpy.data.lights.new("L06_TwilightSkyRim", type="SUN")
        twilight_sun.energy = 0.55
        twilight_sun.angle = 0.90
        twilight_sun.color = (0.72, 0.78, 1.00)
        ts_obj = bpy.data.objects.new("L06_TwilightSkyRim", twilight_sun)
        ts_obj.rotation_euler = (0.16, -0.04, 0.22)
        col.objects.link(ts_obj)
        return

    # 1. Sculpting angled canyon Sun key (broad near-vertical overcast sky dome in Layer 3-5 eliminates stray bend sun slits)
    sun_data = bpy.data.lights.new("L01_SkyKey", type="SUN")
    sun_data.energy = 2.2 if max_layer >= 3 else 3.8
    sun_data.angle = 1.65 if max_layer >= 3 else 0.22
    sun_data.color = (1.00, 0.99, 0.97)
    sun_obj = bpy.data.objects.new("L01_SkyKey", sun_data)
    sun_obj.rotation_euler = (0.04, -0.02, 0.08) if max_layer >= 3 else (0.48, -0.42, 0.28)
    col.objects.link(sun_obj)

    # 2. Diffused curve-turn skylight illuminating the back curve cleanly without hard wall light spots
    bend_spot = bpy.data.lights.new("L01_CurveAccent", type="SPOT")
    bend_spot.energy = 9500.0 if max_layer >= 3 else 26000.0
    bend_spot.spot_size = 1.55 if max_layer >= 3 else 0.72
    bend_spot.spot_blend = 1.0 if max_layer >= 3 else 0.85
    bend_spot.shadow_soft_size = 3.2 if max_layer >= 3 else 1.6
    bend_spot.color = (0.96, 0.98, 1.0)
    bend_obj = bpy.data.objects.new("L01_CurveAccent", bend_spot)
    bend_pos = alley_to_world(50.0, 0.0, 23.0, CFG) if max_layer >= 3 else alley_to_world(46.0, 0.4, 22.0, CFG)
    bend_obj.location = bend_pos
    bend_obj.rotation_euler = (0.10, 0.04, -0.18) if max_layer >= 3 else (0.28, 0.18, -0.22)
    col.objects.link(bend_obj)

    # 3. Street sky fill keeping foreground storefronts, awnings & signs readable without overshooting curve bend
    sky_fill = bpy.data.lights.new("L01_ForeSky", type="AREA")
    sky_fill.shape = "RECTANGLE"
    sky_fill.size = 2.6
    sky_fill.size_y = 30.0 if max_layer >= 3 else 48.0
    sky_fill.energy = 8200.0 if max_layer >= 3 else 3200.0
    sky_fill.color = (0.96, 0.98, 1.0)
    sky_obj = bpy.data.objects.new("L01_ForeSky", sky_fill)
    sky_obj.location = alley_to_world(18.0, 0.0, 26.5, CFG) if max_layer >= 3 else alley_to_world(24.0, 0.0, 26.5, CFG)
    col.objects.link(sky_obj)

    # 4. In Layer 3-5 daylight showcase stages, add gentle balanced sky bounce without flattening deep shadows
    if max_layer >= 3:
        bounce_low = bpy.data.lights.new("L03_DayAmbientLow", type="AREA")
        bounce_low.shape = "RECTANGLE"
        bounce_low.size = 2.0
        bounce_low.size_y = 54.0
        bounce_low.energy = 880.0
        bounce_low.color = (0.92, 0.95, 1.0)
        if hasattr(bounce_low, "use_shadow"):
            bounce_low.use_shadow = False
        b_low = bpy.data.objects.new("L03_DayAmbientLow", bounce_low)
        b_low.location = alley_to_world(28.0, 0.0, 2.35, CFG)
        col.objects.link(b_low)

        bounce_mid = bpy.data.lights.new("L03_DayAmbientMid", type="AREA")
        bounce_mid.shape = "RECTANGLE"
        bounce_mid.size = 2.4
        bounce_mid.size_y = 54.0
        bounce_mid.energy = 1020.0
        bounce_mid.color = (0.94, 0.97, 1.0)
        if hasattr(bounce_mid, "use_shadow"):
            bounce_mid.use_shadow = False
        b_mid = bpy.data.objects.new("L03_DayAmbientMid", bounce_mid)
        b_mid.location = alley_to_world(28.0, 0.0, 8.20, CFG)
        col.objects.link(b_mid)

        # Cross-street daylight glow at the open bend around s=62m (soft daylight sky pour around the corner)
        end_sky = bpy.data.lights.new("L03_BendDaylight", type="AREA")
        end_sky.shape = "RECTANGLE"
        end_sky.size = 6.5
        end_sky.size_y = 6.5
        end_sky.energy = 3600.0
        end_sky.color = (0.94, 0.97, 1.0)
        e_obj = bpy.data.objects.new("L03_BendDaylight", end_sky)
        e_obj.location = alley_to_world(60.0, 1.2, 16.0, CFG)
        col.objects.link(e_obj)

        if max_layer >= 5:
            # Keep low interior bounce helper planes out of glossy reflections, while overhead sky_obj reflects naturally on road & metal
            for helper_light in (b_low, b_mid, e_obj):
                helper_light.visible_glossy = False


def _setup_camera_rig():
    col = l01_blockout.ensure_collection("CAM_Rig")
    for name in ("AlleyCam", "AlleyCam_Target"):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    target_obj = bpy.data.objects.new("AlleyCam_Target", None)
    target_obj.empty_display_type = "PLAIN_AXES"
    target_obj.empty_display_size = 0.5
    col.objects.link(target_obj)

    cam_data = bpy.data.cameras.new("AlleyCam")
    cam_data.lens = CFG.cam_lens_mm
    cam_data.sensor_width = CFG.cam_sensor_width_mm
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250.0
    cam_obj = bpy.data.objects.new("AlleyCam", cam_data)
    col.objects.link(cam_obj)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target_obj
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    bpy.context.scene.camera = cam_obj
    return cam_obj, target_obj


def set_state(layer: int, t: float) -> None:
    """Deterministically steer camera along curved alley, scene frame & toggle layer collections."""
    bpy.context.scene.frame_set(max(1, int(round(t * CFG.fps))))
    frac = max(0.0, min(1.0, t / max(0.01, CFG.total_duration_sec)))
    cam_s = CFG.cam_s_start_m + frac * (CFG.cam_s_end_m - CFG.cam_s_start_m)
    look_s = min(CFG.alley_length + 1.0, cam_s + CFG.cam_look_ahead_m)

    cam_obj = bpy.data.objects.get("AlleyCam")
    target_obj = bpy.data.objects.get("AlleyCam_Target")
    if cam_obj and target_obj:
        cam_obj.location = alley_to_world(cam_s, CFG.cam_lateral_offset_m, CFG.cam_height_m, CFG)
        target_obj.location = alley_to_world(look_s, CFG.cam_target_lateral_m, CFG.cam_target_z_m, CFG)

    haze_obj = bpy.data.objects.get("L08_Alley_Haze")
    if haze_obj and cam_obj:
        half_y = float(haze_obj.get("haze_half_y", 37.0))
        haze_obj.location.y = cam_obj.location.y + 0.45 + half_y

    for lvl in range(2, 9):
        prefix = f"{lvl:02d}_"
        for col in bpy.data.collections:
            if col.name.startswith(prefix):
                visible = layer >= lvl
                col.hide_render = not visible
                col.hide_viewport = not visible

    bpy.context.scene.render.use_compositing = (layer >= 8)


def _set_background_low_priority() -> None:
    """Keep headless CPU build/QA phases responsive by setting BelowNormal priority on Windows."""
    if sys.platform != "win32" or not bpy.app.background:
        return
    try:
        BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = wt.HANDLE
        k32.SetPriorityClass.argtypes = [wt.HANDLE, wt.DWORD]
        k32.SetPriorityClass.restype = wt.BOOL
        k32.SetPriorityClass(k32.GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass


def _configure_render(samples: int, max_layer: int = 1):
    scene = bpy.context.scene
    scene.render.resolution_x = CFG.res_x
    scene.render.resolution_y = CFG.res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = CFG.fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = max(1, (os.cpu_count() or 8) - 2)

    scene.view_settings.view_transform = "AgX"
    if max_layer >= 6:
        for look_candidate in ("AgX - Punchy", "AgX - Medium High Contrast"):
            try:
                scene.view_settings.look = look_candidate
                break
            except Exception:
                continue
        scene.view_settings.exposure = 0.12
    elif max_layer >= 3:
        for look_candidate in ("AgX - Punchy", "AgX - High Contrast", "AgX - Medium High Contrast"):
            try:
                scene.view_settings.look = look_candidate
                break
            except Exception:
                continue
        scene.view_settings.exposure = 0.28
    else:
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = 0.15

    scene.render.engine = CFG.preview_engine
    if CFG.preview_engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.use_denoising = True
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = True
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 6
        prefs = bpy.context.preferences.addons.get("cycles")
        if prefs:
            cp = prefs.preferences
            for backend in ("OPTIX", "CUDA"):
                try:
                    cp.compute_device_type = backend
                    cp.get_devices()
                    gpu_devs = [d for d in cp.devices if d.type == backend] or [
                        d for d in cp.devices if d.type != "CPU"
                    ]
                    if gpu_devs:
                        for d in cp.devices:
                            d.use = (d in gpu_devs)
                        scene.cycles.device = "GPU"
                        break
                except Exception:
                    continue


def build_to_layer(max_layer: int, t: float, do_preview: bool, samples: int) -> dict:
    _set_background_low_priority()
    _reset_empty_scene()
    _setup_world_clay(max_layer)
    _setup_clay_lights(max_layer)
    _setup_camera_rig()
    _configure_render(samples, max_layer)

    l01_stats = l01_blockout.build(CFG)
    l02_stats = l02_model.build(CFG) if max_layer >= 2 else None
    l03_stats = l03_color.apply(CFG) if max_layer >= 3 else None
    l04_stats = l04_texture.apply(CFG) if max_layer >= 4 else None
    l05_stats = l05_materials.apply(CFG) if max_layer >= 5 else None
    l06_stats = l06_lighting.apply(CFG) if max_layer >= 6 else None
    l07_stats = l07_weather.apply(CFG) if max_layer >= 7 else None
    l08_stats = l08_air.apply(CFG) if max_layer >= 8 else None
    set_state(max_layer, t)

    scenes_dir = os.path.join(PROJECT_DIR, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)
    layer_blend = os.path.join(scenes_dir, f"{CFG.slug}_l{max_layer:02d}.blend")
    current_blend = os.path.join(scenes_dir, f"{CFG.slug}_current.blend")
    bpy.ops.wm.save_as_mainfile(filepath=layer_blend)
    bpy.ops.wm.save_as_mainfile(filepath=current_blend)

    print("[STEP] Starting QA check...", flush=True)
    qa_targets = []
    for o in bpy.data.collections["01_Blockout"].objects:
        if o.type == "MESH":
            qa_targets.append(o.name)
    if max_layer >= 2 and "02_Model" in bpy.data.collections:
        # Check architectural bays, props, and sign cabinets (sign lettering & curves tested structurally)
        for o in bpy.data.collections["02_Model"].all_objects:
            if o.type == "MESH" and not o.get("layer_role", "").endswith("text"):
                qa_targets.append(o.name)

    qa_result = qa_check.run(objects=qa_targets, profile="render", eps=0.001, tol=0.002)
    print(f"[STEP] QA check finished: pass={qa_result.get('pass')}", flush=True)

    preview_path = None
    if do_preview:
        prev_dir = os.path.join(PROJECT_DIR, "renders", "preview")
        os.makedirs(prev_dir, exist_ok=True)
        preview_path = os.path.join(prev_dir, f"l{max_layer:02d}_preview_t{t:.1f}.png")
        bpy.context.scene.render.filepath = preview_path
        print(f"[STEP] Starting render ({CFG.preview_engine}, {samples} samples)...", flush=True)
        bpy.ops.render.render(write_still=True)
        print("[STEP] Render finished.", flush=True)

    return {
        "layer": max_layer,
        "t": t,
        "l01_stats": l01_stats,
        "l02_stats": l02_stats,
        "l03_stats": l03_stats,
        "l04_stats": l04_stats,
        "l05_stats": l05_stats,
        "l06_stats": l06_stats,
        "l07_stats": l07_stats,
        "l08_stats": l08_stats,
        "blend_layer": layer_blend,
        "blend_current": current_blend,
        "preview": preview_path,
        "qa_pass": qa_result.get("pass"),
        "qa_errors": qa_result.get("errors", []),
        "qa_warnings_count": len(qa_result.get("warnings", [])),
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--layer", type=int, default=1)
    ap.add_argument("--t", type=float, default=4.5)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--samples", type=int, default=CFG.preview_samples)
    args = ap.parse_args(argv)

    result = build_to_layer(args.layer, args.t, args.preview, args.samples)
    print("@@JSON@@" + json.dumps(result))


if __name__ == "__main__":
    main()
