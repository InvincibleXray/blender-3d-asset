"""Step 00K grids (mm): rear quarter panel (arch ring + window shoulder, welded), wheel-arch liner, dark seam backing."""
import sys
from math import sin, cos, pi, sqrt
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
h0 = load_step('step00h', 'g00h')
d0 = load_step('step00i', 'g00i')
j0 = load_step('step00j', 'g00j')
flank = j0.flank

def offset_right(pts, gaps):
    """Side-view polyline moved to its right by a gap per segment (mitred)."""
    def nrm(a, b):
        t = unit((b[0] - a[0], b[1] - a[1]))
        return (t[1], -t[0])
    N = [nrm(a, b) for a, b in zip(pts, pts[1:])]
    out = []
    for i, p in enumerate(pts):
        if i == 0: o = mul(N[0], gaps[0])
        elif i == len(pts) - 1: o = mul(N[-1], gaps[-1])
        else:                                                # intersection of both offset lines
            (a, b), (c, d), e, f = N[i - 1], N[i], gaps[i - 1], gaps[i]
            det = a * d - b * c
            o = mul(N[i], f) if abs(det) < .08 else ((e * d - b * f) / det, (a * f - e * c) / det)
        out.append((p[0] + o[0], p[1] + o[1]))
    return out

# ---------------------------------------------------------------- outer outline, corner by corner
KN, TIP, TR = j0.ACC_OUT[1], j0.ACC_OUT[2], j0.ACC_OUT[3]
door_rear = [p for p in (d0.Rf(k / 40)[:2] for k in range(41)) if p[1] > 399]
DZ0 = (interp([(p[1], p[0]) for p in (d0.Rf(k / 40)[:2] for k in range(41))], 397.), 397.)
low = offset_right([(j0.RAIL_END, SILL_Z), KN, TIP, TR, DZ0] + door_rear,
                   [TRIM_GAP, TRIM_GAP, TRIM_GAP, TRIM_GAP] + [DOOR_GAP] * len(door_rear))
P_START, P_KNEE, P_TIP, P_TR, P_FT = low[:5]
DOOR_LINE = low[4:]
td, tt = unit((door_rear[-1][0] - door_rear[-3][0], door_rear[-1][1] - door_rear[-3][1])), unit((312., d0.belt_top(2884) - d0.belt_top(2572)))
n1, n2 = (td[1], -td[0]), (-tt[1], tt[0])
k_ = DOOR_GAP / (1 + n1[0] * n2[0] + n1[1] * n2[1])
CORNER = (door_rear[-1][0] + (n1[0] + n2[0]) * k_, door_rear[-1][1] + (n1[1] + n2[1]) * k_)
DOOR_LINE[-1] = CORNER
C3 = (CORNER[0], d0.ytop(2884), CORNER[1])
loop, lidx = h0.expand(h0.quarter, 2 * h0.SEAL_R + h0.SEAL_CLEAR + SEAL_GAP)
win = sorted([(p[0], abs(p[1]), p[2]) for p, (i, k) in zip(loop, lidx) if k == 0])
W3 = win[-1]                                                # window tip

def shoulder(s):
    f = smooth((s - TAIL_TURN[0]) / (TAIL_TURN[1] - TAIL_TURN[0]))
    return unit((lerp(SHOULDER_FRONT[0], SHOULDER_TAIL[0], f), lerp(SHOULDER_FRONT[1], SHOULDER_TAIL[1], f)))
def sail_pt(s):
    y, z = h0.E(s)
    d = unit(h0.SHOULDER_DIR)
    return (s, y + d[0] * SAIL_GAP, z + d[1] * SAIL_GAP)
S0, S1 = W3[0] + 18, h0.SAIL_END

