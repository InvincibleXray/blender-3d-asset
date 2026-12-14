"""Layer 02a — Architectural details (`02_Architecture` sub-collection inside `02_Model`).

Builds clean, non-overlapping Japanese urban architectural details mapped directly
onto Layer 01 curved building lots:
- Multi-pane recessed window arrays (outer frames, mullions, transoms, protruding sills)
- 2nd-floor balcony decks with dense vertical picket balustrade railings
- Corrugated roll-up metal shop shutters with hood box & vertical side guide tracks
- Multi-pane sliding storefront entrances & angled fabric awnings with steel brace rods
- Exterior steel fire-escape staircase + vertical rainwater downpipes + wall AC units
"""

import math
import bpy
import bmesh
from mathutils import Vector

from alley_math import alley_center_x, alley_half_width, alley_yaw


def _append_box_bm(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_idx: int = 0,
    rot_x: float = 0.0,
) -> None:
    """Append an axis-aligned (or X-pitched) manifold cube into an existing BMesh."""
    cx, cy, cz = center
    sx, sy, sz = size
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    ca, sa = math.cos(rot_x), math.sin(rot_x)
    for v in verts:
        vx = v.co.x * sx
        vy = v.co.y * sy
        vz = v.co.z * sz
        if rot_x != 0.0:
            vy, vz = vy * ca - vz * sa, vy * sa + vz * ca
        v.co.x = vx + cx
        v.co.y = vy + cy
        v.co.z = vz + cz

    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _finalize_local_mesh(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    origin: Vector,
    yaw: float,
    materials: list[bpy.types.Material],
    role: str,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    obj.rotation_euler = (0.0, 0.0, yaw)
    for m in materials:
        obj.data.materials.append(m)
    obj["layer_role"] = role
    col.objects.link(obj)
    return obj


def _build_lot_windows(
    col: bpy.types.Collection,
    prefix: str,
    origin: Vector,
    yaw: float,
    sign_x: float,
    half_len: float,
    hw: float,
    lot: tuple,
    mats: dict,
) -> bpy.types.Object | None:
    """Build upper-story gridded window array seated proudly onto lot facade."""
    _, _, total_h, base_inset, upper_z, overhang_dist, _, _ = lot
    face_lat = hw + base_inset
    ux_inner = max(0.55, face_lat - overhang_dist)

    bm = bmesh.new()
    win_count = 0

    # Place clean window rows on 2F/3F (below upper cantilever) and 4F/5F (on upper cantilever)
    floors = []
    z = 4.65
    while z + 1.65 < upper_z - 0.35:
        floors.append((z, face_lat, half_len - 0.78))
        z += 3.15
    z = upper_z + 0.65
    while z + 1.65 < total_h - 0.65:
        floors.append((z, ux_inner, half_len - 0.65))
        z += 3.25

    for fz, wall_lat, span_y in floors:
        if span_y < 1.1:
            continue
        bay_w = 1.65
        n_win = max(1, min(3, int((span_y * 2.0) / 2.25)))
        spacing = (span_y * 2.0) / n_win
        for wi in range(n_win):
            cy = -span_y + (wi + 0.5) * spacing
            win_h = 1.52
            cz = fz + win_h * 0.5
            # Outer wall plane in local coords: sign_x * wall_lat; inward vector: -sign_x (toward alley center)
            inward = -sign_x
            # 1. Dark glass backing slab recessed cleanly behind frames (0 shared planes)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.014), cy, cz), (0.022, bay_w - 0.14, win_h - 0.14), mat_idx=1)
            # 2. Perimeter frame (jambs inset 2cm at top/bot, rails inset 2cm at left/right -> 0 shared faces)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.044), cy, cz + win_h * 0.5 - 0.03), (0.068, bay_w - 0.04, 0.06), mat_idx=0)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.044), cy, cz - win_h * 0.5 + 0.03), (0.068, bay_w - 0.04, 0.06), mat_idx=0)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.042), cy - bay_w * 0.5 + 0.03, cz), (0.060, 0.06, win_h - 0.04), mat_idx=0)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.042), cy + bay_w * 0.5 - 0.03, cz), (0.060, 0.06, win_h - 0.04), mat_idx=0)
            # 3. Vertical center mullion + horizontal transom bar (staggered thinner X -> zero zf)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.036), cy, cz), (0.034, 0.044, win_h - 0.08), mat_idx=0)
            _append_box_bm(bm, (sign_x * (wall_lat - 0.034), cy, cz + 0.25), (0.026, bay_w - 0.09, 0.034), mat_idx=0)
            # 4. Protruding window sill ledge cleanly seated against bottom frame
            _append_box_bm(
                bm,
                (sign_x * (wall_lat - 0.072), cy, fz - 0.015),
                (0.145, bay_w + 0.10, 0.056),
                mat_idx=2,
            )
            win_count += 1

    # Add exposed cam-facing (-Y) 4F-5F windows/stairwell slits on projecting upper skyline towers (L07/L08/R05)
    idx_num = int(prefix.split("_")[1][1:])
    side_ch = prefix.split("_")[1][0]
    _, _, _, _, _, overhang_dist_v, _, _ = lot
    # Exposed cam-facing front gable windows above neighboring lower buildings (`L07` pent, `L08` 4F-5F & pent, `R05` overhang)
    gable_specs = []
    if side_ch == "L" and idx_num == 7:
        # L07_UpDownPent (-Y at y = -half_len + 1.30, z = 14.0..18.0) sits clearly above foreground signs
        py0 = -half_len + 1.30
        w_x = 1.15
        g_cx = sign_x * (max(0.50, ux_inner - 0.18) + 0.88)
        gable_specs.append((g_cx, py0, 15.65, w_x, 1.48))
    elif side_ch == "L" and idx_num == 8:
        # L08_UpperCantilever (-Y at y = -half_len + 0.04, z = 14.5..21.5) & L08_UpDownPent (y = -half_len + 0.45, z = 21.3..24.2)
        gy = -half_len + 0.04
        g_cx = sign_x * (ux_inner + 0.95)
        gable_specs.append((g_cx, gy, 15.85, 1.28, 1.48))
        gable_specs.append((g_cx, gy, 19.05, 1.28, 1.48))
        pent_y = -half_len + 0.45
        gable_specs.append((sign_x * (max(0.50, ux_inner - 0.18) + 0.85), pent_y, 22.35, 1.10, 1.28))
    elif side_ch == "R" and idx_num == 5:
        # Narrow architectural stairwell slot along R05's exposed 32cm inward overhang strip (-Y at y = -half_len + 0.04)
        gy = -half_len + 0.04
        g_cx = sign_x * (ux_inner + 0.16)
        gable_specs.append((g_cx, gy, 13.40, 0.24, 1.45))
        gable_specs.append((g_cx, gy, 16.40, 0.24, 1.45))
        gable_specs.append((sign_x * (ux_inner + 0.85), gy, 22.60, 1.15, 1.45))

    for g_cx, gy, g_cz, gw_x, gw_h in gable_specs:
        # Use >= 4mm stepped Y/Z offsets between glass, rails, jambs & sill so QA eps=1mm never flags coplanar faces
        _append_box_bm(bm, (g_cx, gy - 0.015, g_cz), (gw_x - 0.08, 0.022, gw_h - 0.08), mat_idx=1)
        _append_box_bm(bm, (g_cx, gy - 0.040, g_cz + gw_h * 0.5 - 0.025), (gw_x - 0.02, 0.060, 0.046), mat_idx=0)
        _append_box_bm(bm, (g_cx, gy - 0.040, g_cz - gw_h * 0.5 + 0.025), (gw_x - 0.02, 0.060, 0.046), mat_idx=0)
        _append_box_bm(bm, (g_cx - gw_x * 0.5 + 0.025, gy - 0.034, g_cz), (0.046, 0.038, gw_h - 0.04), mat_idx=0)
        _append_box_bm(bm, (g_cx + gw_x * 0.5 - 0.025, gy - 0.034, g_cz), (0.046, 0.038, gw_h - 0.04), mat_idx=0)
        _append_box_bm(bm, (g_cx, gy - 0.056, g_cz - gw_h * 0.5 - 0.012), (gw_x + 0.08, 0.096, 0.048), mat_idx=2)
        win_count += 1

    if win_count == 0:
        bm.free()
        return None
    return _finalize_local_mesh(
        col,
        f"{prefix}_Windows",
        bm,
        origin,
        yaw,
        [mats["frame"], mats["glass"], mats["trim"]],
        "windows",
    )


def _build_lot_balcony(
    col: bpy.types.Collection,
    prefix: str,
    origin: Vector,
    yaw: float,
    sign_x: float,
    half_len: float,
    hw: float,
    lot: tuple,
    mats: dict,
) -> bpy.types.Object | None:
    """Build projecting 2nd-floor balcony deck + dense vertical picket railing."""
    _, _, _, base_inset, upper_z, _, _, mid_ledge_z = lot
    z_deck = mid_ledge_z + 0.24
    if upper_z - z_deck < 2.2:
        return None

    face_lat = hw + base_inset
    inward = -sign_x
    balc_depth = 0.68
    balc_len = max(2.2, (half_len - 0.35) * 2.0)

    bm = bmesh.new()
    outer_lat = face_lat - balc_depth
    deck_cx = sign_x * (face_lat - balc_depth * 0.5 + 0.08)

    # 1. Steel/concrete balcony deck embedded 8cm into wall
    _append_box_bm(bm, (deck_cx, 0.0, z_deck), (balc_depth + 0.16, balc_len, 0.11), mat_idx=0)

    # 2. Top handrail & bottom rail along front edge + return end rails
    rail_x = sign_x * (outer_lat + 0.04)
    rail_z_bot = z_deck + 0.13
    rail_z_top = z_deck + 1.04
    _append_box_bm(bm, (rail_x, 0.0, rail_z_top), (0.048, balc_len, 0.042), mat_idx=1)
    _append_box_bm(bm, (rail_x, 0.0, rail_z_bot), (0.035, balc_len, 0.030), mat_idx=1)

    # Side returns back into building face
    for sy in (-balc_len * 0.5 + 0.025, balc_len * 0.5 - 0.025):
        _append_box_bm(bm, (deck_cx, sy, rail_z_top), (balc_depth + 0.10, 0.042, 0.042), mat_idx=1)
        _append_box_bm(bm, (rail_x, sy, 0.5 * (rail_z_top + rail_z_bot)), (0.042, 0.042, rail_z_top - rail_z_bot - 0.04), mat_idx=1)

    # 3. Dense crisp vertical square pickets every 15cm
    n_pickets = max(8, int(balc_len / 0.15))
    step_y = (balc_len - 0.16) / n_pickets
    picket_h = rail_z_top - rail_z_bot - 0.03
    picket_cz = 0.5 * (rail_z_top + rail_z_bot)
    for pi in range(1, n_pickets):
        py = -balc_len * 0.5 + 0.08 + pi * step_y
        _append_box_bm(bm, (rail_x, py, picket_cz), (0.022, 0.022, picket_h), mat_idx=1)

    return _finalize_local_mesh(
        col,
        f"{prefix}_Balcony",
        bm,
        origin,
        yaw,
        [mats["trim"], mats["balcony_metal"]],
        "balcony",
    )


def _build_ground_storefront(
    col: bpy.types.Collection,
    prefix: str,
    idx: int,
    side: str,
    origin: Vector,
    yaw: float,
    sign_x: float,
    half_len: float,
    hw: float,
    lot: tuple,
    mats: dict,
) -> list[bpy.types.Object]:
    """Build either corrugated roll-up shutter bay OR glazed doorway + angled awning."""
    _, _, _, base_inset, _, _, has_alcove, mid_ledge_z = lot
    if not has_alcove:
        return []

    face_lat = hw + base_inset
    recess_lat = face_lat + 0.50  # Matches L01 AlcoveWall at +0.52
    bay_len = max(2.0, (half_len - 0.65) * 2.0)
    bay_h = min(3.10, mid_ledge_z - 0.08)
    is_open_shop = (idx in (1, 3) and side == "L") or (idx in (1, 4) and side == "R")

    objs = []
    if is_open_shop:
        # Glazed multi-pane sliding storefront door + crisp transom + angled fabric shop awning (non-coplanar joinery)
        bm = bmesh.new()
        _append_box_bm(bm, (sign_x * (recess_lat - 0.018), 0.0, bay_h * 0.5 + 0.04), (0.016, bay_len - 0.14, bay_h - 0.14), mat_idx=1)
        # Horizontal rails (inset 2cm from outer mullion Y ends -> zero corner coplanarity)
        door_hx = sign_x * (recess_lat - 0.038)
        _append_box_bm(bm, (door_hx, 0.0, 0.06), (0.072, bay_len - 0.04, 0.08), mat_idx=0)
        _append_box_bm(bm, (door_hx, 0.0, 2.25), (0.072, bay_len - 0.04, 0.06), mat_idx=0)
        _append_box_bm(bm, (door_hx, 0.0, bay_h), (0.072, bay_len - 0.04, 0.07), mat_idx=0)
        # Vertical mullions (distinct X thick = 0.056 -> 0 coplanar zf with horizontals)
        door_vx = sign_x * (recess_lat - 0.034)
        n_mull = max(3, int(bay_len / 1.15))
        for mi in range(n_mull + 1):
            my = -bay_len * 0.5 + (mi / n_mull) * bay_len
            _append_box_bm(bm, (door_vx, my, bay_h * 0.5 + 0.02), (0.056, 0.055, bay_h - 0.08), mat_idx=0)

        # Crisp overhanging awning canopy + connected front valance + attached steel brace rods (distinct X/Y bounds)
        awning_w = 0.88
        awning_z = mid_ledge_z - 0.22
        awning_cx = sign_x * (face_lat - awning_w * 0.36)
        _append_box_bm(bm, (awning_cx, 0.0, awning_z), (awning_w, bay_len + 0.14, 0.065), mat_idx=2, rot_x=0.0)
        valance_x = sign_x * (face_lat - awning_w * 0.76)
        _append_box_bm(bm, (valance_x, 0.0, awning_z - 0.085), (0.048, bay_len + 0.08, 0.17), mat_idx=2)
        for sy in (-bay_len * 0.40, bay_len * 0.40):
            _append_box_bm(bm, (sign_x * (face_lat - awning_w * 0.24), sy, awning_z - 0.068), (0.58, 0.045, 0.08), mat_idx=0)

        objs.append(_finalize_local_mesh(
            col, f"{prefix}_Storefront", bm, origin, yaw,
            [mats["frame"], mats["glass"], mats["awning"]], "storefront",
        ))
    else:
        # Closed shop: real corrugated horizontal steel roll-up shutter + hood + side tracks
        bm = bmesh.new()
        sh_h = 2.44 if (side == "R" and idx == 2) else bay_h
        sh_x = sign_x * (recess_lat - 0.05)
        # Shutter top roller hood housing box
        _append_box_bm(bm, (sign_x * (recess_lat - 0.14), 0.0, sh_h - 0.12), (0.24, bay_len - 0.04, 0.28), mat_idx=0)
        # Vertical side guide channels seated cleanly above curb (z >= 0.08)
        for sy in (-bay_len * 0.5 + 0.05, bay_len * 0.5 - 0.05):
            _append_box_bm(bm, (sh_x, sy, sh_h * 0.5 + 0.04), (0.09, 0.07, sh_h - 0.16), mat_idx=0)
        # Individual crisp horizontal corrugated shutter slats (clear 3D horizontal ribbing!)
        slat_h = 0.072
        z_cur = 0.135
        while z_cur < sh_h - 0.28:
            _append_box_bm(bm, (sh_x, 0.0, z_cur), (0.048, bay_len - 0.14, slat_h - 0.012), mat_idx=1)
            z_cur += slat_h
        # Bottom heavy lock bar seated strictly above 0.074 curb top
        _append_box_bm(bm, (sign_x * (recess_lat - 0.07), 0.0, 0.096), (0.07, bay_len - 0.12, 0.042), mat_idx=0)

        mats_list = [mats["frame"], mats["shutter"]]
        if side == "R" and idx == 2:
            # Right foreground sloped café awning anchoring the crimson bicycle below CAFE sign
            awning_w = 0.90
            awning_z = 2.68
            awning_cx = sign_x * (face_lat - awning_w * 0.36)
            _append_box_bm(bm, (awning_cx, 0.0, awning_z), (awning_w, bay_len + 0.16, 0.065), mat_idx=2)
            valance_x = sign_x * (face_lat - awning_w * 0.77)
            _append_box_bm(bm, (valance_x, 0.0, awning_z - 0.095), (0.048, bay_len + 0.10, 0.19), mat_idx=2)
            for sy in (-bay_len * 0.40, bay_len * 0.40):
                _append_box_bm(bm, (sign_x * (face_lat - awning_w * 0.24), sy, awning_z - 0.068), (0.58, 0.045, 0.08), mat_idx=0)
            mats_list.append(mats["awning"])

            td = bpy.data.curves.new(name=f"{prefix}_AwningTxtCurve", type="FONT")
            td.body = "COFFEE"
            try:
                td.font = bpy.data.fonts.load(r"C:\Windows\Fonts\YuGothB.ttc", check_existing=True)
            except Exception:
                pass
            td.align_x = "CENTER"
            td.align_y = "CENTER"
            td.extrude = 0.010
            td.bevel_depth = 0.0008
            td.space_character = 1.18
            td.size = 0.165
            td.materials.append(mats["frame"])
            to = bpy.data.objects.new(f"{prefix}_AwningText", td)
            txt_lat = sign_x * (face_lat - awning_w * 0.77 - 0.028)
            to.location = Vector((origin.x + txt_lat * math.cos(yaw), origin.y + txt_lat * math.sin(yaw), awning_z - 0.095))
            to.rotation_euler = (math.pi * 0.5, 0.0, yaw - math.pi * 0.5)
            to["layer_role"] = "aframe_text"
            col.objects.link(to)
            objs.append(to)

        objs.append(_finalize_local_mesh(
            col, f"{prefix}_Shutter", bm, origin, yaw,
            mats_list, "shutter",
        ))

    return objs


def _build_ac_and_downpipe(
    col: bpy.types.Collection,
    prefix: str,
    idx: int,
    origin: Vector,
    yaw: float,
    sign_x: float,
    half_len: float,
    hw: float,
    lot: tuple,
    mats: dict,
) -> bpy.types.Object:
    """Build wall rainwater downpipe with straps + wall AC condenser unit on L-brackets."""
    _, _, total_h, base_inset, _, _, _, mid_ledge_z = lot
    face_lat = hw + base_inset
    bm = bmesh.new()

    # 1. Vertical rainwater downpipe along PierBack corner, seated cleanly down into curb
    pipe_x = sign_x * (face_lat - 0.14)
    pipe_y = half_len - 0.28
    pipe_h = min(total_h - 0.8, 12.5)
    _append_box_bm(bm, (pipe_x, pipe_y, pipe_h * 0.5 + 0.05), (0.075, 0.075, pipe_h), mat_idx=0)
    for sz in (1.4, 3.6, 6.2, 9.0):
        if sz < pipe_h:
            _append_box_bm(bm, (sign_x * (face_lat - 0.08), pipe_y, sz), (0.14, 0.10, 0.045), mat_idx=1)

    # 2. Mounted outdoor AC condenser box tucked neatly beneath balcony/ledge soffit (clear of 2F windows!)
    if idx % 2 == 0:
        ac_z = mid_ledge_z - 0.52
        ac_y = -half_len + 1.05
        ac_x = sign_x * (face_lat - 0.16)
        _append_box_bm(bm, (ac_x, ac_y, ac_z), (0.30, 0.78, 0.54), mat_idx=0)
        # Circular fan grille boss ring / slat detail
        _append_box_bm(bm, (sign_x * (face_lat - 0.32), ac_y + 0.12, ac_z), (0.035, 0.36, 0.36), mat_idx=1)
        # Wall mounting L-brackets firmly supporting AC bottom face
        for by in (ac_y - 0.28, ac_y + 0.28):
            _append_box_bm(bm, (ac_x, by, ac_z - 0.275), (0.34, 0.045, 0.05), mat_idx=1)

    return _finalize_local_mesh(
        col, f"{prefix}_Utilities", bm, origin, yaw,
        [mats["trim"], mats["balcony_metal"]], "wall_utilities",
    )


def _build_fire_escape(col: bpy.types.Collection, cfg, mats: dict) -> bpy.types.Object:
    """Build multi-story external steel fire escape stair + connected stringers around s=34..38m left."""
    sm = 35.5
    hw = alley_half_width(sm, cfg)
    cx = alley_center_x(sm, cfg)
    yaw = alley_yaw(sm, cfg)
    origin = Vector((cx, sm, 0.0))

    bm = bmesh.new()
    wall_lat = -(hw + 0.04)  # Left side
    plat_w = 0.62
    plat_cx = wall_lat + plat_w * 0.5 - 0.05

    for floor_i in range(3):
        z0 = 3.9 + floor_i * 3.1
        # Steel grating platform landing
        _append_box_bm(bm, (plat_cx, 0.0, z0), (plat_w, 2.8, 0.08), mat_idx=0)
        # Vertical support posts anchored across stories + handrail
        rx = wall_lat + plat_w - 0.08
        _append_box_bm(bm, (rx, 0.0, z0 + 0.96), (0.04, 2.8, 0.04), mat_idx=1)
        for py in (-1.35, -0.45, 0.45, 1.35):
            _append_box_bm(bm, (rx, py, z0 + 0.50), (0.032, 0.032, 0.92), mat_idx=1)
        # Diagonal steel stringer side rails + stair treads connecting consecutive landings
        if floor_i < 2:
            # Side steel stringer beams (anchor every stair tread cleanly!)
            for sx_off in (-0.20, 0.20):
                _append_box_bm(bm, (plat_cx + 0.05 + sx_off, 0.0, z0 + 1.55), (0.035, 4.05, 0.16), mat_idx=1, rot_x=0.95)
            steps = 9
            for st in range(steps):
                frac = (st + 0.5) / steps
                sz = z0 + 0.25 + frac * 2.85
                sy = -1.1 + frac * 2.2
                _append_box_bm(bm, (plat_cx + 0.05, sy, sz), (0.44, 0.24, 0.04), mat_idx=0)
            _append_box_bm(bm, (rx - 0.04, 0.0, z0 + 2.2), (0.03, 2.85, 0.03), mat_idx=1, rot_x=0.95)

    return _finalize_local_mesh(
        col, "L02_FireEscape_Left", bm, origin, yaw,
        [mats["trim"], mats["balcony_metal"]], "fire_escape",
    )


def build(col_arch: bpy.types.Collection, cfg, mats: dict) -> dict:
    """Populate `02_Architecture` sub-collection and return element counts."""
    count = 0
    for side, lots in (("L", cfg.left_lots), ("R", cfg.right_lots)):
        sign_x = -1.0 if side == "L" else 1.0
        for idx, lot in enumerate(lots, start=1):
            s0, s1 = lot[0], lot[1]
            sm = 0.5 * (s0 + s1)
            half_len = 0.5 * (s1 - s0) - 0.07
            hw = alley_half_width(sm, cfg)
            cx = alley_center_x(sm, cfg)
            yaw = alley_yaw(sm, cfg)
            origin = Vector((cx, sm, 0.0))
            prefix = f"L02_{side}{idx:02d}"

            if _build_lot_windows(col_arch, prefix, origin, yaw, sign_x, half_len, hw, lot, mats):
                count += 1
            if _build_lot_balcony(col_arch, prefix, origin, yaw, sign_x, half_len, hw, lot, mats):
                count += 1
            objs = _build_ground_storefront(col_arch, prefix, idx, side, origin, yaw, sign_x, half_len, hw, lot, mats)
            count += len(objs)
            if _build_ac_and_downpipe(col_arch, prefix, idx, origin, yaw, sign_x, half_len, hw, lot, mats):
                count += 1

    if _build_fire_escape(col_arch, cfg, mats):
        count += 1
    return {"architecture_objects": count}
