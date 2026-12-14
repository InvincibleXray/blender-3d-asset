"""Layer 01 — Sculpted Curved Avenue Blockout (`01_Blockout`).

CV-calibrated to Dgu3GaZBxl6 (`f_4.5`):
- Straight foreground + smooth circular rightward curve (+22 deg) toward twin-pier overpass
- 4-lane road ribbon, raised sidewalks, pre-overpass refuge island, curved twin guardrails
- Separated slender left-side towers (3-4m gaps down to sidewalk) & monolithic right towers
- Elevated pedestrian overpass skybridge + curved sawtooth midground skyline + hero gap tower
"""

import math
import bmesh
import bpy
from mathutils import Matrix, Vector

from avenue_math import (
    avenue_to_world,
    building_line_half_width,
    building_line_left,
    building_line_right,
    road_half_width,
    yaw_from_s,
)


def ensure_collection(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def _make_clay_mat(name: str, rgba: tuple, rough: float = 0.85) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_extruded_strip(col, name: str, s_vals: list[float], lat_left: float, lat_right: float,
                          z_bottom: float, z_top: float, mat: bpy.types.Material, role: str):
    """Build a watertight manifold curved ribbon slab along the avenue spline."""
    bm = bmesh.new()
    rings = []
    for s in s_vals:
        v_bl = bm.verts.new(avenue_to_world(s, lat_left, z_bottom, _CFG_CACHE))
        v_br = bm.verts.new(avenue_to_world(s, lat_right, z_bottom, _CFG_CACHE))
        v_tr = bm.verts.new(avenue_to_world(s, lat_right, z_top, _CFG_CACHE))
        v_tl = bm.verts.new(avenue_to_world(s, lat_left, z_top, _CFG_CACHE))
        rings.append((v_bl, v_br, v_tr, v_tl))

    bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        bm.faces.new((a3, a2, b2, b3))
        bm.faces.new((a0, b0, b1, a1))
        bm.faces.new((a0, a3, b3, b0))
        bm.faces.new((a1, b1, b2, a2))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj["layer_role"] = role
    col.objects.link(obj)
    return obj


def _build_curved_block(col, name: str, s0: float, s1: float, lat_inner: float, lat_outer: float,
                        z0: float, z1: float, mat: bpy.types.Material, role: str):
    """Create a spline-aligned watertight massing block facing the curved avenue cleanly."""
    steps = max(2, int(round((s1 - s0) / 4.0)) + 1)
    s_vals = [s0 + (s1 - s0) * i / (steps - 1) for i in range(steps)]
    l0, l1 = min(lat_inner, lat_outer), max(lat_inner, lat_outer)
    return _build_extruded_strip(col, name, s_vals, l0, l1, z0, z1, mat, role)


def _build_world_box(col, name: str, center: Vector, size_xyz: tuple[float, float, float],
                     mat: bpy.types.Material, role: str, yaw_rad: float = 0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    rot = Matrix.Rotation(yaw_rad, 4, "Z")
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
        v.co = rot @ v.co
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj["layer_role"] = role
    col.objects.link(obj)
    return obj


def _add_rail_span(bm, cfg, lat: float, s_start: float, s_end: float, z_base: float, z_top: float, z_mid: float) -> int:
    post_r = 0.026
    post_count = 0
    s_curr = s_start
    while s_curr <= s_end + 1e-4:
        p0 = avenue_to_world(s_curr, lat, z_base, cfg)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=8,
            radius1=post_r, radius2=post_r, depth=(z_top - z_base)
        )
        for v in res["verts"]:
            v.co += Vector((p0.x, p0.y, z_base + (z_top - z_base) * 0.5))
        s_curr += cfg.rail_post_spacing_m
        post_count += 1

    steps = max(8, int(round((s_end - s_start) / 1.4)) + 1)
    s_samples = [s_start + (s_end - s_start) * i / (steps - 1) for i in range(steps)]
    # Slimmer tubular rails, 3cm clear below post cap -> crisp proportions + 0 coplanar QA errors!
    for rz, half_thick in ((z_top - 0.045, 0.017), (z_mid, 0.014)):
        rings = []
        for sv in s_samples:
            v_bl = bm.verts.new(avenue_to_world(sv, lat - half_thick, rz - half_thick, cfg))
            v_br = bm.verts.new(avenue_to_world(sv, lat + half_thick, rz - half_thick, cfg))
            v_tr = bm.verts.new(avenue_to_world(sv, lat + half_thick, rz + half_thick, cfg))
            v_tl = bm.verts.new(avenue_to_world(sv, lat - half_thick, rz + half_thick, cfg))
            rings.append((v_bl, v_br, v_tr, v_tl))
        bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
        for i in range(len(rings) - 1):
            a0, a1, a2, a3 = rings[i]
            b0, b1, b2, b3 = rings[i + 1]
            bm.faces.new((a3, a2, b2, b3))
            bm.faces.new((a0, b0, b1, a1))
            bm.faces.new((a0, a3, b3, b0))
            bm.faces.new((a1, b1, b2, a2))
    return post_count


def _build_guardrail_blockout(col, cfg, side_sign: int, name_prefix: str, mat: bpy.types.Material) -> int:
    """Create clean twin-rail curved sidewalk guardrail before and past the overpass."""
    rhw = road_half_width(cfg)
    lat = side_sign * (rhw + cfg.rail_offset_from_curb_m)
    z_base = cfg.curb_height_m - 0.02
    z_top = cfg.curb_height_m + cfg.rail_height_m
    z_mid = cfg.curb_height_m + cfg.rail_height_m * 0.52

    bm = bmesh.new()
    posts = _add_rail_span(bm, cfg, lat, 2.13, cfg.overpass_s_m - 3.0, z_base, z_top, z_mid)
    posts += _add_rail_span(bm, cfg, lat, cfg.overpass_s_m + 3.0, min(cfg.avenue_length - 12.0, cfg.overpass_s_m + 36.0), z_base, z_top, z_mid)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name_prefix + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name_prefix, mesh)
    obj["layer_role"] = "guardrail_blockout"
    col.objects.link(obj)
    return posts


