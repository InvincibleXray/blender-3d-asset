"""Step 00P grids and lofts (mm), left side."""
import sys
from math import pi, sqrt, sin, cos, atan2
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
g0, h0, i0 = load_step('step00g', 'g00g'), load_step('step00h', 'g00h'), load_step('step00i', 'g00i')
L = {}                                                       # name -> loft spec
# ---------------------------------------------------------------- mirror head: rings from the rear opening to the nose line
R2 = rounded(HEAD, HEAD_R, 5, 3)                             # (|y|, z); index 0 = inner corner, N/2 = outer corner
N = len(R2); H = N // 2
y0, y1 = min(p[0] for p in R2), max(p[0] for p in R2)
def vf(y): return min(1., max(0., (y - y0) / (y1 - y0)))
def s_rear(y, z): return lerp(HEAD_REAR[0], HEAD_REAR[1], vf(y)) - HEAD_REAR[2] * (z - 860.)
def nose(k):
    k = k if k <= H else N - k
    ym = (R2[k][0] + R2[(N - k) % N][0]) / 2
    v = vf(ym)
    turn = 46. * max(0., 1 - v / .22) ** 2                       # the inner end of the nose line curves back: no beak
    return (lerp(NOSE_S[0], NOSE_S[1], v ** NOSE_S[2]) + turn, lerp(*NOSE_Y, v), lerp(*NOSE_Z, v))
TT = [0., .012, .05, .14, .27, .40, .53, .65, .75, .83, .89, .935, .965, .985, 1.]
def head_ring(t):
    out = []
    for k, (y, z) in enumerate(R2):
        n = nose(k)
        up = smooth(.5 + (z - n[2]) / 36.)
        g = lerp((1 - t ** LOW_POW[0]) ** LOW_POW[1], (1 - t ** TOP_POW[0]) ** TOP_POW[1], up)
        s = lerp(s_rear(y, z), n[0], t)
        out.append((s, -lerp(n[1], y, (1 - t ** 3.4) ** .8), lerp(n[2], z, g)))
    return out
shell = [head_ring(t) for t in TT]
def rear_ring(d):
    """Rear outline moved d mm inward, corners kept soft."""
    q = ring_inset([(s_rear(y, z), -y, z) for y, z in HEAD], d)
    return [(s_rear(-y, z), y, z) for _, y, z in rounded(q, [max(r - d, 2.5) for r in HEAD_R], 5, 3)]
lip = rear_ring(GLASS_LIP)
back = lambda ring, d: [(p[0] - d, p[1], p[2]) for p in ring]
L['Mirror_Head'] = loft_data([back(rear_ring(GLASS_LIP + .8), 15.), back(lip, 13.), back(lip, 1.), back(rear_ring(3.2), -.2)] + shell, (True, False))
bz = [rear_ring(d) for d in (GLASS_LIP + .9, GLASS_INSET)]
L['Mirror_Bezel'] = loft_data([back(bz[0], 12.), back(bz[0], 4.5), back(rear_ring(GLASS_LIP + 1.9), 3.4), back(rear_ring(GLASS_INSET - 1.), 3.8), back(bz[1], 5.), back(bz[1], 12.)], (False, False)) | {'loop': True}
gl = [rear_ring(GLASS_INSET + d) for d in (.5, 1.4)]
L['Mirror_Glass'] = loft_data([back(gl[0], 11.4), back(gl[0], GLASS_DEPTH + .8), back(gl[1], GLASS_DEPTH)], (True, True))

# ---------------------------------------------------------------- mirror arm: from the head down to the door skin
A, B = [(p[0], -p[1], p[2]) for p in ARM]
ax = unit(sub(B, A))
th = unit(cross(ax, (1., 0., 0.)))                           # thickness direction, across the chord
def arm_ring(t, grow=0.):
    c = tuple(lerp(a, b, t) for a, b in zip(A, B))
    f = min(1., max(0., t))
    w, h = lerp(*ARM_CHORD, f) / 2 + grow, lerp(*ARM_THICK, f) / 2 + grow
    poly = [(-w, 0.), (-w * .62, h), (w * .55, h), (w, h * .35), (w, -h * .55), (w * .6, -h), (-w * .62, -h)]
    return [add(c, add((x, 0., 0.), mul(th, q))) for x, q in rounded(poly, [6., 8., 7., 5., 5., 7., 8.], 5, 2)]