def arch_pt(deg):
    a = deg * pi / 180
    z = AXLE_Z + (ARCH_R + ARCH_BAND) * sin(a)
    return (AXLE_S + (ARCH_R + ARCH_BAND) * cos(a), ARCH_Y - ARCH_Y_DROP * (1 - max(0., sin(a))) - ARCH_REAR * max(0., cos(a)) ** 2, z)
def tuck(z):
    return SILL_TUCK * max(0., min(1.2, (SILL_TUCK_Z - z) / (SILL_TUCK_Z - SILL_Z))) ** 2

def params(n, length, tight=3.0):
    """0..1 stations with one extra column hugging each end, so outline corners stay crisp."""
    e = tight / max(length, 1.)
    return [0.] + [e] + [k / n for k in range(1, n)] + [1 - e]
def poly(pts):
    L = [0.]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + sqrt(sum((q - p) ** 2 for p, q in zip(a, b))))
    def f(t):
        d = t * L[-1]
        i = max(0, min(len(L) - 2, next((j for j in range(len(L) - 1) if L[j + 1] >= d), len(L) - 2)))
        u = 0 if L[i + 1] == L[i] else (d - L[i]) / (L[i + 1] - L[i])
        return tuple(lerp(a, b, u) for a, b in zip(pts[i], pts[i + 1]))
    return f, L[-1]

A = ARCH_AT
COLS = []                                                   # (outer point, arch angle, kind)
def seg(pts, n, a0, a1, kind, tight=True):
    f, L = poly(pts)
    for t in (params(n, L) if tight else [k / n for k in range(n)]):
        COLS.append((f(t), lerp(a0, a1, t), kind))
side = lambda *ps: [(p[0], p[1]) for p in ps]
seg(side(P_START, P_KNEE), 2, A['start'], A['knee'], 'flank')
seg(side(P_KNEE, P_TIP), 9, A['knee'], A['tip'], 'flank')
seg(side(P_TIP, P_TR), 8, A['tip'], A['top_rear'], 'flank')
seg(side(P_TR, P_FT), 4, A['top_rear'], A['top_front'], 'flank')
seg(DOOR_LINE, 12, A['top_front'], A['door_top'], 'flank')
I_C = len(COLS)
seg([C3, W3], 7, A['door_top'], A['window'], 'blend')
I_W = len(COLS)
seg([W3] + [sail_pt(lerp(S0, S1, k / 60)) for k in range(61)], 36, A['window'], A['tail'], 'sail')
I_T = len(COLS)
# the tail corner above the lamp is rounded, so the top shelf rolls into the side wall
ra = rb = 1 - CORNER_R / 110.
K1 = tuple(lerp(a, b, ra) for a, b in zip(sail_pt(S1), TAIL[0]))
K2 = tuple(lerp(a, b, 1 - rb) for a, b in zip(TAIL[0], TAIL[1]))
bend = [tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for a, b, c in zip(K1, TAIL[0], K2)) for t in [k / 10 for k in range(11)]]
seg([sail_pt(S1)] + bend, 8, A['tail'], A['tail_out'], 'blend', False)
I_O = len(COLS)
ARCH_END = arch_pt(A['end'])
TC = catmull([K2] + TAIL[1:] + [ARCH_END], 91)               # one clean curve from the lamp corner to the arch
I_L = min(range(91), key=lambda k: abs(TC[k][0] - TAIL[-1][0]))
seg(TC[:I_L + 1], 8, A['tail_out'], A['end'], 'tail', False)
COLS.append((TC[I_L], A['end'], 'tail'))

# section end points and tangents
PO, PA, T0, T1 = [], [], [], []
for p, ang, kind in COLS:
    a = arch_pt(ang)
    if kind == 'flank':
        ds, dz = a[0] - p[0], a[2] - p[1]
        e = .12
        y = flank(*p)
        q = (p[0], y, p[1])
        t0 = (ds, max(-60., min(150., (flank(p[0] + ds * e, p[1] + dz * e) - y) / e)), dz)
    else:
        q = p
        d = sub(a, q)
        W = sqrt(d[1] ** 2 + d[2] ** 2)
        if kind == 'sail':
            o = shoulder(q[0]); t0 = (d[0], o[0] * W, o[1] * W)
        elif kind == 'tail':
            t0 = (d[0], d[1] * TAIL_FULL, d[2])
        else:
            t0 = d
    d = sub(a, q)
    PO.append(q); PA.append(a); T0.append(t0)
    T1.append((d[0], FLARE[0] + FLARE[1] * d[1], d[2]))                # reaches the arch nearly upright