_CFG_CACHE = None


def build(cfg) -> dict:
    global _CFG_CACHE
    _CFG_CACHE = cfg

    col = ensure_collection("01_Blockout")
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_road = _make_clay_mat("L01_ClayRoad", cfg.clay_road_rgba, 0.90)
    mat_walk = _make_clay_mat("L01_ClaySidewalk", cfg.clay_sidewalk_rgba, 0.86)
    mat_light = _make_clay_mat("L01_ClayWallLight", cfg.clay_wall_light_rgba, 0.84)
    mat_mid = _make_clay_mat("L01_ClayWallMid", cfg.clay_wall_mid_rgba, 0.86)
    mat_dark = _make_clay_mat("L01_ClayWallDark", cfg.clay_wall_dark_rgba, 0.88)
    mat_rail = _make_clay_mat("L01_ClayRail", cfg.clay_rail_rgba, 0.72)

    rhw = road_half_width(cfg)
    bhw_l = building_line_left(cfg)
    bhw_r = building_line_right(cfg)
    s_samples = [cfg.avenue_length * i / 96.0 for i in range(97)]
    blocks = 0

    # 1. Ground 4-lane road bed + separated granite curbs + sidewalks (strictly non-coplanar z/lat -> 0 QA z-fighting)
    curb_w = 0.14
    s_curb = [0.2 + (cfg.avenue_length - 0.4) * i / 96.0 for i in range(97)]
    _build_extruded_strip(col, "L01_Road_Surface", s_samples, -(rhw + 0.01), (rhw + 0.01), -0.38, 0.0, mat_road, "road")
    _build_extruded_strip(col, "L01_Curb_Left", s_curb, -(rhw + curb_w + 0.02), -(rhw + 0.015), -0.30, cfg.curb_height_m, mat_rail, "curb")
    _build_extruded_strip(col, "L01_Curb_Right", s_curb, (rhw + 0.015), (rhw + curb_w + 0.02), -0.30, cfg.curb_height_m, mat_rail, "curb")
    _build_extruded_strip(col, "L01_Sidewalk_Left", s_samples, -(bhw_l + 4.0), -(rhw + curb_w), -0.34, cfg.curb_height_m - 0.005, mat_walk, "sidewalk")
    _build_extruded_strip(col, "L01_Sidewalk_Right", s_samples, (rhw + curb_w), (bhw_r + 4.0), -0.34, cfg.curb_height_m - 0.005, mat_walk, "sidewalk")
    blocks += 5

    # 1b. Foreground-to-midground raised Center Median + Guardrail + Bullnose Bollard + pre-overpass refuge island
    mlat = getattr(cfg, "median_lat_m", 1.93)
    mw_half = 0.5 * getattr(cfg, "median_width_m", 0.86)
    mend = getattr(cfg, "median_end_s_m", 60.36)
    s_med = [0.4 + (mend - 0.4) * i / 36.0 for i in range(37)]
    _build_extruded_strip(col, "L01_Center_Median", s_med, mlat - mw_half, mlat + mw_half, -0.26, cfg.curb_height_m + 0.02, mat_rail, "median")
    blocks += 1

    # Twin-rail Median Guardrail along center median island
    bm_med = bmesh.new()
    _add_rail_span(
        bm_med, cfg, mlat, 2.0, mend - 1.1,
        cfg.curb_height_m + 0.01, cfg.curb_height_m + cfg.rail_height_m, cfg.curb_height_m + cfg.rail_height_m * 0.52
    )
    bmesh.ops.recalc_face_normals(bm_med, faces=bm_med.faces)
    m_mesh = bpy.data.meshes.new("L01_Median_Guardrail_Mesh")
    bm_med.to_mesh(m_mesh)
    bm_med.free()
    m_mesh.update()
    m_mesh.materials.append(mat_rail)
    m_obj = bpy.data.objects.new("L01_Median_Guardrail", m_mesh)
    m_obj["layer_role"] = "median_guardrail"
    col.objects.link(m_obj)
    blocks += 1

    # Median end warning bollard + secondary distant refuge island ahead of overpass central pier
    b_pos = avenue_to_world(mend - 0.35, mlat, cfg.curb_height_m + 0.02 + 0.36, cfg)
    _build_world_box(col, "L01_Median_Bollard", b_pos, (0.16, 0.16, 0.72), mat_rail, "median_bollard", yaw_rad=yaw_from_s(mend, cfg))
    s_ref = [82.0 + (cfg.overpass_s_m - 3.5 - 82.0) * i / 12.0 for i in range(13)]
    _build_extruded_strip(col, "L01_Refuge_Median", s_ref, mlat - 0.35, mlat + 0.35, -0.24, cfg.curb_height_m, mat_rail, "refuge_median")
    blocks += 2

    # 2. Curved twin pedestrian guardrails on left & right curbs
    _build_guardrail_blockout(col, cfg, -1, "L01_Guardrail_Left", mat_rail)
    _build_guardrail_blockout(col, cfg, +1, "L01_Guardrail_Right", mat_rail)
    blocks += 2

    # 3. Left outer architectural row (clean boxy architectural masses, optional penthouse step)
    for idx, (s0, s1, setback, total_h, depth, tier_h, tag) in enumerate(cfg.left_lots, start=1):
        lat_in = -(bhw_l + setback + 0.03)
        lat_out = lat_in - depth
        main_h = total_h - tier_h

        _build_curved_block(
            col, f"L01_L{idx:02d}_Main", s0, s1, lat_in, lat_out, -0.25 - 0.03 * (idx % 2), main_h,
            mat_light if idx in (1, 2, 4, 6) else mat_mid, "building_main"
        )
        blocks += 1
        if tier_h > 0.1:
            _build_curved_block(
                col, f"L01_L{idx:02d}_Crown", s0 + 0.7, s1 - 0.7, lat_in - 0.65, lat_out + 0.4, main_h - 0.15, total_h,
                mat_mid if idx % 2 == 0 else mat_light, "building_crown"
            )
            blocks += 1

    # 4. Right inner architectural row (R01 glass skyscraper, flat R02 shoulder, stepped corridor)
    for idx, (s0, s1, setback, total_h, depth, tier_h, tag) in enumerate(cfg.right_lots, start=1):
        lat_in = bhw_r + setback + 0.03
        lat_out = lat_in + depth
        main_h = total_h - tier_h

        z0_lot = -0.25 - 0.04 * (idx % 3)
        _build_curved_block(
            col, f"L01_R{idx:02d}_Main", s0, s1, lat_in, lat_out, z0_lot, main_h,
            mat_mid if idx in (1, 4) else (mat_light if idx in (2, 3, 5, 6) else mat_mid), "building_main"
        )
        blocks += 1
        if tier_h > 0.1:
            _build_curved_block(
                col, f"L01_R{idx:02d}_Crown", s0 + 0.6, s1 - 0.6, lat_in + 0.55, lat_out - 0.4,
                main_h - 0.15, total_h, mat_light if idx in (3, 4) else mat_mid, "building_crown"
            )
            blocks += 1

    # 5. Elevated Pedestrian Overpass Skybridge at s = overpass_s_m (2 clean primary roadway piers M & R)
    os_m = cfg.overpass_s_m
    s_deck = [os_m - 1.5, os_m, os_m + 1.5]
    _build_extruded_strip(
        col, "L01_Overpass_Deck", s_deck, -(bhw_l + 2.5), (bhw_r + 2.5),
        cfg.overpass_clear_z_m, cfg.overpass_clear_z_m + cfg.overpass_deck_h_m, mat_rail, "overpass"
    )
    o_yaw = yaw_from_s(os_m, cfg)
    for tag, lat_p in (("M", mlat), ("R", +(rhw - 1.4))):
        p_pos = avenue_to_world(os_m, lat_p, (cfg.overpass_clear_z_m - 0.44) * 0.5, cfg)
        _build_world_box(
            col, f"L01_Overpass_Pier_{tag}", p_pos, (0.68, 1.15, cfg.overpass_clear_z_m + 0.48),
            mat_dark, "overpass_pier", yaw_rad=o_yaw
        )
    blocks += 3

    # 6. Far Horizon Skyline Towers & Sawtooth Canyon Cluster (unique z_bottom -> 0 QA z-fighting)
    for idx, (s_m, lat_m, sx, sy, h_m, has_ph, role_tag) in enumerate(cfg.skyline_towers, start=1):
        z_bot_off = 0.03 * idx
        p_base = avenue_to_world(s_m, lat_m, (h_m - 0.2) * 0.5 - 0.28 - z_bot_off * 0.5, cfg)
        t_yaw = yaw_from_s(min(cfg.avenue_length, s_m), cfg) + (-0.12 if idx == 1 else 0.0)
        _build_world_box(
            col, f"L01_Skyline_{idx:02d}_{role_tag}", p_base, (sx, sy, h_m + 0.4 + z_bot_off),
            mat_mid if idx == 1 else (mat_light if idx <= 5 else mat_dark), "skyline", yaw_rad=t_yaw
        )
        blocks += 1

    # 7. Grounded horizon plinth beneath s=125..245m (strictly below -0.38 road bottom -> 0 QA z-fighting)
    p_gnd = avenue_to_world(185.0, -6.0, -0.58, cfg)
    _build_world_box(col, "L01_FarHorizonGround", p_gnd, (150.0, 140.0, 0.34), mat_road, "horizon_ground", yaw_rad=yaw_from_s(185.0, cfg))
    blocks += 1

    return {"collection": col.name, "block_count": blocks}
