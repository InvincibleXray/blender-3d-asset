"""Step 00M grids (mm)."""
import sys
from math import sqrt, pi, sin, cos, asin
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
k0 = load_step('step00k', 'g00k')
l0 = load_step('step00l', 'g00l')
E_ = 2 / PLAN_N
def curve(table, step=4.):
    """The profile table as one smooth curve (natural cubic spline), sampled densely: no crease where two rows meet."""
    import numpy as np
    x, y = (np.array([float(p[c]) for p in table]) for c in (0, 1))
    n, h = len(x), np.diff(x)
    A, r = np.eye(n), np.zeros(n)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    M, out = np.linalg.solve(A, r), []
    for k in range(int((x[-1] - x[0]) / step) + 1):
        q = x[0] + k * step; i = min(int(np.searchsorted(x, q, 'right')) - 1, n - 2); a, b = x[i + 1] - q, q - x[i]
        out.append((q, float((M[i] * a ** 3 + M[i + 1] * b ** 3) / (6 * h[i]) + (y[i] / h[i] - M[i] * h[i] / 6) * a + (y[i + 1] / h[i] - M[i + 1] * h[i] / 6) * b)))
    return out
PLAN_FRONT, BODY_REAR = curve(PLAN_FRONT), curve(BODY_REAR)

def plan(phi, z, rear):
    """Point of the rear plan curve at height z; phi 0 = side, pi/2 = centre line. Returns (s, |y|, z)."""
    s0 = interp(PLAN_FRONT, z)
    return (s0 + (interp(rear, z) - s0) * max(0., sin(phi)) ** E_, PLAN_HALF * max(0., cos(phi)) ** E_, z)
def phi_y(y): return pi / 2 - asin(min(1., (abs(y) / PLAN_HALF) ** (1 / E_)))
def at(y, z, rear, depth=0.):
    """Rear surface at (y, z), moved inward (forward) by depth. Signed y."""
    s = plan(phi_y(y), z, rear)[0]
    e = 4.
    slope = (plan(phi_y(abs(y) + e), z, rear)[0] - plan(phi_y(abs(y) - e), z, rear)[0]) / (2 * e) if abs(y) > e else 0.
    n = unit((1., -slope))
    return (s - depth * n[0], y - (1 if y > 0 else -1 if y < 0 else 0) * depth * n[1], z)

# ---------------------------------------------------------------- bumper corner (left side built with +y, then flipped)
R_OUT = k0.ARCH_R + k0.ARCH_BAND
def arch(deg, r=R_OUT):
    a = deg * pi / 180
    return (k0.AXLE_S + r * cos(a), k0.ARCH_Y - k0.ARCH_Y_DROP * (1 - max(0., sin(a))) - k0.ARCH_REAR * max(0., cos(a)) ** 2, k0.AXLE_Z + r * sin(a))
seam = [(p[0], -p[1], p[2]) for p in k0.ring[-1][:k0.NT + 1]][::-1]        # quarter's rear edge, arch -> lamp corner
def shift(i):
    a, b = seam[max(i - 1, 0)], seam[min(i + 1, len(seam) - 1)]
    t = unit((b[0] - a[0], b[2] - a[2]))
    p = seam[i]
    g = SEAM_GAP + 2.4 * smooth((p[2] - 655.) / 40.)         # a little more room where the quarter's edge thickens at the lamp corner
    return (p[0] + t[1] * g, p[1], p[2] - t[0] * g)
seam_s = resample([shift(i) for i in range(len(seam))], 9)
corner3 = seam_s[-1]
def lamp_low(t):
    """Lower edge of the lamp opening: |y|, z."""
    return lerp(corner3[1], LAMP_EDGE[0][0], t), lerp(corner3[2], LAMP_EDGE[0][1], t)
