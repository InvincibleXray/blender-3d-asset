"""Step 00G surfaces as point grids (mm): windscreen, frame (A-pillars + header), cowl, seal, roof guides.

The same grids become (1) Sculta sheets/tubes for the watertight check (assets/glasshouse.sculta) and
(2) Blender quad control skins with Subsurf + Solidify, exactly like the approved 0B panels.
"""
from math import cos, sin, pi, sqrt
from pathlib import Path
import json
from config import *
root = Path(__file__).resolve().parent

# ---------------------------------------------------------------- 0B bonnet trailing edge (panels.py)
def bonnet_s(y):
    return 868 + 219 * (min(abs(y), 779) / 779) ** 2.5
def bonnet_z(x, y):
    y = abs(y)
    return 374 + .59 * x - .00016 * x * x - 5 * (y / 600) ** 2 - .096 * max(y - 430, 0) * (x / 1087) ** 1.15
# 0B fender inner edge (its section start points, step00b/panels.py) + the 0B shut gap
FENDER_EDGE = [(1087, 782.8, 784.4), (1128, 792, 797), (1206, 803, 794), (1292, 818, 782), (1390, 842, 755)]
GAP = 3.8

def interp(table, s, k=1):
    for a, b in zip(table, table[1:]):
        if s <= b[0]:
            t = max(0., (s - a[0]) / (b[0] - a[0]))
            return a[k] + (b[k] - a[k]) * t
    return table[-1][k]

# ---------------------------------------------------------------- centreline profile Zc(s)
def _bez(p, s):
    (s0, z0), (s1, z1), (s2, z2) = p
    lo, hi = 0., 1.
    for _ in range(50):
        t = (lo + hi) / 2
        if (1 - t) ** 2 * s0 + 2 * t * (1 - t) * s1 + t * t * s2 < s:
            lo = t
        else:
            hi = t
    return (1 - t) ** 2 * z0 + 2 * t * (1 - t) * z1 + t * t * z2
SEGMENTS = [GLASS_PROFILE, ROOF_PROFILE[:3], ROOF_PROFILE[2:]]
def Zc(s):
    g = GLASS_PROFILE
    if s < g[0][0]:
        return g[0][1] + (s - g[0][0]) * (g[1][1] - g[0][1]) / (g[1][0] - g[0][0])
    for seg in SEGMENTS:
        if s <= seg[2][0]:
            return _bez(seg, s)
    r = ROOF_PROFILE
    return r[-1][1] + (s - r[-1][0]) * (r[-1][1] - r[-2][1]) / (r[-1][0] - r[-2][0])

def lerp(a, b, t):
    return a + (b - a) * t
def smooth(t):
    t = min(1., max(0., t))
    return t * t * (3 - 2 * t)

S_HEAD = GLASS_PROFILE[2][0]
def crown(y, u):
    return lerp(*CROWN, min(1., max(0., u))) * y * y + CROWN_Q * (y / GLASS_HALF[0]) ** 4
def s_base(y):
    return bonnet_s(y) + COWL_DEPTH
def s_head(y):
    return S_HEAD + HEADER_SWEEP * (y / GLASS_HALF[1]) ** 2
def u_of(s, y):
    """Glass row parameter of a point (extends past 0..1 for the frame and roof)."""
    b, h = s_base(y), s_head(y)
    return (s - b) / (h - b)
def F(s, y):
    """Outer surface: glass, extended over the frame and the roof."""
    return Zc(s) - crown(y, u_of(s, y))

# ---------------------------------------------------------------- windscreen grid
SLANT = 1010.0
RB, RH = CORNER_R[0] / SLANT, CORNER_R[1] / SLANT
def half_raw(u):
    return lerp(*GLASS_HALF, u) + GLASS_BOW * sin(pi * min(1., max(0., u)))
def half(u):
    w = half_raw(u)
    if u < RB:
        w -= CORNER_R[0] * (1 - sqrt(max(0., 1 - ((RB - u) / RB) ** 2)))
    if u > 1 - RH:
        w -= CORNER_R[1] * (1 - sqrt(max(0., 1 - ((u - 1 + RH) / RH) ** 2)))
    return w
