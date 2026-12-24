"""Step 00I grids (mm): door outer skins and flush door releases (left built, right mirrored).

Outline: the 0B fender's door edge (offset by the shut gap) at the front, the 0H belt line on top,
the 0A '28 Door sweep' guide at the bottom and rear. The panel is a Coons patch in side view (s, z);
its depth y comes from one flank section Y(s, z) that is flush with the fender at the front edge.
"""
import sys
from math import sin, pi, sqrt
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
h0 = load_step('step00h', 'g00h')
b0 = load_step('step00b', 'b00b', 'panels.py')

# ---------------------------------------------------------------- fender door edge (0B), side view
P_CTRL = [r[0] for r in b0.fender()[8:]]                 # (s, |y|, z) control points, forward top edge -> bottom
def bspline_limit(P, n=8):
    """The fender's rendered edge: Subsurf turns a boundary polyline into a uniform cubic B-spline (ends kept)."""
    Q = [tuple(2 * a - b for a, b in zip(P[0], P[1]))] + list(P) + [tuple(2 * a - b for a, b in zip(P[-1], P[-2]))]
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(n):
            t = k / n
            b = ((1 - t) ** 3 / 6, (3 * t**3 - 6 * t**2 + 4) / 6, (-3 * t**3 + 3 * t**2 + 3 * t + 1) / 6, t**3 / 6)
            out.append(tuple(b[0] * a + b[1] * c + b[2] * d + b[3] * e for a, c, d, e in zip(p0, p1, p2, p3)))
    out.append(tuple(P[-1]))
    return out
P_EDGE = bspline_limit(P_CTRL)
def belt_top(s):
    """Door top edge: just above the glass bottom to TOP_HOLD, then a falling line to the tight top-rear corner."""
    z0 = h0.belt(s)[2] + TOP_RISE
    if s <= TOP_HOLD:
        return z0
    # a clean straight fall from the B-pillar base to the top-rear corner (as in the press photo)
    zh = h0.belt(TOP_HOLD)[2] + TOP_RISE
    t = min(1., (s - TOP_HOLD) / (TOP_CORNER[0] - TOP_HOLD))
    return lerp(zh, TOP_CORNER[1], t)
def ytop(s):
    """Door top edge |y|: outboard of the glass, eased in toward the tongue tip so the tongue doesn't flare into a lip."""
    return abs(h0.belt(s)[1]) + lerp(TOP_OUT_TIP, TOP_OUT, smooth((s - FRONT_TIP) / 300))
def front_boundary():
    """Fender door edge offset by SHUT toward the door, bottom -> top -> forward tongue -> tip."""
    pts = [p for p in reversed(P_EDGE) if p[0] > 1280]       # bottom -> up -> forward along the tongue
    side = [(p[0], p[2], p[1]) for p in pts]                # (s, z, |y|)
    side = [q for q in side]
    out = []
    for i, p in enumerate(side):
        a, b = side[max(i - 1, 0)], side[min(i + 1, len(side) - 1)]
        t = unit((b[0] - a[0], b[1] - a[1]))
        n = (t[1], -t[0])                                   # rotate: points rearward on the vertical part
        if n[0] < 0 or (abs(n[0]) < .3 and n[1] < 0):
            n = (-n[0], -n[1])
        out.append((p[0] + n[0] * SHUT, p[1] + n[1] * SHUT, p[2]))
    # trim to the door bottom and end at the tongue tip on the top line
    zb = BOTTOM[0][1]
    k = next(i for i in range(len(out) - 1) if out[i][1] <= zb <= out[i + 1][1])
    t = (zb - out[k][1]) / (out[k + 1][1] - out[k][1])
    start = tuple(lerp(a, b, t) for a, b in zip(out[k], out[k + 1]))
    body = [start] + [p for p in out[k + 1:] if p[0] > FRONT_TIP]
    fz = interp(sorted([(p[0], p[1]) for p in out if p[1] > 700]), FRONT_TIP)
    fy = interp(sorted([(p[0], p[2]) for p in out if p[1] > 700]), FRONT_TIP)
    body += [(FRONT_TIP, fz, fy), (FRONT_TIP, belt_top(FRONT_TIP), ytop(FRONT_TIP))]
    return body
FB = front_boundary()

