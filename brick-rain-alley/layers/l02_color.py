"""Stage 2 — Flat Base Colour Pass (`02_BaseColour`) for brick-rain-alley.

Matches `t_06_8.jpg` (`2 base colour — one flat colour each`):
- Preserves ALL physical 3D brick, rear apartment, fixture, fire escape & prop geometry from Stage 1
- Unifies alley ground into clean flat matte slate asphalt (removing Stage 1 grid grooves while keeping the recessed iron storm grate, turning debris into autumn russet leaves, and adding curb paper scraps)
- Assigns distinct clean per-element flat base colors (`hex_to_linear` + soft AO, zero procedural grime/noise yet — reserved for Stage 3 texture):
  - Side walls: deep terracotta brick-red + dark recessed mortar + forest green side doorway
  - Rear 3-story building: dusty warm peach-salmon plaster + cream-stone trims + 2 warm amber-lit windows
  - Gooseneck lamp: black arm, forest-green enamel shade, gentle warm bulb
  - Trash cans (silver-grey), garbage bags (matte black), bottles (emerald green), pallet (warm pine tan), cardboard boxes (kraft brown), utility box & AC (light grey)
"""

import math
import random
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from config import CFG
from layers import l01_model


def _make_flat_ao_mat(
    name: str,
    hex_color: str,
    roughness: float = 0.72,
    ao_dist: float = 0.40,
    ao_darken: float = 0.48,
    emit_hex: str = None,
    emit_strength: float = 0.0,
    metallic: float = 0.0,
):
    """Clean physically-based flat albedo + AO crevice material (zero texture noise in Stage 2)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    base_col = l01_model.hex_to_linear(hex_color)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist
    ao.inputs["Color"].default_value = base_col

    dark_col = (base_col[0] * ao_darken, base_col[1] * ao_darken, base_col[2] * ao_darken, 1.0)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = dark_col
    mix.inputs["B"].default_value = base_col
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    if emit_hex and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = l01_model.hex_to_linear(emit_hex)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_stage2_asphalt_floor(m_asphalt, m_dark, m_leaf_a, m_leaf_b, m_paper):
    """Replace Stage 1 tiled pavers with Stage 2 clean flat slate asphalt + grate + autumn leaves + curb paper scraps."""
    col = l01_model.ensure_collection("01_Model")
    old = bpy.data.objects.get("M01_FloorPavers")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    half_w = CFG.alley_width * 0.5
    alley_len = CFG.alley_end_y - CFG.alley_start_y
    mid_y = (CFG.alley_start_y + CFG.alley_end_y) * 0.5
    gx, gy = CFG.grate_pos

    bm = bmesh.new()

    # 1. Unified Smooth Flat Asphalt Surface (1 single watertight closed ring mesh around drain cutout -> ZERO seam z-fighting!)
    g_x0, g_x1 = gx - 0.34, gx + 0.34
    g_y0, g_y1 = gy - 0.23, gy + 0.23
    slab_top = 0.002
    slab_bot = -0.078
    x_min, x_max = -half_w - 0.15, half_w + 0.15
    y_min, y_max = CFG.alley_start_y, CFG.alley_end_y - 0.005

    ot = [
        bm.verts.new((x_min, y_min, slab_top)),
        bm.verts.new((x_max, y_min, slab_top)),
        bm.verts.new((x_max, y_max, slab_top)),
        bm.verts.new((x_min, y_max, slab_top)),
    ]
    it = [
        bm.verts.new((g_x0, g_y0, slab_top)),
        bm.verts.new((g_x1, g_y0, slab_top)),
        bm.verts.new((g_x1, g_y1, slab_top)),
        bm.verts.new((g_x0, g_y1, slab_top)),
    ]
    ob = [bm.verts.new((v.co.x, v.co.y, slab_bot)) for v in ot]
    ib = [bm.verts.new((v.co.x, v.co.y, slab_bot)) for v in it]

    ring_faces = []
    for k in range(4):
        kn = (k + 1) % 4
        ring_faces.append(bm.faces.new((ot[k], ot[kn], it[kn], it[k])))     # top deck
        ring_faces.append(bm.faces.new((ib[k], ib[kn], ob[kn], ob[k])))     # bottom face
        ring_faces.append(bm.faces.new((ob[k], ob[kn], ot[kn], ot[k])))     # outer wall
        ring_faces.append(bm.faces.new((it[k], it[kn], ib[kn], ib[k])))     # inner grate cutout wall
    for f in ring_faces:
        f.material_index = 0

    # 2. Recessed Dark Iron Storm Drain Grate (`wider sump 0.72x0.50 avoids coplanar cutout wall overlap -> ZERO z-fighting!`)
    l01_model._add_box_mat(bm, Vector((gx, gy, -0.025)), Vector((0.72, 0.50, 0.024)), mat_idx=1)
    l01_model._add_box_mat(bm, Vector((gx, gy + 0.19, -0.005)), Vector((0.66, 0.044, 0.024)), mat_idx=1)
    l01_model._add_box_mat(bm, Vector((gx, gy - 0.19, -0.007)), Vector((0.66, 0.044, 0.024)), mat_idx=1)
    l01_model._add_box_mat(bm, Vector((gx - 0.31, gy, -0.009)), Vector((0.042, 0.34, 0.022)), mat_idx=1)
    l01_model._add_box_mat(bm, Vector((gx + 0.31, gy, -0.011)), Vector((0.042, 0.34, 0.022)), mat_idx=1)
    for bi in range(7):
        bx = gx - 0.225 + bi * 0.075
        l01_model._add_box_mat(bm, Vector((bx, gy, -0.006 - bi * 0.0004)), Vector((0.024, 0.36, 0.014)), mat_idx=1)

    # 3. Scattered Autumn Leaves (`dense foreground sprinkle y=1..4.5m + non-overlapping spacing >= 0.14m -> ZERO z-fighting!`)
    leaf_rng = random.Random(108)
    placed_leaves = []
    for li in range(105):
        for _ in range(12):
            lx = leaf_rng.uniform(-half_w + 0.20, half_w - 0.20)
            ly = leaf_rng.uniform(0.85, 4.4) if li < 72 else leaf_rng.uniform(4.4, 11.5)
            if abs(lx - gx) < 0.52 and abs(ly - gy) < 0.40:
                continue
            if all((lx - px) ** 2 + (ly - py) ** 2 > 0.14 ** 2 for px, py in placed_leaves):
                break
        placed_leaves.append((lx, ly))
        res_l = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        sx = leaf_rng.uniform(0.018, 0.036)
        sy = leaf_rng.uniform(0.024, 0.052)
        sz = leaf_rng.uniform(0.004, 0.007)
        rot_m = Euler((math.radians(5.0), math.radians(-4.0), leaf_rng.uniform(0.0, math.tau))).to_matrix()
        vset = set(res_l["verts"])
        for v in res_l["verts"]:
            jx = 1.0 + leaf_rng.uniform(-0.24, 0.24)
            jy = 1.0 + leaf_rng.uniform(-0.24, 0.24)
            pt = Vector((v.co.x * sx * jx, v.co.y * sy * jy, v.co.z * sz))
            v.co = Vector((lx, ly, slab_top + 0.0012)) + (rot_m @ pt)
        m_i = 2 if (li % 2 == 0) else 3
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = m_i

    # 4. Crumpled Curbside Paper / Litter Scraps tucked tight against wall-floor corner (`NO dashed white boxes!`)
    paper_spots = [
        (-half_w + 0.14, 3.85, 0.14, 0.045, 11.0),
        (-half_w + 0.18, 3.96, 0.11, 0.038, -28.0),
        (-half_w + 0.15, 4.60, 0.12, 0.042, 6.0),
        (half_w - 0.15, 3.95, 0.13, 0.044, -15.0),
        (half_w - 0.20, 4.10, 0.09, 0.036, 36.0),
    ]
    for px, py, pw, pl, yaw in paper_spots:
        l01_model._add_box_mat(
            bm,
            Vector((px, py, slab_top + 0.0012)),
            Vector((pw, pl, 0.006)),
            mat_idx=4,
            rot=Euler((math.radians(6.0), math.radians(-4.0), math.radians(yaw))),
        )

    l01_model._finalize_bmesh("M01_FloorPavers", bm, [m_asphalt, m_dark, m_leaf_a, m_leaf_b, m_paper], col)


def _colorize_walls_and_rear(m_mortar, m_brick_a, m_brick_b, m_trim, m_door_green, m_win_dark, m_rear_wall, m_rear_trim, m_rear_lit, m_asphalt):
    # 1. Side Brick Walls (`M01_AlleyBrickWalls`)
    walls = bpy.data.objects.get("M01_AlleyBrickWalls")
    if walls and walls.data:
        # Original slots: [0=m_mortar, 1=m_trim, 2=m_dark, 3=m_glass, 4=m_brick_a, 5=m_brick_b]
        walls.data.materials[0] = m_mortar
        walls.data.materials[1] = m_trim
        walls.data.materials[2] = m_door_green
        walls.data.materials[3] = m_win_dark
        walls.data.materials[4] = m_brick_a
        walls.data.materials[5] = m_brick_b
        walls.data.materials.append(m_door_green)  # slot 6 for doorway pilaster frame
        for p in walls.data.polygons:
            c = p.center
            # Left ground doorway surround (mat 1 near x < -1.5, z < 3.0) -> forest green frame matching REF
            if p.material_index == 1 and c.x < -1.5 and c.z < 3.0:
                p.material_index = 6

    # 2. Rear Apartment (`M01_RearApartment`)
    rear = bpy.data.objects.get("M01_RearApartment")
    if rear and rear.data:
        # Original slots: [0=m_rear_mortar, 1=m_trim, 2=m_dark, 3=m_glass, 4=m_rear_a, 5=m_rear_b]
        rear.data.materials[0] = m_rear_wall
        rear.data.materials[1] = m_rear_trim
        rear.data.materials[2] = m_win_dark
        rear.data.materials[3] = m_win_dark
        rear.data.materials[4] = m_rear_wall
        rear.data.materials[5] = m_rear_wall
        rear.data.materials.append(m_rear_lit)  # slot 6 for the 2 warm lit interior windows!
        # Match t_06_8.jpg at 23.5m setback: middle-center (x~0.02, z~6.22) and bottom-right (x~1.74, z~2.25)
        for p in rear.data.polygons:
            if p.material_index == 3:
                c = p.center
                in_mid_center = abs(c.x - 0.02) < 0.60 and abs(c.z - 6.22) < 1.15
                in_bot_right = abs(c.x - 1.74) < 0.60 and abs(c.z - 2.25) < 1.15
                if in_mid_center or in_bot_right:
                    p.material_index = 6

    # 3. Cross Street Road & Single Far Curb (`exact same M02_FlatAsphalt shader -> ONE unified road color!`)
    cs = bpy.data.objects.get("M01_CrossStreet")
    if cs and cs.data:
        cs.data.materials[0] = m_asphalt
        cs.data.materials[1] = m_rear_trim
        if len(cs.data.materials) > 2:
            cs.data.materials[2] = m_brick_b


def _colorize_fixtures_and_props(m_pipe, m_box_light, m_lamp_arm, m_lamp_shade, m_lamp_bulb, m_ac_body, m_dark, m_can, m_can_rim, m_bag, m_bottle_green, m_pallet_wood, m_cardboard, m_fire_black):
    half_w = CFG.alley_width * 0.5

    # 1. Wall Fixtures & Pipes (`M01_WallFixturesAndPipes`: orig slots [0=m_prop, 1=m_dark, 2=m_glass])
    fix = bpy.data.objects.get("M01_WallFixturesAndPipes")
    if fix and fix.data:
        fix.data.materials[0] = m_pipe
        fix.data.materials[1] = m_dark
        fix.data.materials[2] = m_lamp_bulb
        fix.data.materials.append(m_box_light)    # slot 3: utility box + conduit + wall AC body
        fix.data.materials.append(m_lamp_arm)     # slot 4: black gooseneck arm
        fix.data.materials.append(m_lamp_shade)   # slot 5: deep green enamel conical shade
        for p in fix.data.polygons:
            c = p.center
            if p.material_index == 2:
                continue  # bulb stays glowing warm cream
            # Electrical utility box + adjacent conduit pipe
            if c.x < -1.2 and abs(c.y - CFG.left_box_y) < 0.55 and c.z > 1.8:
                p.material_index = 3
            # Gooseneck lamp assembly
            elif c.x < -0.9 and abs(c.y - CFG.left_lamp_y) < 0.45 and 3.55 < c.z < 4.75:
                # Shade sits near the head (`x > -half_w + 0.38 and z < 4.02`)
                if c.x > -half_w + 0.38 and c.z < 4.02:
                    p.material_index = 5
                else:
                    p.material_index = 4
            # Right wall AC unit housing
            elif c.x > 1.0 and abs(c.y - CFG.ac_unit_y) < 0.65 and c.z > 4.8:
                if p.material_index == 0:
                    p.material_index = 3

    # 2. Street Props (`M01_AlleyStreetProps`: orig slots [0=m_prop, 1=m_dark, 2=m_glass])
    props = bpy.data.objects.get("M01_AlleyStreetProps")
    if props and props.data:
        props.data.materials[0] = m_can
        props.data.materials[1] = m_can_rim
        props.data.materials[2] = m_bottle_green
        props.data.materials.append(m_bottle_green)  # slot 3: lying bottle
        props.data.materials.append(m_pallet_wood)   # slot 4: wooden pallet
        props.data.materials.append(m_cardboard)     # slot 5: cardboard boxes
        bx_f, by_f = CFG.bottle_pos
        for p in props.data.polygons:
            c = p.center
            # Standing bottle on right
            if p.material_index == 2:
                continue
            # Lying foreground bottle near grate
            if abs(c.x - bx_f) < 0.35 and abs(c.y - by_f) < 0.35 and c.z < 0.25:
                p.material_index = 3
            # Leaning wooden pallet on right
            elif c.x > 1.0 and abs(c.y - CFG.pallet_y) < 0.65:
                p.material_index = 4
            # Cardboard boxes behind pallet
            elif c.x > 1.0 and c.y >= CFG.pallet_y + 0.55 and c.z < 1.1:
                p.material_index = 5

    # 3. Crinkled Trash Bags (`M01_CrinkledBags`)
    bags = bpy.data.objects.get("M01_CrinkledBags")
    if bags and bags.data:
        bags.data.materials[0] = m_bag

    # 4. Fire Escape & Overhead Wires (`M01_FireEscapeAndWires`)
    fe = bpy.data.objects.get("M01_FireEscapeAndWires")
    if fe and fe.data:
        fe.data.materials[0] = m_fire_black


def setup(time_sec: float = 6.8):
    # Stage 2 color palette matching `t_06_8.jpg` (`2 base colour — one flat colour each`)
    m_asphalt = _make_flat_ao_mat("M02_FlatAsphalt", "#4A4E54", roughness=0.78, ao_dist=0.35, ao_darken=0.45)
    m_dark = _make_flat_ao_mat("M02_IronDark", "#1F2226", roughness=0.55, ao_dist=0.30, ao_darken=0.42)
    m_leaf_a = _make_flat_ao_mat("M02_LeafOrange", "#845026", roughness=0.72, ao_dist=0.18, ao_darken=0.55)
    m_leaf_b = _make_flat_ao_mat("M02_LeafRusset", "#6C3F1E", roughness=0.74, ao_dist=0.18, ao_darken=0.55)
    m_paper = _make_flat_ao_mat("M02_CurbPaper", "#B8B6AE", roughness=0.80, ao_dist=0.18, ao_darken=0.65)

    m_mortar = _make_flat_ao_mat("M02_BrickMortar", "#4B403C", roughness=0.88, ao_dist=0.16, ao_darken=0.58)
    m_brick_a = _make_flat_ao_mat("M02_BrickTerracottaA", "#7B3A2C", roughness=0.80, ao_dist=0.16, ao_darken=0.64)
    m_brick_b = _make_flat_ao_mat("M02_BrickTerracottaB", "#6D3226", roughness=0.82, ao_dist=0.16, ao_darken=0.64)
    m_trim = _make_flat_ao_mat("M02_StoneTrim", "#AEACA6", roughness=0.70, ao_dist=0.32, ao_darken=0.58)
    m_door_green = _make_flat_ao_mat("M02_DoorForestGreen", "#234233", roughness=0.64, ao_dist=0.32, ao_darken=0.48)
    m_win_dark = _make_flat_ao_mat("M02_WindowDarkSlate", "#1B1F25", roughness=0.30, ao_dist=0.25, ao_darken=0.55)

    m_rear_wall = _make_flat_ao_mat("M02_RearSalmonPlaster", "#BD7C6C", roughness=0.76, ao_dist=0.22, ao_darken=0.68)
    m_rear_trim = _make_flat_ao_mat("M02_RearCreamTrim", "#C0BCB4", roughness=0.68, ao_dist=0.26, ao_darken=0.68)
    m_rear_lit = _make_flat_ao_mat(
        "M02_RearWindowAmberLit", "#D89A54", roughness=0.28, ao_dist=0.22, ao_darken=0.78, emit_hex="#C68640", emit_strength=0.72
    )
    # Warm golden-amber interior variation (`zero white blowout under AgX!`)
    nt_lit = m_rear_lit.node_tree
    bsdf_lit = next(n for n in nt_lit.nodes if n.type == "BSDF_PRINCIPLED")
    tex_c = nt_lit.nodes.new("ShaderNodeTexCoord")
    noise_l = nt_lit.nodes.new("ShaderNodeTexNoise")
    noise_l.inputs["Scale"].default_value = 3.2
    noise_l.inputs["Detail"].default_value = 2.0
    nt_lit.links.new(tex_c.outputs["Object"], noise_l.inputs["Vector"])
    mix_e = nt_lit.nodes.new("ShaderNodeMix")
    mix_e.data_type = "RGBA"
    mix_e.inputs["A"].default_value = l01_model.hex_to_linear("#A8682A")
    mix_e.inputs["B"].default_value = l01_model.hex_to_linear("#E4AC62")
    nt_lit.links.new(noise_l.outputs["Fac"], mix_e.inputs["Factor"])
    nt_lit.links.new(mix_e.outputs["Result"], bsdf_lit.inputs["Emission Color"])

    m_pipe = _make_flat_ao_mat("M02_PipeGrey", "#5C6168", roughness=0.56, ao_dist=0.32, ao_darken=0.48)
    m_box_light = _make_flat_ao_mat("M02_UtilityLightGrey", "#C4C7CC", roughness=0.58, ao_dist=0.32, ao_darken=0.56)
    m_lamp_arm = _make_flat_ao_mat("M02_LampBlackArm", "#181B1F", roughness=0.48, ao_dist=0.28, ao_darken=0.45)
    m_lamp_shade = _make_flat_ao_mat("M02_LampGreenEnamel", "#234938", roughness=0.42, ao_dist=0.28, ao_darken=0.50)
    m_lamp_bulb = _make_flat_ao_mat(
        "M02_LampBulbWarm", "#FFF0CC", roughness=0.25, ao_dist=0.15, ao_darken=0.80, emit_hex="#FFE8B5", emit_strength=2.2
    )
    m_ac_body = m_box_light

    m_can = _make_flat_ao_mat("M02_TrashCanSilver", "#A0A5AC", roughness=0.48, ao_dist=0.34, ao_darken=0.48, metallic=0.15)
    m_can_rim = _make_flat_ao_mat("M02_TrashCanRim", "#B2B7BE", roughness=0.44, ao_dist=0.30, ao_darken=0.50, metallic=0.20)
    m_bag = _make_flat_ao_mat("M02_TrashBagBlack", "#16181C", roughness=0.42, ao_dist=0.35, ao_darken=0.40)
    m_bottle_green = _make_flat_ao_mat("M02_BottleEmerald", "#2E7234", roughness=0.26, ao_dist=0.22, ao_darken=0.52)
    m_pallet_wood = _make_flat_ao_mat("M02_PalletPineWood", "#9B7E57", roughness=0.76, ao_dist=0.32, ao_darken=0.48)
    m_cardboard = _make_flat_ao_mat("M02_CardboardKraft", "#86623F", roughness=0.80, ao_dist=0.32, ao_darken=0.48)
    m_fire_black = _make_flat_ao_mat("M02_FireEscapeBlack", "#141619", roughness=0.52, ao_dist=0.30, ao_darken=0.40)

    _build_stage2_asphalt_floor(m_asphalt, m_dark, m_leaf_a, m_leaf_b, m_paper)
    _colorize_walls_and_rear(m_mortar, m_brick_a, m_brick_b, m_trim, m_door_green, m_win_dark, m_rear_wall, m_rear_trim, m_rear_lit, m_asphalt)
    _colorize_fixtures_and_props(
        m_pipe, m_box_light, m_lamp_arm, m_lamp_shade, m_lamp_bulb, m_ac_body, m_dark, m_can, m_can_rim, m_bag, m_bottle_green, m_pallet_wood, m_cardboard, m_fire_black
    )


def setup_world_and_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.get("BrickAlleyWorld") or bpy.data.worlds.new("BrickAlleyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    # Pale overcast bright grey sky matching t_06_8.jpg (`2 base colour`)
    bg.inputs["Color"].default_value = l01_model.hex_to_linear("#E2E6EC")
    bg.inputs["Strength"].default_value = 1.65
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    cam_col = l01_model.ensure_collection("CAM_Rig")
    for obj in list(cam_col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    # Soft overcast canyon sky light (`real soft directional shading -> deep brick crevices & grounded props`)
    sky_sun = bpy.data.lights.new("L02_OvercastSun", type="SUN")
    sky_sun.energy = 1.45
    sky_sun.angle = math.radians(42.0)
    sky_sun.color = (0.98, 0.98, 1.0)
    sky_sun.use_shadow = True
    sun_obj = bpy.data.objects.new("L02_OvercastSun", sky_sun)
    sun_obj.rotation_euler = Vector((0.26, 0.42, -0.87)).normalized().to_track_quat("-Z", "Y").to_euler()
    cam_col.objects.link(sun_obj)

    # Broad sky slit portal spanning alley + cross street continuously (`ZERO light jump at y=15.60!`)
    sky_fill = bpy.data.lights.new("L02_SkySlitFill", type="AREA")
    sky_fill.shape = "RECTANGLE"
    sky_fill.size = 3.5
    sky_fill.size_y = 23.5
    sky_fill.energy = 740.0
    sky_fill.color = (0.95, 0.97, 1.0)
    sky_fill.use_shadow = True
    sky_obj = bpy.data.objects.new("L02_SkySlitFill", sky_fill)
    sky_obj.location = Vector((0.0, 11.5, 13.0))
    sky_obj.rotation_euler = (0.0, 0.0, 0.0)
    sky_obj.visible_glossy = False
    cam_col.objects.link(sky_obj)

    # Gentle canyon bounce so foreground dark asphalt, bottle, and left brick lower courses read cleanly
    front_fill = bpy.data.lights.new("L02_FrontBounce", type="AREA")
    front_fill.shape = "RECTANGLE"
    front_fill.size = 2.8
    front_fill.size_y = 3.4
    front_fill.energy = 125.0
    front_fill.color = (0.94, 0.95, 0.98)
    front_fill.use_shadow = False
    front_obj = bpy.data.objects.new("L02_FrontBounce", front_fill)
    front_obj.location = Vector((0.1, -1.2, 2.0))
    front_obj.rotation_euler = Vector((-0.10, 1.0, -0.18)).normalized().to_track_quat("-Z", "Y").to_euler()
    front_obj.visible_glossy = False
    cam_col.objects.link(front_obj)