L1 = 159.; L2 = 420.
U1 = .22
us = [0., .01] + [U1 * k / 5 for k in range(1, 5)] + [U1 - .006, U1, U1 + .006] + [U1 + (1 - U1) * k / 13 for k in range(1, 13)] + [.994, 1.]
def top(u):
    """(phi, z, true 3D point) along the upper edge."""
    if u <= U1:
        x = u / U1 * (len(seam_s) - 1); i = min(int(x), len(seam_s) - 2)
        p = tuple(lerp(a, b, x - i) for a, b in zip(seam_s[i], seam_s[i + 1]))
        s0 = interp(PLAN_FRONT, p[2])
        ph = asin(min(1., (max(0., p[0] - s0) / (interp(BODY_REAR, p[2]) - s0)) ** (1 / E_)))
        return ph, p[2], p
    t = (u - U1) / (1 - U1)
    y, z = lamp_low(t)
    ph = phi_y(y)
    q = plan(ph, z, BODY_REAR)
    base = plan(phi_y(corner3[1]), corner3[2], BODY_REAR)
    f = 1 - smooth(t / .45)                                  # start exactly on the quarter's corner
    return ph, z, (q[0] + (corner3[0] - base[0]) * f, q[1], q[2])
def low(u):
    a = arch(ARCH_A0)
    y = None
    ph = lerp(0., phi_y(INNER_LOW[0]), u)
    return ph, lerp(a[2], INNER_LOW[1], smooth(u) * .35 + u * .65)
PH0 = top(0.)[0]
def left(v): return PH0 * v, arch(lerp(ARCH_A0, ARCH_A1, v))[2]
def right(v):
    y, z = lerp(INNER_LOW[0], LAMP_EDGE[0][0], v), lerp(INNER_LOW[1], LAMP_EDGE[0][1], v)
    return phi_y(y), z
def mix(u, v, B, T, Lf, R, c):
    return (1 - v) * B(u)[c] + v * T(u)[c] + (1 - u) * Lf(v)[c] + u * R(v)[c] - \
           ((1 - u) * (1 - v) * B(0)[c] + u * (1 - v) * B(1)[c] + (1 - u) * v * T(0)[c] + u * v * T(1)[c])
vs = [0., .02] + [k / 11 for k in range(1, 10)] + [.88, .905, .93, .985, 1.]
def base_pz(u, v): return mix(u, v, low, top, left, right, 0), mix(u, v, low, top, left, right, 1)
def rough(u, v):
    """Plan surface pulled onto the panel's edges: sets where the grid lines run, not the final shape."""
    ph, z = base_pz(u, v); p = plan(ph, z, BODY_REAR)
    aL = arch(lerp(ARCH_A0, ARCH_A1, v)); eL = sub(aL, plan(left(v)[0], aL[2], BODY_REAR))
    ph, z, q = top(u); eT = sub(q, plan(ph, z, BODY_REAR))
    ph0, z0, q0 = top(0.); eC = sub(q0, plan(ph0, z0, BODY_REAR))
    a, b = 1 - smooth(u / .9), v
    return tuple(p[c] + a * eL[c] + b * eT[c] - a * b * eC[c] for c in range(3))
WX = (sin(FACE_AXIS * pi / 180), cos(FACE_AXIS * pi / 180))     # the corner is shaped as one height field along this direction
def face(q): return q[0] * WX[1] - q[1] * WX[0], q[0] * WX[0] + q[1] * WX[1]
def fair_corner():
    """One minimum curvature-variation surface through the arch, the quarter seam, the lamp edge and the grille frame."""
    pts = [(arch(lerp(ARCH_A0, ARCH_A1, k / 12)), FACE_FIT[0]) for k in range(13)]
    pts += [(top(u)[2], FACE_FIT[0] * (.15 if abs(u - U1) < .06 else 1.)) for u in [U1 * k / 8 for k in range(1, 9)] + [U1 + (1 - U1) * k / 10 for k in range(1, 11)]]
    pts += [(rough(1., k / 6), FACE_FIT[0]) for k in range(6)]
    pts += [(rough(k / 10, 0.), FACE_FIT[1]) for k in range(1, 10)]
    for back in FLOW_COLS:                                   # the quarter just ahead of the seam: its highlights run on into the bumper
        pts += [((q[0], -q[1], q[2]), FACE_FIT[2]) for q in k0.ring[-1 - back][3:k0.NT - 2:4]]
    return k0.Fair([(face(q)[0] - 4000., q[2], face(q)[1], soft) for q, soft in pts])
CORNER_FACE = fair_corner()
def surf(u, v):
    q = rough(u, v); h = face(q)[0]; w = CORNER_FACE(h - 4000., q[2])
    return (h * WX[1] + w * WX[0], w * WX[1] - h * WX[0], q[2])