def poly_fn(pts):
    """Arc-length parametrised polyline function over 0..1 (on the first two coordinates)."""
    L = [0.]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2))
    def f(t):
        d = t * L[-1]
        i = max(0, min(len(L) - 2, next((j for j in range(len(L) - 1) if L[j + 1] >= d), len(L) - 2)))
        u = 0 if L[i + 1] == L[i] else (d - L[i]) / (L[i + 1] - L[i])
        return tuple(lerp(a, b, u) for a, b in zip(pts[i], pts[i + 1]))
    return f
# split the front boundary at the shoulder: the vertical fender edge belongs to the door, the forward-running
# tongue gets its own small patch (welded), so no cell is sheared flat along the tongue's lower edge
_top = max((i for i in range(len(FB)) if FB[i][1] > 650), key=lambda i: FB[i][0])   # rearmost point of the rounded shoulder
SH = next(i for i in range(_top + 1, len(FB) - 1)                                   # ...split once the edge runs forward
          if abs(FB[i + 1][1] - FB[i][1]) < .6 * abs(FB[i + 1][0] - FB[i][0]))
SHOULDER = FB[SH]
TONGUE_EDGE = FB[SH:-1]                                     # shoulder -> tip bottom (s, z, |y|)
NV, NV_TOP = 84, 7                                          # door v-steps; the last NV_TOP climb the shoulder's vertical
Lv = poly_fn(FB[:SH + 1])
S_TOP = belt_top(SHOULDER[0])
def Lf(v):
    k1 = (NV - NV_TOP) / NV
    if v <= k1:
        return Lv(v / k1)
    t = (v - k1) / (1 - k1)
    return (SHOULDER[0], lerp(SHOULDER[1], S_TOP, t), None)
REAR_END = TOP_CORNER[0]
Rf = poly_fn(catmull(REAR + [TOP_CORNER], 60))
Tf = poly_fn([(s, belt_top(s)) for s in [SHOULDER[0] + (REAR_END - SHOULDER[0]) * k / 60 for k in range(61)]])
Bf = poly_fn(catmull([FB[0][:2]] + BOTTOM[1:], 40))

# ---------------------------------------------------------------- flank section Y(s, z)
def char(s):
    return interp(CHAR, s)
UPPER = catmull([(0, 0), (.35, .14), (.69, .52), (.86, .95), (1., 1.)], 40)
LOWER = catmull([(0, 0), (.25, .38), (.65, .86), (1., 1.)], 40)
def zl(s):
    return interp(BOTTOM, s)
def zc(s):
    return CREST_Z + char(s) - char(1474)
def Y(s, z):
    """|y| of the flank at station s, height z."""
    w = WIDEN * smooth((s - 1500) / 1100)
    crest = 932 + w
    if z >= zc(s):
        u = min(1., (z - zc(s)) / (belt_top(s) - zc(s)))
        return crest + (ytop(s) - crest) * interp(UPPER, u)
    v = max(0., (z - zl(s)) / (zc(s) - zl(s)))
    y = 911 + w + (crest - 911 - w) * interp(LOWER, v)
    return y - crease_inset(s, z)
def crease_inset(s, z):
    """Below the feature line the lower door is set in, deepening toward the intake."""
    zf = interp(CREASE_F, s)
    grow = smooth((s - CREASE_START[0]) / (CREASE_START[1] - CREASE_START[0])) * (1 - CREASE_EASE * smooth((s - CREASE_EASE_AT[0]) / (CREASE_EASE_AT[1] - CREASE_EASE_AT[0])))
    return CREASE_DEPTH * grow * smooth((zf - z) / CREASE_SOFT + .5)
CREASE_F = catmull(CREASE, 120)                             # one smooth feature line (no slope breaks)

def tongue_delta(s):
    """Correction that makes the tongue's lower edge flush with the fender edge (by station)."""
    pts = sorted((p[0], p[2] - Y(p[0], p[1])) for p in TONGUE_EDGE)
    return interp(pts, s)
def tongue_z(s):
    return interp(sorted((p[0], p[1]) for p in TONGUE_EDGE), s)
def tongue_fix(s, z):
    zt = tongue_z(s)
    return tongue_delta(s) * (1 - smooth((z - zt) / max(belt_top(s) - zt, 1.)))
def front_fix(L):
    if L[2] is None:                                        # the shoulder's vertical: same field as the tongue
        return tongue_fix(L[0], L[1])
    return L[2] - Y(L[0], L[1])

