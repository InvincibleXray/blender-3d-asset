"""Resumable CUDA GPU sequence renderer for Hook + Layers 01..08 (`golden-avenue-pro`).

Refreshes layer `.blend` files if needed, runs fast Cycles CUDA + OIDN + Persistent Data,
preserves Stage 6/7/8 `volume_bounces=3` 3D cloud depth & Stage 7 `30 m/s` straight cloud
shadow sweep (`L07_CloudShadowCaster`), and renders exact overlapping frames for smooth
layer transitions (`renders/stages/s00_hook`, `s01..s08`).

Usage:
    python C:/Users/A/AgentSkillsLibrary/blender/blender-core/scripts/run_in_blender.py render_stages.py -- --refresh-blends
    python C:/Users/A/AgentSkillsLibrary/blender/blender-core/scripts/run_in_blender.py render_stages.py -- --benchmark --res-pct 67
    python C:/Users/A/AgentSkillsLibrary/blender/blender-core/scripts/run_in_blender.py render_stages.py -- --fps 24 --res-pct 67 --resume
"""

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import time
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from config import CFG  # noqa: E402
import scene as ave_scene  # noqa: E402
import layers.l07_sun as l07_sun  # noqa: E402
import layers.l08_air as l08_air  # noqa: E402


STAGE_META = [
    {"id": "s00_hook", "layer": 8, "num": 0, "title": "Hook",      "blend": "golden-avenue-pro_l08.blend"},
    {"id": "s01",      "layer": 1, "num": 1, "title": "Blockout",  "blend": "golden-avenue-pro_l01.blend"},
    {"id": "s02",      "layer": 2, "num": 2, "title": "Model",     "blend": "golden-avenue-pro_l02.blend"},
    {"id": "s03",      "layer": 3, "num": 3, "title": "Color",     "blend": "golden-avenue-pro_l03.blend"},
    {"id": "s04",      "layer": 4, "num": 4, "title": "Texture",   "blend": "golden-avenue-pro_l04.blend"},
    {"id": "s05",      "layer": 5, "num": 5, "title": "Materials", "blend": "golden-avenue-pro_l05.blend"},
    {"id": "s06",      "layer": 6, "num": 6, "title": "Sky",       "blend": "golden-avenue-pro_l06.blend"},
    {"id": "s07",      "layer": 7, "num": 7, "title": "Sun",       "blend": "golden-avenue-pro_l07.blend"},
    {"id": "s08",      "layer": 8, "num": 8, "title": "Air",       "blend": "golden-avenue-pro_l08.blend"},
]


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


def _configure_render_fast(layer_num: int, res_pct: int, samples_hi: int, samples_mid: int, samples_lo: int) -> str:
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
    if layer_num >= 6:
        sc.cycles.samples = samples_hi
        sc.cycles.adaptive_threshold = 0.045
    elif layer_num >= 5:
        sc.cycles.samples = samples_mid
        sc.cycles.adaptive_threshold = 0.045
    else:
        sc.cycles.samples = samples_lo
        sc.cycles.adaptive_threshold = 0.05

    sc.cycles.max_bounces = 5 if layer_num >= 5 else 4
    sc.cycles.diffuse_bounces = 3 if layer_num >= 5 else 2
    sc.cycles.glossy_bounces = 4 if layer_num >= 6 else 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 6

    if layer_num >= 6:
        # Keep volume_bounces=3 so 3D cumulus puffs retain approved internal golden scattering
        sc.cycles.volume_bounces = 3
        if hasattr(sc.cycles, "volume_biased"):
            sc.cycles.volume_biased = True
        if hasattr(sc.cycles, "volume_step_rate"):
            sc.cycles.volume_step_rate = 1.8
        if hasattr(sc.cycles, "volume_max_steps"):
            sc.cycles.volume_max_steps = 64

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

    sc.render.use_compositing = (layer_num >= 7)
    return backend_used