def bump_pt(u, v):
    p = surf(u, v)
    k = smooth((u - U1 - .02) / .12)                         # ledge under the lamp
    h = (1 - v) * (top(u)[1] - low(u)[1])
    d = CHAMFER[0] * k * max(0., 1 - h / CHAMFER[1])
    ph = phi_y(p[1])
    return (p[0] - d * sin(ph), p[1] - d * .5 * cos(ph), p[2])
core = [[bump_pt(u, v) for u in us] for v in vs]
bump = []
for v, r in zip(vs, core):                                   # arch flange and lip ahead of the first column
    ang = lerp(ARCH_A0, ARCH_A1, v)
    y = r[0][1]
    lip = [(arch(ang, k0.ARCH_R + rr), dy) for rr, dy in ((0., k0.ARCH_RETURN), (0., .5 * k0.ARCH_RETURN), (0., 3.5), (3., .8), (k0.ARCH_BAND / 2, .5), (k0.ARCH_BAND - 3., .2))]
    bump.append([(p[0], y - dy, p[2]) for p, dy in lip] + r)
NL = 6
def normal(G, i, k):
    i0, k0_ = min(i, len(G) - 2), min(k, len(G[0]) - 2)
    n = unit(cross(sub(G[i0][k0_ + 1], G[i0][k0_]), sub(G[i0 + 1][k0_], G[i0][k0_])))
    return n if n[0] * .5 + n[1] > 0 else mul(n, -1)
iu = next(i for i, u in enumerate(us) if u > U1 - .01) + NL
loop = [(len(vs) - 1, k) for k in range(iu, len(bump[0]))] + [(i, len(bump[0]) - 1) for i in range(len(vs) - 2, -1, -1)] + \
       [(0, k) for k in range(len(bump[0]) - 2, NL + 2, -1)]
nr = [normal(bump, i, k) for i, k in loop]
nr = [unit(tuple(sum(nr[min(max(j + q, 0), len(nr) - 1)][c] for q in (-1, 0, 1)) for c in range(3))) for j in range(len(nr))]
bump_turn = []
for (i, k), n in zip(loop, nr):                              # shallow at the front end of the lower edge, where the columns sit close together
    p = bump[i][k]
    if i == len(vs) - 1:                                     # beside the quarter's corner the ledge turns straight in, like the quarter's own edge
        w = 1 - smooth((p[0] - corner3[0]) / 90.)
        n = unit(add(mul(n, 1 - w), mul((0., .97, .25), w)))
    f = 1. if i else lerp(.36, 1., smooth((p[0] - 4120) / 70.))
    bump_turn.append([p, add(p, mul(n, -3. * min(1., f * 1.3))), add(p, mul(n, -TURN * f))])

# ---------------------------------------------------------------- black lamp band
def lip_under(y):
    r = l0.tail_rear(y); f = l0.tail_front(y)
    k = smooth((r[0] - f[0] - 16) / 60.)
    return r, k, r[2] - l0.LIP_DROP * 1.15 * (.42 + .58 * k)
out_hi = interp([(p[2], p[0], p[1]) for p in sorted(k0.TAIL, key=lambda p: p[2])], 812., 1), interp([(p[2], p[0], p[1]) for p in sorted(k0.TAIL, key=lambda p: p[2])], 812., 2)
def band_top(y):
    r, k, z = lip_under(min(y, 861.))
    return (r[0] - lerp(6., l0.LIP_UNDER, k), y, z - BAND_GAP)
def band_low(y, z, f=0.):
    p = at(y, z, BODY_REAR if y > 500 else BLACK_REAR, BAND_RECESS)
    return p
KN = [(0., 0., (0., BAND_CENTRE_Z)), (.36, 318., (BAND_CENTRE_Y, BAND_CENTRE_Z)), (.61, 531., (533., LAMP_EDGE[0][1] + BAND_GAP)), (1., 860., (corner3[1] - BAND_END, corner3[2] + BAND_GAP + 5))]
CB = [c for c in spread([k[0] for k in KN], 22, .005) if c in (0., 1.) or .006 < c < .97]
def band_col(c):
    for a, b in zip(KN, KN[1:]):
        if c <= b[0]:
            t = (c - a[0]) / (b[0] - a[0]); break
    yt = lerp(a[1], b[1], t)
    y, z = (lerp(p, q, t) for p, q in zip(a[2], b[2]))
    T, B = band_top(yt), list(at(y, z, BLACK_REAR if c < .36 else BODY_REAR, BAND_RECESS))
    f = smooth((c - .70) / .30)                              # outer end follows the quarter's lamp edge
    T = tuple(lerp(x, q, f) for x, q in zip(T, (out_hi[0] + 5., out_hi[1] - BAND_END, 809.)))
    B = tuple(lerp(x, q, smooth((c - .72) / .28)) for x, q in zip(B, (corner3[0] + 6., corner3[1] - BAND_END, z)))
    return B, T
