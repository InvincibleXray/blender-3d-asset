"""Layer 02 — Complete Architectural & Street Detail Master (`02_Model` collection).

Coordinates `02_Architecture`, `02_Signage`, `02_Utilities`, and `02_Street_Props`
sub-collections inside `02_Model` so everything toggles and edits cleanly.
"""

import bpy
from layers.l01_blockout import ensure_collection, clear_collection, _get_clay_ao_material
from layers import l02_arch, l02_props_signs


def _ensure_subcollection(name: str, parent: bpy.types.Collection) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        parent.children.link(col)
    return col


def build(cfg) -> dict:
    """Build all Layer 02 details inside semantic sub-collections of `02_Model`."""
    col_root = ensure_collection("02_Model")
    sub_arch = _ensure_subcollection("02_Architecture", col_root)
    sub_signs = _ensure_subcollection("02_Signage", col_root)
    sub_util = _ensure_subcollection("02_Utilities", col_root)
    sub_props = _ensure_subcollection("02_Street_Props", col_root)

    for sc in (col_root, sub_arch, sub_signs, sub_util, sub_props):
        clear_collection(sc)

    # Neutral clay materials for Layer 2 inspection (subtle tone separation, AO depth)
    mats = {
        "frame": _get_clay_ao_material("L02_Clay_Frame", (0.30, 0.31, 0.33, 1.0), (0.16, 0.17, 0.19, 1.0), roughness=0.72, ao_dist=0.55),
        "glass": _get_clay_ao_material("L02_Clay_Glass", (0.19, 0.20, 0.22, 1.0), (0.12, 0.13, 0.15, 1.0), roughness=0.35, ao_dist=0.45, specular=0.65),
        "trim": _get_clay_ao_material("L02_Clay_Trim", (0.46, 0.47, 0.49, 1.0), (0.26, 0.27, 0.29, 1.0), roughness=0.78, ao_dist=0.65),
        "balcony_metal": _get_clay_ao_material("L02_Clay_Metal", (0.24, 0.25, 0.27, 1.0), (0.13, 0.14, 0.16, 1.0), roughness=0.55, ao_dist=0.45, specular=0.50),
        "shutter": _get_clay_ao_material("L02_Clay_Shutter", (0.42, 0.43, 0.45, 1.0), (0.24, 0.25, 0.27, 1.0), roughness=0.62, ao_dist=0.50, specular=0.45),
        "awning": _get_clay_ao_material("L02_Clay_Awning", (0.34, 0.35, 0.37, 1.0), (0.19, 0.20, 0.22, 1.0), roughness=0.88, ao_dist=0.60),
        "cable": _get_clay_ao_material("L02_Clay_Cable", (0.15, 0.16, 0.18, 1.0), (0.09, 0.10, 0.12, 1.0), roughness=0.68, ao_dist=0.30),
        "sign_face": _get_clay_ao_material("L02_Clay_SignFace", (0.54, 0.55, 0.57, 1.0), (0.32, 0.33, 0.35, 1.0), roughness=0.72, ao_dist=0.40),
        "sign_rim": _get_clay_ao_material("L02_Clay_SignRim", (0.64, 0.65, 0.67, 1.0), (0.38, 0.39, 0.41, 1.0), roughness=0.45, ao_dist=0.35, specular=0.55),
        "sign_text": _get_clay_ao_material("L02_Clay_SignText", (0.22, 0.23, 0.25, 1.0), (0.12, 0.13, 0.15, 1.0), roughness=0.65, ao_dist=0.30),
        "crate_plastic": _get_clay_ao_material("L02_Clay_Crate", (0.38, 0.39, 0.41, 1.0), (0.20, 0.21, 0.23, 1.0), roughness=0.60, ao_dist=0.40, specular=0.42),
    }

    arch_stats = l02_arch.build(sub_arch, cfg, mats)
    props_stats = l02_props_signs.build(sub_signs, sub_util, sub_props, cfg, mats)
    return {**arch_stats, **props_stats}