def door_rows(NU=64):
    B0, B1, T0, T1 = Bf(0), Bf(1), Tf(0), Tf(1)
    rows = []
    for i in range(NU + 1):
        u = i / NU
        row = []
        for k in range(NV + 1):
            v = k / NV
            L, R, B, T = Lf(v), Rf(v), Bf(u), Tf(u)
            p = [(1 - v) * B[c] + v * T[c] + (1 - u) * L[c] + u * R[c]
                 - ((1 - u) * (1 - v) * B0[c] + u * (1 - v) * B1[c] + (1 - u) * v * T0[c] + u * v * T1[c]) for c in (0, 1)]
            y = Y(*p) + front_fix(L) * (1 - smooth(u / .14))      # flush with the fender at the front edge
            row.append((p[0], -y, p[1]))
        rows.append(row)
    return rows
door = door_rows()

def tongue_rows(NU_T=8):
    """Tip -> shoulder; each row runs from the tongue's lower edge up to the door top line."""
    k1 = NV - NV_TOP
    tip = TONGUE_EDGE[-1]
    rows = []
    for i in range(NU_T + 1):
        s_ = lerp(tip[0], SHOULDER[0], i / NU_T)
        if i == NU_T:
            rows.append([door[0][k] for k in range(k1, NV + 1)])
            continue
        z0, z1 = tongue_z(s_), belt_top(s_)
        row = []
        for k in range(NV_TOP + 1):
            z = lerp(z0, z1, k / NV_TOP)
            row.append((s_, -(Y(s_, z) + tongue_fix(s_, z)), z))
        rows.append(row)
    return rows
tongue = tongue_rows()

def jamb_rows(w=16.0, inset=11.0):
    """Dark door-jamb strip behind the front shut line, so nothing bright shows through the gap."""
    pts = [p for p in FB[:-1]]
    rows = []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        t = unit((b[0] - a[0], b[1] - a[1]))
        n = (t[1], -t[0])
        c = (p[0] - n[0] * SHUT / 2, p[1] - n[1] * SHUT / 2)
        rows.append([(c[0] + n[0] * d, -(p[2] - inset), c[1] + n[1] * d) for d in (-w, 0., w)])
    return rows
jamb = jamb_rows()


def handle_loop():
    """Rounded-rectangle outline of the flush handle flap, following the door skin."""
    (cs, cz), L, H, r = HANDLE['centre'], HANDLE['length'], HANDLE['height'], HANDLE['radius']
    pts = []
    for (ox, oz), a0 in (((L / 2 - r, H / 2 - r), 0), ((-L / 2 + r, H / 2 - r), 90), ((-L / 2 + r, -H / 2 + r), 180), ((L / 2 - r, -H / 2 + r), 270)):
        for k in range(7):
            a = (a0 + 90 * k / 6) * pi / 180
            from math import cos
            pts.append((cs + ox + r * cos(a), cz + oz + r * sin(a)))
    tilt = (interp(CHAR, cs + 100) - interp(CHAR, cs - 100)) / 200
    pts = resample(pts + pts[:1], 90)[:-1]                  # dense, so the straight runs follow the skin's curvature
    return [(s, -(Y(s, z + (s - cs) * tilt) + HANDLE['proud']), z + (s - cs) * tilt) for s, z in pts]
handle = handle_loop()

def build():
    grids = {'Door_L': (door, PANEL_T), 'Door_R': (mirror_rows(door), PANEL_T),
             'Door_Tongue_L': (tongue, PANEL_T), 'Door_Tongue_R': (mirror_rows(tongue), PANEL_T),
             'Door_Jamb_L': (jamb, 1.5), 'Door_Jamb_R': (mirror_rows(jamb), 1.5)}
    m = lambda pts: [(x, -y, z) for x, y, z in pts]
    curves = {'Door_Handle_L': (handle, True, HANDLE['tube']), 'Door_Handle_R': (m(handle), True, HANDLE['tube'])}
    return write(root, STAGE, grids, curves)

if __name__ == '__main__':
    print(build(), 'parts')
    print('shoulder', SHOULDER, 'tongue', [[tuple(round(c) for c in p) for p in r] for r in tongue])
    for s, z in ((1500, 230), (1500, 485), (1500, 760), (2100, 250), (2500, 260), (2500, 620), (2700, 330)):
        print((s, z), round(Y(s, z), 1))
