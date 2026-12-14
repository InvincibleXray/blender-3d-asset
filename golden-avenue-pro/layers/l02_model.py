"""Layer 02 — Architectural & Street Modeling (`02_Model`).

Modular geometric detailing built atop `01_Blockout` matching `Dgu3GaZBxl6` (`f_6.3`):
- Facade recessed dark glass bays, projecting spandrel ledges, vertical mullions & safety bars
- Storefront ground bays, marquee box fascia (`R01`), slatted fore-right crate/display rack
- Projecting vertical blade signs with twin mounting brackets on left & right canyons
- Japanese light-silver cantilever traffic sign & signal gantries, streetlamps, signal lens hoods
- Interlocking foreground brick sidewalk pavers, curb storm drain grates, manholes, bikes
- Overpass safety parapet handrails + vertical fin facade ribbing on `hero_gap_tower`

Strict QA invariants (`0` z-fighting, `0` floating parts):
- Every layered facade relief element uses unique non-coplanar `lat` offsets (`>= 0.008m` apart)
  and penetrates `>= 0.02m` into its host wall/ground/pole.
"""

import math
import bmesh
import bpy
from mathutils import Matrix, Vector

from avenue_math import (
    avenue_to_world,
    building_line_left,
    building_line_right,
    road_half_width,
    yaw_from_s,
)
from layers.l01_blockout import ensure_collection, _make_clay_mat


def _add_curved_prism(bm, cfg, s0: float, s1: float, lat0: float, lat1: float, z0: float, z1: float, step_m: float = 4.0):
    """Append a watertight manifold spline-aligned box/strip into `bm`."""
    l0, l1 = min(lat0, lat1), max(lat0, lat1)
    steps = max(2, int(round(abs(s1 - s0) / step_m)) + 1)
    s_vals = [s0 + (s1 - s0) * i / (steps - 1) for i in range(steps)]
    rings = []
    for sv in s_vals:
        v_bl = bm.verts.new(avenue_to_world(sv, l0, z0, cfg))
        v_br = bm.verts.new(avenue_to_world(sv, l1, z0, cfg))
        v_tr = bm.verts.new(avenue_to_world(sv, l1, z1, cfg))
        v_tl = bm.verts.new(avenue_to_world(sv, l0, z1, cfg))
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


def _add_world_box_bm(bm, center: Vector, size_xyz: tuple[float, float, float], yaw_rad: float = 0.0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    rot = Matrix.Rotation(yaw_rad, 4, "Z")
    for v in res["verts"]:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
        v.co = (rot @ v.co) + center


def _add_cylinder_between(bm, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 10):
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    if r1 is None:
        r1 = r0
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length
    )
    mid = (p0 + p1) * 0.5
    q = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    for v in res["verts"]:
        v.co = (q @ v.co) + mid


def _finalize_bm_obj(col, bm, name: str, mat: bpy.types.Material, role: str) -> bpy.types.Object:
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


