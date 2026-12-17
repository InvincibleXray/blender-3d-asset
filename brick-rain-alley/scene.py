"""Master scene orchestrator for brick-rain-alley (Blender 5.3 Pro 8-Layer + Toy Blockout)."""

import argparse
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
from layers import l00_toy_blockout, l01_model, l02_color, l03_texture, l04_shading, l05_lighting, l06_fog, l07_rain  # noqa: E402
import qa_check  # noqa: E402


def _reset_empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _setup_camera(time_sec: float = 3.5):
    cam_col = l00_toy_blockout.ensure_collection("CAM_Rig")
    for obj in list(cam_col.objects):
        if obj.type == "CAMERA":
            bpy.data.objects.remove(obj, do_unlink=True)

    cam_data = bpy.data.cameras.new("AlleyCam")
    cam_data.lens = CFG.cam_lens_mm
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.shift_x = CFG.cam_shift_x
    cam_data.shift_y = CFG.cam_shift_y
    cam_data.clip_start = 0.05
    cam_data.clip_end = 250.0

    cam_obj = bpy.data.objects.new("AlleyCam", cam_data)
    u = max(0.0, min(1.0, time_sec / 25.333))
    cy = CFG.cam_y_start + (CFG.cam_y_end - CFG.cam_y_start) * u
    cam_obj.location = Vector((CFG.cam_x, cy, CFG.cam_z))
    # Level +Y view (dead plumb vertical walls)
    cam_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    cam_col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def _configure_render(max_layer: int, preview: bool = True, res_pct: int = 100):
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.resolution_x = CFG.res_x
    scene.render.resolution_y = CFG.res_y
    scene.render.resolution_percentage = res_pct
    scene.render.fps = CFG.fps

    if max_layer == 0:
        # True crisp retro pixel-staircase render: render at low pixel grid (0 AA)
        # so Compositor or cv2 nearest upscale produces chunky voxel edges matching REF!
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.filter_size = 0.01
        scene.render.resolution_x = CFG.toy_pixel_w
        scene.render.resolution_y = CFG.toy_pixel_h
        scene.render.resolution_percentage = 100
        if hasattr(scene, "eevee"):
            scene.eevee.taa_render_samples = 1
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.use_nodes = False
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "GPU"
        scene.cycles.samples = 28 if preview else 56
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 4
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.03
        prefs = bpy.context.preferences.addons.get("cycles")
        if prefs:
            cp = prefs.preferences
            for backend in ("CUDA", "OPTIX"):
                try:
                    cp.compute_device_type = backend
                    cp.get_devices()
                    gpu_devs = [d for d in cp.devices if d.type == backend]
                    if gpu_devs:
                        for d in cp.devices:
                            d.use = (d in gpu_devs)
                        scene.cycles.device = "GPU"
                        break
                except Exception:
                    pass
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = 0.05


def build_scene(max_layer: int = 1, time_sec: float = 4.8, preview: bool = True, res_pct: int = 100):
    _reset_empty_scene()
    if max_layer == 0:
        l00_toy_blockout.setup(time_sec=time_sec)
        l00_toy_blockout.setup_world_and_lighting()
    else:
        l01_model.setup(time_sec=time_sec)
        if max_layer >= 2:
            l02_color.setup(time_sec=time_sec)
        if max_layer >= 3:
            l03_texture.setup(time_sec=time_sec)
        if max_layer >= 4:
            l04_shading.setup(time_sec=time_sec)
            l04_shading.setup_world_and_lighting()
            if max_layer >= 5:
                l05_lighting.setup()
            if max_layer >= 6:
                l06_fog.setup()
        elif max_layer == 3:
            l03_texture.setup_world_and_lighting()
        elif max_layer == 2:
            l02_color.setup_world_and_lighting()
        else:
            l01_model.setup_world_and_lighting()
    _setup_camera(time_sec=time_sec)
    _configure_render(max_layer=max_layer, preview=preview, res_pct=res_pct)
    if max_layer >= 7:
        l07_rain.setup(time_sec)


def run_qa():
    # Exclude airborne particle/raindrop strips from grounded-asset island check
    mesh_names = [o.name for o in bpy.data.objects if o.type == "MESH" and "Rain" not in o.name]
    res = qa_check.run(objects=mesh_names, profile="render")
    for warning in res.get("warnings", []):
        print("QA_WARNING:", warning)
    print("QA_JSON:" + json.dumps({"qa_pass": res.get("pass"), "qa_errors": res.get("errors", []), "warnings_count": len(res.get("warnings", []))}))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--layer", type=int, default=0)
    ap.add_argument("--t", type=float, default=3.5)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--res-pct", type=int, default=100)
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--save-blend", type=str, default="")
    ap.add_argument("--qa", action="store_true")
    args = ap.parse_args(argv)

    build_scene(max_layer=args.layer, time_sec=args.t, preview=args.preview, res_pct=args.res_pct)
    if args.qa:
        run_qa()
    if args.save_blend:
        os.makedirs(os.path.dirname(os.path.abspath(args.save_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
    if args.out:
        out_abs = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(out_abs), exist_ok=True)
        bpy.context.scene.render.filepath = out_abs
        bpy.context.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