NU, NV = 44, 30
U = sorted(set([.5 - .5 * cos(pi * k / NU) for k in range(NU + 1)] + [RB, 1 - RH]))
V = [sin(pi / 2 * (2 * j / NV - 1)) for j in range(NV + 1)]
def glass_point(u, v):
    y = v * half(u)
    s = lerp(s_base(y), s_head(y), u)
    return (s, y, F(s, y))
glass = [[glass_point(u, v) for v in V] for u in U]
K0 = U.index(RB)

# ---------------------------------------------------------------- helpers on the surface
def normal(s, y):
    e = .5
    fs = (F(s + e, y) - F(s - e, y)) / (2 * e)
    fy = (F(s, y + e) - F(s, y - e)) / (2 * e)
    n = (-fs, -fy, 1.)
    L = sqrt(sum(c * c for c in n))
    return tuple(c / L for c in n)
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    L = sqrt(sum(c * c for c in a))
    return mul(a, 1 / L)

# Closed boundary loop: base L->R, right side up, header R->L, left side down
NR = len(U)
loop = [glass[0][j] for j in range(NV + 1)] + [glass[i][NV] for i in range(1, NR)] \
     + [glass[NR - 1][j] for j in range(NV - 1, -1, -1)] + [glass[i][0] for i in range(NR - 2, 0, -1)]
centre = (sum(p[0] for p in loop) / len(loop), 0.)
def outward(path, i, closed=True):
    """In-surface outward direction at path[i] (away from the glass centre)."""
    a = path[(i - 1) % len(path)] if closed or i > 0 else path[i]
    b = path[(i + 1) % len(path)] if closed or i < len(path) - 1 else path[i]
    p = path[i]
    t = unit(sub(b, a))
    n = normal(p[0], p[1])
    o = unit(cross(t, n))
    if (p[0] - centre[0]) * o[0] + p[1] * o[1] < 0:
        o = mul(o, -1)
    return o, n
def on_surface(p, lift=0.):
    return (p[0], p[1], F(p[0], p[1]) + lift)

def offset_loop(path, d, lift, closed=True):
    out = []
    for i, p in enumerate(path):
        o, n = outward(path, i, closed)
        q = add(p, mul(o, d))
        out.append(on_surface(q, lift))
    return out

SEAL_OUT = SEAL_CLEAR + SEAL_R
seal = []
for i, p in enumerate(loop):
    o, n = outward(loop, i)
    seal.append(add(add(p, mul(o, SEAL_OUT)), mul(n, 1.0 - SEAL_R)))   # bead top 1.0 above the glass
EDGE = SEAL_OUT + SEAL_R + FRAME_CLEAR                                # glass edge -> frame/cowl edge

# ---------------------------------------------------------------- frame: left foot -> pillar -> header -> right foot
left = [glass[i][0] for i in range(K0, NR)]
inner_path = left + [glass[NR - 1][j] for j in range(1, NV)] + [glass[i][NV] for i in range(NR - 1, K0 - 1, -1)]
inner = offset_loop(inner_path, EDGE, FLUSH, closed=False)