def on_door(t_ring, sink):
    """Points of a ring moved along the arm axis until they sit `sink` mm below the door skin."""
    out = []
    for p in t_ring:
        lo, hi = -260., 160.
        for _ in range(40):
            m = (lo + hi) / 2
            q = add(p, mul(ax, m))
            if abs(q[1]) > i0.Y(q[0], min(q[2], i0.belt_top(q[0]) - 1.)) - sink: lo = m
            else: hi = m
        out.append(add(p, mul(ax, lo)))
    return out
sp = ARM_SPLIT
foot = on_door(arm_ring(1.), 1.5)
def toward(r, t, u): return [tuple(lerp(a, b, u) for a, b in zip(p, q)) for p, q in zip(arm_ring(t), r)]
L['Mirror_Arm_Upper'] = loft_data([arm_ring(0.), arm_ring(sp - .02), arm_ring(sp - .012)], (True, True))
L['Mirror_Arm_Joint'] = loft_data([arm_ring(sp - .03, -2.5), arm_ring(sp + .03, -2.5)], (True, True))
L['Mirror_Arm'] = loft_data([arm_ring(sp + .012), arm_ring(sp + .02)] + [toward(foot, sp + .02, u) for u in (.3, .6, .85, .97, 1.)], (True, True))
L['Mirror_Gasket'] = loft_data([on_door(arm_ring(1., 1.8), q) for q in (1.2, -.8, -2.2)], (True, True))

# ---------------------------------------------------------------- side window details
G = {}
def post():
    rings = []
    e0, e1 = h0.Sg(BAR[0], .004, -3.4), h0.Sg(BAR[1], .985, -3.4)
    inn = unit(cross(sub(e1, e0), (1., 0., 0.)))
    if inn[1] < 0: inn = mul(inn, -1)
    for w in (0., .5, 1.):
        c = tuple(lerp(p, q, w) for p, q in zip(e0, e1))
        rings.append([add(c, add((x, 0., 0.), mul(inn, d))) for x, d in rounded([(-BAR[2] / 2, 0.), (BAR[2] / 2, 0.), (BAR[2] / 2, 12.), (-BAR[2] / 2, 12.)], 2.5, 3, 0)])
    return loft_data(rings)
L['Quarterlight_Bar'] = post()
WS = [lerp(WAIST[0], WAIST[1], k / 120) for k in range(121)]
waist = [h0.Sg(s, .016, WAIST[3]) for s in WS]
# black corner cap: from the pillar foot over the glass front edge, one surface with the door tongue below it
PIL = [(1237., 800., 795.), (1260., 797., 804.), (1280., 793., 813.), (1300., 786., 826.), (1318., 777., 836.), (1337., 771., 850.)]   # pillar edge measured on 0G
FE = sorted((p[0], abs(p[1]), p[2]) for p in i0.P_EDGE if 1200 < p[0] < 1372)
s0c, s1c, s2c = CAP
def glass_pt(s, w): return h0.Sg(s, w, 4.9)
def w_low(s):
    z = i0.belt_top(s) + 3.5
    return next(k / 400 for k in range(401) if glass_pt(s, k / 400)[2] >= z)