def _build_facade_lot_details(bm_glass, bm_frame, bm_rail, cfg, s0: float, s1: float, lat_in: float,
                              total_h: float, tier_h: float, side_sign: int, idx: int, style: str):
    """Build recessed window panes + projecting concrete/mullion grid + rooftop parapet on one lot.

    Every sub-layer (`glass`, `gf_mullion`, `spandrel`, `pilaster`, `parapet`, `rail`) uses strictly
    distinct `lat_back` and `lat_front` depths so 0 coplanar z-fighting can occur.
    """
    d_str = -side_sign
    main_h = min(total_h - tier_h, 38.0)
    span_s = max(2.0, s1 - s0)
    margin_s = min(0.85, span_s * 0.10)
    ws0, ws1 = s0 + margin_s, s1 - margin_s
    if ws1 <= ws0 + 0.8:
        return

    # Minimal clean architectural slit style for calm R02 tower (`hero_glass_tower` in `f_6.3`)
    if style == "slit_tower":
        for sl_lat, sl_s in ((lat_in, s0 + 1.45), (lat_in, s1 - 1.45)):
            _add_curved_prism(bm_glass, cfg, sl_s - 0.14, sl_s + 0.14, sl_lat - 0.02 * d_str, sl_lat + 0.045 * d_str, 6.0, 26.0, step_m=5.0)
        # Split R02 ground bay cleanly into left shutter panel (`ws0..42.2`) + right recessed doorway (`42.4..ws1`)
        _add_curved_prism(bm_glass, cfg, ws0, 42.18, lat_in - 0.02 * d_str, lat_in + 0.045 * d_str, 0.22, 3.65, step_m=2.5)
        _add_curved_prism(bm_glass, cfg, 42.45, ws1, lat_in - 0.02 * d_str, lat_in + 0.032 * d_str, 0.18, 3.65, step_m=2.5)
        _add_curved_prism(bm_frame, cfg, 42.14, 42.48, lat_in - 0.025 * d_str, lat_in + 0.15 * d_str, 0.16, 3.68, step_m=1.5)
        _add_curved_prism(bm_frame, cfg, s0 + 0.18, s1 - 0.18, lat_in - 0.036 * d_str, lat_in + 0.18 * d_str, 3.72, 4.40, step_m=3.5)
        return

    is_curtain = (style == "curtain")
    floor_h = 3.95 if is_curtain else 3.25
    z_start = 6.0 if (side_sign > 0 and idx == 1) else 4.35
    z_win_top = main_h - 1.15

    # Ground floor recessed retail storefront glass + distinct mullions
    _add_curved_prism(
        bm_glass, cfg, ws0, ws1,
        lat_in - 0.020 * d_str, lat_in + 0.055 * d_str,
        0.22, 3.60, step_m=5.0
    )
    n_gf_cols = max(2, int(round((ws1 - ws0) / 3.2)) + 1)
    for ci in range(n_gf_cols):
        cs = ws0 + (ws1 - ws0) * ci / max(1, n_gf_cols - 1)
        _add_curved_prism(
            bm_frame, cfg, cs - 0.14, cs + 0.14,
            lat_in - 0.030 * d_str, lat_in + 0.175 * d_str,
            0.16, 3.98, step_m=2.0
        )

    # Upper floors window strips + non-overlapping horizontal spandrel beams
    z_curr = z_start
    while z_curr + 1.8 < z_win_top:
        fh = floor_h - 1.10 if is_curtain else floor_h - 1.35
        zt = min(z_curr + fh, z_win_top)
        glass_front = lat_in + 0.055 * d_str
        sp_front = lat_in + (0.215 if is_curtain else 0.195) * d_str

        if style == "loggia":
            # R03 `hero_tower_front`: deep shadow loggia slots (`f_6.3` right midground)
            _add_curved_prism(bm_glass, cfg, ws0, ws1, lat_in - 0.020 * d_str, lat_in + 0.045 * d_str, z_curr, zt, step_m=2.5)
            _add_curved_prism(bm_frame, cfg, s0 + 0.15, s1 - 0.15, lat_in - 0.036 * d_str, lat_in + 0.275 * d_str, zt + 0.02, zt + 0.64, step_m=2.5)
            _add_curved_prism(bm_rail, cfg, ws0 + 0.05, ws1 - 0.05, lat_in + 0.20 * d_str, lat_in + 0.255 * d_str, z_curr + 0.42, z_curr + 0.49, step_m=2.5)
        else:
            _add_curved_prism(bm_glass, cfg, ws0, ws1, lat_in - 0.020 * d_str, glass_front, z_curr, zt, step_m=2.5)
            _add_curved_prism(bm_frame, cfg, s0 + 0.15, s1 - 0.15, lat_in - 0.036 * d_str, sp_front, zt + 0.02, zt + 0.54, step_m=2.5)
            if is_curtain and side_sign > 0 and idx == 1:
                # Mid-height transom bar + double exterior window-cleaning/safety bars anchored into pilasters
                if zt - z_curr > 2.2:
                    mid_z = 0.5 * (z_curr + zt)
                    _add_curved_prism(
                        bm_rail, cfg, ws0 - 0.04, ws1 + 0.04,
                        lat_in + 0.065 * d_str, lat_in + 0.145 * d_str,
                        mid_z - 0.03, mid_z + 0.03, step_m=2.5
                    )
                for rz in (z_curr + 0.72, z_curr + 1.48):
                    if rz < zt - 0.25:
                        _add_curved_prism(
                            bm_rail, cfg, ws0 - 0.08, ws1 + 0.08,
                            lat_in + 0.140 * d_str, lat_in + 0.205 * d_str,
                            rz - 0.025, rz + 0.025, step_m=2.5
                        )
        z_curr += floor_h

    # Vertical pilasters/mullions (denser `1.15m` curtain grid on hero R01 matching `f_6.3` & `ref_final_hook`)
    bay_w = 1.15 if (is_curtain and side_sign > 0 and idx == 1) else (2.40 if is_curtain else 2.95)
    n_bays = max(2, int(round((ws1 - ws0) / bay_w)))
    pil_front = lat_in + (0.165 if is_curtain else 0.255) * d_str
    for bi in range(n_bays + 1):
        bs = ws0 + (ws1 - ws0) * bi / n_bays
        is_main = (bi in (0, n_bays) or not is_curtain or (bi % 2 == 0))
        hw = 0.165 if (bi in (0, n_bays) or not is_curtain) else (0.095 if is_main else 0.048)
        _add_curved_prism(
            bm_frame, cfg, bs - hw, bs + hw,
            lat_in - 0.048 * d_str, pil_front,
            z_start - 0.45, main_h - 0.12, step_m=2.5
        )

    # Rooftop parapet cornice lip (distinct `lat_back=-0.45`, distinct `lat_front=+0.285`)
    if main_h < 34.0:
        _add_curved_prism(
            bm_frame, cfg, s0 + 0.08, s1 - 0.08,
            lat_in - 0.45 * d_str, lat_in + 0.285 * d_str,
            main_h - 0.08, main_h + 0.44, step_m=4.5
        )


