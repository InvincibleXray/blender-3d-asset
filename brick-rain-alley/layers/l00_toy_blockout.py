"""Stage 0 — Toy Box Blockout (`00_ToyBlockout`).

Quantized box-proxy representation of the finished Brick Rain Alley, rendered
via Blender 5.3 EEVEE (`filter_size=0.01`, flat/crisp unlit shaders) + pixelated
Compositor pass matching the reference `How? 8 steps` & Hook/Outro Split-Screen.
"""

import random
import bmesh
import bpy
from mathutils import Vector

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


def _make_toy_mat(name: str, hex_color: str, shade_diff: float = 0.14):
    """Crisp flat toy shader: mostly unlit clean chroma with subtle sun-side step."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    rgba = hex_to_linear(hex_color)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = rgba
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = rgba
    emit.inputs["Strength"].default_value = 1.0

    mix.inputs["Fac"].default_value = 1.0 - shade_diff
    nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _add_box(bm, center: Vector, size: Vector, mat_idx: int = 0):
    """Add an axis-aligned box to `bm` cleanly."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    for v in verts:
        v.co.x = v.co.x * size.x + center.x
        v.co.y = v.co.y * size.y + center.y
        v.co.z = v.co.z * size.z + center.z
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _finalize_bmesh(name: str, bm, mats: list, col):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    for m in mats:
        obj.data.materials.append(m)
    col.objects.link(obj)
    return obj