W1 = .945
VL, VG = 7, 14                                               # columns below / above the door's top edge
wl = w_low(s1c)
low_z, low_y = interp(FE, s1c, 2), i0.Y(s1c, interp(FE, s1c, 2) + 6.) + i0.tongue_fix(s1c + 5., interp(FE, s1c, 2) + 6.)
g_ = glass_pt(s1c, wl)
REF = [(lerp(low_y, -g_[1], k / VL) + 3. * sin(pi * k / VL), lerp(low_z + 5.5, g_[2], k / VL)) for k in range(VL)] + [(-p[1], p[2]) for p in (glass_pt(s1c, lerp(wl, W1, k / VG)) for k in range(VG + 1))]
fill = []
for k in range(13):
    s = lerp(s0c, s1c, k / 12); u = smooth(k / 12)
    if k == 12: fill.append([(s1c, -y, z) for y, z in REF]); break
    a = (interp(FE, s, 1) - lerp(5.5, 3., u), interp(FE, s, 2) + lerp(.5, 2., u))
    b = (lerp(interp(PIL, s, 1) - 1., REF[-1][0], smooth((s - 1312.) / 22.)), lerp(interp(PIL, s, 2) - 4., REF[-1][1], smooth((s - 1312.) / 22.)))
    a = tuple(lerp(p, q, smooth((s - 1300.) / 34.)) for p, q in zip(a, REF[0]))
    A0, B0 = REF[0], REF[-1]
    f = min(1., max(0., (b[1] - a[1]) / (B0[1] - A0[1])))
    row, T_ = [], len(REF) - 1
    for j, (y, z) in enumerate(REF):                         # same profile, scaled toward the tip, so the cap reads flat
        v = (z - A0[1]) / (B0[1] - A0[1])
        bulge = y - lerp(A0[0], B0[0], v)
        row.append((s, -(lerp(a[0], b[0], v) + bulge * f), lerp(a[1], b[1], v)))
    fill.append(row)
G['Corner_Cap'] = (fill, 1.)
G['Corner_Cap_Rear'] = ([[glass_pt(s, lerp(w_low(s), W1, k / VG)) for k in range(VG + 1)] for s in [lerp(s1c, s2c, i / 6) for i in range(7)]], 1.)
G['Corner_Cap_Rear'][0][0] = fill[-1][VL:]

# front wheel houses: rolled liner plus inner wall
FL = FRONT_LINER; AX, AZ = TYRES['Front'][0], TYRES['Front'][2]
AN = [lerp(*FL['angles'], k / 48) * pi / 180 for k in range(49)]
G['Front_Liner'] = ([[(AX + FL['r'] * cos(a), -lerp(*FL['y'], t), AZ + FL['r'] * sin(a)) for t in (0., .33, .66, 1.)] for a in AN], 2.5)
def wall_pt(a, f):
    r = FL['r'] - 4.
    if sin(a) < 0: r = min(r, (AZ - FL['floor']) / -sin(a))
    return (AX + r * f * cos(a), -FL['y'][1] + 4., AZ + r * f * sin(a))
G['Front_Liner_Wall'] = ([[wall_pt(2 * pi * k / 64, f) for f in (1., .72, .45, .2)] for k in range(65)], 2.)

# ---------------------------------------------------------------- wipers (asymmetric: one tandem pair)
def on_glass(s, y, h):
    n = g0.normal(s, y); return add((s, y, g0.F(s, y)), mul(n, h)), n