CORNER_ZONE = 1 - 1.6 * RH          # rows above this u turn the pillar into the header
def frame_rows():
    n_left, n = len(left), len(inner)
    outer = []
    for i, p in enumerate(inner):
        o, _ = outward(inner, i, closed=False)
        o = unit((o[0], o[1], 0.))
        side = i < n_left or i >= n - n_left
        if side:
            u = U[K0 + (i if i < n_left else n - 1 - i)]
            w, roll = lerp(*PILLAR_WIDTH, u), lerp(*PILLAR_ROLL, u)
        else:
            u, w, roll = 1., HEADER_DEPTH, 0.
        q = add(p, mul(o, w))
        outer.append([q, roll, side, u])
    # Header corners: the pillar's outer line runs straight on to a crisp corner K, then along the header edge.
    corners = []
    for sgn, idx in ((-1, list(range(n_left))), (1, list(range(n - 1, n - 1 - n_left, -1)))):
        zone = [i for i in idx if outer[i][3] > CORNER_ZONE]
        a0, a1 = outer[zone[0] - (1 if sgn < 0 else -1)][0], outer[zone[0] - (3 if sgn < 0 else -3)][0]
        h = outer[n_left if sgn < 0 else n - 1 - n_left][0]
        d = unit(sub(a0, a1))
        K = add(a0, mul(d, (h[0] - a0[0]) / d[0]))
        roll0 = outer[zone[0]][1]
        for m, i in enumerate(zone):
            t = (m + 1) / (len(zone) + 1)
            q = (lerp(a0[0], K[0], 2 * t), lerp(a0[1], K[1], 2 * t), 0) if t < .5 else \
                (lerp(K[0], h[0], 2 * t - 1), lerp(K[1], h[1], 2 * t - 1), 0)
            outer[i][0], outer[i][1] = q, roll0 * (1 - t)
        corners.append((K[0], K[1], F(K[0], K[1]) - roll0 * .5))
    rows = []
    for (q, roll, side, u), p in zip(outer, inner):
        zo = F(q[0], q[1]) - roll
        # Foot: a long landing on the 0B fender inner edge (shoulder) with the 0B shut gap
        land = smooth((FOOT_END - p[0]) / FOOT_BLEND) if side else 0.
        if land > 0:
            sgn = 1 if p[1] > 0 else -1
            fs = max(q[0], FENDER_EDGE[1][0])
            fy, fz = interp(FENDER_EDGE, fs, 1) - GAP, interp(FENDER_EDGE, fs, 2)
            q = (lerp(q[0], fs, land), lerp(q[1], sgn * fy, land), 0.)
            zo = lerp(zo, fz, land)
        zi = p[2]
        row = []
        for f in (0, .06, .18, .34, .5, .66, .8, .91, 1.):
            x = (lerp(p[0], q[0], f), lerp(p[1], q[1], f))
            # follow the surface; correct the ends linearly; a small crown makes the pillar read rounded
            z = F(*x) + (zi - F(p[0], p[1])) * (1 - f) + (zo - F(q[0], q[1])) * f
            z += (2.2 if side else 0.) * sin(pi * f) * (1 - land)
            row.append((x[0], x[1], z))
        rows.append(row)
    return rows, corners
frame, CORNERS = frame_rows()

# ---------------------------------------------------------------- cowl: under the bonnet lip -> glass base
def cowl_rows():
    back_path = [glass[i][0] for i in range(K0, 0, -1)] + [glass[0][j] for j in range(NV + 1)] \
              + [glass[i][NV] for i in range(1, K0 + 1)]
    back = offset_loop(back_path, EDGE, .2, closed=False)
    rows = []
    for b in back:
        rows.append(_cowl_row(b))
    # close the corner between the bonnet corner and the pillar foot
    for end in (frame[0], frame[-1]):
        sgn = 1 if end[0][1] > 0 else -1
        foot = end[-1]
        y = sgn * (abs(foot[1]) - 1.5)
        b = (foot[0] - 5, y, foot[2] - PANEL_T - 4.5)
        rows.insert(0 if sgn < 0 else len(rows), _cowl_row(b))
    # one row per y: the corner arc's first point faces sideways and repeats its neighbour's y
    # Build the left half and mirror it, so both sides drop the same rows.
    keep = [rows[0]]
    for r in rows[1:]:
        if r[0][1] > 1e-6:
            break
        if r[0][1] - keep[-1][0][1] > 2.:
            keep.append(r)
    assert abs(keep[-1][0][1]) < 1e-6, 'cowl needs a centre row'
    return keep + [[(x, -y, z) for x, y, z in r] for r in reversed(keep[:-1])]
def _cowl_row(b):
    y = b[1]
    fs = bonnet_s(y) - 8
    front = (fs, y, bonnet_z(fs, y) - 7)
    return [(lerp(front[0], b[0], f), y, lerp(front[2], b[2], f) - 2.5 * sin(pi * f)) for f in (0, .2, .4, .6, .8, 1.)]
cowl = cowl_rows()

# ---------------------------------------------------------------- pillar foot end seals
def foot_seal(row, nxt):
    """Rubber bead along the front edge of a pillar foot, from the windscreen seal to the fender."""
    pts = []
    for p, q in zip(row[1:-1], nxt[1:-1]):
        d = unit((p[0] - q[0], p[1] - q[1], 0.))
        pts.append((p[0] + d[0] * (SEAL_R + .9), p[1] + d[1] * (SEAL_R + .9), p[2] - 1.2))
    return pts