for i0, i1 in ((I_T, I_O),):                     # blend segments take their neighbours' tangents
    a, b = T0[i0 - 1], T0[i1]
    for i in range(i0, i1):
        T0[i] = tuple(lerp(x, y, smooth((i - i0 + 1) / (i1 - i0 + 1))) for x, y in zip(a, b))
for i in range(25, 45):                                      # above the intake the sections leave steeply, across the edge instead of along it
    w = smooth((i - 25) / 5) * (1 - smooth((i - 32) / 7))
    T0[i] = (T0[i][0] * (1 - .35 * w), T0[i][1], T0[i][2] + 190. * w)
for i in range(I_O - 3, len(COLS) - 1):                      # ahead of the lamp the sections also leave across the edge
    w = smooth((i - I_O + 4) / 7)
    T0[i] = (T0[i][0] - 210. * w, T0[i][1], T0[i][2] + 60. * w)
ARC = [0.]
for a, b in zip(PO, PO[1:]):
    ARC.append(ARC[-1] + sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))
from math import exp
def relax(T, w, pin=False):
    """Gaussian smoothing along the outline's length; pin keeps both ends in place."""
    out, n = [], len(T[0])
    for i, x in enumerate(ARC):
        wi = max(1., min(w, .45 * min(x, ARC[-1] - x))) if pin else w
        W = [exp(-((x - y) / wi) ** 2) * (.5 * (ARC[min(j + 1, len(ARC) - 1)] - ARC[max(j - 1, 0)]) + (0. if pin else .5)) + (1e-9 if i == j else 0) for j, y in enumerate(ARC)]
        out.append(tuple(sum(k * t[c] for k, t in zip(W, T)) / sum(W) for c in range(n)))
    return out
T0, T1 = relax(T0, 110.), relax(T1, 110.)
PS = relax(PO, SMOOTH_W, True)                               # corner-free outline that shapes the panel's interior
def forward(p, q, a):
    """Keep a smoothed outline point from pulling the section back past its own start (that would fold the sheet)."""
    d = sub(a, p); L = sqrt(dot(d, d)); u = mul(d, 1 / L)
    back = dot(sub(q, p), u) + .10 * L
    return add(q, mul(u, -back)) if back < 0 else q
PS = [forward(p, q, a) for p, q, a in zip(PO, PS, PA)]
TS = relax(T0, SMOOTH_W)
FREE = [1 - smooth((i - (I_T - 12)) / 12) for i in range(len(COLS))]   # the crease above the lamp stays

# ---------------------------------------------------------------- fair body surface |y| = Y(s, z)
import numpy as np
class Fair:
    """Minimum curvature-variation surface (r^4 log r; thin plates pinch the highlights at every point) through the panel's boundary lines and their edge slopes."""
    def __init__(self, pts):                                 # (s, z, |y|, softness)
        self.P = np.array([(p[0], p[1]) for p in pts]) / 1000.
        Y, lam = np.array([p[2] for p in pts]), np.array([p[3] for p in pts])
        n = len(pts)
        A = np.zeros((n + 6, n + 6))
        A[:n, :n] = self.k(self.P) - np.diag(lam)
        A[:n, n:] = self.poly(self.P); A[n:, :n] = A[:n, n:].T
        self.w = np.linalg.solve(A, np.r_[Y, np.zeros(6)])
    def k(self, Q):
        r2 = ((Q[:, None] - self.P[None]) ** 2).sum(-1)
        return .5 * r2 * r2 * np.log(r2 + 1e-12)
    def poly(self, P):
        return np.c_[np.ones(len(P)), P, P[:, 0] ** 2, P[:, 0] * P[:, 1], P[:, 1] ** 2]
    def __call__(self, s, z):
        q = np.array([[s, z]]) / 1000.
        return float(self.k(q)[0] @ self.w[:-6] + self.poly(q)[0] @ self.w[-6:])
