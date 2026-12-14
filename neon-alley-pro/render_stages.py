"""Resumable CUDA GPU sequence renderer for Hook + Layers 01..08 (`neon-alley-pro`).

Uses the verified layer `.blend` files (`scenes/neon-alley-pro_l01.blend .. l08.blend`),
applies fast Cycles CUDA + OIDN + Light Tree + persistent-data optimizations without
sacrificing visual fidelity, and renders exact overlapping frames for smooth HyperFrames
glowing shockwave transitions.

Usage:
    python C:/Users/A/AgentSkillsLibrary/blender/blender-core/scripts/run_in_blender.py render_stages.py -- --fps 24 --res-pct 67 --resume
"""

import argparse
import json
import math
import os
import sys
import time
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from config import CFG  # noqa: E402
from alley_math import alley_to_world  # noqa: E402


STAGE_META = [
    {"id": "s00_hook", "layer": 8, "num": 0, "title": "Hook",      "blend": "neon-alley-pro_l08.blend"},
    {"id": "s01",      "layer": 1, "num": 1, "title": "Blockout",  "blend": "neon-alley-pro_l01.blend"},
    {"id": "s02",      "layer": 2, "num": 2, "title": "Model",     "blend": "neon-alley-pro_l02.blend"},
    {"id": "s03",      "layer": 3, "num": 3, "title": "Color",     "blend": "neon-alley-pro_l03.blend"},
    {"id": "s04",      "layer": 4, "num": 4, "title": "Texture",   "blend": "neon-alley-pro_l04.blend"},
    {"id": "s05",      "layer": 5, "num": 5, "title": "Materials", "blend": "neon-alley-pro_l05.blend"},
    {"id": "s06",      "layer": 6, "num": 6, "title": "Neon",      "blend": "neon-alley-pro_l06.blend"},
    {"id": "s07",      "layer": 7, "num": 7, "title": "Rain",      "blend": "neon-alley-pro_l07.blend"},
    {"id": "s08",      "layer": 8, "num": 8, "title": "Air",       "blend": "neon-alley-pro_l08.blend"},
]


def _enable_cycles_cuda(layer_num: int, res_pct: int, samples_hi: int, samples_lo: int) -> str:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = CFG.res_x
    sc.render.resolution_y = CFG.res_y
    sc.render.resolution_percentage = res_pct
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_persistent_data = True

    prefs = bpy.context.preferences.addons.get("cycles")
    backend_used = "CPU"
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
                    sc.cycles.device = "GPU"
                    backend_used = backend
                    break
            except Exception:
                continue

    sc.cycles.use_adaptive_sampling = True
    if layer_num >= 7:
        sc.cycles.samples = samples_hi
        sc.cycles.adaptive_threshold = 0.055 if res_pct < 100 else 0.06
    elif layer_num >= 5:
        sc.cycles.samples = max(12, samples_hi - 2)
        sc.cycles.adaptive_threshold = 0.06
    else:
        sc.cycles.samples = samples_lo
        sc.cycles.adaptive_threshold = 0.06

    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 6

    sc.cycles.use_denoising = True
    if hasattr(sc.cycles, "denoiser"):
        try:
            sc.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
    if hasattr(sc.cycles, "denoising_use_gpu"):
        sc.cycles.denoising_use_gpu = True
    if hasattr(sc.cycles, "use_light_tree"):
        sc.cycles.use_light_tree = True

    if layer_num >= 8:
        sc.cycles.volume_bounces = 0
        sc.cycles.volume_biased = True
        sc.cycles.volume_step_rate = 12.0
        sc.cycles.volume_max_steps = 18
        hz = bpy.data.objects.get("L08_Alley_Haze")
        if hz:
            # Cover full alley canyon (-3.85..+8.65m X, 0..27m Z) cleanly without empty outer wall volume
            hz.scale = (0.70, 1.0, 0.85)
            hz.location.x = 2.4

    return backend_used


def _step_state(t_video: float, total_video_dur: float, layer_num: int) -> None:
    sc = bpy.context.scene
    # Map video time linearly onto full camera & rain/steam progression range (0..CFG.total_duration_sec)
    frac = max(0.0, min(1.0, t_video / max(0.01, total_video_dur)))
    t_sim = frac * CFG.total_duration_sec
    exact_frame = max(1.0, t_sim * float(CFG.fps))
    f_int = int(exact_frame)
    sc.frame_set(f_int, subframe=exact_frame - f_int)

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

    sc.render.use_compositing = (layer_num >= 8)