W, HW = {}, []
for i, ((ps, py), yc, half) in enumerate(WIPERS):
    ya, yb = yc - half, yc + half
    sa, sb = g0.s_base(ya) + BLADE_CLEAR, g0.s_base(yb) + BLADE_CLEAR
    low = max(g0.s_base(lerp(ya, yb, k / 20)) + BLADE_CLEAR - lerp(sa, sb, k / 20) for k in range(21))
    sa, sb = sa + max(low, 0.), sb + max(low, 0.)
    rub, beam = [], []
    for k in range(25):
        u = k / 24
        y, s = lerp(ya, yb, u), lerp(sa, sb, u)
        e = min(1., .35 + 8. * min(u, 1 - u))
        d = unit((sb - sa, yb - ya, 0.))
        c, n = on_glass(s, y, 0.)
        x = unit(cross(n, d))
        if x[0] < 0: x = mul(x, -1)                          # x points up the glass
        pt = lambda a, h: add(c, add(mul(x, a), mul(n, h)))
        rub.append([pt(-.8, 1.), pt(.8, 1.), pt(1.4, 5.5), pt(-1.4, 5.5)])
        beam.append([pt(-5. * e, 5.7), pt(5. * e, 5.7), pt(5.4 * e, 7.5), pt(1.5 * e, 8. + 7. * e), pt(-.5 * e, 8. + 7. * e), pt(-5.4 * e, 8.)])
    W[f'Wiper_Rubber_{i}'], W[f'Wiper_Beam_{i}'] = loft_data(rub), loft_data(beam)
    sm = lerp(sa, sb, .5)
    tip, nt = on_glass(sm, yc, 18.)
    base, nb = on_glass(ps, py, 9.5)
    arm = []
    for k in range(17):
        u = k / 16
        y, s = lerp(py, yc, u), lerp(ps, sm, u)
        c, n = on_glass(s, y, lerp(9.5, 19.4, smooth(u / .60)))
        d = unit(sub(tip, base)); x = unit(cross(n, d))
        w, h = lerp(5.6, 3.2, smooth(u * 1.3)), lerp(3.2, 2.2, u)
        arm.append([add(c, add(mul(x, a), mul(n, b))) for a, b in rounded([(-w, -h), (w, -h), (w * .75, h), (-w * .75, h)], 1.6, 3, 0)])
    W[f'Wiper_Arm_{i}'] = loft_data(arm)
    c, n = on_glass(ps, py, 0.)
    x = unit(cross(n, (0., 1., 0.))); yv = cross(n, x)
    W[f'Wiper_Pivot_{i}'] = loft_data([[add(c, add(add(mul(x, r * cos(a)), mul(yv, r * sin(a))), mul(n, h))) for a in [2 * pi * q / 24 for q in range(24)]]
                                       for r, h in ((12., -2.), (12., 4.5), (11., 5.5), (9.5, 5.8), (9.5, 12.4), (8., 13.6), (3., 14.))])
    W[f'Wiper_Clip_{i}'] = loft_data([[add(c2, add(mul(x2, a), mul(n2, b))) for a, b in rounded([(-7.5, 6.2), (7.5, 6.2), (6., 15.2), (-6., 15.2)], 2., 3, 0)]
                                      for c2, n2, x2 in [(lambda q, m: (q, m, unit(cross(m, unit((sb - sa, yb - ya, 0.))))))(*on_glass(sm + (sb - sa) * t, yc + (yb - ya) * t, 0.)) for t in (-.055, -.03, .03, .055)]])

# ---------------------------------------------------------------- plain nose shield
bs, bw, bh = BADGE
slope = atan2(interp(NOSE, bs + 25) - interp(NOSE, bs - 25), 50.)
up, out = (cos(slope), 0., sin(slope)), (-sin(slope), 0., cos(slope))
HALF = [(0., -.5), (.50, -.28), (.86, .02), (1., .34), (.93, .47), (.55, .46), (0., .5)]
def shield(scale, h):
    q = catmull([(x * bw, v * bh) for x, v in HALF[:5]], 13) + [(x * bw, v * bh) for x, v in HALF[5:]]
    ring = q + [(-x, v) for x, v in q[-2:0:-1]]
    c = (bs, 0., interp(NOSE, bs))
    res = []
    for x, v in ring:
        x, v = x - scale * (x / bw) * 1., v - scale * (2 * v / bh)
        s = bs + v * up[0]
        z = interp(NOSE, s)                                  # follows the bumper's curve
        res.append((s + out[0] * h, x, z + out[2] * h))
    return res
W['Badge_Rim'] = loft_data([shield(0., -2.), shield(0., 2.2), shield(.8, 3.), shield(3., 3.), shield(3.6, 2.4), shield(3.6, .6)], (True, True))
W['Badge_Field'] = loft_data([shield(3.9, .8), shield(3.9, 2.), shield(4.8, 2.5), shield(12., 3.4), shield(20., 3.8)], (True, True))