RL = catmull(RIDGE, 60)
def ridge(s, z):
    """Outward crease along the shoulder line, zero at the window tip."""
    d = z - interp(RL, s)
    return RIDGE_K * RIDGE_L * smooth((s - RIDGE_FADE[0]) / (RIDGE_FADE[1] - RIDGE_FADE[0])) * (1 - smooth((s - RIDGE_OUT[0]) / (RIDGE_OUT[1] - RIDGE_OUT[0]))) * exp(-sqrt(d * d + RIDGE_R ** 2) / RIDGE_L)
con = []
def thin(idx, gap):
    out, last = [], None
    for i in idx:
        if last is None or sqrt(sum((a - b) ** 2 for a, b in zip(PO[i], PO[last]))) >= gap:
            out.append(i); last = i
    return out
for i in thin(range(0, I_C), 18):                            # sill, intake, door edge: position and the flank's own slope
    p, d = PO[i], unit((PA[i][0] - PO[i][0], PA[i][2] - PO[i][2]))
    con.append((p[0], p[2], p[1], FIT[0]))
    q = (p[0] + 16 * d[0], p[2] + 16 * d[1])
    if p[2] < 560: con.append((*q, flank(*q), FIT[1] * (1 + 12 * smooth((p[2] - 600) / 80))))
con.append((C3[0], C3[2], C3[1], FIT[0]))
for i in thin(range(I_W, I_T), 45):                          # buttress seam: position and shoulder direction
    p, o = PO[i], shoulder(PO[i][0])
    con.append((p[0], p[2], p[1], FIT[0]))
    if p[0] > W3[0] + 60: con.append((p[0], p[2] + 16 * o[1], p[1] + 16 * o[0], FIT[1]))
for i in thin(range(I_T, len(COLS)), 22):
    con.append((PO[i][0], PO[i][2], PO[i][1], FIT[0] + EDGE_SOFT * smooth((i - I_O) / 5)))
for k in range(27):                                          # arch flange
    q = arch_pt(lerp(A['start'], A['end'], k / 26)); con.append((q[0], q[2], q[1], FIT[0]))
for x in (2650., 2700., 2750., 2800., 2845.):                # door top edge and quarter-window edge
    con.append((x - tt[1] * DOOR_GAP, d0.belt_top(x) + tt[0] * DOOR_GAP, d0.ytop(x), FIT[0]))
for p in win[::2]:
    if p[0] > 2640: con.append((p[0], p[2], p[1], FIT[0]))
# the door's shoulder roll, as the difference between its rear edge section and one smooth parabola up to the window tip
DE = sorted([(p[1], p[0], flank(*p)) for p in DOOR_LINE if p[1] > 500])
SEC = [(p[0], p[2]) for p in DE] + [(lerp(C3[2], W3[2], k / 12), lerp(C3[1], W3[1], k / 12)) for k in range(1, 13)]
cub = np.polyfit([z - 700 for z, _ in SEC], [y for _, y in SEC], 2)
ZG = [480. + 4 * k for k in range(121)]
raw = [(interp(SEC, z) - float(np.polyval(cub, z - 700))) * smooth((z - 500) / 110) * (1 - smooth((z - 850) / 90)) for z in ZG]
gw = [[exp(-((a_ - b_) / DOOR_FLOW[2]) ** 2) for b_ in ZG] for a_ in ZG]
DEV = [(z, sum(w * r for w, r in zip(W_, raw)) / sum(W_)) for z, W_ in zip(ZG, gw)]
def flow(s, z):
    """Carries the door's roll rearward so its highlight runs out as one long line instead of stopping at the shut line."""
    se = interp([(q[0], q[1]) for q in DE], z)
    x = max(0., s - se)
    return interp(DEV, z - DOOR_FLOW[1] * x) * (1 - smooth(x / DOOR_FLOW[0]))
