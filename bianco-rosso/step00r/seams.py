"""Finish shared by all 00R panels: shadow-black returns inside the door shut lines, and a quieter small quarter glass.
The return faces (3 mm deep, body colour) hid the gap from oblique views, so an even 3.8 mm seam looked thick in one place and vanished in another."""
import bpy
from mathutils.geometry import intersect_point_line as ipl
PAIRS = (('Door_Panel', 'Front_Fender'), ('Door_Panel', 'Rear_Quarter'))
REACH = .012                                                # a panel edge within 12 mm of its neighbour belongs to the shut line

def border(o):
    c = {}
    for p in o.data.polygons:
        for k in p.edge_keys: c.setdefault(k, []).append(p.index)
    v = [o.matrix_world @ x.co for x in o.data.vertices]
    return [(v[a], v[b], f[0]) for (a, b), f in c.items() if len(f) == 1]

def near(p, edges):
    for a, b, _ in edges:
        q, t = ipl(p, a, b); q = a + (b - a) * min(1, max(0, t))
        if (p - q).length < REACH: return True
    return False

def dark_returns(sc):
    """Slots become paint, paint, black: only faces on a shut line use the second one, whose rim is black."""
    marked = {}
    for s in 'LR':
        for pair in PAIRS:
            a, b = (sc.objects.get(f'{n}_{s}') for n in pair)
            if not a or not b: continue
            A, B = border(a), border(b)
            for o, E, F in ((a, A, B), (b, B, A)): marked.setdefault(o.name, set()).update(f for p, q, f in E if near((p + q) / 2, F))
    for n, faces in marked.items():
        o = sc.objects[n]; m = o.data.materials; th = o.modifiers['Inward return']
        assert len(m) == 2 and th.material_offset == 1 and th.material_offset_rim == 0 and not any(p.material_index for p in o.data.polygons), n
        dark = m[1]; m[1] = m[0]; m.append(dark)
        th.material_offset, th.material_offset_rim = 2, 1
        for f in faces: o.data.polygons[f].material_index = 1
    return {n: len(f) for n, f in marked.items()}

def outline(o):
    """Boundary edges of the smooth skin before its thickness is added."""
    import bmesh
    off = [m for m in o.modifiers if m.type != 'SUBSURF' and m.show_viewport]
    for m in off: m.show_viewport = False
    bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); bm = bmesh.new(); bm.from_mesh(e.to_mesh())
    r = [(o.matrix_world @ k.verts[0].co, o.matrix_world @ k.verts[1].co) for k in bm.edges if k.is_boundary]
    bm.free(); e.to_mesh_clear()
    for m in off: m.show_viewport = True
    return r

def gap(p, edges, reach=.05):
    best = (9., None)
    for a, b in edges:
        if abs(a.x - p.x) > reach or abs(a.z - p.z) > reach: continue
        q, t = ipl(p, a, b); q = a + (b - a) * min(1, max(0, t)); w = (p - q).length
        if w < best[0]: best = (w, q)
    return best

def even_seams(sc, target=.0037, fall=.085, rounds=5):
    """Smoothing rounds the door's corners off, so its gaps opened to 5-8 mm there. Ease the door skin out to an even width; right side = mirror of left."""
    L, R = sc.objects['Door_Panel_L'], sc.objects['Door_Panel_R']; V = L.data.vertices; start = [v.co.copy() for v in V]
    N = [outline(sc.objects[n]) for n in ('Front_Fender_L', 'Rear_Quarter_L') if n in sc.objects]
    E = {}
    for p in L.data.polygons:
        for k in p.edge_keys: E[k] = E.get(k, 0) + 1
    ring = [k for k, n in E.items() if n == 1]; nb = {}
    for a, b in ring: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    tip = min(V[i].co.x for i in nb) + .03                  # the thin front tip stays as built
    for _ in range(rounds):
        skin = outline(L); D = {}
        for i in nb:
            p = V[i].co
            if p.x < tip or p.z < .24: continue
            on = min((((a + b) / 2 - p).length, (a + b) / 2) for a, b in skin)[1]          # smooth edge beside this control point
            w, q = min((gap(on, n) for n in N), key=lambda g: g[0])
            if target + .0002 < w < .0095:
                d = (q - on) * ((w - target) / w); d.y *= .5; D[i] = d
        if not D: break
        S = {i: (D.get(i, V[i].co * 0) * 2 + sum((D.get(j, V[i].co * 0) for j in nb[i]), V[i].co * 0)) / (2 + len(nb[i])) for i in nb}
        S = {i: d for i, d in S.items() if d.length > 1e-6}; P = {i: V[i].co.copy() for i in S}
        for v in V:
            if v.index in S: v.co += S[v.index]; continue
            near_ = [(max(0., 1 - (P[i] - v.co).length / fall), d) for i, d in S.items()]; near_ = [(w, d) for w, d in near_ if w > 0]
            if near_: f = max(w for w, _ in near_); v.co += sum((d * w * w for w, d in near_), v.co * 0) / sum(w * w for w, _ in near_) * (f * f * (3 - 2 * f))
    L.data.update()
    from mathutils.kdtree import KDTree
    kd = KDTree(len(start))
    for i, c in enumerate(start): kd.insert((c.x, -c.y, c.z), i)
    kd.balance()
    for v in R.data.vertices:
        _, i, d = kd.find(v.co); assert d < 1e-5, d
        c = V[i].co; v.co = (c.x, -c.y, c.z)
    R.data.update()
    W = [gap((a + b) / 2, n)[0] * 1000 for a, b in outline(L) for n in N if (a.x + b.x) / 2 > tip and (a.z + b.z) / 2 > .25]; W = [w for w in W if w < 9.5]
    return round(min(W), 2), round(max(W), 2), round(max((v.co - s).length for v, s in zip(V, start)) * 1000, 2)

def quiet_glass(sc, ior=1.05):
    """The small glass mirrored the white buttress as a hard-edged pale patch; same tint, lower surface reflection."""
    G = [o for o in sc.objects if o.name.startswith('Rear_Side_Glass_')]
    if not G: return
    m = G[0].data.materials[0].copy(); m.name = 'Glass | quarter tinted'
    next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['IOR'].default_value = ior
    for o in G: o.data.materials[0] = m