# ---------------------------------------------------------------- tyres
def tyre(station, yc, r, h, n_pitch):
    b = 254.
    k = h / 122.5
    side = [(b, h - 13), (b + 5, h - 9.5), (b + 9, h - 5.6), (b + 14, h - 5.), (b + 16, h - 8.8), (b + 20, h - 8.4), (b + 23.5, h - 2.4), (b + 29, h - .4), (b + 34, h - .1),
            (b + 34.6, h - 1.2), (b + 36.6, h - 1.3), (b + 37.2, h - .2), (b + 42, h - .6), (b + 42.6, h - 1.8), (b + 44.6, h - 2.1), (b + 45.2, h - 1.2)]
    a, e = r - 25.5, r - .9
    th = h * TREAD
    n_s = 9
    P0, P1, P2 = (r - 25., h - 2.6), (r - 4.2, h - 4.), (r - 1.3, th)      # shoulder: quadratic bend into the tread
    side += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * s for p, q, s in zip(P0, P1, P2)) for t in [i / n_s for i in range(n_s + 1)]]
    crown = lambda y: r - 1.3 * (y / th) ** 2
    ys = []
    for f in GROOVES:
        c, w = f * h * .82, GROOVE_W * (1.12 if h > 130 else 1.) / 2
        ys += [(c + w, 0.), (c + w - .7, .9), (c + w - 1.6, 1.), (c - w + 1.6, 1.), (c - w + .7, .9), (c - w, 0.)]
    mids = [th * .93, th * .82, (ys[0][0] + th * .82) / 2, ys[0][0] + 1.5, ys[5][0] - 1.5, (ys[5][0] + ys[6][0]) / 2, ys[6][0] + 1.5, ys[11][0] - 1.5, ys[11][0] * .5]
    tread = sorted([(y, 0.) for y in mids] + ys, reverse=True)
    half = [(q[0], q[1], 0.) for q in side] + [(crown(y) - d * GROOVE_D, y, 1.) for y, d in tread]
    full = half + [(crown(0.), 0., 1.)] + [(p, -q, f) for p, q, f in half[::-1]]
    c1, c2 = ys[0][0], ys[6][0]
    def cut(y, j):
        """Depth fraction of the cross cuts at this rib; odd / even pitches differ on the centre ribs."""
        q = abs(y)
        if q > c1 + 1.:
            e = h * (.95 if j % 2 else .87)                  # long and short shoulder cuts in turn
            return 1 - smooth((q - e) / (h * .04))
        if c2 + 1. < q < c1 - 8.: return (1. if j % 2 else 0.) * smooth((q - c2 - 9.) / 5.)
        return 0.
    def skew(y):
        q = abs(y)
        return -.62 * q / r * (1 + .25 * smooth((q - c1) / 30.)) + (.10 if y > 0 else 0.)
    pitch = 2 * pi / n_pitch
    sub_ = [0., .5 / r, (SIPE_W - .5) / r, SIPE_W / r, pitch * .42, pitch * .7]
    rings = []
    for j in range(n_pitch):
        for m, d in enumerate(sub_):
            ring = []
            for p, y, f in full:
                q = cut(y, j)
                if abs(y) > h - 8. and p < r - 14.: q = 0.
                w = smooth((p - (r - 16.)) / 8.)
                p2 = p - (SIPE_D * q * w if m in (1, 2) else 0.)
                if f and p < r - 2.5: p2 = p                  # groove floors stay level
                an = j * pitch + d + skew(y) * smooth((p - (r - 45.)) / 22.)
                ring.append((station + p2 * sin(an), -(yc + y), r + p2 * cos(an)))
            rings.append(ring)
    return rings
TY = {k: tyre(*v) for k, v in TYRES.items()}

def build():
    g, curves, lofts = {}, {}, dict(W)
    for n, (rows, t) in G.items():
        g[n + '_L'], g[n + '_R'] = (rows, t), (mirror_rows(rows), t)
    curves['Waist_Seal_L'] = (waist, False, WAIST[2]); curves['Waist_Seal_R'] = ([(a, -b, c) for a, b, c in waist], False, WAIST[2])
    for n, d in L.items():
        lofts[n + '_L'], lofts[n + '_R'] = d, mirror_loft(d)
    for n, r in TY.items():
        d = {'rings': [[blender(p) for p in q] for q in r], 'caps': [False, False], 'loop': True}
        lofts[f'Tyre_{n}_L'], lofts[f'Tyre_{n}_R'] = d, mirror_loft(d)
    return write(root, STAGE, g, curves, {'lofts': lofts}) + len(lofts)

if __name__ == '__main__':
    print(build(), 'parts')
    f = [tuple(round(c) for c in p) for p in foot]
    print('arm foot s', min(p[0] for p in f), max(p[0] for p in f), 'z', min(p[2] for p in f), max(p[2] for p in f), 'head y', round(min(p[1] for p in shell[0])), 's', round(min(p[0] for r in shell for p in r)))