VB = [0., .03] + [k / 8 for k in range(1, 8)] + [.97, 1.]
half = []
for c in CB:
    B, T = band_col(c)
    half.append([tuple(lerp(a, b, v) + (4 * v * (1 - v) * 6. if i == 0 else 0.) for i, (a, b) in enumerate(zip(B, T))) for v in VB])
band = [[(p[0], -p[1], p[2]) for p in r] for r in half[:0:-1]] + half

# ---------------------------------------------------------------- grille frame (half outline in (-z, y))
P = [(-z, y) for y, z in FRAME]
P = [P[0], P[1], P[2], P[3], P[4]]
IN, W2 = offset_poly(P, FRAME_W), offset_poly(P, FRAME_W + 4)
IN2 = offset_poly(P, 3.)
O, A, I, W = dense_lines([P, IN2, IN, W2], (1, 2, 3), 55., 7.)
b_ = lambda p, d: at(p[1] if p[1] else 0., -p[0], BLACK_REAR, d)
frame = []
for o, a, i, w in zip(O, A, I, W):
    mid = tuple(lerp(x, y, .5) for x, y in zip(a, i))
    frame.append([b_(o, 62.), b_(o, 20.), b_(o, 2.5), b_(a, 0.), b_(mid, 0.), b_(i, 3.), b_(tuple(lerp(x, y, .3) for x, y in zip(i, w)), 8.), b_(w, WELL)])
def inside(y, z, m=0.):
    """Is (|y|, z) inside the well outline with margin m?"""
    y = abs(y)
    H = [(-a, b) for a, b in offset_poly(P, FRAME_W + 4 + m)]
    if not H[-1][0] < z < H[0][0]: return False
    best = 0.
    for (z1, y1), (z2, y2) in zip(H, H[1:]):
        if abs(z1 - z2) > 1e-6 and min(z1, z2) <= z <= max(z1, z2):
            best = max(best, lerp(y1, y2, (z - z1) / (z2 - z1)))
    return y < best
H = offset_poly(P, FRAME_W + 10)
back = []
for k in range(9):
    z = lerp(-H[0][0], -H[-1][0], k / 8)
    hw = max(lerp(y1, y2, (z - -z1) / (-z2 + z1)) for (z1, y1), (z2, y2) in zip(H, H[1:]) if abs(z1 - z2) > 1e-6 and min(-z1, -z2) - 1e-6 <= z <= max(-z1, -z2) + 1e-6)
    back.append([at(hw * c, z, BLACK_REAR, WELL - 5.) for c in [q / 8 - 1 for q in range(17)]])

# ---------------------------------------------------------------- plate recess and exhaust bezels
hw, z0, z1 = PLATE
YP = [-hw, -hw + 3, -hw + 13, -hw + 18, -hw + 26] + [q / 5 * (hw - 26) for q in range(-4, 5)] + [hw - 26, hw - 18, hw - 13, hw - 3, hw]
ZP = [z0, z0 + 3, z0 + 13, z0 + 18, z0 + 26, (z0 + z1) / 2, z1 - 26, z1 - 18, z1 - 13, z1 - 3, z1]
def plate_d(y, z):
    e = min(hw - abs(y), z - z0, z1 - z)
    return 9. + (3. * (1 - e / 3.) if e < 3 else 0.) + 13. * smooth((e - 13) / 12.)
