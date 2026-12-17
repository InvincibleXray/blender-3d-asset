"""Bake the foreground pool's four-second height field from GN first hits."""
import bpy
import numpy as np

W, H = 384, 288
COLS, ROWS = 8, 12
LOOP = COLS * ROWS
PPM = 160
X0, Y0 = -1.25, 1.0


def collisions(rain, t, since, strength):
    """Read each particle's two paths once, including hits either side of frame 1."""
    tree = t.nt
    before = set(tree.nodes)
    out = next(n for n in tree.nodes if n.type == "GROUP_OUTPUT").inputs[0]
    old = out.links[0].from_socket
    gi = next(n for n in tree.nodes if n.type == "GROUP_INPUT")
    ray = next(n for n in tree.nodes if n.bl_idname == "GeometryNodeRaycast")
    points = t.n("GeometryNodePoints", {"Count": gi.outputs["Count"], "Position": ray.outputs["Hit Position"]})
    data = t.out(t.n("GeometryNodePointsToVertices", {"Points": t.out(points)}))
    for name, value in (("age", since), ("strength", strength)):
        data = t.out(t.n("GeometryNodeStoreNamedAttribute",
                    {"Geometry": data, "Name": name, "Value": value}, data_type="FLOAT", domain="POINT"))
    tree.links.new(data, out)
    scene = bpy.context.scene
    start = scene.frame_current
    events = []
    try:
        for frame in (1, 49):
            scene.frame_set(frame)
            ev = rain.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = ev.to_mesh()
            try:
                age = mesh.attributes["age"].data
                intensity = mesh.attributes["strength"].data
                for i, v in enumerate(mesh.vertices):
                    x, y, z = rain.matrix_world @ v.co
                    if abs(z-.002) > .0005 or ((x+.04)/1.16)**2 + ((y-1.78)/.96)**2 > 1:
                        continue
                    when = (frame - 1 - LOOP/2 * age[i].value) % LOOP
                    events.append((x, y, when, intensity[i].value))
            finally:
                ev.to_mesh_clear()
    finally:
        tree.links.new(old, out)
        for node in set(tree.nodes) - before:
            tree.nodes.remove(node)
        scene.frame_set(start)
    if not events:
        raise RuntimeError("No rain hits recorded in foreground water")
    return events


def height_field(events, fps):
    # Work in metres. Multiple low-amplitude wave packets interfere linearly.
    field = np.zeros((LOOP, H, W), np.float32)
    for x, y, birth, size in events:
        cx, cy = (x-X0)*PPM-.5, (y-Y0)*PPM-.5
        left, right = max(0, int(cx)-35), min(W, int(cx)+36)
        bottom, top = max(0, int(cy)-35), min(H, int(cy)+36)
        if left>=right or bottom>=top:
            continue
        dy, dx = np.ogrid[bottom:top, left:right]
        dx, dy = (dx-cx)/PPM, (dy-cy)/PPM
        r = np.hypot(dx, dy)
        # Small disturbances ride a shared, uneven water surface.
        r *= 1 + .036*np.sin(28*(dx+x)+14*(dy+y)) + .028*np.cos(36*(dy+y))
        amp = .028 + .37 * (1-size)**6
        for frame in range(int(birth)+1, int(birth)+16):
            age = (frame-birth)/fps
            d = r - .008 - (.39-.11*size)*age
            envelope = np.exp(-np.square((d+.009)/(.019+.036*age)))
            fade = min(1., age*40) * np.exp(-4.1*age) * max(0., 1-(age/.62)**3)
            field[frame % LOOP, bottom:top, left:right] += (
                amp * fade * envelope * np.cos(d * (156+33*size)))
    field *= np.clip(np.minimum(np.arange(H), np.arange(H)[::-1])/8., 0, 1)[None,:,None]
    field *= np.clip(np.minimum(np.arange(W), np.arange(W)[::-1])/8., 0, 1)[None,None,:]
    return field


def packed_map(rain, t, since, strength, fps):
    events = collisions(rain, t, since, strength)
    field = height_field(events, fps)
    tiles = field.reshape(ROWS, COLS, H, W).transpose(0,2,1,3).reshape(ROWS*H, COLS*W)
    pixels = np.empty((*tiles.shape, 4), np.float32)
    pixels[:,:,:3] = np.clip(.5 + tiles[:,:,None], 0., 1.)
    pixels[:,:,3] = 1.
    im = bpy.data.images.new("M07_ImpactHeights", width=W*COLS, height=H*ROWS, alpha=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    im.pack()
    im["pool_hits"] = len(events)
    print("RAIN_HITS",len(events),"peak",float(abs(field).max()))
    return im


def sample(t, pos, clock, image):
    xy = t.n("ShaderNodeSeparateXYZ", {0: pos})
    def coord(key, start, span, index, count):
        part = t.out(t.n("ShaderNodeMapRange", {"Value": xy.outputs[key], "From Min": start,
                      "From Max": start+span, "To Min": 0., "To Max": 1.}))
        part = t.math("MAXIMUM", .004, t.math("MINIMUM", .996, part))
        return t.math("DIVIDE", t.math("ADD", index, part), count)
    x = coord("X", X0, W/PPM, t.math("FLOORED_MODULO", clock, COLS), COLS)
    y = coord("Y", Y0, H/PPM, t.math("FLOOR", t.math("DIVIDE", clock, COLS)), ROWS)
    uv = t.out(t.n("ShaderNodeCombineXYZ", {"X": x, "Y": y}))
    tex = t.n("ShaderNodeTexImage", {"Vector": uv}, image=image, interpolation="Cubic", extension="EXTEND")
    tex.label = "Pool impacts / 96 frames"
    return t.out(tex, "Color")