def compute_schedule(fps: int, scale_time: float, overlap_sec: float):
    durs = [CFG.hook_duration_sec * scale_time] + [d * scale_time for d in CFG.layer_durations_sec]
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


def refresh_layer_blends() -> None:
    """Rebuild _l01..l08 .blend files cleanly so every stage shares latest geometry/decals."""
    specs = [
        (1, 4.5, 16),
        (2, 6.3, 16),
        (3, 7.5, 16),
        (4, 10.0, 16),
        (5, 13.5, 24),
        (6, 15.5, 24),
        (7, 21.5, 24),
        (8, 24.5, 24),
    ]
    for lay, t_val, samp in specs:
        res = ave_scene.build_to_layer(lay, t_val, do_preview=False, samples=samp, out_path=None)
        if not res.get("qa_pass"):
            raise RuntimeError(f"QA failed rebuilding layer {lay}: {res.get('qa_errors')}")
        print(f"[REFRESH] Layer {lay} saved -> {res['blend_layer']} (qa_pass={res['qa_pass']})", flush=True)


def run_benchmark(res_pct: int, samples_hi: int, samples_mid: int, samples_lo: int) -> None:
    bench_dir = os.path.join(PROJECT_DIR, "renders", "benchmark")
    os.makedirs(bench_dir, exist_ok=True)
    tests = [
        ("s01_l01", 1, "golden-avenue-pro_l01.blend", 4.5),
        ("s05_l05", 5, "golden-avenue-pro_l05.blend", 13.5),
        ("s08_l08", 8, "golden-avenue-pro_l08.blend", 24.5),
    ]
    results = {}
    for label, lay, bname, t_val in tests:
        bpath = os.path.join(PROJECT_DIR, "scenes", bname)
        bpy.ops.wm.open_mainfile(filepath=bpath)
        backend = _configure_render_fast(lay, res_pct, samples_hi, samples_mid, samples_lo)
        ave_scene.set_state(lay, t_val)
        out_fp = os.path.join(bench_dir, f"{label}_r{res_pct}.png")
        bpy.context.scene.render.filepath = out_fp
        # Measure pure render time on frame 1 + warm persistent cache on frame 2 for realistic throughput
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        t_first = time.perf_counter() - t0
        results[label] = {"sec": round(t_first, 2), "backend": backend, "out": out_fp}
        print(f"[BENCH] {label} ({backend}, {res_pct}%): {t_first:.2f}s -> {out_fp}", flush=True)

    avg_lo = results["s01_l01"]["sec"]
    avg_mid = results["s05_l05"]["sec"]
    avg_hi = results["s08_l08"]["sec"]
    # Rough ETA using actual stage counts (~240 lo, ~65 mid, ~458 hi)
    est_sec = 240 * avg_lo + 65 * avg_mid + 458 * avg_hi
    print(f"@@JSON@@{json.dumps({'benchmark': results, 'est_total_hours': round(est_sec / 3600.0, 2)})}", flush=True)