def setup(time_sec: float = 3.5):
    col = ensure_collection("00_ToyBlockout")
    clear_collection("00_ToyBlockout")

    m_brick = _make_toy_mat("Toy_BrickOrange", CFG.toy_brick_hex, shade_diff=0.18)
    m_rear = _make_toy_mat("Toy_RearOchre", CFG.toy_rear_hex, shade_diff=0.14)
    m_paver_l = _make_toy_mat("Toy_PaverLight", CFG.toy_paver_light_hex, shade_diff=0.10)
    m_paver_d = _make_toy_mat("Toy_PaverDark", CFG.toy_paver_dark_hex, shade_diff=0.10)
    m_puddle = _make_toy_mat("Toy_PuddleBlue", CFG.toy_puddle_hex, shade_diff=0.0)
    m_dark = _make_toy_mat("Toy_DarkCharcoal", CFG.toy_dark_prop_hex, shade_diff=0.10)
    m_pipe = _make_toy_mat("Toy_PipeGrey", CFG.toy_pipe_hex, shade_diff=0.16)
    m_tan = _make_toy_mat("Toy_TanBoxes", CFG.toy_tan_box_hex, shade_diff=0.16)
    m_win_d = _make_toy_mat("Toy_WinDark", CFG.toy_window_dark_hex, shade_diff=0.05)
    m_win_l = _make_toy_mat("Toy_WinLit", CFG.toy_window_lit_hex, shade_diff=0.0)
    m_blue_w = _make_toy_mat("Toy_BlueWindow", CFG.toy_blue_win_hex, shade_diff=0.05)
    m_bottle = _make_toy_mat("Toy_GreenBottle", CFG.toy_bottle_hex, shade_diff=0.05)
    m_lamp = _make_toy_mat("Toy_LampGold", CFG.toy_lamp_gold_hex, shade_diff=0.10)
    m_rain = _make_toy_mat("Toy_WhiteRain", "#FFFFFF", shade_diff=0.0)

    half_w = CFG.alley_width * 0.5  # 1.775m

    # 1. Floor Base + Paver Grid + Embedded Blue Puddle Slabs (distinct bottom Zs -> ZERO coplanar z-fighting)
    bm_floor = bmesh.new()
    # Base grout slab: Z in [-0.140, -0.004]
    _add_box(
        bm_floor,
        Vector((0.0, (CFG.alley_start_y + CFG.alley_end_y) * 0.5, -0.072)),
        Vector((CFG.alley_width + 0.4, CFG.alley_end_y - CFG.alley_start_y + 1.0, 0.136)),
        mat_idx=1,
    )
    rng = random.Random(42)
    tile_w = 0.56
    tile_l = 0.64
    nx = 6
    ny = 30
    start_x = -half_w + tile_w * 0.5
    for ix in range(nx):
        cx = start_x + ix * (tile_w + 0.03)
        if abs(cx) > half_w + 0.05:
            continue
        for iy in range(ny):
            cy = -1.6 + iy * (tile_l + 0.04)
            if cy > CFG.alley_end_y - 0.30:
                continue
            mat_i = 0 if ((ix + iy) % 2 == 0 or rng.random() > 0.35) else 1
            # Pavers: Z in [-0.018, +0.008]
            _add_box(bm_floor, Vector((cx, cy, -0.005)), Vector((tile_w * 0.91, tile_l * 0.89, 0.026)), mat_idx=mat_i)

    # Dark foreground drain grate slab: Z in [-0.030, +0.014]
    gx, gy = CFG.grate_pos
    _add_box(bm_floor, Vector((gx, gy, -0.008)), Vector((0.76, 0.48, 0.044)), mat_idx=3)

    # Blue toy puddle slabs: Z in [-0.042, +0.019]
    for px, py, pw, pl in CFG.puddle_zones:
        _add_box(bm_floor, Vector((px, py, -0.0115)), Vector((pw, pl, 0.061)), mat_idx=2)

    _finalize_bmesh("Toy_FloorAndPuddles", bm_floor, [m_paver_l, m_paver_d, m_puddle, m_dark], col)

    # 2. Left & Right Brick Building Massing + Protruding Architectural Toy Blocks
    bm_walls = bmesh.new()
    alley_len = CFG.alley_end_y - CFG.alley_start_y
    mid_y = (CFG.alley_start_y + CFG.alley_end_y) * 0.5
    m_beige = _make_toy_mat("Toy_WallDoorBeige", "#ADA38E", shade_diff=0.14)

    # Left wall main block (X from -3.775 to -1.775, Z from -0.08 to 19.42)
    _add_box(bm_walls, Vector((-half_w - 1.0, mid_y, CFG.left_wall_height * 0.5 - 0.08)),
             Vector((2.0, alley_len, CFG.left_wall_height)), mat_idx=0)
    # Left foreground thick grey vertical pipe (centered at y=left_pipe_fg_y, embeds 0.05m into wall)
    _add_box(bm_walls, Vector((-half_w + 0.06, CFG.left_pipe_fg_y, 6.20)), Vector((0.24, 0.24, 12.6)), mat_idx=1)
    # Left wall grey electrical utility box + warm greige doorway pilaster block clearly visible behind it
    _add_box(bm_walls, Vector((-half_w + 0.12, CFG.left_box_y, 2.65)), Vector((0.36, 0.44, 0.90)), mat_idx=1)
    _add_box(bm_walls, Vector((-half_w + 0.08, CFG.left_door_y, 2.45)), Vector((0.28, 1.45, 4.40)), mat_idx=4)
    _add_box(bm_walls, Vector((-half_w + 0.04, 10.20, 5.50)), Vector((0.20, 0.18, 11.2)), mat_idx=1)

    m_dark_ac = _make_toy_mat("Toy_DarkSlateAC", "#48505A", shade_diff=0.10)
    # Right wall main block (X from +1.75 to +3.75)
    _add_box(bm_walls, Vector((half_w + 1.0, mid_y, CFG.right_wall_height * 0.5 - 0.08)),
             Vector((2.0, alley_len, CFG.right_wall_height)), mat_idx=0)
    # Right dark charcoal fire-escape tower overhang block (squared box jutting inward cleanly in upper sky gap)
    _add_box(bm_walls, Vector((half_w - 0.30, (CFG.fire_escape_y_start - 0.9 + CFG.fire_escape_y_end) * 0.5, 11.40)),
             Vector((0.76, CFG.fire_escape_y_end - (CFG.fire_escape_y_start - 0.9), 10.20)), mat_idx=2)
    # Right upper-foreground dark-slate AC box cleanly separated above-left of blue window
    _add_box(bm_walls, Vector((half_w - 0.18, CFG.ac_unit_y, CFG.ac_unit_z)), Vector((0.48, 0.72, 1.05)), mat_idx=5)
    # Right vertical drainpipe
    _add_box(bm_walls, Vector((half_w - 0.06, 8.20, 5.40)), Vector((0.22, 0.22, 11.0)), mat_idx=1)
    # Right upper hero blue window + grey blocky sill/frame
    _add_box(bm_walls, Vector((half_w - 0.04, CFG.right_win_y, CFG.right_win_z)), Vector((0.20, 1.65, 2.35)), mat_idx=1)
    _add_box(bm_walls, Vector((half_w - 0.07, CFG.right_win_y, CFG.right_win_z)), Vector((0.20, 1.36, 1.98)), mat_idx=3)

    _finalize_bmesh("Toy_SideWalls", bm_walls, [m_brick, m_pipe, m_dark, m_blue_w, m_beige, m_dark_ac], col)

    # 3. Rear Cross-Alley 3-Story Apartment Block + 3x3 Windows
    bm_rear = bmesh.new()
    ry = CFG.alley_end_y + CFG.rear_bldg_depth * 0.5
    _add_box(bm_rear, Vector((0.0, ry, CFG.rear_bldg_height * 0.5 - 0.08)),
             Vector((CFG.rear_bldg_width, CFG.rear_bldg_depth, CFG.rear_bldg_height)), mat_idx=0)

    col_xs = [-0.96, 0.05, 1.06]
    row_zs = [2.10, 5.20, 8.20]
    lit_windows = {(1, 1), (2, 0)}
    for ci, wx in enumerate(col_xs):
        for ri, wz in enumerate(row_zs):
            is_lit = (ci, ri) in lit_windows
            _add_box(
                bm_rear,
                Vector((wx, CFG.alley_end_y - 0.04, wz)),
                Vector((0.64, 0.16, 1.55)),
                mat_idx=2 if is_lit else 1,
            )
    _finalize_bmesh("Toy_RearBuilding", bm_rear, [m_rear, m_win_d, m_win_l], col)

    # 4. Toy Street Props (unique bottom Zs and clear non-coplanar face offsets -> ZERO z-fighting)
    bm_props = bmesh.new()
    bx, by = CFG.bottle_pos
    _add_box(bm_props, Vector((bx, by, 0.042)), Vector((0.38, 0.18, 0.18)), mat_idx=0)

    # Left streetlamp gold head + dark arm attached cleanly INTO left wall (x = -half_w - 0.06 left edge)
    _add_box(bm_props, Vector((-half_w + 0.22, CFG.left_lamp_y, CFG.left_lamp_z)), Vector((0.72, 0.42, 0.32)), mat_idx=1)
    _add_box(bm_props, Vector((-half_w + 0.08, CFG.left_lamp_y + 0.02, CFG.left_lamp_z + 0.42)), Vector((0.52, 0.24, 0.58)), mat_idx=2)

    # Left trash cans (dark bodies + grey lid top) + foreground black garbage bags (distinct Z_bottoms)
    # Left trash cans + grey lids + foreground black garbage bags reaching cleanly to wall/pipe
    _add_box(bm_props, Vector((-half_w + 0.45, CFG.trash_can_y, 0.60)), Vector((1.24, 1.48, 1.34)), mat_idx=2)
    _add_box(bm_props, Vector((-half_w + 0.44, CFG.trash_can_y + 0.04, 1.36)), Vector((1.16, 1.24, 0.24)), mat_idx=4)
    _add_box(bm_props, Vector((-half_w + 0.62, CFG.trash_can_y - 1.35, 0.40)), Vector((1.50, 1.50, 0.92)), mat_idx=2)
    _add_box(bm_props, Vector((-half_w + 0.30, CFG.trash_can_y + 1.35, 0.46)), Vector((0.98, 0.92, 1.02)), mat_idx=2)

    # Right tan pallet + stepped brown cardboard boxes (distinct Z_bottoms -0.075, -0.065, -0.055, -0.045)
    _add_box(bm_props, Vector((half_w - 0.24, CFG.pallet_y, 0.885)), Vector((0.74, 0.95, 1.92)), mat_idx=3)
    _add_box(bm_props, Vector((half_w - 0.54, CFG.pallet_y + 0.65, 0.315)), Vector((0.58, 0.68, 0.76)), mat_idx=3)
    _add_box(bm_props, Vector((half_w - 0.52, CFG.pallet_y + 1.25, 0.195)), Vector((0.54, 0.58, 0.50)), mat_idx=3)
    _add_box(bm_props, Vector((half_w - 0.34, CFG.pallet_y + 2.55, 0.465)), Vector((0.92, 1.45, 1.02)), mat_idx=2)

    _finalize_bmesh("Toy_StreetProps", bm_props, [m_bottle, m_lamp, m_dark, m_tan, m_pipe], col)

    # 5. Vertical 2D White Toy Rain Strips (animated Z fall)
    bm_rain = bmesh.new()
    rain_rng = random.Random(108)
    fall_offset = (time_sec * 6.5) % 9.0
    for _ in range(110):
        rx = rain_rng.uniform(-half_w + 0.18, half_w - 0.18)
        ry = rain_rng.uniform(2.8, CFG.alley_end_y - 0.8)
        rz_base = rain_rng.uniform(0.8, 11.2)
        rz = ((rz_base - fall_offset) % 10.4) + 0.8
        strip_h = rain_rng.uniform(0.36, 0.82)
        # Scale width slightly by distance so each streak registers cleanly at 128px width (~1-2 voxel cols)
        strip_w = rain_rng.uniform(0.022, 0.032) * (0.65 + 0.05 * ry)
        _add_box(bm_rain, Vector((rx, ry, rz)), Vector((strip_w, 0.015, strip_h)), mat_idx=0)
    _finalize_bmesh("Toy_RainStreaks", bm_rain, [m_rain], col)