for k in range(15):                                          # the panel leaves the arch flange almost upright
    a_ = lerp(52., 150., k / 14) * pi / 180; q = arch_pt(a_ * 180 / pi)
    con.append((q[0] + ARCH_SLOPE[0] * cos(a_), q[2] + ARCH_SLOPE[0] * sin(a_), q[1] - ARCH_SLOPE[1], FIT[1]))
TP = Fair([(p[0], p[1], p[2] - ridge(p[0], p[1]) - flow(p[0], p[1]), p[3]) for p in con])
def Y(s, z): return TP(s, z) + ridge(s, z) + flow(s, z)
for i in range(I_C + 1, I_W):                                # the weld line lies in the fair surface: no crease along it
    PO[i] = (PO[i][0], Y(PO[i][0], PO[i][2]), PO[i][2])
for i in range(I_T, len(COLS)):                              # the rear edge lies in the fair surface too; lamp and bumper follow it
    PO[i] = (PO[i][0], lerp(PO[i][1], Y(PO[i][0], PO[i][2]), smooth((i - I_T) / 8)), PO[i][2])
TC = [(p[0], Y(p[0], p[2]), p[2]) for p in TC]

# ---------------------------------------------------------------- shoulder between door top and quarter window
NK = I_W - I_C                                              # steps along the C3 -> W3 edge
EDGE = [(PO[i][0], -PO[i][1], PO[i][2]) for i in range(I_C, I_W + 1)]
S_FIRST = 2640.0
off = (-tt[1] * DOOR_GAP, tt[0] * DOOR_GAP)
def door_top(s):
    return (s + off[0], d0.ytop(min(s, 2884)), d0.belt_top(s) + off[1])
winf, _ = poly([tuple(interp(win, S_FIRST, k) if k else S_FIRST for k in range(3))] + [p for p in win if p[0] > S_FIRST + 5])
NS = 14
spike = []
for i in range(NS + 1):
    u = i / NS
    if i == NS:
        spike.append(list(EDGE)); continue
    lo, hi = door_top(lerp(S_FIRST, 2884., u)), winf(u)
    if u > .8: lo = tuple(lerp(a, b, smooth((u - .8) / .2)) for a, b in zip(lo, C3))
    ts = [sqrt(sum((a - b) ** 2 for a, b in zip(e, EDGE[0]))) / sqrt(sum((a - b) ** 2 for a, b in zip(EDGE[-1], EDGE[0]))) for e in EDGE]
    spike.append([(lerp(lo[0], hi[0], t), -lerp(lo[1], hi[1], t), lerp(lo[2], hi[2], t)) for t in ts])

for r in spike:
    a, b = -r[0][1] - Y(r[0][0], r[0][2]), -r[-1][1] - Y(r[-1][0], r[-1][2])
    if r is spike[-1]: continue
    for k in range(1, len(r) - 1):
        t = k / (len(r) - 1)
        f = smooth((abs(r[-1][2] - r[0][2]) - 15) / 60.)    # the narrow front end stays a plain strip
        r[k] = (r[k][0], lerp(r[k][1], -(Y(r[k][0], r[k][2]) + lerp(a, b, t)), f), r[k][2])

NT = 26
def row_at(i, k):
    """Rows sit denser near the outline, where the shoulder line runs; evenly at the lamp corner, whose narrow cells would fold the inner face."""
    return (k / NT) ** (1.3 - .3 * smooth((i - len(COLS) + 12) / 8))
