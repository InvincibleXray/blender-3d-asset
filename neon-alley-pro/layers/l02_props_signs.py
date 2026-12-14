"""Layer 02b — Signs, overhead utilities/cables, and clean street props (`02_Model`).

Every element maps cleanly onto the curved street spline (`alley_math.py`) and
sits strictly grounded on walls, curbs, or road (zero floating parts or clutter):
- Parametric 3D cabinet signs (`CFG.signs`) with steel stand-off brackets, thin raised
  neon-ready perimeter tube rim, and crisp extruded `YuGothB.ttc` Japanese + sans text
- Utility poles, cylindrical transformers, curved cobra-head streetlamps, catenary power cables
- Slotted storm-drain grates, round cast-iron manholes, slatted beer crates, Japanese
  bicycle, hanging lantern (`chochin`), and clean A-frame street menu signs
"""

import math
import bpy
import bmesh
from mathutils import Vector

from alley_math import (
    alley_center_x,
    alley_half_width,
    alley_to_world,
    alley_yaw,
)

FONT_JP = r"C:\Windows\Fonts\YuGothB.ttc"
_FONT_CACHE = {}


def _load_font():
    if FONT_JP not in _FONT_CACHE:
        try:
            _FONT_CACHE[FONT_JP] = bpy.data.fonts.load(FONT_JP)
        except Exception:
            _FONT_CACHE[FONT_JP] = None
    return _FONT_CACHE[FONT_JP]


def _append_box(bm, center, size, mat_idx=0, rot_euler=(0.0, 0.0, 0.0)):
    cx, cy, cz = center
    sx, sy, sz = size
    rx, ry, rz = rot_euler
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    cx_r, sx_r = math.cos(rx), math.sin(rx)
    cy_r, sy_r = math.cos(ry), math.sin(ry)
    cz_r, sz_r = math.cos(rz), math.sin(rz)
    for v in verts:
        x, y, z = v.co.x * sx, v.co.y * sy, v.co.z * sz
        if rx:
            y, z = y * cx_r - z * sx_r, y * sx_r + z * cx_r
        if ry:
            x, z = x * cy_r + z * sy_r, -x * sy_r + z * cy_r
        if rz:
            x, y = x * cz_r - y * sz_r, x * sz_r + y * cz_r
        v.co.x = x + cx
        v.co.y = y + cy
        v.co.z = z + cz
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _append_cyl(bm, center, radius, depth, segs=16, mat_idx=0, axis="Z"):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    verts = ret["verts"]
    cx, cy, cz = center
    for v in verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if axis == "X":
            x, z = z, -x
        elif axis == "Y":
            y, z = z, y
        v.co.x = x + cx
        v.co.y = y + cy
        v.co.z = z + cz
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _finalize(col, name, bm, location, yaw, materials, role):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = (0.0, 0.0, yaw)
    for m in materials:
        obj.data.materials.append(m)
    obj["layer_role"] = role
    col.objects.link(obj)
    return obj


def _find_wall_lat(s: float, side: str, cfg) -> float:
    """Lookup exact wall lateral offset at distance s so signs & brackets anchor with 0 gap."""
    hw = alley_half_width(s, cfg)
    lots = cfg.left_lots if side == "L" else cfg.right_lots
    for lot in lots:
        if lot[0] <= s <= lot[1]:
            return hw + lot[3]
    return hw


