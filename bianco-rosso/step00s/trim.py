"""00S door closures: the pieces you only see with a door open. Left side is built, right side is its mirror."""
import bpy, bmesh
import numpy as np
from mathutils import Vector

def loop(o):
    """Longest boundary loop of the panel surface, without its thickness."""
    keep = [(m, m.show_viewport) for m in o.modifiers if m.type not in ('SUBSURF', 'MIRROR')]
    for m, _ in keep: m.show_viewport = False
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); e.to_mesh_clear()
    for m, v in keep: m.show_viewport = v
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    left = {x for x in bm.edges if x.is_boundary}; best = []
    while left:
        ed = left.pop(); a, b = ed.verts; path = [a, b]
        while True:
            n = next((x for x in path[-1].link_edges if x in left), None)
            if n is None: break
            left.discard(n); path.append(n.other_vert(path[-1]))
        if len(path) > len(best): best = path
    M = o.matrix_world; p = np.array([M @ v.co for v in best]); bm.free()
    if np.linalg.norm(p[0] - p[-1]) < 1e-4: p = p[:-1]
    x, z = p[:, 0], p[:, 2]                                                   # same turning direction for every loop
    if np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z) < 0: p = p[::-1]
    return p

def resample(p, n, corners):
    """n points per side between the loop points nearest to four corners (x, z)."""
    k = [int(np.argmin(np.hypot(p[:, 0] - cx, p[:, 2] - cz))) for cx, cz in corners]; out = []
    for a, b in zip(k, k[1:] + k[:1]):
        s = p[a:b + 1] if b > a else np.vstack([p[a:], p[:b + 1]])
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]; t = np.linspace(0, d[-1], n + 1)[:-1]
        out.append(np.stack([np.interp(t, d, s[:, i]) for i in range(3)], 1))
    return np.vstack(out)

def sheet(name, rows, mat, col, closed=False, thick=.002):
    for s, sy in (('L', 1), ('R', -1)):
        R = np.array(rows, float) * (1, sy, 1); m, n = R.shape[:2]; J = n if closed else n - 1
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(J)]
        me = bpy.data.meshes.new(f'{name}_{s}'); me.from_pydata([tuple(p) for p in R.reshape(-1, 3)], [], f if sy > 0 else [q[::-1] for q in f])
        me.materials.append(mat); me.shade_smooth(); o = bpy.data.objects.new(me.name, me); col.objects.link(o); o['stage'] = '00S'
        me.set_sharp_from_angle(angle=.6)
        so = o.modifiers.new('Thickness', 'SOLIDIFY'); so.thickness = thick; so.offset = 0

def raise_card(o, bottom=.262, top=.40, front=-.775):
    """The card's lower edge swept through the sill and its front edge through the jamb: ease both inwards."""
    inv = o.matrix_world.inverted(); M = o.matrix_world
    P = [M @ v.co for v in o.data.vertices]; z0 = min(p.z for p in P); x0 = min(p.x for p in P)
    for v, p in zip(o.data.vertices, P):
        if p.z < top: p.z = top - (top - p.z) * (top - bottom) / (top - z0)
        if p.x < -.45: p.x = -.45 - (-.45 - p.x) * (-.45 - front) / (-.45 - x0)
        v.co = inv @ p

def widen_arch(o, outer=.93, inner=.65, new=.545):
    """Room behind the front wheel so it can steer 26 degrees."""
    M = o.matrix_world; inv = M.inverted()
    for v in o.data.vertices:
        p = M @ v.co; a = abs(p.y); p.y = (outer - (outer - a) * (outer - new) / (outer - inner)) * (1 if p.y > 0 else -1); v.co = inv @ p

def clear_tyre(o, start=-1.62, keep=.78):
    """Pull the splitter's rear corners 22 mm forward: the steered tyre swept through them."""
    M = o.matrix_world; inv = M.inverted()
    for v in o.data.vertices:
        p = M @ v.co
        if p.x > start and abs(p.y) > .60: p.x = start + (p.x - start) * keep; v.co = inv @ p

def build(sc):
    O = sc.objects; M = bpy.data.materials; col = bpy.data.collections.new('00S  |  Door closures'); sc.collection.children.link(col)
    for s in 'LR': raise_card(O[f'Door_Card_{s}'])
    for s in 'LR': widen_arch(O[f'Front_Liner_{s}']); widen_arch(O[f'Front_Liner_Wall_{s}'])
    for n in ('Splitter', 'Accent'): clear_tyre(O[n])
    bpy.context.view_layer.update()
    skin, card = loop(O['Door_Panel_L']), loop(O['Door_Card_L'])
    box = lambda p: [(p[:, 0].min(), p[:, 2].min()), (p[:, 0].max(), p[:, 2].min()), (p[:, 0].max(), p[:, 2].max()), (p[:, 0].min(), p[:, 2].max())]
    a, b = resample(skin, 60, box(skin)), resample(card, 60, box(card))
    k = np.interp(a[:, 0], [-.90, -.70], [.22, .06])[:, None]                # further back at the front, where the door tucks behind the fender
    a = a + (b - a) * k; a[:, 1] += .006
    a[:, 0] += .035 * np.interp(a[:, 0], [-.80, -.70], [1, 0])
    sheet('Door_Edge', [a, a + (b - a) * .45 + (0, .012, 0), b], M['Trim | satin black'], col, closed=True)
    q = loop(O['Rear_Quarter_L']); z = np.linspace(.405, .815, 24); post = []
    for h in z:                                                               # leading edge of the quarter at each height
        k = q[np.abs(q[:, 2] - h) < .012]; k = k[k[:, 0] < .75]; e = k[np.argmin(k[:, 0])]
        post.append([(e[0] + .012, e[1] + .012, h), (e[0] + .022, -.865, h), (e[0] + .022, -.80, h), (.47, -.785, h)])
    sheet('B_Post', post, M['Trim | satin black'], col)
    sheet('A_Post', [[(-.855, -.885, h), (-.808, -.885, h), (-.802, -.77, h), (-.845, -.762, h)] for h in np.linspace(.19, .66, 12)], M['Trim | satin black'], col)
    x = np.linspace(-.80, .45, 40)
    sheet('Sill_Tread', [[(t, -.868, .210) for t in x], [(t, -.86, .215) for t in x], [(t, -.80, .222) for t in x], [(t, -.785, .20) for t in x]], M['Cabin | satin graphite'], col)
    return col