def section(i):
    a, m1 = PA[i], T1[i]
    row = []
    for k in range(NT + 1):
        t = row_at(i, k)
        h = (2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2)
        q0, q1 = (tuple(h[0] * p[c] + h[1] * m0[c] + h[2] * a[c] + h[3] * m1[c] for c in range(3)) for p, m0 in ((PO[i], T0[i]), (PS[i], TS[i])))
        f = FREE[i] * smooth(t / SMOOTH_DEPTH)
        q = tuple(lerp(x, y, f) for x, y in zip(q0, q1))
        e0, e1 = PO[i][1] - Y(PO[i][0], PO[i][2]), a[1] - Y(a[0], a[2])
        y = Y(q[0], q[2]) + e0 * (1 - smooth(t / .3)) + e1 * smooth((t - .7) / .3)
        row.append((q[0], -(y - tuck(q[2])), q[2]))
    # rolled wheel-arch lip
    g = COLS[i][1] * pi / 180
    y = -row[-1][1]
    for r, dy in ((ARCH_BAND - 3., .2), (ARCH_BAND / 2, .5), (3., .8), (0., 3.5), (0., .5 * ARCH_RETURN), (0., ARCH_RETURN)):
        if dy > 3.5: dy = 3.5 + (dy - 3.5) * (.45 + .55 * smooth((211.5 - COLS[i][1]) / 9.))   # no nub at the sill corner
        row.append((AXLE_S + (ARCH_R + r) * cos(g), -(y - dy), AXLE_Z + (ARCH_R + r) * sin(g)))
    return row
ring = [section(i) for i in range(len(COLS))]
last, lf = ring[-1], poly(TC[I_L:])[0]                       # the last section is exactly that curve; its neighbours follow
shift = []
for k in range(NT + 1):
    q = lf(row_at(len(COLS) - 1, k))
    shift.append((q[0] - last[k][0], -q[1] - last[k][1], q[2] - last[k][2]))
for i in range(I_T, len(COLS)):
    w = smooth((i - I_T) / (len(COLS) - 1 - I_T)) ** 4
    for k in range(NT + 1):
        ring[i][k] = add(ring[i][k], mul(shift[k], w))

# ---------------------------------------------------------------- turned-in edge toward the lamp and the rear bumper
path = [(i, 0) for i in range(I_T + 4, len(COLS))] + [(len(COLS) - 1, k) for k in range(1, NT + 1)]
turn, turn_n = [], []
for m, (i, k) in enumerate(path):
    p = ring[i][k]
    i0, k1 = min(i, len(COLS) - 2), min(k, NT - 1)
    n = unit(cross(sub(ring[i0 + 1][k1], ring[i0][k1]), sub(ring[i0][k1 + 1], ring[i0][k1])))
    if n[1] > 0: n = mul(n, -1)
    turn_n.append(n); turn.append(p)
for m, p in enumerate(turn):
    n = unit(tuple(sum(turn_n[min(max(m + q, 0), len(turn_n) - 1)][c] * (4 - abs(q)) for q in range(-3, 4)) for c in range(3)))
    f = min(1., .25 + m / 6)                                 # runs out where the edge disappears under the sail tail
    turn[m] = [p, add(p, mul(n, -3. * f)), add(p, mul(n, -EDGE_TURN * f))]
I_K = min(range(len(turn)), key=lambda m: sum((x - y) ** 2 for x, y in zip(turn[m][0], ring[-1][0])))
turn_low = [t for t in turn[I_K:] if t[0][0] < 4056.]        # no turned edge round the lamp corner itself: it would run into the bumper
turn = turn[:I_K - 1]
for m, t in enumerate(turn):                                 # and it runs out softly before that corner
    f = min(1., .3 + (len(turn) - 1 - m) / 4.); turn[m] = [t[0]] + [add(t[0], mul(sub(q, t[0]), f)) for q in t[1:]]