def _build_signs(col_signs: bpy.types.Collection, cfg, mats: dict) -> int:
    font = _load_font()
    count = 0

    for sign_def in cfg.signs:
        sid, side, s_m, z_c, w_across, h_tall, thick, kind, lines, _bg, _brd, _txt = sign_def
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        cx = alley_center_x(s_m, cfg)
        yaw = alley_yaw(s_m, cfg)
        origin = Vector((cx, s_m, 0.0))

        # Keep clear of narrowest street center
        if kind == "blade":
            # Extend S03/S08/S12/S24-S29 clear of 2F balconies; S13 extends cleanly between adjacent signs
            gap = 0.60 if sid in ("S03", "S24", "S25", "S26", "S27", "S28", "S29") else (0.48 if sid in ("S08", "S12") else (0.36 if sid == "S13" else 0.24))
            box_center_lat = sign_x * wall_lat + inward * (gap + w_across * 0.5)
            # Bracket arm attaches cleanly inside wall
            arm_cx = sign_x * wall_lat + inward * (gap * 0.5 - 0.04)
            arm_len = gap + 0.14
            box_sx, box_sy, box_sz = w_across, thick, h_tall
        else:
            # Flush wall sign fascia (oriented parallel to street length Y)
            box_center_lat = sign_x * wall_lat + inward * (thick * 0.5 + 0.04)
            arm_cx = sign_x * wall_lat + inward * 0.02
            arm_len = 0.10
            box_sx, box_sy, box_sz = thick, w_across, h_tall

        bm = bmesh.new()
        # 1. Steel wall mounting arms + flange plates (never floating signs; recessed flange avoids coplanar wall touch)
        arm_z_offsets = [-h_tall * 0.34, h_tall * 0.34] if h_tall > 1.2 else [0.0]
        for az in arm_z_offsets:
            _append_cyl(bm, (arm_cx, 0.0, z_c + az), 0.022, arm_len, segs=10, mat_idx=0, axis="X")
            _append_box(bm, (sign_x * (wall_lat - 0.008), 0.0, z_c + az), (0.064, 0.14, 0.14), mat_idx=0)

        # 2. Main sign cabinet body
        _append_box(bm, (box_center_lat, 0.0, z_c), (box_sx, box_sy, box_sz), mat_idx=1)

        # 3. Thin protruding outer neon rim bezel on front AND back faces (non-overlapping corners -> zero zf)
        rim_t = 0.022
        rim_d = 0.018
        if kind == "blade":
            for face_dir in (-1.0, 1.0):
                ry = face_dir * (box_sy * 0.5 + rim_d * 0.45)
                _append_box(bm, (box_center_lat, ry, z_c + box_sz * 0.5 - rim_t * 0.5), (box_sx + 0.02, rim_d, rim_t), mat_idx=2)
                _append_box(bm, (box_center_lat, ry, z_c - box_sz * 0.5 + rim_t * 0.5), (box_sx + 0.02, rim_d, rim_t), mat_idx=2)
                _append_box(bm, (box_center_lat - box_sx * 0.5 + rim_t * 0.5, ry, z_c), (rim_t, rim_d, box_sz - 2.05 * rim_t), mat_idx=2)
                _append_box(bm, (box_center_lat + box_sx * 0.5 - rim_t * 0.5, ry, z_c), (rim_t, rim_d, box_sz - 2.05 * rim_t), mat_idx=2)
        else:
            rx = box_center_lat + inward * (box_sx * 0.5 + rim_d * 0.45)
            _append_box(bm, (rx, 0.0, z_c + box_sz * 0.5 - rim_t * 0.5), (rim_d, box_sy + 0.02, rim_t), mat_idx=2)
            _append_box(bm, (rx, 0.0, z_c - box_sz * 0.5 + rim_t * 0.5), (rim_d, box_sy + 0.02, rim_t), mat_idx=2)
            _append_box(bm, (rx, -box_sy * 0.5 + rim_t * 0.5, z_c), (rim_d, rim_t, box_sz - 2.05 * rim_t), mat_idx=2)
            _append_box(bm, (rx, box_sy * 0.5 - rim_t * 0.5, z_c), (rim_d, rim_t, box_sz - 2.05 * rim_t), mat_idx=2)

        cab_obj = _finalize(
            col_signs, f"L02_Sign_{sid}_Body", bm, origin, yaw,
            [mats["frame"], mats["sign_face"], mats["sign_rim"]], "sign_body"
        )
        cab_obj["sign_id"] = sid
        count += 1

        # 4. Crisp 3D extruded signage text (`YuGothB.ttc`) sized per-line so CJK kanji stay bold & Latin words fit cleanly
        face_w = box_sx if kind == "blade" else box_sy
        n_lines = max(1, len(lines))
        span_z = box_sz * 0.80
        line_h = span_z / n_lines
        for li, line_text in enumerate(lines):
            txt_data = bpy.data.curves.new(name=f"L02_Sign_{sid}_L{li:02d}_Curve", type="FONT")
            txt_data.body = line_text
            if font:
                txt_data.font = font
            txt_data.align_x = "CENTER"
            txt_data.align_y = "CENTER"
            has_cjk = any(ord(ch) > 127 for ch in line_text)
            eff_chars = sum(1.0 if ord(ch) > 127 else 0.56 for ch in line_text)
            txt_data.extrude = 0.013
            txt_data.bevel_depth = 0.0022 if (has_cjk and kind == "blade" and len(line_text) <= 2 and n_lines <= 7) else 0.0008
            txt_data.space_character = 1.08 if not has_cjk else 1.02
            txt_data.size = min(line_h * (0.80 if n_lines >= 8 else 0.86), (face_w * 0.80) / max(0.88, eff_chars), 0.46)
            txt_data.materials.append(mats["sign_text"])

            z_line = z_c if n_lines == 1 else (z_c + span_z * 0.5 - (li + 0.5) * line_h)
            if kind == "blade":
                offset_vec = Vector((math.sin(yaw), -math.cos(yaw), 0.0)) * (box_sy * 0.5 + 0.012)
                txt_obj = bpy.data.objects.new(f"L02_Sign_{sid}_TextF_{li:02d}", txt_data)
                txt_obj.location = alley_to_world(s_m, box_center_lat, z_line, cfg) + offset_vec
                txt_obj.rotation_euler = (math.pi * 0.5, 0.0, yaw)
                col_signs.objects.link(txt_obj)

                txt_back = bpy.data.objects.new(f"L02_Sign_{sid}_TextB_{li:02d}", txt_data.copy())
                txt_back.location = alley_to_world(s_m, box_center_lat, z_line, cfg) - offset_vec
                txt_back.rotation_euler = (math.pi * 0.5, 0.0, yaw + math.pi)
                col_signs.objects.link(txt_back)
                count += 2
            else:
                txt_obj = bpy.data.objects.new(f"L02_Sign_{sid}_Text_{li:02d}", txt_data)
                lat_face = box_center_lat + inward * (box_sx * 0.5 + 0.012)
                txt_obj.location = alley_to_world(s_m, lat_face, z_line, cfg)
                rot_z = yaw + (math.pi * 0.5 if side == "L" else -math.pi * 0.5)
                txt_obj.rotation_euler = (math.pi * 0.5, 0.0, rot_z)
                col_signs.objects.link(txt_obj)
                count += 1

    return count