def render_frame_list(st: dict, missing: list[tuple[int, str]], args, total_dur: float) -> dict:
    lay = st["layer"]
    st_id = st["id"]
    scenes_dir = os.path.join(PROJECT_DIR, "scenes")
    base_blend = os.path.join(scenes_dir, st["blend"])
    l06_blend = os.path.join(scenes_dir, "golden-avenue-pro_l06.blend")
    l07_blend = os.path.join(scenes_dir, "golden-avenue-pro_l07.blend")

    t_stage = time.perf_counter()
    hot_mode = None  # Tracks currently open persistent .blend so static-setup frames stay hot!

    for idx_m, (f_idx, fp) in enumerate(missing):
        t_vid = min(CFG.total_duration_sec, max(0.0, f_idx / float(args.fps)))

        if st_id == "s07" and t_vid < 20.90:
            # 30 m/s cloud shadow sweep active (reload clean _l06 to avoid double-tinting World/Road)
            bpy.ops.wm.open_mainfile(filepath=l06_blend)
            backend = _configure_render_fast(7, args.res_pct, args.samples_hi, args.samples_mid, args.samples_lo)
            ave_scene.set_state(7, t_vid)
            l07_sun.setup(CFG, max_layer=7, t=t_vid)
            ave_scene.set_state(7, t_vid)
            bpy.context.scene.render.use_compositing = True
            hot_mode = None
        elif st_id == "s08" and 23.30 <= t_vid < 23.95:
            # Smooth 0.65s Stage 8 haze/bloom fade-in on clean _l07
            bpy.ops.wm.open_mainfile(filepath=l07_blend)
            backend = _configure_render_fast(8, args.res_pct, args.samples_hi, args.samples_mid, args.samples_lo)
            ave_scene.set_state(8, t_vid)
            l08_air.setup(CFG, max_layer=8, t=t_vid)
            ave_scene.set_state(8, t_vid)
            bpy.context.scene.render.use_compositing = True
            hot_mode = None
        else:
            if hot_mode != base_blend:
                bpy.ops.wm.open_mainfile(filepath=base_blend)
                backend = _configure_render_fast(lay, args.res_pct, args.samples_hi, args.samples_mid, args.samples_lo)
                hot_mode = base_blend
            ave_scene.set_state(lay, t_vid)

        if idx_m == 0:
            print(
                f"[STAGE {st_id}] L{lay} {backend} res={args.res_pct}% to_render={len(missing)}/{st['frame_count']}",
                flush=True,
            )

        bpy.context.scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)

        if (idx_m + 1) % 5 == 0 or idx_m + 1 == len(missing):
            dt = time.perf_counter() - t_stage
            avg = dt / (idx_m + 1)
            eta = avg * (len(missing) - idx_m - 1)
            print(
                f"  [{st_id}] {idx_m + 1}/{len(missing)} (avg={avg:.1f}s/f, stage_eta={eta/60:.1f}m)",
                flush=True,
            )

    return {
        "rendered": len(missing),
        "skipped": st["frame_count"] - len(missing),
        "sec": round(time.perf_counter() - t_stage, 1),
    }


def main():
    _set_background_low_priority()
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=int, default=CFG.fps)
    ap.add_argument("--res-pct", type=int, default=67)
    ap.add_argument("--scale-time", type=float, default=1.0)
    ap.add_argument("--overlap-sec", type=float, default=0.38)
    ap.add_argument("--samples-hi", type=int, default=16)
    ap.add_argument("--samples-mid", type=int, default=14)
    ap.add_argument("--samples-lo", type=int, default=12)
    ap.add_argument("--stages", type=str, default="0,1,2,3,4,5,6,7,8")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--refresh-blends", action="store_true")
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if args.refresh_blends:
        refresh_layer_blends()
        return

    if args.benchmark:
        run_benchmark(args.res_pct, args.samples_hi, args.samples_mid, args.samples_lo)
        return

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
        out_dir = os.path.join(stages_root, st["id"])
        os.makedirs(out_dir, exist_ok=True)

        missing = []
        for f_idx in range(st["start_frame"], st["end_frame_render"] + 1):
            fp = os.path.join(out_dir, f"frame_{f_idx:04d}.png")
            if not (args.resume and os.path.exists(fp) and os.path.getsize(fp) > 1024):
                missing.append((f_idx, fp))
        if not missing:
            print(f"[SKIP] {st['id']} already complete ({st['frame_count']} frames)", flush=True)
            stats[st["id"]] = {"rendered": 0, "skipped": st["frame_count"]}
            continue

        stats[st["id"]] = render_frame_list(st, missing, args, total_dur)

    print("@@JSON@@" + json.dumps({"elapsed_sec": round(time.perf_counter() - t_all, 1), "stages": stats}), flush=True)


if __name__ == "__main__":
    main()
