"""Master editable builder for neon-alley-pro (Blender 5.3 Pro 8-Layer Pipeline).

Rebuilds Layers 1..8 deterministically from config.py, verifies geometry via qa_check.py,
configures clean Material Preview viewport shading so the user immediately sees colors &
lights upon opening scenes/neon-alley-pro_final.blend, and optionally renders previews.

Usage:
    python C:/Users/A/AgentSkillsLibrary/blender/blender-core/scripts/run_in_blender.py build_all.py -- --stage 8
"""

import argparse
import json
import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from config import CFG  # noqa: E402
import scene  # noqa: E402


def _set_viewport_material_preview() -> int:
    """Switch all 3D Viewports to MATERIAL preview so opening _final.blend shows full colors."""
    updated = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.shading.type = "MATERIAL"
                    space.shading.use_scene_lights = True
                    space.shading.use_scene_world = True
                    updated += 1
    return updated


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=8, help="Build up to layer 1..8")
    ap.add_argument("--t", type=float, default=4.5, help="Initial camera timeline position (s)")
    ap.add_argument("--samples", type=int, default=CFG.preview_samples)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--solid-viewport", action="store_true", help="Keep default Solid viewport shading")
    args = ap.parse_args(argv)

    res = scene.build_to_layer(args.stage, args.t, args.preview, args.samples)
    vp_updated = 0 if args.solid_viewport else _set_viewport_material_preview()

    final_blend = os.path.join(PROJECT_DIR, "scenes", f"{CFG.slug}_final.blend")
    bpy.ops.wm.save_as_mainfile(filepath=final_blend)
    res["blend_final"] = final_blend
    res["viewport_material_spaces"] = vp_updated
    print("@@JSON@@" + json.dumps(res))


if __name__ == "__main__":
    main()
