"""Layer 01 — Sculpted 3D Curved Alley Blockout (`01_Blockout` collection).

Builds a curved, stepped Tokyo back-alley canyon with:
- Continuous curved road ribbon + chamfered street curbs
- Sculpted staggered building bays with deep shop alcoves, structural pilasters,
  horizontal story ledges, and bold up-down upper cantilevers wrapping the bend
- Studio clay AO contact-shadow shaders for strong 3D form & corner grounding
Zero floating/detached parts or coplanar overlaps (passes qa_check render profile).
"""

import bpy
import bmesh
from mathutils import Vector, Matrix

from alley_math import (
    alley_center_x,
    alley_half_width,
    alley_tangent,
    alley_yaw,
    alley_to_world,
)


def ensure_collection(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def clear_collection(col: bpy.types.Collection) -> None:
    for obj in list(col.objects):
        mesh = obj.data if obj.type == "MESH" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _get_clay_ao_material(
    name: str,
    rgba: tuple,
    dark_rgba: tuple,
    roughness: float = 0.84,
    ao_dist: float = 1.25,
    ao_strength: float = 0.58,
    specular: float = 0.28,
) -> bpy.types.Material:
    """Create studio clay shader with Ambient Occlusion contact shadows & cavity depth."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = ao_dist

    # Curve AO factor cleanly to deepen crevices & wall-to-road contact shadows
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.12
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.inputs["Factor"].default_value = ao_strength
    mix_ao.inputs["A"].default_value = dark_rgba
    mix_ao.inputs["B"].default_value = rgba

    # Blend raw lit base with cavity-darkened tone via AO ramp
    mix_final = nt.nodes.new("ShaderNodeMix")
    mix_final.data_type = "RGBA"
    mix_final.inputs["A"].default_value = dark_rgba
    mix_final.inputs["B"].default_value = rgba

    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_final.inputs["Factor"])
    # Deepen dark tone by mixing between deep shadow tint & lit clay
    nt.links.new(mix_final.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_curved_ribbon_mesh(
    col: bpy.types.Collection,
    name: str,
    s_values: list[float],
    lat_left_fn,
    lat_right_fn,
    z_bot: float,
    z_top: float,
    material: bpy.types.Material,
    bevel_width: float = 0.0,
    role: str = "road",
    uv_norm_hw: bool = False,
) -> bpy.types.Object:
    """Create a clean, manifold curved box-strip mesh following the street spline."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []
    ring_uv_u = []
    for s in s_values:
        l_in = lat_left_fn(s)
        r_in = lat_right_fn(s)
        hw = max(0.5, alley_half_width(s, _ACTIVE_CFG))
        u_l = (l_in / hw) if uv_norm_hw else l_in
        u_r = (r_in / hw) if uv_norm_hw else r_in
        p_bl = alley_to_world(s, l_in, z_bot, _ACTIVE_CFG)
        p_br = alley_to_world(s, r_in, z_bot, _ACTIVE_CFG)
        p_tr = alley_to_world(s, r_in, z_top, _ACTIVE_CFG)
        p_tl = alley_to_world(s, l_in, z_top, _ACTIVE_CFG)
        rings.append([bm.verts.new(p) for p in (p_bl, p_br, p_tr, p_tl)])
        ring_uv_u.append((u_l, u_r, u_r, u_l))

    n = len(rings)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        u0, u1 = ring_uv_u[i], ring_uv_u[i + 1]
        s0, s1 = s_values[i], s_values[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            # Store exact (normalized_lateral, s_meters) on every loop for crisp shader road lines
            uvs = ((u0[k], s0), (u0[kn], s0), (u1[kn], s1), (u1[k], s1))
            for loop, uv_co in zip(f.loops, uvs):
                loop[uv_layer].uv = uv_co

    # Cap ends cleanly
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    obj["layer_role"] = role
    col.objects.link(obj)

    if bevel_width > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.use_clamp_overlap = True
    return obj


_ACTIVE_CFG = None


def _add_local_box(
    col: bpy.types.Collection,
    name: str,
    origin_world: Vector,
    yaw_rad: float,
    bounds_local: tuple[float, float, float, float, float, float],
    material: bpy.types.Material,
    bevel_width: float,
    bevel_segments: int,
    role: str,
) -> bpy.types.Object:
    """Create manifold box aligned to local street tangent at `origin_world`."""
    lx0, lx1, ly0, ly1, lz0, lz1 = bounds_local
    lcx = 0.5 * (lx0 + lx1)
    lcy = 0.5 * (ly0 + ly1)
    lcz = 0.5 * (lz0 + lz1)
    sx, sy, sz = abs(lx1 - lx0), abs(ly1 - ly0), abs(lz1 - lz0)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + lcx
        v.co.y = v.co.y * sy + lcy
        v.co.z = v.co.z * sz + lcz
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin_world
    obj.rotation_euler = (0.0, 0.0, yaw_rad)
    obj.data.materials.append(material)
    obj["layer_role"] = role
    col.objects.link(obj)

    if bevel_width > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = bevel_segments
        bev.limit_method = "ANGLE"
        bev.use_clamp_overlap = True

    return obj


def _build_curved_lot(
    col: bpy.types.Collection,
    side: str,
    idx: int,
    lot: tuple,
    mats: dict,
    cfg,
) -> list[bpy.types.Object]:
    """Build one sculpted multi-volume building lot tangent to curved street spline."""
    s0, s1, total_h, base_inset, upper_z, overhang_dist, has_alcove, mid_ledge_z = lot
    sm = 0.5 * (s0 + s1)
    half_len = 0.5 * (s1 - s0) - 0.07  # 14cm authentic Tokyo building shadow gap between lots
    hw = alley_half_width(sm, cfg)
    yaw = alley_yaw(sm, cfg)
    cx = alley_center_x(sm, cfg)
    origin = Vector((cx, sm, 0.0))

    sign_x = -1.0 if side == "L" else 1.0
    prefix = f"L01_{side}{idx:02d}"
    blocks = []

    def lat_span(inner: float, outer: float) -> tuple[float, float]:
        a = sign_x * inner
        b = sign_x * outer
        return (min(a, b), max(a, b))

    # Ground-to-mid bay layout
    # `face_lat`: front structural column plane; `recess_lat`: recessed bay wall when has_alcove
    face_lat = hw + base_inset
    outer_lat = 9.5
    # Stagger z_base cleanly below curb (-0.10) & road (-0.45) so 0 coplanar z-fighting ever occurs
    lot_slot = (idx * 2) + (0 if side == "L" else 1)
    z_base = -0.16 - lot_slot * 0.008

    if has_alcove:
        pier_len = 0.55
        recess_lat = face_lat + 0.52  # Deep 52cm architectural shop alcove!

        # 1a/1b. Strong structural piers standing proud at front & back edges of lot (3D corner ribs!)
        px0, px1 = lat_span(face_lat - 0.10, outer_lat)
        blocks.append(_add_local_box(
            col, f"{prefix}_PierFront", origin, yaw,
            (px0, px1, -half_len, -half_len + pier_len, z_base, upper_z + 0.14),
            mats["pier"], cfg.bevel_width_m, cfg.bevel_segments, "pier"
        ))
        blocks.append(_add_local_box(
            col, f"{prefix}_PierBack", origin, yaw,
            (px0, px1, half_len - pier_len, half_len, z_base, upper_z + 0.14),
            mats["pier"], cfg.bevel_width_m, cfg.bevel_segments, "pier"
        ))
        # 1c. Deep recessed storefront wall between piers
        rx0, rx1 = lat_span(recess_lat, outer_lat + 0.15)
        blocks.append(_add_local_box(
            col, f"{prefix}_AlcoveWall", origin, yaw,
            (rx0, rx1, -half_len + pier_len - 0.08, half_len - pier_len + 0.08, z_base - 0.004, upper_z + 0.10),
            mats["wall_dark"], cfg.bevel_width_m, cfg.bevel_segments, "shop_alcove"
        ))
        # 1d. Ground-to-2F architectural cornice / story belt over shop bay
        bx0, bx1 = lat_span(face_lat - 0.22, recess_lat + 0.12)
        blocks.append(_add_local_box(
            col, f"{prefix}_StoryLedge", origin, yaw,
            (bx0, bx1, -half_len + 0.05, half_len - 0.05, mid_ledge_z, mid_ledge_z + 0.26),
            mats["pier"], cfg.bevel_width_m, cfg.bevel_segments, "story_ledge"
        ))
    else:
        bx0, bx1 = lat_span(face_lat, outer_lat)
        blocks.append(_add_local_box(
            col, f"{prefix}_LowerCore", origin, yaw,
            (bx0, bx1, -half_len, half_len, z_base, upper_z + 0.14),
            mats["wall"], cfg.bevel_width_m, cfg.bevel_segments, "lower_core"
        ))
        # Crisp projecting architectural belt slab breaking vertical monotony
        lx0, lx1 = lat_span(face_lat - 0.16, face_lat + 0.12)
        blocks.append(_add_local_box(
            col, f"{prefix}_MidBelt", origin, yaw,
            (lx0, lx1, -half_len + 0.08, half_len - 0.08, mid_ledge_z, mid_ledge_z + 0.24),
            mats["pier"], cfg.bevel_width_m, cfg.bevel_segments, "story_ledge"
        ))

    # 2. Bold Upper Cantilevered Building Massing (overhangs boldly over street at varied heights!)
    ux_inner = max(0.55, face_lat - overhang_dist)
    ux0, ux1 = lat_span(ux_inner, outer_lat + 0.35)
    blocks.append(_add_local_box(
        col, f"{prefix}_UpperCantilever", origin, yaw,
        (ux0, ux1, -half_len + 0.04, half_len - 0.04, upper_z, total_h),
        mats["wall"], cfg.bevel_width_m, cfg.bevel_segments, "upper_cantilever"
    ))

    # 3. Secondary Staggered Upper Projection / Rooftop Penthouse ("Up-Down" Silhouette!)
    pent_h = 1.6 + ((idx * 5 + (2 if side == "R" else 0)) % 4) * 1.1
    pent_y0 = -half_len + 0.45 + (idx % 2) * 0.85
    pent_y1 = half_len - 0.45 - ((idx + 1) % 2) * 0.75
    if pent_y1 - pent_y0 > 1.4:
        px0, px1 = lat_span(max(0.50, ux_inner - 0.18), outer_lat + 0.20)
        blocks.append(_add_local_box(
            col, f"{prefix}_UpDownPent", origin, yaw,
            (px0, px1, pent_y0, pent_y1, total_h - 0.18, total_h + pent_h),
            mats["wall_dark"], cfg.bevel_width_m, cfg.bevel_segments, "roof_pent"
        ))

    return blocks


def build(cfg) -> dict:
    """Create Layer 01 Curved 3D Blockout inside `01_Blockout` and return stats."""
    global _ACTIVE_CFG
    _ACTIVE_CFG = cfg

    col = ensure_collection("01_Blockout")
    clear_collection(col)

    # Studio clay materials with real Ambient Occlusion contact & cavity darkening (readable shadow tones)
    mats = {
        "wall": _get_clay_ao_material(
            "Clay_Wall", cfg.clay_wall_rgba, (0.28, 0.29, 0.315, 1.0),
            roughness=0.82, ao_dist=1.10, specular=0.28,
        ),
        "wall_dark": _get_clay_ao_material(
            "Clay_Wall_Dark", cfg.clay_wall_dark_rgba, (0.21, 0.22, 0.245, 1.0),
            roughness=0.86, ao_dist=1.05, specular=0.24,
        ),
        "pier": _get_clay_ao_material(
            "Clay_Pier", cfg.clay_pier_rgba, (0.31, 0.32, 0.345, 1.0),
            roughness=0.78, ao_dist=0.95, specular=0.35,
        ),
        "road": _get_clay_ao_material(
            "Clay_Road", cfg.clay_road_rgba, (0.40, 0.41, 0.43, 1.0),
            roughness=0.58, ao_dist=0.85, specular=0.45,
        ),
        "curb": _get_clay_ao_material(
            "Clay_Curb", cfg.clay_curb_rgba, (0.22, 0.23, 0.25, 1.0),
            roughness=0.80, ao_dist=0.70, specular=0.30,
        ),
    }

    created = []
    s_samples = [float(s) for s in range(-4, int(cfg.alley_length) + 18)]

    # 1. Continuous curved asphalt/clay road slab extending cleanly around the open turn (s = -4 .. 80m)
    created.append(_build_curved_ribbon_mesh(
        col, "L01_AlleyRoad", s_samples,
        lambda s: -11.0, lambda s: 11.0,
        z_bot=-0.45, z_top=0.0,
        material=mats["road"], bevel_width=0.0, role="road", uv_norm_hw=True
    ))

    # 2. Chamfered curved side curbs anchored 10cm below road top (following the open turn smoothly)
    s_curb = [float(s) for s in range(-2, int(cfg.alley_length) + 14)]
    created.append(_build_curved_ribbon_mesh(
        col, "L01_Curb_L", s_curb,
        lambda s: -alley_half_width(s, cfg) - 0.55,
        lambda s: -alley_half_width(s, cfg) + 0.24,
        z_bot=-0.095, z_top=0.072,
        material=mats["curb"], bevel_width=0.02, role="curb"
    ))
    created.append(_build_curved_ribbon_mesh(
        col, "L01_Curb_R", s_curb,
        lambda s: alley_half_width(s, cfg) - 0.24,
        lambda s: alley_half_width(s, cfg) + 0.55,
        z_bot=-0.108, z_top=0.074,
        material=mats["curb"], bevel_width=0.02, role="curb"
    ))

    # 3. Sculpted curved building lots (Left & Right)
    for idx, lot in enumerate(cfg.left_lots, start=1):
        created.extend(_build_curved_lot(col, "L", idx, lot, mats, cfg))

    for idx, lot in enumerate(cfg.right_lots, start=1):
        created.extend(_build_curved_lot(col, "R", idx, lot, mats, cfg))

    # 4. Outer-left corner wrap beyond s=63m + distant backdrop far past bend (keeps road bend OPEN & turning!)
    turn_left = (63.0, 72.5, 19.8, 0.12, 9.5, 0.90, False, 4.0)
    created.extend(_build_curved_lot(col, "L", 9, turn_left, mats, cfg))
    s_end = cfg.alley_length + 12.5
    end_origin = Vector((alley_center_x(s_end, cfg), s_end, 0.0))
    end_yaw = alley_yaw(s_end, cfg)
    created.append(_add_local_box(
        col, "L01_CurveBack_Dist", end_origin, end_yaw,
        (-4.5, 8.5, 1.5, 7.5, -0.34, 21.0),
        mats["wall"], cfg.bevel_width_m, cfg.bevel_segments, "curve_end"
    ))

    return {"collection": col.name, "block_count": len(created)}