def _build_utilities_and_cables(col_util: bpy.types.Collection, cfg, mats: dict) -> int:
    """Build tapered steel utility poles, pole transformers, curved streetlamps, and Bezier cables."""
    count = 0
    pole_anchors = []

    # 1. Steel utility poles + cylindrical transformers on alternating curbs
    pole_specs = [
        ("L", 13.8, 12.2, True),
        ("R", 24.5, 11.8, False),
        ("L", 37.5, 12.4, True),
        ("R", 50.2, 11.6, False),
    ]
    for pi, (side, s_m, h_m, has_xfmr) in enumerate(pole_specs, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        hw = alley_half_width(s_m, cfg)
        lat_pole = sign_x * (hw - 0.10)  # Seated firmly on curb
        origin = Vector((alley_center_x(s_m, cfg), s_m, 0.0))
        yaw = alley_yaw(s_m, cfg)

        bm = bmesh.new()
        _append_cyl(bm, (lat_pole, 0.0, h_m * 0.5 - 0.04), 0.11, h_m + 0.08, segs=12, mat_idx=0, axis="Z")
        # Horizontal cable cross-arm near pole top
        _append_box(bm, (lat_pole + inward * 0.18, 0.0, h_m - 1.1), (0.65, 0.08, 0.08), mat_idx=0)
        _append_box(bm, (lat_pole + inward * 0.12, 0.0, h_m - 2.3), (0.48, 0.07, 0.07), mat_idx=0)
        if has_xfmr:
            # Classic cylindrical drum electrical transformer mounted neatly near top
            _append_cyl(bm, (lat_pole + inward * 0.24, 0.0, h_m - 2.95), 0.21, 0.68, segs=14, mat_idx=1, axis="Z")

        _finalize(col_util, f"L02_UtilityPole_{pi:02d}", bm, origin, yaw, [mats["balcony_metal"], mats["trim"]], "pole")
        pole_anchors.append((s_m, lat_pole + inward * 0.18, h_m - 1.1))
        count += 1

    # 2. Sleek smoothly curved tubular gooseneck streetlamps arching clearly into the alley sky corridor
    lamp_specs = [
        ("L", 16.4, 7.22, 1.48),  # Elevated cleanly into open sky above S08 喫茶 with breathing room
        ("R", 26.5, 6.65, 1.25),
        ("L", 37.5, 6.45, 1.15),
        ("R", 50.5, 6.15, 1.10),
    ]
    for li, (side, s_m, arm_z, reach) in enumerate(lamp_specs, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        origin = Vector((alley_center_x(s_m, cfg), s_m, 0.0))
        yaw = alley_yaw(s_m, cfg)

        bm = bmesh.new()
        # Wall mounting flange anchored cleanly into facade
        _append_box(bm, (sign_x * (wall_lat - 0.025), 0.0, arm_z - 0.30), (0.10, 0.16, 0.36), mat_idx=0)
        # Smooth 12-segment curved tubular gooseneck arch rising gracefully out over the alley
        n_arc = 12
        tube_segs = 8
        tube_r = 0.028
        arc_rings = []
        for ai in range(n_arc + 1):
            u = ai / n_arc
            # Quadratic Bezier curve from wall bracket up-and-over to cobra head
            p0 = Vector((sign_x * (wall_lat - 0.03), 0.0, arm_z - 0.25))
            p1 = Vector((sign_x * wall_lat + inward * (reach * 0.42), 0.0, arm_z + 0.56))
            p2 = Vector((sign_x * wall_lat + inward * (reach + 0.04), 0.0, arm_z + 0.34))
            pt = ((1.0 - u) ** 2) * p0 + 2.0 * (1.0 - u) * u * p1 + (u ** 2) * p2
            d_pt = 2.0 * (1.0 - u) * (p1 - p0) + 2.0 * u * (p2 - p1)
            tan_arc = d_pt.normalized()
            n_perp = Vector((-tan_arc.z, 0.0, tan_arc.x)).normalized()
            b_perp = Vector((0.0, 1.0, 0.0))
            ring = []
            for ti in range(tube_segs):
                phi = (ti / tube_segs) * 2.0 * math.pi
                vco = pt + n_perp * (tube_r * math.cos(phi)) + b_perp * (tube_r * math.sin(phi))
                ring.append(bm.verts.new(vco))
            arc_rings.append(ring)
        for ai in range(n_arc):
            r0, r1 = arc_rings[ai], arc_rings[ai + 1]
            for ti in range(tube_segs):
                tn = (ti + 1) % tube_segs
                f = bm.faces.new((r0[ti], r0[tn], r1[tn], r1[ti]))
                f.material_index = 0
        bm.faces.new(tuple(reversed(arc_rings[0]))).material_index = 0
        bm.faces.new(tuple(arc_rings[-1])).material_index = 0

        # Cobra-head luminaire housing angled slightly so camera clearly sees bright LED lens face
        head_x = sign_x * wall_lat + inward * (reach + 0.14)
        tilt_lum = 0.10 if side == "L" else -0.10
        _append_box(bm, (head_x, 0.0, arm_z + 0.32), (0.48, 0.26, 0.095), mat_idx=0, rot_euler=(0.06, tilt_lum, 0.0))
        _append_box(bm, (head_x, 0.0, arm_z + 0.265), (0.40, 0.20, 0.030), mat_idx=1, rot_euler=(0.06, tilt_lum, 0.0))

        _finalize(col_util, f"L02_Streetlamp_{li:02d}", bm, origin, yaw, [mats["balcony_metal"], mats["sign_face"]], "streetlamp")
        count += 1

    # 3. Dense bundled Tokyo Bezier catenary power cable system (diagonal drops + longitudinal trunk lines)
    cables_data = bpy.data.curves.new("L02_OverheadCables_Curve", type="CURVE")
    cables_data.dimensions = "3D"
    cables_data.bevel_depth = 0.0085
    cables_data.bevel_resolution = 2
    cables_data.materials.append(mats["cable"])

    def _add_wire_arc(p0: Vector, p2: Vector, sag: float) -> None:
        p1 = 0.5 * (p0 + p2) - Vector((0.0, 0.0, sag))
        sp = cables_data.splines.new("BEZIER")
        sp.bezier_points.add(2)
        for pt, co in zip(sp.bezier_points, (p0, p1, p2)):
            pt.co = co
            pt.handle_left_type = "AUTO"
            pt.handle_right_type = "AUTO"

    # 3a. Criss-crossing bundled alley overhead utility cables (dense natural upper-sky canopy)
    for ci in range(cfg.overhead_cables_count):
        s_a = 8.0 + ci * 1.18
        if s_a > cfg.alley_length - 2.0:
            break
        s_b = s_a + (1.4 + (ci % 5) * 0.85)
        side_a = "L" if (ci % 3 != 2) else "R"
        side_b = "R" if side_a == "L" else "L"
        lat_a = (-1.0 if side_a == "L" else 1.0) * (_find_wall_lat(s_a, side_a, cfg) - 0.14)
        lat_b = (-1.0 if side_b == "L" else 1.0) * (_find_wall_lat(s_b, side_b, cfg) - 0.14)
        z_a = 7.2 + (ci % 6) * 0.92
        z_b = 7.3 + ((ci + 2) % 6) * 0.90
        sag = 0.42 + (ci % 4) * 0.20
        _add_wire_arc(alley_to_world(s_a, lat_a, z_a, cfg), alley_to_world(s_b, lat_b, z_b, cfg), sag)
        # Every 3rd span carries a companion bundled messenger cable closely parallel underneath
        if ci % 3 == 0:
            _add_wire_arc(
                alley_to_world(s_a, lat_a, z_a - 0.22, cfg),
                alley_to_world(s_b, lat_b, z_b - 0.26, cfg),
                sag + 0.14,
            )

    # 3b. Longitudinal multi-wire trunk bundles spanning between utility pole crossarms down both sides
    for side in ("L", "R"):
        sign_x = -1.0 if side == "L" else 1.0
        for band_i, z_off in enumerate((8.8, 9.15, 9.55, 10.2)):
            for seg_s0 in (12.0, 24.5, 37.5, 50.0):
                seg_s1 = seg_s0 + 13.0
                if seg_s1 > cfg.alley_length + 6.0:
                    continue
                l0 = sign_x * (_find_wall_lat(seg_s0, side, cfg) - (0.35 + band_i * 0.08))
                l1 = sign_x * (_find_wall_lat(seg_s1, side, cfg) - (0.35 + band_i * 0.08))
                _add_wire_arc(alley_to_world(seg_s0, l0, z_off, cfg), alley_to_world(seg_s1, l1, z_off + 0.12, cfg), 0.58)

    cables_obj = bpy.data.objects.new("L02_OverheadCables", cables_data)
    cables_obj["layer_role"] = "cables"
    col_util.objects.link(cables_obj)
    count += 1
    return count


def _build_street_props(col_props: bpy.types.Collection, cfg, mats: dict) -> int:
    """Build crisp, realistic grounded street props & road ironwork with 0 clutter."""
    count = 0

    # 1. Road cast-iron storm drain grates (foreground right + mid left) & manholes along road
    drain_specs = [(9.4, 1.48), (22.0, -1.25), (38.0, 1.15)]
    for di, (s_m, lat_m) in enumerate(drain_specs, start=1):
        origin = Vector((alley_center_x(s_m, cfg), s_m, 0.0))
        yaw = alley_yaw(s_m, cfg)
        bm = bmesh.new()
        # Outer rim frame embedded slightly into road (z0=-0.015 -> zero zf)
        _append_box(bm, (lat_m, 0.0, 0.008), (0.48, 0.92, 0.042), mat_idx=0)
        for gi in range(-5, 6):
            _append_box(bm, (lat_m, gi * 0.075, 0.018), (0.38, 0.036, 0.025), mat_idx=1)
        _finalize(col_props, f"L02_StormGrate_{di:02d}", bm, origin, yaw, [mats["balcony_metal"], mats["frame"]], "road_grate")
        count += 1

    manhole_specs = [(14.6, -0.35), (29.5, 0.40), (45.0, -0.20)]
    for mi, (s_m, lat_m) in enumerate(manhole_specs, start=1):
        origin = alley_to_world(s_m, lat_m, 0.005, cfg)
        bm = bmesh.new()
        _append_cyl(bm, (0.0, 0.0, 0.0), 0.34, 0.024, segs=24, mat_idx=0, axis="Z")
        _append_cyl(bm, (0.0, 0.0, 0.006), 0.27, 0.018, segs=20, mat_idx=1, axis="Z")
        _finalize(col_props, f"L02_Manhole_{mi:02d}", bm, origin, 0.0, [mats["balcony_metal"], mats["frame"]], "manhole")
        count += 1

    # 2. Slatted plastic delivery crates positioned cleanly inside left foreground (s=11.35m, 0 overlapping corners)
    crate_origin = alley_to_world(11.35, -1.56, 0.0, cfg)
    crate_yaw = alley_yaw(11.35, cfg) + 0.10
    bm = bmesh.new()
    for ci, (ox, oy, oz) in enumerate([(0.0, 0.0, 0.0), (0.01, -0.015, 0.275), (0.0, 0.01, 0.550)]):
        cw, cl, ch = 0.42, 0.32, 0.276
        t = 0.024
        p_t = 0.032  # Corner post thickness
        # Recessed bottom tray spanning strictly inside corner posts
        _append_box(bm, (ox, oy, oz + t * 0.5), (cw - 2 * p_t - 0.004, cl - 2 * p_t - 0.004, t), mat_idx=0)
        for sx in (-cw * 0.5 + p_t * 0.5, cw * 0.5 - p_t * 0.5):
            for sy in (-cl * 0.5 + p_t * 0.5, cl * 0.5 - p_t * 0.5):
                _append_box(bm, (ox + sx, oy + sy, oz + ch * 0.5), (p_t, p_t, ch), mat_idx=0)
        # Slatted perimeter rails spanning strictly between corner posts (no coplanar corner collision)
        span_x = cw - 2.0 * p_t - 0.002
        span_y = cl - 2.0 * p_t - 0.002
        for rz in (oz + 0.08, oz + 0.16, oz + 0.245):
            _append_box(bm, (ox, oy - cl * 0.5 + t * 0.5, rz), (span_x, t * 0.85, 0.030), mat_idx=0)
            _append_box(bm, (ox, oy + cl * 0.5 - t * 0.5, rz), (span_x, t * 0.85, 0.030), mat_idx=0)
            _append_box(bm, (ox - cw * 0.5 + t * 0.5, oy, rz), (t * 0.85, span_y, 0.030), mat_idx=0)
            _append_box(bm, (ox + cw * 0.5 - t * 0.5, oy, rz), (t * 0.85, span_y, 0.030), mat_idx=0)
    _finalize(col_props, "L02_Prop_CrateStack", bm, crate_origin, crate_yaw, [mats["crate_plastic"]], "crates")
    count += 1

    # 3. Clean Japanese city bicycle parked beside right shop front (fully connected frame/post/stem/stays!)
    bike_s = 10.6
    bike_origin = alley_to_world(bike_s, 1.56, 0.0, cfg)
    bike_yaw = alley_yaw(bike_s, cfg) + 0.12
    bm = bmesh.new()
    wr = 0.31
    for wy in (-0.54, 0.54):
        ring_segs = 20
        tube_segs = 6
        tube_r = 0.018
        rings = []
        for si_r in range(ring_segs):
            ang = (si_r / ring_segs) * 2.0 * math.pi
            cy_r = wy + wr * math.cos(ang)
            cz_r = wr + 0.015 + wr * math.sin(ang)
            radial_y, radial_z = math.cos(ang), math.sin(ang)
            sec = []
            for ti in range(tube_segs):
                phi = (ti / tube_segs) * 2.0 * math.pi
                px = tube_r * math.cos(phi)
                pr = tube_r * math.sin(phi)
                sec.append(bm.verts.new((px, cy_r + pr * radial_y, cz_r + pr * radial_z)))
            rings.append(sec)
        for si_r in range(ring_segs):
            r0 = rings[si_r]
            r1 = rings[(si_r + 1) % ring_segs]
            for ti in range(tube_segs):
                tn = (ti + 1) % tube_segs
                f = bm.faces.new((r0[ti], r0[tn], r1[tn], r1[ti]))
                f.material_index = 1
        _append_cyl(bm, (0.0, wy, wr + 0.015), 0.024, 0.08, segs=8, mat_idx=0, axis="X")
        for si_sp, sp_ang in enumerate((0.0, 0.78, 1.57, 2.35)):
            sx_sp = 0.0055 + si_sp * 0.0018
            _append_box(bm, ((si_sp - 1.5) * 0.001, wy, wr + 0.015), (sx_sp, wr * 1.92, 0.007), mat_idx=0, rot_euler=(sp_ang, 0.0, 0.0))

    # Connected frame tubes (strictly distinct X thicknesses -> zero coplanar face overlap)
    _append_box(bm, (0.0, -0.28, 0.32), (0.044, 0.52, 0.022), mat_idx=0)
    _append_box(bm, (0.0, -0.34, 0.52), (0.036, 0.44, 0.022), mat_idx=0, rot_euler=(0.78, 0.0, 0.0))
    _append_box(bm, (0.0, -0.14, 0.59), (0.030, 0.028, 0.62), mat_idx=0, rot_euler=(0.24, 0.0, 0.0))
    _append_box(bm, (0.0, -0.21, 0.89), (0.14, 0.24, 0.05), mat_idx=1)
    _append_box(bm, (0.0, 0.16, 0.48), (0.024, 0.58, 0.026), mat_idx=0, rot_euler=(-0.55, 0.0, 0.0))
    _append_box(bm, (0.0, 0.44, 0.62), (0.032, 0.032, 0.68), mat_idx=0, rot_euler=(0.30, 0.0, 0.0))
    _append_box(bm, (0.0, 0.34, 0.94), (0.44, 0.028, 0.028), mat_idx=0)
    # Basket mounted directly via horizontal bracket arm to front fork/stem + non-overlapping open frame
    _append_box(bm, (0.0, 0.44, 0.698), (0.058, 0.24, 0.024), mat_idx=0)
    _append_box(bm, (0.0, 0.55, 0.716), (0.27, 0.21, 0.020), mat_idx=0)
    _append_box(bm, (0.0, 0.655, 0.81), (0.268, 0.018, 0.18), mat_idx=0)
    _append_box(bm, (0.0, 0.445, 0.81), (0.268, 0.018, 0.18), mat_idx=0)
    _append_box(bm, (-0.128, 0.55, 0.812), (0.016, 0.192, 0.166), mat_idx=0)
    _append_box(bm, (0.128, 0.55, 0.812), (0.016, 0.192, 0.166), mat_idx=0)
    # Kickstand anchored to road Z=0
    _append_box(bm, (-0.08, -0.42, 0.16), (0.018, 0.022, 0.34), mat_idx=0, rot_euler=(0.0, 0.24, 0.0))
    _finalize(col_props, "L02_Prop_Bicycle", bm, bike_origin, bike_yaw, [mats["trim"], mats["balcony_metal"]], "bicycle")
    count += 1

    # 4. Hanging Japanese paper lantern (chochin) anchored cleanly up into left awning (s=5.8m)
    lant_origin = alley_to_world(5.8, -1.62, 2.75, cfg)
    bm = bmesh.new()
    _append_cyl(bm, (0.0, 0.0, 0.46), 0.014, 0.72, segs=8, mat_idx=0, axis="Z")
    _append_cyl(bm, (0.0, 0.0, 0.16), 0.15, 0.03, segs=16, mat_idx=0, axis="Z")
    _append_cyl(bm, (0.0, 0.0, 0.0), 0.19, 0.31, segs=18, mat_idx=1, axis="Z")
    _append_cyl(bm, (0.0, 0.0, -0.17), 0.14, 0.03, segs=16, mat_idx=0, axis="Z")
    _finalize(col_props, "L02_Prop_Lantern", bm, lant_origin, 0.0, [mats["frame"], mats["sign_face"]], "lantern")
    count += 1

    # 5. Standing A-frame sidewalk signs (`2F`, `OPEN`) with crisp extruded lettering + orange safety cones + lidded bins + mid-left bike & crate
    font = _load_font()
    aframe_specs = [
        (13.8, "L", "2F"),
        (17.4, "R", "OPEN"),
        (27.5, "L", "2F"),
        (33.2, "R", "2F"),
    ]
    for si, (s_m, side, txt_label) in enumerate(aframe_specs, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        hw = alley_half_width(s_m, cfg)
        # Position cleanly on road surface alongside curb shoulder (zero curb overlap)
        lat = sign_x * (hw - 0.44)
        origin = alley_to_world(s_m, lat, 0.0, cfg)
        yaw = alley_yaw(s_m, cfg) + (0.08 if side == "L" else -0.08)
        bm = bmesh.new()
        _append_box(bm, (0.0, -0.095, 0.335), (0.34, 0.024, 0.69), mat_idx=0, rot_euler=(-0.14, 0.0, 0.0))
        _append_box(bm, (0.0, 0.095, 0.335), (0.34, 0.024, 0.69), mat_idx=0, rot_euler=(0.14, 0.0, 0.0))
        _append_box(bm, (0.0, 0.0, 0.652), (0.355, 0.11, 0.055), mat_idx=0)  # Top hinge embeds both sloped panels cleanly
        _finalize(col_props, f"L02_Prop_AFrame_{si:02d}", bm, origin, yaw, [mats["frame"]], "aframe")
        count += 1

        # Add clean extruded `2F` / `OPEN` lettering onto front-facing A-frame board
        td = bpy.data.curves.new(name=f"L02_Prop_AFrame_{si:02d}_TxtCurve", type="FONT")
        td.body = txt_label
        if font:
            td.font = font
        td.align_x = "CENTER"
        td.align_y = "CENTER"
        td.extrude = 0.004
        td.size = 0.14 if len(txt_label) <= 2 else 0.095
        td.materials.append(mats["sign_face"])
        to = bpy.data.objects.new(f"L02_Prop_AFrame_{si:02d}_Text", td)
        # Place flush on sloped front panel (-Y side of A-frame at Z=0.38)
        fwd_vec = Vector((math.sin(yaw), -math.cos(yaw), 0.0)) * 0.105
        to.location = origin + fwd_vec + Vector((0.0, 0.0, 0.38))
        to.rotation_euler = (math.pi * 0.5 - 0.14, 0.0, yaw)
        to["layer_role"] = "aframe_text"
        col_props.objects.link(to)
        count += 1

    # 6. Pair of Japanese street traffic cones with white reflective collars along right-mid curb (s=25.2m, 26.0m)
    for ci, (s_m, lat_off) in enumerate([(25.2, -0.45), (26.0, -0.52), (39.5, 0.45)], start=1):
        side = "R" if lat_off < 0 else "L"
        hw = alley_half_width(s_m, cfg)
        lat = (hw + lat_off) if side == "R" else (-hw + lat_off)
        origin = alley_to_world(s_m, lat, 0.0, cfg)
        yaw = alley_yaw(s_m, cfg)
        bm = bmesh.new()
        _append_box(bm, (0.0, 0.0, 0.015), (0.34, 0.34, 0.03), mat_idx=0)  # Base weighted pad on Z=0
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.14, radius2=0.035, depth=0.62)
        for v in ret["verts"]:
            v.co.z += 0.32
        vset = set(ret["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 0
        # White reflective collar sleeve slightly thicker (zero coplanar face overlap)
        ret2 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.102, radius2=0.072, depth=0.14)
        for v in ret2["verts"]:
            v.co.z += 0.41
        vset2 = set(ret2["verts"])
        for f in bm.faces:
            if all(v in vset2 for v in f.verts):
                f.material_index = 1
        _finalize(col_props, f"L02_Prop_Cone_{ci:02d}", bm, origin, yaw, [mats["crate_plastic"], mats["sign_face"]], "cone")
        count += 1

    # 7. Lidded municipal street waste bins tucked beside piers along both curbs
    bin_specs = [(15.8, "L"), (22.6, "R"), (32.4, "L"), (37.8, "R")]
    for bi, (s_m, side) in enumerate(bin_specs, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        hw = alley_half_width(s_m, cfg)
        lat = sign_x * (hw - 0.45)
        origin = alley_to_world(s_m, lat, 0.0, cfg)
        yaw = alley_yaw(s_m, cfg)
        bm = bmesh.new()
        _append_box(bm, (0.0, 0.0, 0.33), (0.36, 0.34, 0.66), mat_idx=0)
        _append_box(bm, (0.0, 0.0, 0.68), (0.40, 0.38, 0.06), mat_idx=1)  # Overhanging lid (0 coplanar zf)
        _finalize(col_props, f"L02_Prop_Bin_{bi:02d}", bm, origin, yaw, [mats["crate_plastic"], mats["frame"]], f"trash_bin_{bi % 2}")
        count += 1

    # 8. Secondary foreground/mid-alley grounded crate stack on left curb (s=21.2m) to enrich left bay rhythm
    c2_origin = alley_to_world(21.2, -1.48, 0.0, cfg)
    c2_yaw = alley_yaw(21.2, cfg) - 0.06
    bm = bmesh.new()
    for ox, oy, oz in [(0.0, 0.0, 0.0), (0.015, 0.01, 0.275)]:
        cw, cl, ch = 0.42, 0.32, 0.276
        t, p_t = 0.024, 0.032
        _append_box(bm, (ox, oy, oz + t * 0.5), (cw - 2 * p_t - 0.004, cl - 2 * p_t - 0.004, t), mat_idx=0)
        for sx in (-cw * 0.5 + p_t * 0.5, cw * 0.5 - p_t * 0.5):
            for sy in (-cl * 0.5 + p_t * 0.5, cl * 0.5 - p_t * 0.5):
                _append_box(bm, (ox + sx, oy + sy, oz + ch * 0.5), (p_t, p_t, ch), mat_idx=0)
        span_x, span_y = cw - 2.0 * p_t - 0.002, cl - 2.0 * p_t - 0.002
        for rz in (oz + 0.08, oz + 0.16, oz + 0.245):
            _append_box(bm, (ox, oy - cl * 0.5 + t * 0.5, rz), (span_x, t * 0.85, 0.030), mat_idx=0)
            _append_box(bm, (ox, oy + cl * 0.5 - t * 0.5, rz), (span_x, t * 0.85, 0.030), mat_idx=0)
            _append_box(bm, (ox - cw * 0.5 + t * 0.5, oy, rz), (t * 0.85, span_y, 0.030), mat_idx=0)
            _append_box(bm, (ox + cw * 0.5 - t * 0.5, oy, rz), (t * 0.85, span_y, 0.030), mat_idx=0)
    _finalize(col_props, "L02_Prop_CrateMid", bm, c2_origin, c2_yaw, [mats["crate_plastic"]], "crates")
    count += 1

    # 9. Glowing sidewalk menu/beacon stand boxes & architectural doorway wall sconces (physical night light sources!)
    light_stands = [
        (17.20, "L", 0.28, 0.24, 0.78),  # Warm coral/amber street beacon outside izakaya glass (leaves foreground 2F clear!)
        (23.80, "R", 0.30, 0.26, 0.78),  # Mid-right illuminated menu beacon near cones
        (33.60, "L", 0.32, 0.26, 0.90),  # Left mid-far glowing stand beside fire-escape bay (lights 30-38m corridor!)
    ]
    for lbi, (s_m, side, w_b, d_b, h_b) in enumerate(light_stands, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        hw = alley_half_width(s_m, cfg)
        lat = sign_x * (hw - 0.34)
        origin = alley_to_world(s_m, lat, 0.0, cfg)
        yaw = alley_yaw(s_m, cfg) + (0.06 if side == "L" else -0.06)
        bm = bmesh.new()
        _append_box(bm, (0.0, 0.0, 0.045), (w_b + 0.04, d_b + 0.04, 0.09), mat_idx=0)  # Grounded plinth
        _append_box(bm, (0.0, 0.0, h_b - 0.03), (w_b + 0.04, d_b + 0.04, 0.06), mat_idx=0)  # Top cap
        _append_box(bm, (0.0, 0.0, h_b * 0.5 + 0.01), (w_b, d_b, h_b - 0.14), mat_idx=1)  # Luminous lightbox core
        _finalize(col_props, f"L02_Prop_LightBox_{lbi:02d}", bm, origin, yaw, [mats["frame"], mats["sign_face"]], "light_stand")
        count += 1

    sconce_specs = [
        (15.05, "L", 2.42),
        (15.05, "R", 2.42),
        (22.55, "L", 2.45),
        (30.35, "R", 2.42),
        (30.85, "L", 2.45),  # Mid-left pier sconce lighting Lot 4L/5L shutter bay
        (38.05, "L", 2.45),  # Far-left pier sconce lighting fire-escape bay
        (38.05, "R", 2.42),
        (45.95, "L", 2.45),
    ]
    for sci, (s_m, side, z_sc) in enumerate(sconce_specs, start=1):
        sign_x = -1.0 if side == "L" else 1.0
        inward = -sign_x
        wall_lat = _find_wall_lat(s_m, side, cfg)
        origin = Vector((alley_center_x(s_m, cfg), s_m, 0.0))
        yaw = alley_yaw(s_m, cfg)
        bm = bmesh.new()
        _append_box(bm, (sign_x * (wall_lat - 0.01), 0.0, z_sc), (0.08, 0.16, 0.24), mat_idx=0)
        _append_box(bm, (sign_x * wall_lat + inward * 0.08, 0.0, z_sc), (0.11, 0.14, 0.22), mat_idx=1)
        _finalize(col_props, f"L02_WallSconce_{sci:02d}", bm, origin, yaw, [mats["frame"], mats["sign_face"]], "wall_sconce")
        count += 1

    # 10. Recessed under-balcony fluorescent ceiling tubes over dark mid-left shop shutters (Lot 4L s=26.7m, Lot 5L s=34.4m)
    for ti, s_m in enumerate((26.7, 34.4), start=1):
        wall_lat = _find_wall_lat(s_m, "L", cfg)
        origin = Vector((alley_center_x(s_m, cfg), s_m, 0.0))
        yaw = alley_yaw(s_m, cfg)
        lat_tube = -(wall_lat + 0.14)  # Recessed neatly inside shop alcove soffit above shutter hood (z > 3.10)
        bm = bmesh.new()
        _append_box(bm, (lat_tube, 0.0, 3.24), (0.14, 1.55, 0.055), mat_idx=0)
        _append_box(bm, (lat_tube, 0.0, 3.20), (0.10, 1.45, 0.036), mat_idx=1)
        _finalize(col_props, f"L02_CeilingTube_{ti:02d}", bm, origin, yaw, [mats["frame"], mats["sign_face"]], "wall_sconce")
        count += 1

    return count


def build(col_signs: bpy.types.Collection, col_util: bpy.types.Collection, col_props: bpy.types.Collection, cfg, mats: dict) -> dict:
    s_cnt = _build_signs(col_signs, cfg, mats)
    u_cnt = _build_utilities_and_cables(col_util, cfg, mats)
    p_cnt = _build_street_props(col_props, cfg, mats)
    return {"signs": s_cnt, "utilities": u_cnt, "props": p_cnt}
