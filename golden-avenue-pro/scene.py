"""Master scene orchestrator for golden-avenue-pro (Blender 5.3 Pro 8-Layer Pipeline).

Layers:
  1 Blockout -> 2 Model -> 3 Color -> 4 Texture -> 5 Materials -> 6 Sky -> 7 Sun -> 8 Air
"""

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import math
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
from avenue_math import avenue_to_world  # noqa: E402
from layers import l01_blockout, l02_model, l03_color, l04_texture, l05_materials, l06_sky, l07_sun, l08_air  # noqa: E402
import qa_check  # noqa: E402


def _reset_empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _setup_world(max_layer: int = 1):
    scene = bpy.context.scene
    world = bpy.data.worlds.get("AvenueWorld") or bpy.data.worlds.new("AvenueWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if max_layer <= 2:
        bg.inputs["Color"].default_value = CFG.clay_sky_rgba
        bg.inputs["Strength"].default_value = 0.60
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    elif max_layer <= 5:
        # Smooth overcast horizon-to-zenith gradient matching `f_7.5` airy grey sky
        bg.inputs["Strength"].default_value = 1.65
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.04
        ramp.color_ramp.elements[0].color = (0.108, 0.112, 0.120, 1.0)
        ramp.color_ramp.elements[1].position = 0.62
        ramp.color_ramp.elements[1].color = (0.060, 0.063, 0.070, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _setup_lights(max_layer: int = 1):
    col = l01_blockout.ensure_collection("CAM_Rig")
    for obj in list(col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    if max_layer <= 2:
        # Clean directional studio key + soft fill for Stage 1 & 2 clay
        sun_data = bpy.data.lights.new("L01_ClaySunKey", type="SUN")
        sun_data.energy = 1.65
        sun_data.angle = 0.25
        sun_data.color = (1.0, 0.99, 0.98)
        if hasattr(sun_data, "use_shadow"):
            sun_data.use_shadow = False
        sun_obj = bpy.data.objects.new("L01_ClaySunKey", sun_data)
        sun_obj.rotation_euler = Vector((0.86, -0.32, -0.45)).normalized().to_track_quat("-Z", "Y").to_euler()
        sun_obj.visible_shadow = False
        col.objects.link(sun_obj)

        rim_data = bpy.data.lights.new("L01_ClaySideFill", type="SUN")
        rim_data.energy = 1.25
        rim_data.angle = 0.55
        rim_data.color = (0.95, 0.97, 1.0)
        if hasattr(rim_data, "use_shadow"):
            rim_data.use_shadow = False
        rim_obj = bpy.data.objects.new("L01_ClaySideFill", rim_data)
        rim_obj.rotation_euler = Vector((-0.88, -0.42, -0.40)).normalized().to_track_quat("-Z", "Y").to_euler()
        rim_obj.visible_shadow = False
        col.objects.link(rim_obj)

        sky_fill = bpy.data.lights.new("L01_SkyFill", type="SUN")
        sky_fill.energy = 0.70
        sky_fill.angle = 1.6
        sky_fill.color = (0.95, 0.97, 1.0)
        if hasattr(sky_fill, "use_shadow"):
            sky_fill.use_shadow = False
        sf_obj = bpy.data.objects.new("L01_SkyFill", sky_fill)
        sf_obj.rotation_euler = (0.04, -0.02, 0.0)
        sf_obj.visible_shadow = False
        col.objects.link(sf_obj)
    elif max_layer <= 5:
        # Stage 3-5 Overcast Urban Daylight with REAL soft shadows (calibrated to f_7.5 exposure)
        sun_data = bpy.data.lights.new("L03_OvercastSkyKey", type="SUN")
        sun_data.energy = 1.15
        sun_data.angle = 1.65
        sun_data.color = (0.97, 0.98, 1.0)
        sun_obj = bpy.data.objects.new("L03_OvercastSkyKey", sun_data)
        sun_obj.rotation_euler = Vector((0.32, -0.16, -0.88)).normalized().to_track_quat("-Z", "Y").to_euler()
        col.objects.link(sun_obj)

        # Downward canyon sky portal AREA light pouring natural overcast daylight without blowing out road
        fore_sky = bpy.data.lights.new("L03_CanyonSkyPortal", type="AREA")
        fore_sky.shape = "RECTANGLE"
        fore_sky.size = 13.0
        fore_sky.size_y = 75.0
        fore_sky.energy = 21500.0 if max_layer == 5 else 14500.0
        fore_sky.color = (0.96, 0.97, 1.0)
        fs_obj = bpy.data.objects.new("L03_CanyonSkyPortal", fore_sky)
        fs_obj.location = avenue_to_world(52.0, 0.0, 32.0, CFG)
        fs_obj.rotation_euler = (0.0, 0.0, -0.22)
        fs_obj.visible_glossy = False
        col.objects.link(fs_obj)

        # Gentle street-canyon bounce fill lifting left canyon facade shadows cleanly toward f_7.5 / f_13.5
        low_bounce = bpy.data.lights.new("L03_DayBounceFill", type="AREA")
        low_bounce.shape = "RECTANGLE"
        low_bounce.size = 9.0
        low_bounce.size_y = 75.0
        low_bounce.energy = 6400.0 if max_layer == 5 else 2600.0
        low_bounce.color = (0.95, 0.95, 0.97)
        if hasattr(low_bounce, "use_shadow"):
            low_bounce.use_shadow = False
        lb_obj = bpy.data.objects.new("L03_DayBounceFill", low_bounce)
        lb_obj.location = avenue_to_world(48.0, 1.2 if max_layer == 5 else 0.0, 5.2 if max_layer == 5 else 4.2, CFG)
        lb_obj.rotation_euler = (0.0, -0.65 if max_layer == 5 else -0.35, -0.20)
        lb_obj.visible_shadow = False
        lb_obj.visible_glossy = False
        col.objects.link(lb_obj)

        # Subtle broad far sky fill past overpass (no spotlight hot-streaks on skyline walls)
        far_wash = bpy.data.lights.new("L03_HorizonWash", type="AREA")
        far_wash.shape = "RECTANGLE"
        far_wash.size = 24.0
        far_wash.size_y = 32.0
        far_wash.energy = 4800.0 if max_layer == 5 else 3200.0
        far_wash.color = (0.94, 0.96, 1.0)
        fw_obj = bpy.data.objects.new("L03_HorizonWash", far_wash)
        fw_obj.location = avenue_to_world(142.0, -2.0, 30.0, CFG)
        fw_obj.rotation_euler = (0.08, 0.0, -0.45)
        fw_obj.visible_glossy = False
        col.objects.link(fw_obj)


def _setup_camera_rig():
    col = l01_blockout.ensure_collection("CAM_Rig")
    for name in ("AvenueCam", "AvenueCam_Target"):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    cam_data = bpy.data.cameras.new("AvenueCam")
    cam_data.lens = CFG.cam_lens_mm
    cam_data.sensor_width = CFG.cam_sensor_width_mm
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.shift_y = CFG.cam_shift_y
    cam_data.clip_start = 0.15
    cam_data.clip_end = 550.0
    cam_obj = bpy.data.objects.new("AvenueCam", cam_data)
    col.objects.link(cam_obj)

    bpy.context.scene.camera = cam_obj
    return cam_obj


def set_state(layer: int, t: float) -> None:
    bpy.context.scene.frame_set(max(1, int(round(t * CFG.fps))))
    frac = max(0.0, min(1.0, t / max(0.01, CFG.total_duration_sec)))
    cam_s = CFG.cam_s_start_m + frac * (CFG.cam_s_end_m - CFG.cam_s_start_m)
    yaw_deg = CFG.cam_yaw_start_deg + frac * (CFG.cam_yaw_end_deg - CFG.cam_yaw_start_deg)
    # Linear curb glide matching 4.5s (-9.635m) -> 15.5s (-8.800m), clamped safely left of -7.84m rail
    cam_lat_lin = CFG.cam_lateral_start_m + t * ((-8.800 - (-9.635)) / 11.0)
    cam_lat = min(-8.15, max(-10.10, cam_lat_lin))

    cam_obj = bpy.data.objects.get("AvenueCam")
    if cam_obj:
        cam_obj.location = avenue_to_world(cam_s, cam_lat, CFG.cam_height_m, CFG)
        # Level zero-pitch orientation: +90 deg X faces +Y, -yaw_deg Z turns right toward +X
        cam_obj.rotation_mode = "XYZ"
        cam_obj.rotation_euler = (math.pi * 0.5, 0.0, -math.radians(yaw_deg))


def _set_background_low_priority() -> None:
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

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.05 if max_layer <= 2 else 0.15

    scene.render.engine = CFG.preview_engine
    if CFG.preview_engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.04
        scene.cycles.use_denoising = True
        if hasattr(scene.cycles, "denoiser"):
            try:
                scene.cycles.denoiser = "OPENIMAGEDENOISE"
            except Exception:
                pass
        if hasattr(scene.cycles, "denoising_use_gpu"):
            scene.cycles.denoising_use_gpu = True
        scene.cycles.max_bounces = 5 if max_layer >= 5 else 4
        scene.cycles.diffuse_bounces = 3 if max_layer >= 5 else 2
        scene.cycles.glossy_bounces = 4 if max_layer >= 6 else 3
        prefs = bpy.context.preferences.addons.get("cycles")
        if prefs:
            cp = prefs.preferences
            for backend in ("CUDA", "OPTIX"):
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


def build_to_layer(max_layer: int, t: float, do_preview: bool, samples: int, out_path: str | None = None) -> dict:
    _set_background_low_priority()
    _reset_empty_scene()
    _setup_world(max_layer)
    _setup_lights(max_layer)
    _setup_camera_rig()
    _configure_render(samples, max_layer)

    l01_stats = l01_blockout.build(CFG)
    l02_stats = l02_model.build(CFG) if max_layer >= 2 else None
    l03_stats = l03_color.build(CFG) if max_layer >= 3 else None
    l04_stats = l04_texture.build(CFG) if max_layer >= 4 else None
    l05_stats = l05_materials.apply(CFG) if max_layer >= 5 else None
    set_state(max_layer, t)
    l06_stats = l06_sky.setup(CFG, max_layer=max_layer, t=t) if max_layer >= 6 else None
    l07_stats = l07_sun.setup(CFG, max_layer=max_layer, t=t) if max_layer >= 7 else None
    l08_stats = l08_air.setup(CFG, max_layer=max_layer, t=t) if max_layer >= 8 else None
    set_state(max_layer, t)

    scenes_dir = os.path.join(PROJECT_DIR, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)
    layer_blend = os.path.join(scenes_dir, f"{CFG.slug}_l{max_layer:02d}.blend")
    current_blend = os.path.join(scenes_dir, f"{CFG.slug}_current.blend")
    bpy.ops.wm.save_as_mainfile(filepath=layer_blend)
    bpy.ops.wm.save_as_mainfile(filepath=current_blend)

    qa_cols = ["01_Blockout"] + (["02_Model"] if max_layer >= 2 else []) + (["03_Color"] if max_layer >= 3 else [])
    qa_targets = [
        o.name
        for cname in qa_cols
        if cname in bpy.data.collections
        for o in bpy.data.collections[cname].objects
        if o.type == "MESH"
    ]
    qa_result = qa_check.run(objects=qa_targets, profile="render", eps=0.001, tol=0.002)

    preview_path = None
    if do_preview:
        if out_path:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            preview_path = out_path
        else:
            prev_dir = os.path.join(PROJECT_DIR, "renders", "preview")
            os.makedirs(prev_dir, exist_ok=True)
            preview_path = os.path.join(prev_dir, f"l{max_layer:02d}_preview_t{t:.1f}.png")
        bpy.context.scene.render.filepath = preview_path
        bpy.ops.render.render(write_still=True)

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
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--out", type=str, default=None)
    args = ap.parse_args(argv)

    result = build_to_layer(args.layer, args.t, args.preview, args.samples, args.out)
    print("@@JSON@@" + json.dumps(result))


if __name__ == "__main__":
    main()