foot_seals = {'Pillar_Foot_Seal_L': foot_seal(frame[0], frame[1]), 'Pillar_Foot_Seal_R': foot_seal(frame[-1], frame[-2])}

# ---------------------------------------------------------------- roof outline guides (for 0H)
def roof_edge_y(s):
    return interp(ROOF_EDGE, s, 1)
def guides():
    s0 = CORNERS[0][0]                              # crisp outer corner of the left header
    ss = [s0 + (ROOF_EDGE[-1][0] - s0) * k / 40 for k in range(41)]
    roll = PILLAR_ROLL[1] * .5
    side_l = [(s, -roof_edge_y(s), F(s, roof_edge_y(s)) - roll) for s in ss]
    ye = ROOF_EDGE[-1][1]
    rear = [(ROOF_EDGE[-1][0] - 25 * (1 - (y / ye) ** 2), y, 0.) for y in [-ye + 2 * ye * k / 20 for k in range(1, 20)]]
    rear = [(s, y, F(s, y) - roll * (y / ye) ** 2) for s, y, _ in rear]
    side_r = [(s, -y, z) for s, y, z in reversed(side_l)]
    outline = side_l + rear + side_r
    hs = frame[len(inner) // 2][-1][0]
    crown_line = [(s, 0., F(s, 0.)) for s in [hs + (ROOF_EDGE[-1][0] - 25 - hs) * k / 40 for k in range(41)]]
    return outline, crown_line
outline, crown_line = guides()

# ---------------------------------------------------------------- outputs
def blender(p):
    return (round((p[0] - MID) / 1000, 7), round(p[1] / 1000, 7), round(p[2] / 1000, 7))
def build():
    grids = {'Windscreen': glass, 'Greenhouse_Frame': frame, 'Cowl': cowl}
    curves = {'Windscreen_Seal': (seal, True), **{k: (v, False) for k, v in foot_seals.items()}, 'Roof_Outline_Guide': (outline, False), 'Roof_Crown_Guide': (crown_line, False)}
    data = {'grids': {k: [[blender(p) for p in r] for r in v] for k, v in grids.items()},
            'curves': {k: {'points': [blender(p) for p in pts], 'closed': c} for k, (pts, c) in curves.items()},
            'u': U, 'v': V}
    (root / 'assets/grids.json').write_text(json.dumps(data))
    f = lambda p: f'({p[0] - MID:.3f},{p[1]:.3f},{p[2]:.3f})'
    lines = ['units("mm")', f'# {STAGE} windscreen, frame, cowl, seal and roof guides (station - {MID:.0f}, y, z)']
    for k, v in grids.items():
        t = GLASS_T if k == 'Windscreen' else PANEL_T
        lines.append(f'{k} = sheet([' + ','.join('[' + ','.join(f(p) for p in r) + ']' for r in v) + f'], t={t})')
    for k, (pts, c) in curves.items():
        r = GUIDE_R if 'Guide' in k else SEAL_R
        lines.append(f'{k} = tube([' + ','.join(f(p) for p in pts) + f'], r={r}, closed={"true" if c else "false"})')
    (root / 'assets/glasshouse.sculta').write_text('\n'.join(lines) + '\n')
    return len(grids) + len(curves)

if __name__ == '__main__':
    print(build(), 'parts')
    print('glass rows', NR, 'K0', K0, 'base corner', [round(c) for c in glass[0][0]], [round(c) for c in glass[K0][0]],
          'header corner', [round(c) for c in glass[-1][0]])
    for s, zp in [(1130, 849), (1203, 882), (1348, 944), (1494, 999), (1640, 1054), (1786, 1101), (1932, 1141), (2078, 1159), (2224, 1170), (2515, 1170), (2734, 1156), (2880, 1137)]:
        print(f'  s={s} model centre z={Zc(s):.0f} press={zp} d={Zc(s) - zp:+.0f}')
    for i in (0, 3, 8, 15, 25, len(left) - 1, len(inner) // 2):
        r = frame[i]
        print('frame row', i, [tuple(round(c) for c in r[0]), tuple(round(c) for c in r[4]), tuple(round(c) for c in r[-1])])
    print('cowl row 0', [tuple(round(c) for c in p) for p in cowl[0]])
    print('cowl mid', [tuple(round(c) for c in p) for p in cowl[len(cowl) // 2]])