def compute_schedule(fps: int, scale_time: float, overlap_sec: float):
    durs = [CFG.hook_duration_sec * scale_time] + [d * scale_time for d in CFG.layer_durations_sec]
    total_dur = sum(durs)
    overlap_frames = max(0, int(round(overlap_sec * fps)))
    schedule = []
    cur_frame = 0
    for idx, (meta, dur) in enumerate(zip(STAGE_META, durs)):
        base_frames = max(1, int(round(dur * fps)))
        tail_frames = overlap_frames if idx < len(STAGE_META) - 1 else 0
        start_f = cur_frame
        end_f_base = cur_frame + base_frames - 1
        end_f_render = end_f_base + tail_frames
        schedule.append({
            **meta,
            "duration_sec": round(base_frames / fps, 4),
            "start_sec": round(start_f / fps, 4),
            "tail_sec": round(tail_frames / fps, 4),
            "render_duration_sec": round((end_f_render - start_f + 1) / fps, 4),
            "start_frame": start_f,
            "end_frame_base": end_f_base,
            "end_frame_render": end_f_render,
            "frame_count": end_f_render - start_f + 1,
        })
        cur_frame += base_frames
    return schedule, round(cur_frame / fps, 4), cur_frame


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res-pct", type=int, default=67)
    ap.add_argument("--scale-time", type=float, default=1.0)
    ap.add_argument("--overlap-sec", type=float, default=0.38)
    ap.add_argument("--samples-hi", type=int, default=16)
    ap.add_argument("--samples-lo", type=int, default=12)
    ap.add_argument("--stages", type=str, default="0,1,2,3,4,5,6,7,8")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    want_nums = {int(x.strip()) for x in args.stages.split(",") if x.strip()}
    schedule, total_dur, total_timeline_frames = compute_schedule(args.fps, args.scale_time, args.overlap_sec)

    stages_root = os.path.join(PROJECT_DIR, "renders", "stages")
    os.makedirs(stages_root, exist_ok=True)
    manifest = {
        "fps": args.fps,
        "res_pct": args.res_pct,
        "render_width": int(round(CFG.res_x * args.res_pct / 100.0)),
        "render_height": int(round(CFG.res_y * args.res_pct / 100.0)),
        "target_width": CFG.res_x,
        "target_height": CFG.res_y,
        "total_duration_sec": total_dur,
        "total_timeline_frames": total_timeline_frames,
        "overlap_sec": args.overlap_sec,
        "stages": schedule,
    }
    manifest_path = os.path.join(stages_root, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    if args.dry_run:
        print("@@JSON@@" + json.dumps(manifest))
        return

    t_all = time.perf_counter()
    stats = {}
    for st in schedule:
        if st["num"] not in want_nums:
            continue
        blend_path = os.path.join(PROJECT_DIR, "scenes", st["blend"])
        out_dir = os.path.join(stages_root, st["id"])
        os.makedirs(out_dir, exist_ok=True)

        # Quick check if all frames already exist on disk when --resume is passed
        missing = []
        for f_idx in range(st["start_frame"], st["end_frame_render"] + 1):
            fp = os.path.join(out_dir, f"frame_{f_idx:04d}.png")
            if not (args.resume and os.path.exists(fp) and os.path.getsize(fp) > 1024):
                missing.append((f_idx, fp))
        if not missing:
            print(f"[SKIP] {st['id']} already complete ({st['frame_count']} frames)", flush=True)
            stats[st["id"]] = {"rendered": 0, "skipped": st["frame_count"]}
            continue

        bpy.ops.wm.open_mainfile(filepath=blend_path)
        backend = _enable_cycles_cuda(st["layer"], args.res_pct, args.samples_hi, args.samples_lo)
        sc = bpy.context.scene
        t_stage = time.perf_counter()
        print(
            f"[STAGE {st['id']}] L{st['layer']} {backend} res={args.res_pct}% "
            f"to_render={len(missing)}/{st['frame_count']}",
            flush=True,
        )
        for idx_m, (f_idx, fp) in enumerate(missing):
            t_vid = f_idx / float(args.fps)
            _step_state(t_vid, total_dur, st["layer"])
            sc.render.filepath = fp
            bpy.ops.render.render(write_still=True)
            if (idx_m + 1) % 10 == 0 or idx_m + 1 == len(missing):
                dt = time.perf_counter() - t_stage
                avg = dt / (idx_m + 1)
                eta = avg * (len(missing) - idx_m - 1)
                print(
                    f"  [{st['id']}] {idx_m + 1}/{len(missing)} (avg={avg:.1f}s/f, stage_eta={eta/60:.1f}m)",
                    flush=True,
                )

        stats[st["id"]] = {
            "rendered": len(missing),
            "skipped": st["frame_count"] - len(missing),
            "sec": round(time.perf_counter() - t_stage, 1),
        }

    print("@@JSON@@" + json.dumps({"elapsed_sec": round(time.perf_counter() - t_all, 1), "stages": stats}))


if __name__ == "__main__":
    main()
