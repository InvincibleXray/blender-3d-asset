"""System-python helpers for stage geometry (mm). Loads earlier stage geometry modules safely."""
import sys, importlib.util, json
from math import sqrt, sin, cos, pi
from pathlib import Path
CAR = Path(__file__).resolve().parents[1]
MID = 2260.0

def load_step(folder, name, file='geometry.py'):
    """Import stepXX/geometry.py with its own config (no clash with the caller's config)."""
    folder = CAR / folder
    saved = sys.modules.pop('config', None)
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location(name, folder / file)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        sys.path.remove(str(folder))
        sys.modules.pop('config', None)
        if saved is not None:
            sys.modules['config'] = saved
    return m

def lerp(a, b, t): return a + (b - a) * t
def smooth(t):
    t = min(1., max(0., t)); return t * t * (3 - 2 * t)
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    L = sqrt(dot(a, a)); return mul(a, 1 / L)
def interp(table, x, k=1):
    """Piecewise-linear lookup in a list of tuples sorted by element 0."""
    if x <= table[0][0]:
        return table[0][k]
    for a, b in zip(table, table[1:]):
        if x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0]); return a[k] + (b[k] - a[k]) * t
    return table[-1][k]
def catmull(pts, n):
    """Smooth polyline through pts (tuples), n samples, centripetal-free uniform Catmull-Rom."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    segs = len(pts) - 1
    for k in range(n):
        t = k / (n - 1) * segs
        i = min(int(t), segs - 1); u = t - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(tuple(.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    return out
def resample(poly, n):
    """Arc-length resample of a polyline to n points."""
    L = [0.]
    for a, b in zip(poly, poly[1:]):
        L.append(L[-1] + sqrt(dot(sub(b, a), sub(b, a))))
    out = []
    for k in range(n):
        d = L[-1] * k / (n - 1)
        i = max(0, min(len(L) - 2, next((j for j in range(len(L) - 1) if L[j + 1] >= d), len(L) - 2)))
        t = 0 if L[i + 1] == L[i] else (d - L[i]) / (L[i + 1] - L[i])
        out.append(tuple(lerp(a, b, t) for a, b in zip(poly[i], poly[i + 1])))
    return out
def mirror_rows(rows):
    return [[(x, -y, z) for x, y, z in r] for r in rows]
def blender(p):
    return (round((p[0] - MID) / 1000, 7), round(p[1] / 1000, 7), round(p[2] / 1000, 7))

def write(root, stage, grids, curves, extra=None, thick=None):
    """grids: name -> (rows, thickness_mm); curves: name -> (points or [splines], closed, r_mm).
    Writes assets/parts.json (Blender, metres) and assets/parts.sculta (mm), returns part count."""
    data = {'grids': {k: [[blender(p) for p in r] for r in v[0]] for k, v in grids.items()},
            'curves': {}, 'extra': extra or {}}
    f = lambda p: f'({p[0] - MID:.3f},{p[1]:.3f},{p[2]:.3f})'
    lines = ['units("mm")', f'# {stage} parts (station - {MID:.0f}, y, z)']
    for k, (rows, t) in grids.items():
        lines.append(f'{k} = sheet([' + ','.join('[' + ','.join(f(p) for p in r) + ']' for r in rows) + f'], t={t})')
    for k, (pts, closed, r) in curves.items():
        splines = pts if pts and isinstance(pts[0][0], (list, tuple)) else [pts]
        data['curves'][k] = {'splines': [[blender(p) for p in sp] for sp in splines], 'closed': closed, 'r': r}
        for j, sp in enumerate(splines):
            lines.append(f'{k}{"_" + str(j) if len(splines) > 1 else ""} = tube([' + ','.join(f(p) for p in sp) + f'], r={r}, closed={"true" if closed else "false"})')
    (root / 'assets').mkdir(exist_ok=True)
    (root / 'assets/parts.json').write_text(json.dumps(data))
    (root / 'assets/parts.sculta').write_text('\n'.join(lines) + '\n')
    return len(grids) + sum(len(c['splines']) for c in data['curves'].values())

# ---- outline rings (added at 0M): frames that follow a polygon, one half, mirrored on y = 0
def offset_poly(P, w):
    """Offset a half outline (a, y) to its inside; both ends sit on the centre line y = 0 and stay there."""
    N = []
    for a, b in zip(P, P[1:]):
        t = unit((b[0] - a[0], b[1] - a[1])); N.append((t[1], -t[0]))
    out = []
    for i, p in enumerate(P):
        n1, n2 = N[max(i - 1, 0)], N[min(i, len(N) - 1)]
        if i == 0: n1 = (n2[0], -n2[1])
        if i == len(P) - 1: n2 = (n1[0], -n1[1])
        k = w / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((p[0] + (n1[0] + n2[0]) * k, p[1] + (n1[1] + n2[1]) * k))
    for i in (0, -1):
        out[i] = (out[i][0], 0.)
    return out
def dense_lines(Ps, corners, step=60., tight=3.):
    """Sample several matching outlines at the same fractions; extra samples hug the listed corner indices."""
    res = [[] for _ in Ps]
    for i in range(len(Ps[0]) - 1):
        L = sqrt(sum((a - b) ** 2 for a, b in zip(Ps[0][i], Ps[0][i + 1])))
        ts = [0.] + ([tight / L] if i in corners else [])
        m = max(1, round(L / step))
        ts += [k / m for k in range(1, m)] + ([1 - tight / L] if i + 1 in corners else [])
        for t in ts:
            for r, P in zip(res, Ps):
                r.append(tuple(lerp(a, b, t) for a, b in zip(P[i], P[i + 1])))
    for r, P in zip(res, Ps):
        r.append(tuple(P[-1]))
    return res
def spread(knots, n, tight):
    """Stations through all knots with extra ones hugging each knot."""
    L, out = knots[-1] - knots[0], [knots[0]]
    for a, b in zip(knots, knots[1:]):
        m = max(1, round(n * (b - a) / L))
        out += [a + tight] + [lerp(a, b, k / m) for k in range(1, m)] + [b - tight, b]
    return out
def edge_flange(path, normals, depths):
    """Rows for a turned-in edge: each path point, then the point moved inward by each depth."""
    return [[p] + [add(p, mul(n, -d)) for d in depths] for p, n in zip(path, normals)]

# ---- closed sections for lofted solids (added at 0P)
def rounded(poly, r, n=5, mid=2):
    """Closed polygon (2D or 3D points) with soft corners: n points per corner, mid points on each edge.
    The ring starts at the middle point of corner 0. r: one radius or one per corner."""
    m, out = len(poly), []
    rs = r if isinstance(r, (list, tuple)) else [r] * m
    cs = []
    for i, p in enumerate(poly):
        a, b = sub(poly[i - 1], p), sub(poly[(i + 1) % m], p)
        la, lb = sqrt(dot(a, a)), sqrt(dot(b, b))
        e, f = add(p, mul(a, min(rs[i], .45 * la) / la)), add(p, mul(b, min(rs[i], .45 * lb) / lb))
        cs.append([tuple((1 - t) ** 2 * x + 2 * t * (1 - t) * y + t * t * z for x, y, z in zip(e, p, f)) for t in [k / (n - 1) for k in range(n)]])
    for i, c in enumerate(cs):
        d = cs[(i + 1) % m][0]
        out += c + [tuple(lerp(x, y, (k + 1) / (mid + 1)) for x, y in zip(c[-1], d)) for k in range(mid)]
    h = n // 2
    return out[h:] + out[:h]
def ring_inset(ring, d):
    """Planar-ish closed ring moved d mm inward (toward its own inside), point count kept."""
    c = mul(tuple(sum(p[k] for p in ring) for k in range(3)), 1 / len(ring))
    N = (0., 0., 0.)
    for a, b in zip(ring, ring[1:] + ring[:1]): N = add(N, cross(sub(a, c), sub(b, c)))
    N, out = unit(N), []
    L = len(ring)
    for i, p in enumerate(ring):
        e1, e2 = unit(sub(p, ring[i - 1])), unit(sub(ring[(i + 1) % L], p))
        n1, n2 = cross(N, e1), cross(N, e2)
        k = d / max(.35, 1 + dot(n1, n2))
        out.append(add(p, mul(add(n1, n2), k)))
    return out
def loft_data(rings, caps=(True, True)):
    return {'rings': [[blender(p) for p in r] for r in rings], 'caps': list(caps)}
def mirror_loft(L):
    return {'rings': [[(x, -y, z) for x, y, z in r] for r in L['rings']], 'caps': L['caps'], 'loop': L.get('loop', False)}