# ---------------------------------------------------------------- wheel-arch liner and dark seam backing
liner = []
for k in range(45):
    a = lerp(208., 39., k / 44) * pi / 180
    liner.append([(AXLE_S + LINER_R * cos(a), -lerp(*LINER_Y, t), AXLE_Z + LINER_R * sin(a)) for t in (0, .33, .66, 1.)])
wall = []
for k in range(73):                                          # full disc behind the wheel, open round the hub, cut level above the road
    a = lerp(-61., 297., k / 72) * pi / 180
    R = min(WALL_R[0], (AXLE_Z - WALL_FLOOR) / max(1e-6, -sin(a))) if sin(a) < 0 else WALL_R[0]
    wall.append([(AXLE_S + r * cos(a), -LINER_Y[1] + 5, AXLE_Z + r * sin(a)) for r in (R, min(R * .97, WALL_R[1]) if R > 300 else lerp(R, WALL_R[3], .2), lerp(min(R, WALL_R[1]), WALL_R[3], .6), WALL_R[3])])
def backing(i0, i1, w=15., depth=12.):
    rows = []
    for i in range(i0, i1):
        p, q = ring[i][0], ring[i][1]
        a, b = ring[max(i - 1, i0)][0], ring[min(i + 1, i1 - 1)][0]
        d, tan = unit(sub(q, p)), unit(sub(b, a))
        n = unit(cross(d, tan))
        if n[1] > 0: n = mul(n, -1)                         # outward on the left side
        c = add(p, mul(n, -depth))
        rows.append([add(c, mul(d, x)) for x in (-w, 0., w)])
    return rows
fill = []
for k in range(7):
    x = lerp(FILLER[0], FILLER[1], k / 6)
    fill.append([(x, -(d0.ytop(x) - FILLER[2]), lerp(d0.belt_top(x) - 14., interp(win, max(x, win[0][0] + 1), 2) + 2., t)) for t in (0., .5, 1.)])
seam = backing(I_W + 2, I_T - 1, 14., 3.8)                  # body colour, just under the panels: the joint reads as a soft line
jamb = backing(I_C - 13, I_C - 1, 15., 13.5)

def build():
    grids = {}
    for name, rows, t in (('Quarter', ring, PANEL_T), ('Quarter_Shoulder', spike, PANEL_T), ('Quarter_Turn', turn, PANEL_T), ('Quarter_Turn_Low', turn_low, PANEL_T), ('Arch_Liner', liner, 3.), ('Arch_Wall', wall, 2.), ('Pillar_Filler', fill, 1.5),
                          ('Quarter_Seam', seam, 1.5), ('Quarter_Jamb', jamb, 1.5)):
        grids[name + '_L'] = (rows, t)
        grids[name + '_R'] = (mirror_rows(rows), t)
    return write(root, STAGE, grids, {})

if __name__ == '__main__':
    print(build(), 'parts', len(ring), 'columns', I_C, I_W, I_T, I_O)
    print('outline', [tuple(round(c) for c in p) for p in (P_START, P_KNEE, P_TIP, P_TR, P_FT, C3, W3)])
    print('max |y|', round(max(-p[1] for r in ring for p in r), 1))
    worst = []
    def nrm(G, i, k):
        a, b, c = G[i][k], G[i + 1][k], G[i][k + 1]
        return unit(cross(sub(b, a), sub(c, a)))
    for nme, G, kmax in (('ring', ring, NT - 1), ('spike', spike, len(spike[0]) - 2)):
        bad = [(round(dot(nrm(G, i, k), nrm(G, i + di, k + dk)), 2), i, k, tuple(round(c) for c in G[i][k]))
               for i in range(len(G) - 2) for k in range(kmax) for di, dk in ((1, 0), (0, 1)) if dot(nrm(G, i, k), nrm(G, i + di, k + dk)) < .9]
        print(nme, len(bad), sorted(bad)[:6])