def setup_world_and_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.get("BrickAlleyWorld") or bpy.data.worlds.new("BrickAlleyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_to_linear(CFG.toy_sky_hex)
    bg.inputs["Strength"].default_value = 1.05
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    cam_col = ensure_collection("CAM_Rig")
    for obj in list(cam_col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    sun_data = bpy.data.lights.new("L00_ToySun", type="SUN")
    sun_data.energy = 1.15
    sun_data.angle = 0.02
    sun_obj = bpy.data.objects.new("L00_ToySun", sun_data)
    sun_obj.rotation_euler = Vector((0.45, 0.35, -0.82)).normalized().to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(sun_obj)


def setup_pixel_compositor(scene):
    """Blender 5.3 Compositor pixelation pass for Stage 0 Toy Box Blockout."""
    scene.use_nodes = True
    ng = bpy.data.node_groups.get("ToyPixelComp")
    if ng is None:
        ng = bpy.data.node_groups.new("ToyPixelComp", "CompositorNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    scene.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    sc_down = ng.nodes.new("CompositorNodeScale")
    sc_up = ng.nodes.new("CompositorNodeScale")
    out = ng.nodes.new("NodeGroupOutput")

    factor = CFG.toy_pixel_w / float(CFG.res_x)  # 1/6 -> true razor-sharp voxel pixels
    for nd, f_val in ((sc_down, factor), (sc_up, 1.0 / factor)):
        nd.inputs["Type"].default_value = "Relative"
        nd.inputs["X"].default_value = f_val
        nd.inputs["Y"].default_value = f_val
        nd.inputs["Interpolation"].default_value = "Nearest"

    ng.links.new(rl.outputs["Image"], sc_down.inputs["Image"])
    ng.links.new(sc_down.outputs["Image"], sc_up.inputs["Image"])
    ng.links.new(sc_up.outputs["Image"], out.inputs["Image"])