plate = [[at(y * (1 - .10 * (z1 - z) / (z1 - z0) * 0), z, BLACK_REAR, plate_d(y, z)) for y in YP] for z in ZP]
plate = [[(p[0] - 14., p[1], p[2]) for p in plate[0]]] + plate + [[(p[0] - 14., p[1], p[2]) for p in plate[-1]]]
ey, ez, ew, eh = EXHAUST
HEX = [(ew, 0.), (ew * .56, eh), (-ew * .56, eh), (-ew, 0.), (-ew * .56, -eh), (ew * .56, -eh), (ew, 0.)]
def hexpt(t, k, d):
    """Point of the hexagon (parameter 0..6) scaled outward by k mm, at depth d."""
    i = min(int(t), 5); f = t - i
    g = lambda q: (q[0] * (1 + k / ew), q[1] * (1 + k / eh))
    a, b = g(HEX[i]), g(HEX[i + 1])
    return at(-(ey + lerp(a[0], b[0], f)), ez + lerp(a[1], b[1], f), BLACK_REAR, d)
TH = [i + f for i in range(6) for f in (0., .05, .35, .65, .95)] + [6.]
def bezel(t0, t1):
    rows = []
    for t in [q for q in TH if t0 <= q <= t1]:
        rows.append([hexpt(t, 14., 28.), hexpt(t, 14., 12.), hexpt(t, 13., 6.), hexpt(t, 5., 4.), hexpt(t, 1., 7.), hexpt(t, 0., 14.), hexpt(t, 0., 48.)])
    return rows
bez_a, bez_b = bezel(0., 3.), bezel(3., 6.)

# ---------------------------------------------------------------- honeycomb cells (clipped)
def in_hex(y, z, m):
    a, b = abs(abs(y) - ey) / (ew + m), abs(z - ez) / (eh + m)
    return b < 1 and a < 1 - .44 * b
def cells():
    r = MESH_PITCH / sqrt(3)
    out = []
    for j in range(40):
        z = FRAME[-1][1] + j * r * 1.5
        for i in range(-60, 61):
            y = MESH_PITCH * (i + (j % 2) * .5)
            ring = [(y + r * cos(a * pi / 180), z + r * sin(a * pi / 180)) for a in range(30, 390, 60)]
            if not all(inside(a, b, 2.) for a, b in ring): continue
            if any(in_hex(a, b, 4.5) for a, b in ring + [((ring[q][0] + ring[q - 1][0]) / 2, (ring[q][1] + ring[q - 1][1]) / 2) for q in range(6)]): continue
            inner = [(y + .86 * r * cos(a * pi / 180), z + .86 * r * sin(a * pi / 180)) for a in range(30, 390, 60)]
            out.append([[blender(at(a, b, BLACK_REAR, MESH_DEPTH)) for a, b in q] for q in (ring, inner)])
    return out
CELLS = cells()

def flip(rows): return [[(p[0], -p[1], p[2]) for p in r] for r in rows]
def build():
    g = {'Bumper_L': (flip(bump), PANEL_T), 'Bumper_R': (bump, PANEL_T), 'Bumper_Turn_L': (flip(bump_turn), PANEL_T), 'Bumper_Turn_R': (bump_turn, PANEL_T),
         'Tail_Band': (band, 3.), 'Rear_Frame_R': (frame, 3.), 'Rear_Frame_L': (mirror_rows(frame), 3.), 'Rear_Back': (back, 2.), 'Plate_Recess': (plate, 3.)}
    for s, f in (('L', lambda r: r), ('R', mirror_rows)):
        g['Exhaust_Bezel_' + s] = (f(bez_a), 2.5); g['Exhaust_Bezel_Low_' + s] = (f(bez_b), 2.5)
    return write(root, STAGE, g, {}, {'cells': CELLS})

if __name__ == '__main__':
    print(build(), 'parts; bumper', len(bump), len(bump[0]), 'cells', len(CELLS))
    print('corner3', [round(c) for c in corner3], 'bump corners', [tuple(round(c) for c in core[i][k]) for i, k in ((0, 0), (0, -1), (-1, 0), (-1, -1))])
    print('band', [tuple(round(c) for c in p) for p in (half[0][0], half[0][-1], half[-1][0], half[-1][-1])])
    worst = sorted((round(dot(unit(cross(sub(bump[i][k + 1], bump[i][k]), sub(bump[i + 1][k], bump[i][k]))), unit(cross(sub(bump[i][k + 2], bump[i][k + 1]), sub(bump[i + 1][k + 1], bump[i][k + 1])))), 2), i, k) for i in range(len(bump) - 1) for k in range(NL, len(bump[0]) - 2))
    print('worst', worst[:6])