def build(cfg) -> dict:
    col = ensure_collection("02_Model")
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Modular Stage 2 Clay Material Palette tuned for crisp `f_6.3` contrast
    mat_glass = _make_clay_mat("L02_ClayWindowGlass", (0.042, 0.046, 0.054, 1.0), 0.32)
    mat_frame = _make_clay_mat("L02_ClayConcreteTrim", (0.41, 0.42, 0.44, 1.0), 0.78)
    mat_rail = _make_clay_mat("L02_ClayMetalRail", (0.58, 0.60, 0.62, 1.0), 0.48)
    mat_sign = _make_clay_mat("L02_ClaySignBoard", (0.68, 0.70, 0.72, 1.0), 0.56)
    mat_pole_silver = _make_clay_mat("L02_ClayPoleSilver", (0.64, 0.66, 0.68, 1.0), 0.44)
    mat_paver = _make_clay_mat("L02_ClayPaver", (0.195, 0.200, 0.212, 1.0), 0.88)

    bhw_l = building_line_left(cfg)
    bhw_r = building_line_right(cfg)
    rhw = road_half_width(cfg)

    bm_glass = bmesh.new()
    bm_frame = bmesh.new()
    bm_rail = bmesh.new()
    bm_sign = bmesh.new()
    bm_pole = bmesh.new()
    bm_paver = bmesh.new()

    # ------------------------------------------------------------------
    # 1. Left & Right Building Facade Detailing
    # ------------------------------------------------------------------
    for idx, (s0, s1, setback, total_h, depth, tier_h, tag) in enumerate(cfg.left_lots, start=1):
        lat_in = -(bhw_l + setback + 0.03)
        style = "curtain" if idx == 4 else "office"
        _build_facade_lot_details(
            bm_glass, bm_frame, bm_rail, cfg, s0, s1, lat_in,
            total_h, tier_h, side_sign=-1, idx=idx, style=style
        )
        # Left storefront ground canopy ledges (`L01..L04`)
        if idx <= 4:
            _add_curved_prism(
                bm_frame, cfg, s0 + 0.55, s1 - 0.55,
                lat_in - 0.065, lat_in + 0.72,
                3.78, 4.18, step_m=3.5
            )
        # Rooftop tubular safety parapet rail on street-facing rim of L02 (`tall_office_a` top-left in `f_6.3`!)
        if idx == 2:
            for rz in (total_h + 0.56, total_h + 0.96):
                _add_curved_prism(bm_rail, cfg, s0 + 0.35, s1 - 0.35, lat_in + 0.14, lat_in + 0.22, rz - 0.03, rz + 0.03, step_m=3.0)
            for ps in (s0 + 0.8, (s0 + s1) * 0.5, s1 - 0.8):
                _add_curved_prism(bm_rail, cfg, ps - 0.04, ps + 0.04, lat_in + 0.12, lat_in + 0.24, total_h - 0.05, total_h + 1.02, step_m=1.0)

    for idx, (s0, s1, setback, total_h, depth, tier_h, tag) in enumerate(cfg.right_lots, start=1):
        lat_in = bhw_r + setback + 0.03
        style = "curtain" if idx in (1, 5) else ("slit_tower" if idx == 2 else ("loggia" if idx == 3 else "office"))
        _build_facade_lot_details(
            bm_glass, bm_frame, bm_rail, cfg, s0, s1, lat_in,
            total_h, tier_h, side_sign=+1, idx=idx, style=style
        )
        # R01 Foreground Marutoku Store Marquee Fascia (`s=18.5..39.0`) + slatted fore-right display rack
        if idx == 1:
            _add_curved_prism(
                bm_sign, cfg, 18.5, 39.0,
                lat_in - 0.52, lat_in + 0.05,
                4.02, 5.56, step_m=3.0
            )
            _add_curved_prism(
                bm_rail, cfg, 18.42, 39.12,
                lat_in - 0.58, lat_in + 0.068,
                5.50, 5.66, step_m=3.0
            )
            # Corner neon conduit strips (`s=38.75..38.96m`, unique s end caps)
            for clat in (lat_in - 0.14, lat_in + 0.02):
                _add_curved_prism(bm_rail, cfg, 38.75, 38.96, clat - 0.03, clat + 0.03, 5.72, 38.0, step_m=4.0)
            # Fore-right sidewalk slatted crate / display rack inside visible `R01` storefront (`s=31.6..37.8m`)
            for ri in range(18):
                rs = 31.6 + ri * 0.34
                _add_curved_prism(
                    bm_rail, cfg, rs, rs + 0.06,
                    lat_in - 0.44, lat_in + 0.05,
                    0.12, 1.38, step_m=1.0
                )
            for rz in (0.45, 0.92, 1.34):
                _add_curved_prism(
                    bm_rail, cfg, 31.55, 37.65,
                    lat_in - 0.52, lat_in - 0.44,
                    rz - 0.03, rz + 0.03, step_m=2.0
                )
        # R04 Roof Penthouse box + slender spire antenna rising inside blue-circle silhouette (`f_6.3`)
        if idx == 4:
            p_ph = avenue_to_world(61.5, lat_in + 3.4, total_h + 1.0, cfg)
            _add_world_box_bm(bm_frame, p_ph, (4.2, 5.8, 2.4), yaw_rad=yaw_from_s(61.5, cfg))
            p_ant0 = avenue_to_world(60.5, lat_in + 2.8, total_h + 2.0, cfg)
            p_ant1 = avenue_to_world(60.5, lat_in + 2.8, total_h + 6.4, cfg)
            _add_cylinder_between(bm_pole, p_ant0, p_ant1, 0.045, 0.02, segs=8)

    # ------------------------------------------------------------------
    # 2. Projecting Vertical Facade Blade Signs (Left & Right street walls)
    # ------------------------------------------------------------------
    blade_specs = [
        # Left wall signs (matches tall yellow banner & shop blades in `f_6.3` / `f_1.5`)
        (-1, 0.00, 36.8, 0.22, 0.98,  6.2, 15.8),
        (-1, 0.90, 50.2, 0.18, 0.85,  5.8, 13.0),
        (-1, 0.05, 62.4, 0.18, 0.90,  6.4, 14.2),
        (-1, 0.95, 74.8, 0.18, 0.82,  6.2, 12.6),
        (-1, 0.25, 88.2, 0.16, 0.78,  6.0, 11.4),
        # Right wall vertical kanji blade signs (`R02`, `R03`, `R04`, `R05`)
        (+1, 1.05, 43.2, 0.20, 0.88,  6.6, 15.0),
        (+1, 0.15, 50.6, 0.18, 0.85,  6.2, 12.6),
        (+1, 0.15, 57.2, 0.18, 0.82,  7.4, 13.8),
        (+1, 2.40, 62.5, 0.18, 0.82,  9.2, 16.2),
        (+1, 0.40, 74.5, 0.18, 0.78,  6.4, 12.4),
    ]
    for side_sign, sb, sc, sth, w_out, zb, zt in blade_specs:
        d_str = -side_sign
        lat_wall = side_sign * ((bhw_l if side_sign < 0 else bhw_r) + sb + 0.03)
        for bz in (zb + 0.9, zt - 0.9):
            _add_curved_prism(
                bm_pole, cfg, sc - 0.05, sc + 0.05,
                lat_wall - 0.06 * d_str, lat_wall + (w_out + 0.12) * d_str,
                bz - 0.05, bz + 0.05, step_m=1.0
            )
        _add_curved_prism(
            bm_sign, cfg, sc - sth * 0.5, sc + sth * 0.5,
            lat_wall + 0.22 * d_str, lat_wall + (w_out + 0.22) * d_str,
            zb, zt, step_m=1.0
        )

    # ------------------------------------------------------------------
    # 3. Light-Silver Japanese Cantilever Sign/Signal Gantries & Streetlamps
    # ------------------------------------------------------------------
    # Hero Foreground Left Curved L-Pipe Cantilever Gantry at `s=36.0m, lat=-8.04m` (`f_6.3` curved elbow + large sign!)
    gs_1 = 36.0
    p_pole_lat = -8.04
    _add_cylinder_between(bm_pole, avenue_to_world(gs_1, p_pole_lat, 0.0, cfg), avenue_to_world(gs_1, p_pole_lat, 1.48, cfg), 0.155, 0.142, segs=12)
    # Main mast up to curved elbow start (`z=6.75m`) + tall upper luminaire mast (`z=6.55..10.45m`) + top curved streetlamp arm!
    _add_cylinder_between(bm_pole, avenue_to_world(gs_1, p_pole_lat, 1.42, cfg), avenue_to_world(gs_1, p_pole_lat, 6.75, cfg), 0.110, 0.095, segs=12)
    _add_cylinder_between(bm_pole, avenue_to_world(gs_1, p_pole_lat, 6.55, cfg), avenue_to_world(gs_1, p_pole_lat, 10.45, cfg), 0.072, 0.052, segs=10)
    _add_cylinder_between(bm_pole, avenue_to_world(gs_1, p_pole_lat - 0.04, 10.32, cfg), avenue_to_world(gs_1, p_pole_lat + 1.65, 10.72, cfg), 0.052, 0.044, segs=8)
    _add_cylinder_between(bm_pole, avenue_to_world(gs_1, p_pole_lat + 1.58, 10.70, cfg), avenue_to_world(gs_1, p_pole_lat + 4.15, 10.78, cfg), 0.044, 0.036, segs=8)
    _add_world_box_bm(bm_pole, avenue_to_world(gs_1, p_pole_lat + 4.25, 10.74, cfg), (0.76, 0.26, 0.14), yaw_rad=yaw_from_s(gs_1, cfg))
    # Smooth continuous curved L-elbow (`radius=0.95m`, center `lat=-7.09, z=6.66`) -> horizontal arm (0 internal/coplanar caps!)
    elb_r = 0.95
    elb_c_lat = p_pole_lat + elb_r
    elb_c_z = 6.66
    sweep_pts = []
    for ei in range(7):
        ang = math.pi * 0.5 * (ei / 6.0)
        e_lat = elb_c_lat - elb_r * math.cos(ang)
        e_z = elb_c_z + elb_r * math.sin(ang)
        rad = 0.088 - 0.0025 * ei
        tang = Vector((math.sin(ang), 0.0, math.cos(ang)))
        sweep_pts.append((e_lat, e_z, rad, tang))
    sweep_pts.append((-2.25, elb_c_z + elb_r - 0.08, 0.056, Vector((1.0, 0.0, 0.0))))
    yaw_elb = yaw_from_s(gs_1, cfg)
    rot_elb = Matrix.Rotation(yaw_elb, 4, "Z")
    n_seg_ring = 10
    elb_rings = []
    for s_lat, s_z, s_rad, s_tang in sweep_pts:
        pc = avenue_to_world(gs_1, s_lat, s_z, cfg)
        n1 = rot_elb @ Vector((-s_tang.z, 0.0, s_tang.x))
        n2 = rot_elb @ Vector((0.0, 1.0, 0.0))
        ring = []
        for k in range(n_seg_ring):
            phi = 2.0 * math.pi * k / n_seg_ring
            pt = pc + n1 * (s_rad * math.cos(phi)) + n2 * (s_rad * math.sin(phi))
            ring.append(bm_pole.verts.new(pt))
        elb_rings.append(ring)
    bm_pole.faces.new(list(reversed(elb_rings[0])))
    bm_pole.faces.new(elb_rings[-1])
    for ri in range(len(elb_rings) - 1):
        ra, rb = elb_rings[ri], elb_rings[ri + 1]
        for k in range(n_seg_ring):
            kn = (k + 1) % n_seg_ring
            bm_pole.faces.new((ra[k], rb[k], rb[kn], ra[kn]))

    # Larger front-facing vertical route sign + rear border frame mounted cleanly along arm (`x≈34..40%, y≈28..37%`)
    _add_world_box_bm(bm_sign, avenue_to_world(gs_1, -3.95, 8.20, cfg), (1.62, 0.09, 2.34), yaw_rad=yaw_elb)
    _add_world_box_bm(bm_pole, avenue_to_world(gs_1 + 0.03, -3.95, 8.20, cfg), (1.70, 0.05, 2.42), yaw_rad=yaw_elb)
    # Dual clamp bars attaching sign cleanly onto arm
    for h_lat in (-4.40, -3.50):
        _add_cylinder_between(
            bm_pole,
            avenue_to_world(gs_1, h_lat, 7.52, cfg),
            avenue_to_world(gs_1, h_lat, 8.65, cfg),
            0.032, 0.032, segs=8
        )
    # Mid-pole circular street sign + slender silver sidewalk post + `通学路` sub-sign (`s=52.0m, lat=-7.93m`, ON brick sidewalk inside `-7.84m` guardrail & right of gantry post!)
    ped_s = 52.00
    ped_lat = -(rhw + cfg.rail_offset_from_curb_m + 0.09)  # `-7.93m`: cleanly behind left guardrail & clear of gantry pole
    ped_yaw = yaw_from_s(ped_s, cfg)
    rot_ped = Matrix.Rotation(ped_yaw, 4, "Z")
    _add_cylinder_between(
        bm_pole,
        avenue_to_world(ped_s, ped_lat, cfg.curb_height_m - 0.02, cfg),
        avenue_to_world(ped_s, ped_lat, 3.22, cfg),
        0.034, 0.030, segs=8
    )
    res_mir = bmesh.ops.create_cone(bm_sign, cap_ends=True, cap_tris=False, segments=14, radius1=0.34, radius2=0.34, depth=0.06)
    q_mir = rot_ped @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    mir_c = avenue_to_world(ped_s, ped_lat, 3.15, cfg)
    for v in res_mir["verts"]:
        v.co = (q_mir @ v.co) + mir_c
    _add_world_box_bm(bm_sign, avenue_to_world(ped_s, ped_lat, 2.38, cfg) + (rot_ped @ Vector((0.0, -0.020, 0.0))), (0.28, 0.05, 0.58), yaw_rad=ped_yaw)

    # Secondary Left Signal Gantry (`s=62.0m`, `s=82.5m`) + Distant Lamp (`s=98.5m`) with 3 lens hoods
    for sg_s, has_arm, arm_tip_lat in ((62.0, True, -3.0), (82.5, True, -4.4), (98.5, False, -5.8)):
        gy = yaw_from_s(sg_s, cfg)
        _add_cylinder_between(
            bm_pole,
            avenue_to_world(sg_s, -8.06, 0.0, cfg),
            avenue_to_world(sg_s, -8.06, 6.45, cfg),
            0.095, 0.072, segs=10
        )
        _add_cylinder_between(
            bm_pole,
            avenue_to_world(sg_s, -8.10, 6.26, cfg),
            avenue_to_world(sg_s, arm_tip_lat, 6.32, cfg),
            0.062, 0.048, segs=8
        )
        if has_arm:
            head_lat = arm_tip_lat - 0.65
            _add_world_box_bm(bm_pole, avenue_to_world(sg_s, head_lat, 6.22, cfg), (1.02, 0.22, 0.34), yaw_rad=gy)
            for l_off in (-0.32, 0.0, +0.32):
                _add_cylinder_between(
                    bm_glass,
                    avenue_to_world(sg_s - 0.06, head_lat + l_off, 6.22, cfg),
                    avenue_to_world(sg_s - 0.24, head_lat + l_off, 6.22, cfg),
                    0.105, 0.115, segs=10
                )
        else:
            _add_world_box_bm(bm_pole, avenue_to_world(sg_s, arm_tip_lat - 0.28, 6.28, cfg), (0.62, 0.24, 0.14), yaw_rad=gy)

    # Right Curb Signal Cantilevers with 3-lens signal hoods (`s=51.5m` prominently across R02/R03, `72.0m`, `92.0m`)
    for rs_s, arm_lat, is_sig in ((51.5, +4.05, True), (72.0, +4.7, True), (92.0, +5.4, False)):
        ry = yaw_from_s(rs_s, cfg)
        _add_cylinder_between(
            bm_pole,
            avenue_to_world(rs_s, +7.96, 0.0, cfg),
            avenue_to_world(rs_s, +7.96, 5.95, cfg),
            0.095, 0.070, segs=10
        )
        _add_cylinder_between(
            bm_pole,
            avenue_to_world(rs_s, +8.00, 5.82, cfg),
            avenue_to_world(rs_s, arm_lat, 5.90, cfg),
            0.062, 0.045, segs=8
        )
        if is_sig:
            head_lat = arm_lat + 0.62
            _add_world_box_bm(bm_pole, avenue_to_world(rs_s, head_lat, 5.78, cfg), (1.04, 0.22, 0.34), yaw_rad=ry)
            for l_off in (-0.32, 0.0, +0.32):
                _add_cylinder_between(
                    bm_glass,
                    avenue_to_world(rs_s - 0.06, head_lat + l_off, 5.78, cfg),
                    avenue_to_world(rs_s - 0.25, head_lat + l_off, 5.78, cfg),
                    0.108, 0.118, segs=10
                )
        else:
            _add_world_box_bm(bm_pole, avenue_to_world(rs_s, arm_lat + 0.25, 5.85, cfg), (0.58, 0.22, 0.14), yaw_rad=ry)

    # Foreground & Midground Right Utility Lamp Poles (`s=34.5m` & `s=45.6m`, `R01/R02` curb overhang)
    for rl_s, rl_z, rl_tip in ((34.5, 6.45, +5.60), (45.6, 7.25, +5.05)):
        _add_cylinder_between(bm_pole, avenue_to_world(rl_s, +8.02, 0.0, cfg), avenue_to_world(rl_s, +8.02, rl_z, cfg), 0.092, 0.070, segs=10)
        _add_cylinder_between(bm_pole, avenue_to_world(rl_s, +8.06, rl_z - 0.07, cfg), avenue_to_world(rl_s, rl_tip, rl_z + 0.15, cfg), 0.055, 0.042, segs=8)
        _add_world_box_bm(bm_pole, avenue_to_world(rl_s, rl_tip + 0.25, rl_z + 0.11, cfg), (0.65, 0.22, 0.14), yaw_rad=yaw_from_s(rl_s, cfg))

    # Overhead Cross-Avenue Catenary Utility Cables (`f_10.0.png` upper canyon wires)
    for ws, wz, wsag in ((36.5, 10.6, 0.42), (43.5, 9.2, 0.36), (51.5, 8.6, 0.34), (60.5, 9.6, 0.38), (69.5, 8.8, 0.35), (80.0, 9.2, 0.36)):
        n_wseg = 6
        for wi in range(n_wseg):
            t0 = wi / n_wseg
            t1 = (wi + 1) / n_wseg
            l0 = -(bhw_l + 0.12) * (1.0 - t0) + (bhw_r + 0.12) * t0
            l1 = -(bhw_l + 0.12) * (1.0 - t1) + (bhw_r + 0.12) * t1
            z0 = wz - wsag * math.sin(math.pi * t0)
            z1 = wz - wsag * math.sin(math.pi * t1)
            _add_cylinder_between(bm_rail, avenue_to_world(ws, l0, z0, cfg), avenue_to_world(ws, l1, z1, cfg), 0.014, 0.014, segs=5)

    # ------------------------------------------------------------------
    # 4. Sidewalk Brick Pavers, Curb Storm Drains & Road Manholes
    # ------------------------------------------------------------------
    z_walk_bot = cfg.curb_height_m - 0.025
    z_walk_top = cfg.curb_height_m + 0.008

    # Fine staggered brick pavers in foreground (`s=19.2..36.5m`), larger pavers mid (`36.5..50.0m`)
    for s0_zone, s1_zone, tile_s, tile_l in ((19.2, 36.5, 0.26, 0.13), (36.6, 50.0, 0.44, 0.22)):
        gap = 0.011
        for side_sign, l_start, l_end in ((-1, -(bhw_l - 0.12), -(rhw + 0.20)), (+1, rhw + 0.20, bhw_r - 0.12)):
            s_curr = s0_zone
            row = 0
            while s_curr < s1_zone:
                s0_t = s_curr + gap * 0.5
                s1_t = s_curr + tile_s - gap * 0.5
                l_off = 0.5 * tile_l if (row % 2 == 1) else 0.0
                l_curr = l_start - (tile_l * 0.5 if l_off > 0 else 0.0)
                while l_curr < l_end:
                    la = max(l_start, l_curr + gap * 0.5)
                    lb = min(l_end, l_curr + tile_l - gap * 0.5)
                    if lb - la > 0.04:
                        _add_curved_prism(bm_paver, cfg, s0_t, s1_t, la, lb, z_walk_bot, z_walk_top, step_m=1.0)
                    l_curr += tile_l
                s_curr += tile_s
                row += 1

    s_exp = 50.5
    while s_exp < 106.0:
        _add_curved_prism(bm_paver, cfg, s_exp, s_exp + 2.12, -(bhw_l - 0.1), -(rhw + 0.20), z_walk_bot, z_walk_top, step_m=2.5)
        _add_curved_prism(bm_paver, cfg, s_exp, s_exp + 2.12, rhw + 0.20, bhw_r - 0.1, z_walk_bot, z_walk_top, step_m=2.5)
        s_exp += 2.2

    # Curb Steel Storm Drain Grates visible in bottom-right & left foreground (`s=33.2, 35.0` hit bottom-right `f_6.3`!)
    for ds in (23.0, 27.5, 33.2, 35.0, 39.2, 47.0):
        for lat_d in (-(rhw - 0.24), +(rhw - 0.24)):
            _add_curved_prism(bm_frame, cfg, ds - 0.54, ds + 0.54, lat_d - 0.22, lat_d + 0.22, -0.025, 0.011, step_m=1.0)
            for gi in range(10):
                gs = ds - 0.45 + gi * 0.095
                _add_curved_prism(bm_pole, cfg, gs, gs + 0.035, lat_d - 0.18, lat_d + 0.18, -0.01, 0.016, step_m=1.0)

    # Subtle foreground curb weed tufts anchored cleanly along paver-curb joint (`f_6.3` bottom-right!)
    for ws, wlat in ((32.6, rhw + 0.16), (33.8, rhw + 0.17), (35.4, rhw + 0.16), (25.4, -(rhw + 0.16)), (28.2, -(rhw + 0.17))):
        for bi in range(4):
            ang_w = -0.35 + bi * 0.24
            wb = avenue_to_world(ws + bi * 0.09, wlat, cfg.curb_height_m - 0.01, cfg)
            wt = avenue_to_world(ws + bi * 0.09 + 0.05 * math.sin(ang_w), wlat + (-0.03 if wlat > 0 else 0.03), cfg.curb_height_m + 0.12 + 0.03 * (bi % 2), cfg)
            _add_cylinder_between(bm_rail, wb, wt, 0.012, 0.004, segs=5)

    # Roadway Manhole Covers
    for ms, mlat in ((35.5, -1.6), (51.0, +4.2), (76.0, -2.4)):
        mp = avenue_to_world(ms, mlat, -0.005, cfg)
        res = bmesh.ops.create_cone(bm_pole, cap_ends=True, cap_tris=False, segments=16, radius1=0.39, radius2=0.39, depth=0.028)
        for v in res["verts"]:
            v.co += mp

    # ------------------------------------------------------------------
    # 5. Overpass Handrail Parapets + Skyline Hero Tower Vertical Fins
    # ------------------------------------------------------------------
    os_m = cfg.overpass_s_m
    oz_top = cfg.overpass_clear_z_m + cfg.overpass_deck_h_m
    for s_rail in (os_m - 1.38, os_m + 1.38):
        for r_off in (0.48, 0.94):
            _add_curved_prism(
                bm_rail, cfg, s_rail - 0.035, s_rail + 0.035,
                -(bhw_l + 2.4), (bhw_r + 2.4),
                oz_top + r_off - 0.025, oz_top + r_off + 0.025, step_m=4.0
            )
        lat_p = -(bhw_l + 2.0)
        while lat_p <= (bhw_r + 2.0):
            _add_curved_prism(
                bm_rail, cfg, s_rail - 0.045, s_rail + 0.045,
                lat_p - 0.04, lat_p + 0.04,
                oz_top - 0.10, oz_top + 0.98, step_m=1.0
            )
            lat_p += 2.8

    _add_curved_prism(bm_frame, cfg, os_m - 1.60, os_m + 1.60, -(bhw_l - 0.05), (bhw_r - 0.05), oz_top - 0.14, oz_top + 0.06, step_m=4.5)
    _add_curved_prism(bm_frame, cfg, os_m - 1.60, os_m + 1.60, -(bhw_l - 0.05), (bhw_r - 0.05), cfg.overpass_clear_z_m - 0.06, cfg.overpass_clear_z_m + 0.14, step_m=4.5)

    # Vertical structural facade fins on `L01_Skyline_01_hero_gap_tower` (`s=188m, lat=-17.5m`)
    t_s, t_lat, t_sx, t_sy, t_h, _, _ = cfg.skyline_towers[0]
    t_yaw = yaw_from_s(t_s, cfg) - 0.12
    for fi in range(7):
        x_off = -t_sx * 0.42 + fi * (t_sx * 0.84 / 6.0)
        p_fin = avenue_to_world(t_s, t_lat, (t_h - 0.4) * 0.5, cfg) + (Matrix.Rotation(t_yaw, 4, "Z") @ Vector((x_off, -t_sy * 0.5 - 0.10, 0.0)))
        _add_world_box_bm(bm_frame, p_fin, (0.38, 0.34, t_h - 0.5), yaw_rad=t_yaw)

    # ------------------------------------------------------------------
    # 6. Midground Parked Sidewalk Bicycles & Cylindrical Guardrail Collar Boots
    # ------------------------------------------------------------------
    for bs, blat in ((50.2, +8.45), (53.2, +8.55), (58.0, +8.50)):
        by = yaw_from_s(bs, cfg) + 0.25
        z0_b = cfg.curb_height_m
        rot_b = Matrix.Rotation(by, 4, "Z")
        base_b = avenue_to_world(bs, blat, z0_b, cfg)
        for dx in (-0.42, +0.42):
            wc = base_b + (rot_b @ Vector((0.0, dx, 0.32)))
            res = bmesh.ops.create_cone(bm_pole, cap_ends=True, cap_tris=False, segments=12, radius1=0.33, radius2=0.33, depth=0.05)
            q_w = Matrix.Rotation(math.pi * 0.5, 4, "Y")
            for v in res["verts"]:
                v.co = (rot_b @ (q_w @ v.co)) + wc
        p_rw = base_b + (rot_b @ Vector((0.0, -0.42, 0.32)))
        p_fw = base_b + (rot_b @ Vector((0.0, +0.42, 0.32)))
        p_seat = base_b + (rot_b @ Vector((0.0, -0.18, 0.82)))
        p_stem = base_b + (rot_b @ Vector((0.0, +0.26, 0.88)))
        _add_cylinder_between(bm_pole, p_rw, p_seat, 0.022, 0.022, segs=6)
        _add_cylinder_between(bm_pole, p_seat, p_stem, 0.022, 0.022, segs=6)
        _add_cylinder_between(bm_pole, p_fw, p_stem, 0.024, 0.024, segs=6)

    # Japanese Drink Vending Machines, Sidewalk A-Frame Shop Stands, AC Compressors & Crates
    z_walk = cfg.curb_height_m
    # 3 Vending Machines embedded against building lines (`R03`, `R04`, `L01`)
    for vs, vlat_off, side_s in ((54.8, 0.15, +1), (66.5, 0.90, +1), (43.5, 0.00, -1)):
        vyaw = yaw_from_s(vs, cfg)
        wline = (bhw_r if side_s > 0 else bhw_l) + vlat_off
        vc_lat = side_s * (wline - 0.32)
        _add_world_box_bm(bm_frame, avenue_to_world(vs, vc_lat, z_walk + 0.90, cfg), (0.68, 0.98, 1.84), yaw_rad=vyaw)
        # Lit front drink display panel facing street
        face_lat = side_s * (wline - 0.675)
        _add_world_box_bm(bm_glass, avenue_to_world(vs, face_lat, z_walk + 1.18, cfg), (0.05, 0.84, 0.96), yaw_rad=vyaw)
        _add_world_box_bm(bm_rail, avenue_to_world(vs, face_lat, z_walk + 0.42, cfg), (0.06, 0.76, 0.26), yaw_rad=vyaw)

    # 4 Sidewalk A-Frame Shop Menu Boards (`2F` / `OPEN`)
    for as_m, alat_off, side_s in ((48.4, 0.15, +1), (61.2, 2.40, +1), (34.2, 0.0, -1), (49.5, 0.90, -1)):
        ayaw = yaw_from_s(as_m, cfg) + (0.18 * side_s)
        wline = (bhw_r if side_s > 0 else bhw_l) + alat_off
        ac_lat = side_s * (wline - 0.78)
        _add_world_box_bm(bm_sign, avenue_to_world(as_m, ac_lat, z_walk + 0.44, cfg), (0.34, 0.46, 0.92), yaw_rad=ayaw)
        _add_world_box_bm(bm_rail, avenue_to_world(as_m, ac_lat, z_walk + 0.45, cfg), (0.38, 0.50, 0.05), yaw_rad=ayaw)

    # 6 Wall-Mounted AC Outdoor Condenser Units (`R02/R03` & `L01/L02` clear of lintels/canopies)
    for ac_s, ac_off, ac_z, side_s in (
        (43.2, 1.05, 4.95, +1), (49.0, 0.15, 2.75, +1), (56.5, 0.15, 2.75, +1),
        (35.2, 0.00, 2.85, -1), (51.0, 0.90, 2.85, -1), (63.0, 0.05, 2.85, -1),
    ):
        wline = (bhw_r if side_s > 0 else bhw_l) + ac_off
        ac_c = avenue_to_world(ac_s, side_s * (wline - 0.16), ac_z, cfg)
        _add_world_box_bm(bm_frame, ac_c, (0.36, 0.82, 0.56), yaw_rad=yaw_from_s(ac_s, cfg))
        _add_world_box_bm(bm_pole, avenue_to_world(ac_s, side_s * (wline - 0.35), ac_z, cfg), (0.04, 0.44, 0.44), yaw_rad=yaw_from_s(ac_s, cfg))

    # Sleek round cylindrical guardrail base sleeves + domed post caps (`f_6.3` foreground curb posts!)
    s_col = 2.13
    while s_col < 46.5:
        if s_col >= 18.0:
            for side_sign in (-1, +1):
                g_lat = side_sign * (rhw + cfg.rail_offset_from_curb_m)
                p_bot = avenue_to_world(s_col, g_lat, cfg.curb_height_m - 0.01, cfg)
                p_top = avenue_to_world(s_col, g_lat, cfg.curb_height_m + 0.075, cfg)
                _add_cylinder_between(bm_rail, p_bot, p_top, 0.052, 0.044, segs=10)
                c_bot = avenue_to_world(s_col, g_lat, cfg.curb_height_m + cfg.rail_height_m - 0.01, cfg)
                c_top = avenue_to_world(s_col, g_lat, cfg.curb_height_m + cfg.rail_height_m + 0.035, cfg)
                _add_cylinder_between(bm_rail, c_bot, c_top, 0.036, 0.022, segs=10)
        s_col += cfg.rail_post_spacing_m

    objs = [
        _finalize_bm_obj(col, bm_glass, "L02_Facade_WindowGlass", mat_glass, "window_glass"),
        _finalize_bm_obj(col, bm_frame, "L02_Facade_ConcreteTrim", mat_frame, "concrete_trim"),
        _finalize_bm_obj(col, bm_rail, "L02_Metal_Rails_Curtain", mat_rail, "metal_rails"),
        _finalize_bm_obj(col, bm_sign, "L02_Blade_Signboards", mat_sign, "signboards"),
        _finalize_bm_obj(col, bm_pole, "L02_Cantilever_StreetPoles", mat_pole_silver, "street_poles"),
        _finalize_bm_obj(col, bm_paver, "L02_Sidewalk_Pavers", mat_paver, "pavers"),
    ]
    total_tris = sum(len(o.data.polygons) for o in objs)
    return {"collection": col.name, "object_count": len(objs), "poly_count": total_tris}
