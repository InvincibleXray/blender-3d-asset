"""Stage 1 — Detailed Clay Model (`01_Model`) for brick-rain-alley.

100% procedural Blender 5.3 geometry (zero downloaded meshes or textures):
- Real 3D beveled ground pavers + recessed drain grate + scattered fallen leaves
- Left/Right brick walls with procedural 3D brick bump/AO relief, upper recessed
  double-hung windows, side doorway + transom, standoff drainpipes & wall brackets,
  electrical utility cabinet + conduit, curved gooseneck streetlamp + glass bulb
- Rear 3-story cross-alley apartment building with 3x3 deeply recessed framed
  windows, overhanging sills, lintels, horizontal masonry cornice, and coping
- Foreground & midground props: smooth glass wine bottle, fluted galvanized
  metal trash cans + domed handle lids, organic crinkled garbage bags with tied
  knots, leaning wooden pallet (slats + runners), open-flap cardboard boxes,
  wall-mounted AC condenser on L-brackets, multi-story steel fire-escape balconies,
  railings, zig-zag stairs & drop ladder, plus 4 sagged catenary overhead wires.
"""

import math
import random
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from config import CFG


def ensure_collection(name: str, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def clear_collection(name: str):
    col = bpy.data.collections.get(name)
    if col is None:
        return
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def hex_to_linear(hex_str: str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def _lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (_lin(r), _lin(g), _lin(b), 1.0)


def _make_clay_mat(
    name: str,
    hex_color: str,
    roughness: float = 0.72,
    ao_dist: float = 0.45,
    ao_darken: float = 0.52,
    brick_relief: bool = False,
    tile_grout: bool = False,
):
    """Photoreal matte clay material with Ambient Occlusion + optional brick/tile bump."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness

    rgba = hex_to_linear(hex_color)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist
    ao.inputs["Color"].default_value = rgba

    dark_rgba = (rgba[0] * ao_darken, rgba[1] * ao_darken, rgba[2] * ao_darken, 1.0)
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.inputs["A"].default_value = dark_rgba
    mix_ao.inputs["B"].default_value = rgba
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])

    if brick_relief:
        # Physical running-bond brick scale (`~0.25m x 0.08m`, crisp mortar groove relief without cast shadows!)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.5
        brick.offset_frequency = 2
        brick.squash = 1.0
        brick.inputs["Scale"].default_value = 1.85
        brick.inputs["Mortar Size"].default_value = 0.048
        brick.inputs["Mortar Smooth"].default_value = 0.04
        brick.inputs["Bias"].default_value = 0.0
        brick.inputs["Brick Width"].default_value = 0.50
        brick.inputs["Row Height"].default_value = 0.165
        brick.inputs["Color1"].default_value = (0.96, 0.96, 0.96, 1.0)
        brick.inputs["Color2"].default_value = (0.72, 0.72, 0.72, 1.0)
        brick.inputs["Mortar"].default_value = (0.12, 0.12, 0.12, 1.0)

        # Planar side/front UV mapping from Object coordinates
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        add_xy = nt.nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["X"], add_xy.inputs[0])
        nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
        nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
        nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 0.56
        nt.links.new(mix_ao.outputs["Result"], mul.inputs["A"])
        nt.links.new(brick.outputs["Color"], mul.inputs["B"])
        nt.links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 1.0
        bump.inputs["Distance"].default_value = 0.058
        nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif tile_grout:
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_box_mat(bm, center: Vector, size: Vector, mat_idx: int = 0, rot: Euler = None, bevel_w: float = 0.0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    mat_rot = rot.to_matrix().to_4x4() if rot is not None else Matrix.Identity(4)
    for v in verts:
        p = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z))
        v.co = (mat_rot @ p) + center
    vset = set(verts)
    edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
    if bevel_w > 0.0 and edges:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=1, affect="EDGES", clamp_overlap=True)


def _add_cylinder_pts(bm, p0: Vector, p1: Vector, r0: float, r1: float = None, segs: int = 16, mat_idx: int = 0, cap_ends: bool = True):
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    mid = (p0 + p1) * 0.5
    quat = vec.normalized().to_track_quat("Z", "Y")
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
    )
    verts = res["verts"]
    rmat = quat.to_matrix()
    for v in verts:
        v.co = (rmat @ v.co) + mid
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _finalize_bmesh(name: str, bm, mats: list, col, smooth: bool = False, smooth_angle_deg: float = 34.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    for m in mats:
        obj.data.materials.append(m)
    if smooth:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.split_angle = math.radians(smooth_angle_deg)
        mod.use_edge_angle = True
    col.objects.link(obj)
    return obj


def _build_floor_pavers_and_grate(col, m_floor, m_grout, m_dark):
    half_w = CFG.alley_width * 0.5
    bm = bmesh.new()

    # Sub-base mortar bed (`stops cleanly at alley_end_y - 0.005 so cross-street curb apron joins without overlap`)
    bed_end = CFG.alley_end_y - 0.005
    _add_box_mat(
        bm,
        Vector((0.0, (CFG.alley_start_y + bed_end) * 0.5, -0.076)),
        Vector((CFG.alley_width + 0.5, bed_end - CFG.alley_start_y, 0.130)),
        mat_idx=1,
    )

    # 8 cols x 38 rows wide concrete pavers (`alley_width=3.85m`, ~5.5 tiles across foreground path!)
    rng = random.Random(17)
    tile_w = 0.455
    tile_l = 0.485
    gap = 0.024
    gx, gy = CFG.grate_pos
    start_x = -half_w + tile_w * 0.5 + 0.018
    for ix in range(8):
        cx = start_x + ix * (tile_w + gap)
        if cx - tile_w * 0.5 > half_w + 0.02:
            continue
        for iy in range(38):
            cy = -1.8 + iy * (tile_l + gap)
            if cy > CFG.alley_end_y - 0.10:
                continue
            # Generous clear cutout around drain grate (`tile_w=0.455 -> half 0.228 + grate half 0.35 = 0.58`)
            if abs(cx - gx) < 0.62 and abs(cy - gy) < 0.50:
                continue
            z_jitter = rng.uniform(-0.0018, 0.0018)
            _add_box_mat(
                bm,
                Vector((cx, cy, -0.004 + z_jitter * 0.5)),
                Vector((tile_w, tile_l, 0.018 + z_jitter)),
                mat_idx=0,
                bevel_w=0.0,
            )

    # Dark Recessed Storm Drain Grate (`strictly staggered Z -> ZERO coplanar pairs`)
    _add_box_mat(bm, Vector((gx, gy, -0.032)), Vector((0.68, 0.46, 0.022)), mat_idx=2)
    _add_box_mat(bm, Vector((gx, gy + 0.19, -0.006)), Vector((0.66, 0.038, 0.022)), mat_idx=2)
    _add_box_mat(bm, Vector((gx, gy - 0.19, -0.009)), Vector((0.66, 0.038, 0.022)), mat_idx=2)
    _add_box_mat(bm, Vector((gx - 0.31, gy, -0.012)), Vector((0.038, 0.33, 0.020)), mat_idx=2)
    _add_box_mat(bm, Vector((gx + 0.31, gy, -0.015)), Vector((0.038, 0.33, 0.020)), mat_idx=2)
    for bi in range(7):
        bx = gx - 0.225 + bi * 0.075
        _add_box_mat(bm, Vector((bx, gy, -0.005 - bi * 0.0005)), Vector((0.024, 0.31, 0.018)), mat_idx=2)

    # Organic irregular 3D rubble/leaf chips (`strictly anchored inside valid non-cutout pavers -> ZERO floating!`)
    leaf_rng = random.Random(91)
    valid_tiles = []
    for ix in range(8):
        cx = start_x + ix * (tile_w + gap)
        if cx - tile_w * 0.5 > half_w + 0.02:
            continue
        for iy in range(4, 30):
            cy = -1.8 + iy * (tile_l + gap)
            if cy > CFG.alley_end_y - 0.8:
                continue
            if abs(cx - gx) < 0.62 and abs(cy - gy) < 0.50:
                continue
            valid_tiles.append((cx, cy))
    leaf_rng.shuffle(valid_tiles)
    for tx, ty in valid_tiles[:26]:
        lx = tx + leaf_rng.uniform(-0.12, 0.12)
        ly = ty + leaf_rng.uniform(-0.14, 0.14)
        res_c = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        sx = leaf_rng.uniform(0.016, 0.036)
        sy = leaf_rng.uniform(0.020, 0.052)
        sz = leaf_rng.uniform(0.005, 0.010)
        rot_m = Euler((math.radians(8.0), math.radians(-6.0), leaf_rng.uniform(0.0, math.tau))).to_matrix()
        vset_c = set(res_c["verts"])
        for v in res_c["verts"]:
            jx = 1.0 + leaf_rng.uniform(-0.28, 0.28)
            jy = 1.0 + leaf_rng.uniform(-0.28, 0.28)
            pt = Vector((v.co.x * sx * jx, v.co.y * sy * jy, v.co.z * sz))
            v.co = Vector((lx, ly, 0.0012)) + (rot_m @ pt)
        for f in bm.faces:
            if all(v in vset_c for v in f.verts):
                f.material_index = 2

    _finalize_bmesh("M01_FloorPavers", bm, [m_floor, m_grout, m_dark], col)


def _add_window_assembly(bm, center: Vector, face_dir: Vector, w: float, h: float, recess_depth: float, m_wall_i: int, m_trim_i: int, m_glass_i: int, slim_frame: bool = False):
    """Build real 3D framed double-hung sash window proud of solid brick plane (`crisp glass vs frame contrast`)."""
    q = face_dir.normalized().to_track_quat("Y", "Z")
    rmat = q.to_matrix().to_4x4()

    def _p(dx, dy, dz):
        return center + (rmat @ Vector((dx, dy, dz)))

    rot_e = q.to_euler()
    t = 0.056 if slim_frame else 0.088
    inset = t * 1.65
    # 1. Darker smooth recessed glass pane (`contrasts crisply against white outer frame!`)
    _add_box_mat(bm, _p(0.0, 0.020, 0.0), Vector((w - inset * 0.85, 0.018, h - 0.10)), mat_idx=m_glass_i, rot=rot_e)
    # 2. Outer perimeter trim jambs (+0.056m -> clean recessed reveal shadow around glass)
    _add_box_mat(bm, _p(-w * 0.5 + t * 0.5, 0.056, 0.0), Vector((t, 0.095, h + 0.04)), mat_idx=m_trim_i, rot=rot_e)
    _add_box_mat(bm, _p(w * 0.5 - t * 0.5, 0.056, 0.0), Vector((t, 0.095, h + 0.04)), mat_idx=m_trim_i, rot=rot_e)
    # 3. Bottom stone sill + top lintel (`clean non-bevel crisp edges`)
    _add_box_mat(bm, _p(0.0, 0.072, -h * 0.5 - 0.052), Vector((w + 0.18, 0.165, 0.105)), mat_idx=m_trim_i, rot=rot_e)
    _add_box_mat(bm, _p(0.0, 0.066, h * 0.5 + 0.060), Vector((w + 0.14, 0.135, 0.125)), mat_idx=m_trim_i, rot=rot_e)
    # 4. Crisp slender muntin grid (1 vertical center + horizontal meeting rail -> 2x2 panes matching REF)
    mw = 0.024 if slim_frame else 0.036
    sh = 0.032 if slim_frame else 0.048
    _add_box_mat(bm, _p(0.0, 0.040, 0.0), Vector((mw, 0.026, h - 0.08)), mat_idx=m_trim_i, rot=rot_e)
    _add_box_mat(bm, _p(0.0, 0.048, 0.02), Vector((w - t * 1.4, 0.032, sh)), mat_idx=m_trim_i, rot=rot_e)


def _add_3d_brick_wall(
    bm,
    origin: Vector,
    u_axis: Vector,
    v_axis: Vector,
    u_min: float,
    u_max: float,
    z_min: float,
    z_max: float,
    cutouts: list,
    mat_a: int,
    mat_b: int,
    seed: int = 1,
    brick_l: float = 0.28,
    brick_h: float = 0.095,
    gap: float = 0.012,
    protrude_base: float = 0.009,
    bevel_inset: float = 0.0055,
):
    """Add beveled/tapered physical 3D closed-manifold bricks with realistic shallow relief & subtle masonry irregularity."""
    rng = random.Random(seed)
    step_u = brick_l + gap
    step_z = brick_h + gap
    row = 0
    z = z_min + brick_h * 0.5
    z_axis = Vector((0.0, 0.0, 1.0))

    while z < z_max:
        offset = (step_u * 0.5) if (row % 2 == 1) else 0.0
        u = u_min + offset + brick_l * 0.5
        while u < u_max - brick_l * 0.35:
            u0 = u - brick_l * 0.5
            u1 = u + brick_l * 0.5
            z0 = z - brick_h * 0.5
            z1 = z + brick_h * 0.5
            skip = False
            for cu0, cu1, cz0, cz1 in cutouts:
                if u1 > cu0 and u0 < cu1 and z1 > cz0 and z0 < cz1:
                    skip = True
                    break
            if not skip:
                p_center = protrude_base + rng.uniform(-0.0022, 0.0030)
                back = -0.006  # strictly embedded inside mortar wall (`zero coplanar overlap!`)
                mat_i = mat_a if rng.random() > 0.42 else mat_b
                # Subtle hand-laid corner variation (`breaks rigid CG uniformity without changing tri count`)
                j0 = rng.uniform(-0.0014, 0.0014)
                j1 = rng.uniform(-0.0014, 0.0014)
                j2 = rng.uniform(-0.0014, 0.0014)
                j3 = rng.uniform(-0.0014, 0.0014)
                ins = bevel_inset
                p_u0 = origin + u_axis * u0
                p_u1 = origin + u_axis * u1
                p_fu0 = origin + u_axis * (u0 + ins)
                p_fu1 = origin + u_axis * (u1 - ins)
                vb0 = bm.verts.new(p_u0 + v_axis * back + z_axis * z0)
                vb1 = bm.verts.new(p_u1 + v_axis * back + z_axis * z0)
                vb2 = bm.verts.new(p_u1 + v_axis * back + z_axis * z1)
                vb3 = bm.verts.new(p_u0 + v_axis * back + z_axis * z1)
                vf0 = bm.verts.new(p_fu0 + v_axis * (p_center + j0) + z_axis * (z0 + ins))
                vf1 = bm.verts.new(p_fu1 + v_axis * (p_center + j1) + z_axis * (z0 + ins))
                vf2 = bm.verts.new(p_fu1 + v_axis * (p_center + j2) + z_axis * (z1 - ins))
                vf3 = bm.verts.new(p_fu0 + v_axis * (p_center + j3) + z_axis * (z1 - ins))
                for quad in (
                    (vf0, vf1, vf2, vf3),  # front
                    (vb3, vb2, vb1, vb0),  # back
                    (vb0, vb1, vf1, vf0),  # bottom chamfer
                    (vf3, vf2, vb2, vb3),  # top chamfer
                    (vb0, vf0, vf3, vb3),  # left chamfer
                    (vf1, vb1, vb2, vf2),  # right chamfer
                ):
                    f = bm.faces.new(quad)
                    f.material_index = mat_i
            u += step_u
        z += step_z
        row += 1


def _build_walls_and_rear(col, m_mortar, m_brick_a, m_brick_b, m_rear_mortar, m_rear_a, m_rear_b, m_trim, m_dark, m_glass, m_floor):
    half_w = CFG.alley_width * 0.5
    alley_len = CFG.alley_end_y - CFG.alley_start_y
    mid_y = (CFG.alley_start_y + CFG.alley_end_y) * 0.5

    bm_walls = bmesh.new()
    # Left & right structural mortar backing slabs
    _add_box_mat(
        bm_walls,
        Vector((-half_w - 1.0, mid_y, CFG.left_wall_height * 0.5 - 0.10)),
        Vector((2.0, alley_len, CFG.left_wall_height)),
        mat_idx=0,
    )
    _add_box_mat(
        bm_walls,
        Vector((half_w + 1.0, mid_y, CFG.right_wall_height * 0.5 - 0.10)),
        Vector((2.0, alley_len, CFG.right_wall_height)),
        mat_idx=0,
    )
    # Left wall doorway + pilaster surround
    dy = CFG.left_door_y
    _add_box_mat(bm_walls, Vector((-half_w + 0.025, dy, 1.38)), Vector((0.12, 1.18, 2.84)), mat_idx=1, bevel_w=0.012)
    _add_box_mat(bm_walls, Vector((-half_w + 0.045, dy, 1.33)), Vector((0.10, 0.90, 2.58)), mat_idx=2)
    # Left wall small upper window set cleanly deeper/higher (`ZERO clipping with gooseneck lamp!`)
    _add_window_assembly(bm_walls, Vector((-half_w + 0.04, 7.65, 5.45)), Vector((1.0, 0.0, 0.0)), 0.85, 1.45, 0.16, 0, 1, 3)

    # Right wall SINGLE hero foreground double-hung window
    _add_window_assembly(bm_walls, Vector((half_w - 0.04, CFG.right_win_y, CFG.right_win_z)), Vector((-1.0, 0.0, 0.0)), 1.38, 2.10, 0.18, 0, 1, 3)

    # REAL 3D Protruding Bricks on Left & Right Walls (`skip window & doorway cutouts cleanly!`)
    left_cutouts = [
        (dy - 0.64, dy + 0.64, -0.10, 2.90),
        (7.65 - 0.52, 7.65 + 0.52, 5.45 - 0.82, 5.45 + 0.82),
    ]
    right_cutouts = [
        (CFG.right_win_y - 0.80, CFG.right_win_y + 0.80, CFG.right_win_z - 1.16, CFG.right_win_z + 1.16),
    ]
    _add_3d_brick_wall(
        bm_walls, Vector((-half_w, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0)),
        -0.5, CFG.alley_end_y - 0.1, 0.01, 11.4, left_cutouts, mat_a=4, mat_b=5, seed=101,
    )
    _add_3d_brick_wall(
        bm_walls, Vector((half_w, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((-1.0, 0.0, 0.0)),
        0.5, CFG.alley_end_y - 0.1, 0.01, 11.4, right_cutouts, mat_a=4, mat_b=5, seed=202,
    )

    _finalize_bmesh("M01_AlleyBrickWalls", bm_walls, [m_mortar, m_trim, m_dark, m_glass, m_brick_a, m_brick_b], col)

    # Cross-Street Open Corridor (`REAL 3D left-right asphalt street + single far curb + off-camera canyon blocks -> ZERO sudden horizon bright band!`)
    bm_street = bmesh.new()
    cs_w = 26.0
    # 1. Cross Street Roadbed flush at +0.002 (`same height & asphalt material as alley -> NO step band at y=15.60!`)
    _add_box_mat(bm_street, Vector((0.0, 19.24, -0.058)), Vector((cs_w, 7.28, 0.120)), mat_idx=0)
    # 2. Single Clean Far Cross-Street Sidewalk Curb (`y = 22.885..23.52`, z_top=+0.080 flush under opposite plinth)
    _add_box_mat(bm_street, Vector((0.0, 23.20, 0.000)), Vector((cs_w, 0.64, 0.160)), mat_idx=1)
    # 3. Off-camera cross-street side canyon blocks (`x=±6.5..±12.0`, prevent sharp horizon sky-bleed line across y=15.60 while keeping 13m wide 3D street!)
    for sx in (-9.25, 9.25):
        _add_box_mat(bm_street, Vector((sx, 19.45, 6.98)), Vector((5.5, 6.50, 14.04)), mat_idx=2)
    _finalize_bmesh("M01_CrossStreet", bm_street, [m_floor, m_trim, m_brick_b], col)

    # Opposite Cross-Street 3-Story Apartment Building (`set back across the 3D cross street at CFG.rear_bldg_y = 23.50m`)
    bm_rear = bmesh.new()
    ry_f = CFG.rear_bldg_y
    ry = ry_f + CFG.rear_bldg_depth * 0.5
    _add_box_mat(
        bm_rear,
        Vector((0.0, ry, CFG.rear_bldg_height * 0.5 - 0.10)),
        Vector((CFG.rear_bldg_width, CFG.rear_bldg_depth, CFG.rear_bldg_height)),
        mat_idx=0,
    )
    # Stone foundation plinth base + belt cornice + top roof cornice
    _add_box_mat(bm_rear, Vector((0.0, ry_f - 0.04, 0.25)), Vector((CFG.rear_bldg_width - 0.10, 0.20, 0.38)), mat_idx=1)
    _add_box_mat(bm_rear, Vector((0.0, ry_f - 0.05, 4.24)), Vector((CFG.rear_bldg_width - 0.10, 0.24, 0.26)), mat_idx=1)
    _add_box_mat(bm_rear, Vector((0.0, ry_f - 0.06, CFG.rear_bldg_height - 0.15)), Vector((CFG.rear_bldg_width - 0.14, 0.32, 0.30)), mat_idx=1)

    rear_cutouts = [(-9.0, 9.0, -0.20, 0.46), (-9.0, 9.0, 4.06, 4.42)]
    for wx in (-1.70, 0.02, 1.74):
        for wz in (2.25, 6.22, 9.98):
            _add_window_assembly(bm_rear, Vector((wx, ry_f - 0.03, wz)), Vector((0.0, -1.0, 0.0)), 1.14, 2.22, 0.18, 0, 1, 3, slim_frame=True)
            rear_cutouts.append((wx - 0.66, wx + 0.66, wz - 1.20, wz + 1.20))

    _add_3d_brick_wall(
        bm_rear, Vector((0.0, ry_f, 0.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        -3.5, 3.5, 0.46, CFG.rear_bldg_height - 0.32, rear_cutouts,
        mat_a=4, mat_b=5, seed=303, brick_l=0.40, brick_h=0.14, gap=0.016, protrude_base=0.0045, bevel_inset=0.004,
    )

    _finalize_bmesh("M01_RearApartment", bm_rear, [m_rear_mortar, m_trim, m_dark, m_glass, m_rear_a, m_rear_b], col)


def _build_pipes_utility_lamp_ac(col, m_prop, m_dark, m_glass):
    half_w = CFG.alley_width * 0.5
    bm = bmesh.new()

    # 1. Left foreground vertical drainpipe (`standoff 0.075m from brick wall!` + elbow + 4 wall collar clamps)
    px_fg = -half_w + 0.085
    py_fg = CFG.left_pipe_fg_y
    _add_cylinder_pts(bm, Vector((px_fg, py_fg, 0.22)), Vector((px_fg, py_fg, 12.5)), 0.052, 0.052, segs=14, mat_idx=0)
    # 45/90 deg base boot discharging cleanly into floor edge
    _add_cylinder_pts(bm, Vector((px_fg, py_fg, 0.23)), Vector((px_fg + 0.08, py_fg, -0.02)), 0.055, 0.055, segs=12, mat_idx=0)
    for bz in (0.65, 2.35, 4.25, 6.20, 8.20):
        _add_cylinder_pts(bm, Vector((px_fg, py_fg, bz - 0.035)), Vector((px_fg, py_fg, bz + 0.035)), 0.068, 0.068, segs=14, mat_idx=1)
        _add_cylinder_pts(bm, Vector((-half_w - 0.06, py_fg, bz)), Vector((px_fg, py_fg, bz)), 0.022, 0.022, segs=10, mat_idx=1)

    # Companion thinner conduit pipe feeding Left Electrical Utility Box (`y = left_box_y`)
    conduit_y = CFG.left_box_y - 0.14
    _add_cylinder_pts(bm, Vector((-half_w + 0.055, conduit_y, 2.65)), Vector((-half_w + 0.055, conduit_y, 11.8)), 0.026, 0.026, segs=10, mat_idx=0)
    for cz in (3.20, 4.80, 6.60):
        _add_cylinder_pts(bm, Vector((-half_w - 0.04, conduit_y, cz)), Vector((-half_w + 0.055, conduit_y, cz)), 0.016, 0.016, segs=8, mat_idx=1)

    # Left rear secondary vertical drainpipes along trash cans & rear corner
    for ry_p in (7.45, 11.40, 15.42):
        _add_cylinder_pts(bm, Vector((-half_w + 0.065, ry_p, 0.08)), Vector((-half_w + 0.065, ry_p, 12.0)), 0.044, 0.044, segs=12, mat_idx=0)
        for bz in (0.80, 3.10, 5.80):
            _add_cylinder_pts(bm, Vector((-half_w - 0.04, ry_p, bz)), Vector((-half_w + 0.065, ry_p, bz)), 0.020, 0.020, segs=8, mat_idx=1)

    # 2. Left Wall Electrical Utility Box (`3mm z/y offset breaks brick coplanar chance -> ZERO z-fighting`)
    by = CFG.left_box_y + 0.004
    _add_box_mat(bm, Vector((-half_w + 0.075, by, 2.383)), Vector((0.20, 0.42, 0.72)), mat_idx=0, bevel_w=0.012)
    _add_box_mat(bm, Vector((-half_w + 0.165, by, 2.383)), Vector((0.04, 0.37, 0.65)), mat_idx=0, bevel_w=0.006)
    _add_box_mat(bm, Vector((-half_w + 0.19, by - 0.13, 2.383)), Vector((0.03, 0.04, 0.11)), mat_idx=1)

    # 3. Left Wall Curved Gooseneck Streetlamp (`lowered height z=3.58m + taller graceful arch + conical reflector & sphere bulb!`)
    ly = CFG.left_lamp_y
    lz = CFG.left_lamp_z
    _add_cylinder_pts(bm, Vector((-half_w - 0.03, ly, lz + 0.14)), Vector((-half_w + 0.048, ly, lz + 0.14)), 0.082, 0.070, segs=16, mat_idx=0)
    arm_pts = []
    for k in range(15):
        u = k / 14.0
        px = -half_w + 0.03 + 0.66 * (u ** 0.88)
        pz = lz + 0.14 + 0.52 * math.sin(u * math.pi * 0.94) - 0.16 * (u ** 2.0)
        arm_pts.append(Vector((px, ly, pz)))
    for i in range(len(arm_pts) - 1):
        _add_cylinder_pts(bm, arm_pts[i], arm_pts[i + 1], 0.021, 0.021, segs=10, mat_idx=0)

    hx = arm_pts[-1].x
    hz = arm_pts[-1].z
    _add_cylinder_pts(bm, Vector((hx, ly, hz + 0.030)), Vector((hx, ly, hz - 0.050)), 0.040, 0.072, segs=22, mat_idx=0)
    _add_cylinder_pts(bm, Vector((hx, ly, hz - 0.050)), Vector((hx, ly, hz - 0.190)), 0.072, 0.220, segs=28, mat_idx=0)
    res_bulb = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.050)
    bverts = set(res_bulb["verts"])
    for v in res_bulb["verts"]:
        v.co += Vector((hx, ly, hz - 0.205))
    for f in bm.faces:
        if all(v in bverts for v in f.verts):
            f.material_index = 2

    # 4. Right Wall Drainpipe + Clean Architectural AC Outdoor Unit (`horizontal vent louvers, NO bulbous knob!`)
    _add_cylinder_pts(bm, Vector((half_w - 0.075, 7.05, 0.05)), Vector((half_w - 0.075, 7.05, 11.5)), 0.048, 0.048, segs=14, mat_idx=0)
    for bz in (1.20, 3.60, 6.20):
        _add_cylinder_pts(bm, Vector((half_w + 0.06, 7.05, bz)), Vector((half_w - 0.075, 7.05, bz)), 0.022, 0.022, segs=10, mat_idx=1)

    ax = half_w - 0.22
    ay = CFG.ac_unit_y
    az = CFG.ac_unit_z
    _add_box_mat(bm, Vector((ax, ay, az)), Vector((0.48, 0.78, 0.62)), mat_idx=0, bevel_w=0.014)
    # Side recessed louver grille slats facing alley (`clean rectangular AC housing`)
    _add_box_mat(bm, Vector((ax - 0.21, ay + 0.08, az)), Vector((0.08, 0.44, 0.44)), mat_idx=1)
    for lzi in range(5):
        _add_box_mat(bm, Vector((ax - 0.24, ay + 0.08, az - 0.16 + lzi * 0.08)), Vector((0.04, 0.40, 0.022)), mat_idx=0)
    # 2 clean wall-mounted L-brackets attached via round wall-anchor rods into right brick wall
    for dy_b in (-0.28, 0.28):
        _add_box_mat(bm, Vector((half_w - 0.24, ay + dy_b, az - 0.32)), Vector((0.40, 0.05, 0.05)), mat_idx=1)
        _add_cylinder_pts(bm, Vector((half_w - 0.04, ay + dy_b, az - 0.32)), Vector((half_w + 0.08, ay + dy_b, az - 0.32)), 0.024, 0.024, segs=10, mat_idx=1)
        _add_cylinder_pts(bm, Vector((half_w + 0.05, ay + dy_b, az - 0.64)), Vector((half_w - 0.34, ay + dy_b, az - 0.30)), 0.022, 0.022, segs=8, mat_idx=1)

    _finalize_bmesh("M01_WallFixturesAndPipes", bm, [m_prop, m_dark, m_glass], col, smooth=True)


def _build_fire_escape_and_wires(col, m_dark):
    half_w = CFG.alley_width * 0.5
    bm = bmesh.new()

    # Two multi-story cantilevered fire-escape balconies + handrails + zig-zag stairs + wall drop ladder
    fe_x_in = half_w - 0.92
    fe_y0 = CFG.fire_escape_y_start
    fe_y1 = CFG.fire_escape_y_end
    fe_mid_y = (fe_y0 + fe_y1) * 0.5
    fe_len = fe_y1 - fe_y0
    balc_w = 0.94

    for bz in (5.05, 8.20, 11.35):
        # Main perimeter I-beam side rails & crossbars (stop cleanly at half_w - 0.04, wall-anchored via round rods -> ZERO coplanar z-fighting!)
        bar_span = 0.88
        bar_cx = fe_x_in + bar_span * 0.5
        _add_box_mat(bm, Vector((fe_x_in, fe_mid_y, bz)), Vector((0.05, fe_len, 0.08)), mat_idx=0)
        for sy_off in (-fe_len * 0.5, fe_len * 0.5):
            _add_box_mat(bm, Vector((bar_cx, fe_mid_y + sy_off, bz)), Vector((bar_span, 0.05, 0.08)), mat_idx=0)
            _add_cylinder_pts(bm, Vector((half_w - 0.06, fe_mid_y + sy_off, bz)), Vector((half_w + 0.14, fe_mid_y + sy_off, bz)), 0.024, 0.024, segs=8, mat_idx=0)
        # Diagonal underside support struts anchored via cylinders into brick wall
        for sy_off in (-fe_len * 0.42, 0.0, fe_len * 0.42):
            _add_cylinder_pts(bm, Vector((half_w + 0.10, fe_mid_y + sy_off, bz - 0.68)), Vector((fe_x_in + 0.05, fe_mid_y + sy_off, bz - 0.02)), 0.024, 0.024, segs=8, mat_idx=0)
        # Dense horizontal grate slats along balcony floor (transparent silhouette just like t_04_8.jpg!)
        num_slats = 24
        for si in range(num_slats + 1):
            sy = fe_y0 + si * (fe_len / num_slats)
            _add_box_mat(bm, Vector((bar_cx, sy, bz + 0.02)), Vector((bar_span * 0.94, 0.025, 0.025)), mat_idx=0)
        # Guardrail posts + 2 horizontal top/mid rails along front & ends
        for rh in (0.48, 0.96):
            _add_box_mat(bm, Vector((fe_x_in, fe_mid_y, bz + rh)), Vector((0.032, fe_len, 0.032)), mat_idx=0)
            for sy_off in (-fe_len * 0.5, fe_len * 0.5):
                _add_box_mat(bm, Vector((bar_cx, fe_mid_y + sy_off, bz + rh)), Vector((bar_span, 0.032, 0.032)), mat_idx=0)
                _add_cylinder_pts(bm, Vector((half_w - 0.06, fe_mid_y + sy_off, bz + rh)), Vector((half_w + 0.14, fe_mid_y + sy_off, bz + rh)), 0.016, 0.016, segs=8, mat_idx=0)
        for pi in range(9):
            py = fe_y0 + pi * (fe_len / 8.0)
            _add_box_mat(bm, Vector((fe_x_in, py, bz + 0.48)), Vector((0.032, 0.032, 0.98)), mat_idx=0)

    # Diagonal staircase flights between balconies (bz=5.05 -> 8.20 -> 11.35) with real treads
    for z_low, y_a, y_b in ((5.05, fe_y0 + 0.5, fe_y1 - 0.5), (8.20, fe_y1 - 0.5, fe_y0 + 0.5)):
        z_hi = z_low + 3.15
        sx_l = fe_x_in + 0.14
        sx_r = fe_x_in + 0.62
        for sx in (sx_l, sx_r):
            _add_cylinder_pts(bm, Vector((sx, y_a, z_low + 0.04)), Vector((sx, y_b, z_hi + 0.04)), 0.026, 0.026, segs=8, mat_idx=0)
            _add_cylinder_pts(bm, Vector((sx, y_a, z_low + 0.85)), Vector((sx, y_b, z_hi + 0.85)), 0.018, 0.018, segs=8, mat_idx=0)
        for ti in range(11):
            u = (ti + 0.5) / 11.0
            ty = y_a + (y_b - y_a) * u
            tz = z_low + 3.15 * u
            _add_box_mat(bm, Vector(((sx_l + sx_r) * 0.5, ty, tz)), Vector((sx_r - sx_l, 0.22, 0.03)), mat_idx=0)

    # Vertical hanging drop-ladder on front right of lower balcony (matches t_04_8 silhouette)
    lad_y = fe_y0 + 0.85
    for lx in (fe_x_in + 0.18, fe_x_in + 0.54):
        _add_cylinder_pts(bm, Vector((lx, lad_y, 3.65)), Vector((lx, lad_y, 6.20)), 0.020, 0.020, segs=8, mat_idx=0)
    for rzi in range(9):
        _add_cylinder_pts(bm, Vector((fe_x_in + 0.18, lad_y, 3.80 + rzi * 0.28)), Vector((fe_x_in + 0.54, lad_y, 3.80 + rzi * 0.28)), 0.014, 0.014, segs=6, mat_idx=0)

    # 4 Overhead Sagged Catenary Cables spanning alley wall-to-wall
    for wy_l, wy_r, wz, sag in (
        (5.50, 5.20, 7.20, 0.45),
        (7.80, 8.40, 8.60, 0.58),
        (10.50, 9.80, 9.50, 0.52),
        (12.80, 13.50, 10.60, 0.65),
    ):
        pts = []
        for si in range(17):
            u = si / 16.0
            x = -half_w - 0.04 + (CFG.alley_width + 0.08) * u
            y = wy_l + (wy_r - wy_l) * u
            z = wz - sag * 4.0 * u * (1.0 - u)
            pts.append(Vector((x, y, z)))
        for si in range(len(pts) - 1):
            _add_cylinder_pts(bm, pts[si], pts[si + 1], 0.012, 0.012, segs=6, mat_idx=0)

    _finalize_bmesh("M01_FireEscapeAndWires", bm, [m_dark], col)


def _add_fluted_trash_can(bm, center_xy: tuple, radius: float, height: float, lid_tilt_deg: float, m_can: int, m_rim: int):
    """Galvanized corrugated trash can with ribs, rolled rim, domed lid, and top handle."""
    cx, cy = center_xy
    segs = 28
    # Corrugated cylindrical drum (`radial fluted wave` via alternating vertex radii)
    res_body = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius * 0.90, radius2=radius, depth=height
    )
    vset = set(res_body["verts"])
    for i, v in enumerate(res_body["verts"]):
        ang = math.atan2(v.co.y, v.co.x)
        rib = 0.016 * math.cos(ang * 14.0)
        r_cur = math.hypot(v.co.x, v.co.y)
        if r_cur > 0.05:
            scale = (r_cur + rib) / r_cur
            v.co.x *= scale
            v.co.y *= scale
        v.co += Vector((cx, cy, height * 0.5 - 0.03))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = m_can

    # Rolled rim ring + domed lid + curved top handle (`0.006m offset avoids cap coplanar overlaps`)
    lid_z = height - 0.02
    _add_cylinder_pts(bm, Vector((cx, cy, lid_z - 0.035)), Vector((cx, cy, lid_z + 0.016)), radius * 1.04, radius * 1.05, segs=24, mat_idx=m_rim, cap_ends=True)
    _add_cylinder_pts(bm, Vector((cx, cy, lid_z + 0.020)), Vector((cx, cy, lid_z + 0.075)), radius * 1.06, radius * 0.42, segs=24, mat_idx=m_can, cap_ends=True)
    # Top grip handle arch (`single continuous non-coplanar segments`)
    _add_cylinder_pts(bm, Vector((cx - 0.07, cy, lid_z + 0.062)), Vector((cx - 0.07, cy, lid_z + 0.128)), 0.013, 0.013, segs=8, mat_idx=m_rim, cap_ends=False)
    _add_cylinder_pts(bm, Vector((cx + 0.07, cy, lid_z + 0.062)), Vector((cx + 0.07, cy, lid_z + 0.128)), 0.013, 0.013, segs=8, mat_idx=m_rim, cap_ends=False)
    _add_cylinder_pts(bm, Vector((cx - 0.088, cy, lid_z + 0.142)), Vector((cx + 0.088, cy, lid_z + 0.142)), 0.015, 0.015, segs=8, mat_idx=m_rim, cap_ends=True)


def _add_crinkled_trash_bag(bm, pos: Vector, rx: float, ry: float, rz: float, seed: int, mat_idx: int):
    """Sculpted crumpled plastic garbage bag with crisp angled creases and pinched tapered tie peak (NO mushroom ball!)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    verts = res["verts"]
    rng = random.Random(seed)
    ph1, ph2, ph3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    for v in verts:
        p = v.co.copy()
        ang = math.atan2(p.y, p.x)
        z_norm = (p.z + 1.0) * 0.5
        # Asymmetric lumpy garbage bag base + sharp faceted plastic folds converging smoothly to pinched wedge peak
        lobe = 0.16 * math.sin(ang * 3.0 + ph1) + 0.11 * math.cos(ang * 5.0 - p.z * 2.5 + ph2)
        crease_a = abs(math.sin(ang * 6.0 + p.z * 3.2 + ph3)) * 0.14
        crease_b = abs(math.cos(p.x * 7.5 - p.y * 6.5 + ph1)) * 0.09
        fold = lobe - crease_a + crease_b
        # Smooth continuous pinch toward top wedge (`no bulbous pawn head!`)
        crest = (1.06 - 0.84 * (z_norm ** 1.85))
        crest = max(0.06, crest)
        # Slight horizontal pinch flattening at very top tip like real tied plastic bag ears
        x_scale = crest * (1.0 + (0.45 if z_norm > 0.85 else 0.0))
        y_scale = crest * (1.0 - (0.35 if z_norm > 0.85 else 0.0))
        x = p.x * rx * x_scale * (1.0 + fold)
        y = p.y * ry * y_scale * (1.0 + fold)
        z_val = (z_norm * rz * 1.18) - 0.018
        if z_norm < 0.12:
            z_val = -0.020 - 0.004 * math.sin(p.x * 5.0 + p.y * 4.5)
        v.co = Vector((pos.x + x, pos.y + y, pos.z + z_val))
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _add_lathe_bottle(bm, pos: Vector, rot_mat, radii_z: list, segs: int, mat_idx: int):
    """Seamless watertight lathe bottle (`ZERO internal stacked caps -> ZERO z-fighting`)."""
    rings = []
    for z_val, r_val in radii_z:
        ring = []
        for s_i in range(segs):
            ang = (s_i / float(segs)) * math.tau
            local = Vector((r_val * math.cos(ang), r_val * math.sin(ang), z_val))
            ring.append(bm.verts.new(pos + (rot_mat @ local)))
        rings.append(ring)
    faces = []
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for s_i in range(segs):
            sn = (s_i + 1) % segs
            faces.append(bm.faces.new((r0[s_i], r0[sn], r1[sn], r1[s_i])))
    faces.append(bm.faces.new(list(reversed(rings[0]))))
    faces.append(bm.faces.new(rings[-1]))
    for f in faces:
        f.material_index = mat_idx


def _add_wine_bottle(bm, pos: Vector, yaw_deg: float, mat_idx: int):
    """Smooth seamless 3D glass bottle lying horizontally on pavers."""
    rot = Euler((0.0, math.radians(90.0), math.radians(yaw_deg))).to_matrix()
    radii_h = [
        (-0.145, 0.036),
        (-0.132, 0.040),
        (-0.020, 0.040),
        (0.032, 0.017),
        (0.112, 0.014),
        (0.124, 0.018),
        (0.140, 0.015),
    ]
    _add_lathe_bottle(bm, pos, rot, radii_h, segs=22, mat_idx=mat_idx)


def _build_street_props(col, m_prop, m_dark, m_glass):
    half_w = CFG.alley_width * 0.5
    bm = bmesh.new()

    # 1. Left Fluted Metal Trash Cans (`BOTH distinct cans staggered cleanly & tucked left like REF`)
    ty = CFG.trash_can_y
    _add_fluted_trash_can(bm, (-half_w + 0.42, ty + 0.10), 0.37, 0.96, 2.0, m_can=0, m_rim=1)
    _add_fluted_trash_can(bm, (-half_w + 0.56, ty + 0.80), 0.34, 0.92, -2.5, m_can=0, m_rim=1)

    # 2. Foreground Hero Lying Bottle (`mid-grey clay matching REF visibility`)
    bx, by = CFG.bottle_pos
    _add_wine_bottle(bm, Vector((bx, by, 0.042)), yaw_deg=12.0, mat_idx=0)

    # 3. Right Side Leaning Wooden Pallet (`TOP rests solidly against brick wall at +half_w, BOTTOM stands out on pavers!`)
    px = half_w - 0.22
    py = CFG.pallet_y
    lean_rot = Euler((0.0, math.radians(+14.0), math.radians(-4.5)))
    rmat_p = lean_rot.to_matrix().to_4x4()
    p_base = Vector((px, py, 0.72))
    for dy_r in (-0.40, 0.0, 0.40):
        loc = p_base + (rmat_p @ Vector((0.032, dy_r, 0.0)))
        _add_box_mat(bm, loc, Vector((0.078, 0.088, 1.52)), mat_idx=0, rot=lean_rot, bevel_w=0.0)
    for si in range(7):
        sz = -0.64 + si * 0.212
        loc = p_base + (rmat_p @ Vector((-0.010, 0.0, sz)))
        _add_box_mat(bm, loc, Vector((0.034, 0.96, 0.145)), mat_idx=0, rot=lean_rot, bevel_w=0.0)

    # 4. Right Open-Flap Cardboard Boxes + Standing Seamless Bottle (`clean zero-bevel -> ZERO coplanar`)
    bxy = CFG.boxes_y
    _add_box_mat(bm, Vector((half_w - 0.34, bxy, 0.165)), Vector((0.40, 0.46, 0.38)), mat_idx=0, rot=Euler((0, 0, math.radians(8.0))), bevel_w=0.0)
    _add_box_mat(bm, Vector((half_w - 0.54, bxy - 0.01, 0.382)), Vector((0.18, 0.42, 0.018)), mat_idx=0, rot=Euler((0, math.radians(54.0), math.radians(8.0))))
    _add_box_mat(bm, Vector((half_w - 0.33, bxy - 0.24, 0.392)), Vector((0.36, 0.18, 0.018)), mat_idx=0, rot=Euler((math.radians(-48.0), 0.0, math.radians(8.0))))
    _add_box_mat(bm, Vector((half_w - 0.28, bxy + 0.18, 0.478)), Vector((0.32, 0.34, 0.28)), mat_idx=0, rot=Euler((0, 0, math.radians(-10.0))), bevel_w=0.0)
    _add_lathe_bottle(
        bm,
        Vector((half_w - 0.56, bxy - 0.28, -0.01)),
        Matrix.Identity(3),
        [(0.0, 0.032), (0.01, 0.035), (0.19, 0.035), (0.24, 0.015), (0.30, 0.012), (0.31, 0.016)],
        segs=16,
        mat_idx=1,
    )

    _finalize_bmesh("M01_AlleyStreetProps", bm, [m_prop, m_dark, m_glass], col, smooth=True, smooth_angle_deg=32.0)

    m_bags_mat = _make_clay_mat("M01_ClayBagPlastic", "#9FA3A9", roughness=0.44, ao_dist=0.40, ao_darken=0.35)
    bm_bags = bmesh.new()
    _add_crinkled_trash_bag(bm_bags, Vector((-half_w + 0.40, ty - 0.54, 0.0)), 0.38, 0.35, 0.48, seed=21, mat_idx=0)
    _add_crinkled_trash_bag(bm_bags, Vector((-half_w + 0.72, ty - 0.28, 0.0)), 0.32, 0.30, 0.40, seed=37, mat_idx=0)
    _add_crinkled_trash_bag(bm_bags, Vector((half_w - 0.42, bxy + 0.94, 0.0)), 0.36, 0.34, 0.44, seed=55, mat_idx=0)
    _finalize_bmesh("M01_CrinkledBags", bm_bags, [m_bags_mat], col, smooth=True, smooth_angle_deg=175.0)


def setup(time_sec: float = 4.8):
    col = ensure_collection("01_Model")
    clear_collection("01_Model")

    m_mortar = _make_clay_mat("M01_ClayMortarBed", "#42464C", roughness=0.84, ao_dist=0.35, ao_darken=0.45)
    m_brick_a = _make_clay_mat("M01_ClayBrickLight", "#74787F", roughness=0.72, ao_dist=0.30, ao_darken=0.52)
    m_brick_b = _make_clay_mat("M01_ClayBrickMid", "#656970", roughness=0.74, ao_dist=0.30, ao_darken=0.50)
    m_rear_mortar = _make_clay_mat("M01_ClayRearMortar", "#969AA0", roughness=0.78, ao_dist=0.30, ao_darken=0.62)
    m_rear_a = _make_clay_mat("M01_ClayRearBrickA", "#C4C8CE", roughness=0.70, ao_dist=0.28, ao_darken=0.68)
    m_rear_b = _make_clay_mat("M01_ClayRearBrickB", "#B8BCC2", roughness=0.72, ao_dist=0.28, ao_darken=0.66)
    m_floor = _make_clay_mat("M01_ClayPavers", CFG.clay_floor_hex, roughness=0.72, ao_dist=0.35, ao_darken=0.48)
    m_grout = _make_clay_mat("M01_ClayFloorGrout", "#62666C", roughness=0.82, ao_dist=0.25, ao_darken=0.58)
    m_trim = _make_clay_mat("M01_ClayTrimStone", "#E2E5EA", roughness=0.62, ao_dist=0.35, ao_darken=0.60)
    m_prop = _make_clay_mat("M01_ClayPropGrey", CFG.clay_prop_hex, roughness=0.56, ao_dist=0.35, ao_darken=0.45)
    m_dark = _make_clay_mat("M01_ClayDarkMetal", CFG.clay_dark_hex, roughness=0.52, ao_dist=0.32, ao_darken=0.42)
    m_glass = _make_clay_mat("M01_ClayGlassTint", CFG.clay_glass_hex, roughness=0.22, ao_dist=0.25, ao_darken=0.65)

    _build_floor_pavers_and_grate(col, m_floor, m_grout, m_dark)
    _build_walls_and_rear(col, m_mortar, m_brick_a, m_brick_b, m_rear_mortar, m_rear_a, m_rear_b, m_trim, m_dark, m_glass, m_floor)
    _build_pipes_utility_lamp_ac(col, m_prop, m_dark, m_glass)
    _build_fire_escape_and_wires(col, m_dark)
    _build_street_props(col, m_prop, m_dark, m_glass)


def setup_world_and_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.get("BrickAlleyWorld") or bpy.data.worlds.new("BrickAlleyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_to_linear(CFG.clay_sky_hex)
    bg.inputs["Strength"].default_value = 1.65
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    cam_col = ensure_collection("CAM_Rig")
    for obj in list(cam_col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Shadowless Grazing Studio Clay Key (`ZERO cast shadows per user, rakes across 3D brick bump grooves cleanly!`)
    sun_data = bpy.data.lights.new("L01_ClaySun", type="SUN")
    sun_data.energy = 2.45
    sun_data.angle = math.radians(28.0)
    sun_data.color = (1.0, 0.99, 0.98)
    sun_data.use_shadow = False
    sun_obj = bpy.data.objects.new("L01_ClaySun", sun_data)
    sun_obj.rotation_euler = Vector((0.28, 0.58, -0.76)).normalized().to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(sun_obj)

    # Secondary gentle shadowless side-wall raking fill so left brick courses pop equally crisply without cast shadows
    rake_data = bpy.data.lights.new("L01_BrickRakeFill", type="SUN")
    rake_data.energy = 1.15
    rake_data.angle = math.radians(32.0)
    rake_data.color = (0.96, 0.97, 1.0)
    rake_data.use_shadow = False
    rake_obj = bpy.data.objects.new("L01_BrickRakeFill", rake_data)
    rake_obj.rotation_euler = Vector((-0.28, 0.55, -0.78)).normalized().to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(rake_obj)

    # 2. Broad Sky-Slit Canyon Ambient (`shadowless top sky light revealing pavers, pipes, trash cans & rear facade cleanly`)
    sky_data = bpy.data.lights.new("L01_CanyonSkyFill", type="AREA")
    sky_data.shape = "RECTANGLE"
    sky_data.size = 3.2
    sky_data.size_y = 23.0
    sky_data.energy = 920.0
    sky_data.color = (0.90, 0.93, 0.98)
    sky_data.use_shadow = False
    sky_obj = bpy.data.objects.new("L01_CanyonSkyFill", sky_data)
    sky_obj.location = Vector((0.0, 11.5, 12.5))
    sky_obj.rotation_euler = (0.0, 0.0, 0.0)
    sky_obj.visible_glossy = False
    cam_col.objects.link(sky_obj)

    # 3. Gentle Camera-Front Clay Fill (`zero cast shadow, keeps foreground pavers, bottle & pallet evenly readable`)
    fill_data = bpy.data.lights.new("L01_FrontClayBounce", type="AREA")
    fill_data.shape = "RECTANGLE"
    fill_data.size = 2.8
    fill_data.size_y = 3.6
    fill_data.energy = 115.0
    fill_data.color = (0.95, 0.96, 0.99)
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new("L01_FrontClayBounce", fill_data)
    fill_obj.location = Vector((0.2, -1.5, 2.2))
    fill_obj.rotation_euler = Vector((-0.15, 1.0, -0.20)).normalized().to_track_quat("-Z", "Y").to_euler()
    fill_obj.visible_glossy = False
    cam_col.objects.link(fill_obj)

    # 4. Rear Facade Gentle Bounce (`balanced so white trim pops crisply against darker window panes`)
    rear_data = bpy.data.lights.new("L01_RearClayGlow", type="AREA")
    rear_data.shape = "RECTANGLE"
    rear_data.size = 3.2
    rear_data.size_y = 6.5
    rear_data.energy = 135.0
    rear_data.color = (0.96, 0.97, 1.0)
    rear_data.use_shadow = False
    rear_obj = bpy.data.objects.new("L01_RearClayGlow", rear_data)
    rear_obj.location = Vector((0.0, 12.0, 5.2))
    rear_obj.rotation_euler = Vector((0.0, 1.0, -0.10)).normalized().to_track_quat("-Z", "Y").to_euler()
    rear_obj.visible_glossy = False
    cam_col.objects.link(rear_obj)
