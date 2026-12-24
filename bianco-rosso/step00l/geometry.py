"""Step 00L grids (mm): deck + trailing edge (welded), cover frame with well wall, louvre blades, engine glass, red strips, seam backing."""
import sys
from math import sqrt, pi, sin
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
h0 = load_step('step00h', 'g00h')
base = h0.base
def Yin(s): return interp(h0.SAIL_INNER, s)                  # sail inner edge |y|
def side(s): return Yin(s) - DECK_GAP
def zt(s, y): return base(s, abs(y))

def spread(knots, n, tight):
    """Stations through all knots with extra columns hugging each knot."""
    L, out = knots[-1] - knots[0], [knots[0]]
    for a, b in zip(knots, knots[1:]):
        m = max(1, round(n * (b - a) / L))
        out += [a + tight] + [lerp(a, b, k / m) for k in range(1, m)] + [b - tight, b]
    return out

# ---------------------------------------------------------------- deck between the sails
cs = DECK_CHAMFER[0]
def front(c):
    c = abs(c)
    return DECK_FRONT if c <= cs else lerp(DECK_FRONT, DECK_FRONT_SIDE, (c - cs) / (1 - cs))
CH = spread([0., cs, 1.], 18, .006)
CC = [-c for c in CH[:0:-1]] + CH
NB = 12
def deck_pt(c, t):
    s = lerp(front(c), BAND_S, t)
    y = c * side(s)
    return (s, y, zt(s, y))
TT = [0., .022] + [k / NB for k in range(1, NB)] + [.99, 1.]
deck = []
for j, t in enumerate(TT):
    deck.append([deck_pt(c, t) for c in CC])
ret = []
for f in (1., .45):                                          # front return (edge of the engine opening)
    ret.append([(p[0] + 2.5 * f, p[1] - (1 if c > 0 else -1) * 7. * f * smooth((abs(c) - .85) / .15), p[2] - 24. * f) for p, c in zip(deck[0], CC)])
deck = ret + deck

# ---------------------------------------------------------------- trailing edge band (full width)
Y0 = side(BAND_S)
k0 = load_step('step00k', 'g00k')
QE = [(k0.PO[i][1], k0.PO[i][0], k0.PO[i][2]) for i in range(k0.I_T - 1, k0.I_O + 3)]
def tail_front(y):
    """Front line of the band: deck end, then just behind the sail tails and the quarter's upper rear edge."""
    y = abs(y)
    if y <= Y0: return (BAND_S, y, zt(BAND_S, y))
    s0 = h0.SAIL_END
    Ey, Ez = h0.E(s0)
    k = min(1., (y - Y0) / (Ey - Y0))
    lo, hi = h0.H_IN, 1.
    if y <= Ey:                                              # invert the sail section for this y
        lo, hi = h0.LAM_R + (1 - h0.LAM_R) * h0.H_IN, 1.
        for _ in range(30):
            m = (lo + hi) / 2
            if -h0.U(s0, m)[1] < y: lo = m
            else: hi = m
        return (BAND_S, y, h0.U(s0, hi)[2] - 1.)
    w = smooth((y - Ey) / 35.)                               # beyond the sail the joint follows the quarter's rear edge
    return (lerp(BAND_S, interp(QE, y) + TIP_GAP, w), y, lerp(Ez - 1., interp(QE, y, 2), w))
def tail_rear(y):
    u = abs(y) / TAIL_HALF
    return (lerp(TAIL_CENTRE[0], TAIL_TIP[0], u ** TAIL_POW[0]), abs(y), lerp(TAIL_CENTRE[1], TAIL_TIP[1], u ** TAIL_POW[1]))
OUT = [Y0 + x for x in (2.,)] + [lerp(Y0, TAIL_HALF, k / 12) for k in range(1, 12)] + [TAIL_HALF - 2.5, TAIL_HALF]
BY = [-y for y in OUT[::-1]] + [c * Y0 for c in CC] + OUT
NS = 8
band = []
BT = [0., .03] + [k / NS for k in range(1, NS)] + [.975, 1.]
for tb in BT:
    row = []
    for y in BY:
        a, b = tail_front(y), tail_rear(y)
        ds = b[0] - a[0]
        e = max(3.2 / ds, .02)                               # edge-hugging rows keep a real distance, even at the short tips
        t = 0. if tb == 0 else 1. if tb == 1 else lerp(e, 1 - e, (tb - BT[1]) / (BT[-2] - BT[1]))
        m0 = (zt(BAND_S, min(abs(y), Y0)) - zt(BAND_S - 20., min(abs(y), Y0))) / 20. * ds
        m1 = TAIL_KICK * ds
        h = (2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2)
        row.append((a[0] + ds * t, y, h[0] * a[2] + h[1] * m0 + h[2] * b[2] + h[3] * m1))
    band.append(row)
for ds, dz in ((-.8, -.12), (-3., -1.), (-LIP_UNDER, -1.15)):   # lip face and return underneath
    row = []
    for y, a, p in zip(BY, band[0], band[len(BT) - 1]):
        k = smooth((p[0] - a[0] - 16) / 60.)                # the tips taper to a thin edge
        row.append((p[0] + lerp(ds * .3 if ds > -10 else -7., ds, k), y, p[2] + LIP_DROP * dz * (.42 + .58 * k)))
    band.append(row)
o_ = len(OUT)
for j in range(len(CC)):                                     # weld line: identical points
    band[0][o_ + j] = deck[-1][j]

# ---------------------------------------------------------------- engine cover frame: half outline, mirrored
re = sorted([(abs(p[1]), p[0]) for p in h0.roof[-1] if p[1] <= 0])          # roof rear edge s(|y|)
yc, sc_ = COVER_CORNER
P = [(interp(re, yc * k / 6) + COVER_FRONT_GAP, yc * k / 6) for k in range(7)]
sides = [sc_ + (DECK_FRONT_SIDE - COVER_CLEAR * 1.6 - sc_) * k / 10 for k in range(11)]
P += [(s, Yin(s) - COVER_SIDE_GAP) for s in sides]
P += [(DECK_FRONT - COVER_CLEAR, cs * side(DECK_FRONT) - 1.), (DECK_FRONT - COVER_CLEAR, 0.)]
def offset_in(P, w):
    """Offset the half outline toward the inside (mitred); the ends stay on the centre line."""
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
    return out
corner = [i for i in range(len(P)) if i in (6, 7, 17, 18)]
def dense(O, I):
    """Matching points on both outlines, extra columns at the corners."""
    o, q = [], []
    for i in range(len(O) - 1):
        L = sqrt(sum((a - b) ** 2 for a, b in zip(O[i], O[i + 1])))
        ts = [0.]
        if i in corner: ts.append(3. / L)
        m = max(1, round(L / 60))
        ts += [k / m for k in range(1, m)]
        if i + 1 in corner: ts.append(1 - 3. / L)
        for t in ts:
            o.append(tuple(lerp(a, b, t) for a, b in zip(O[i], O[i + 1])))
            q.append(tuple(lerp(a, b, t) for a, b in zip(I[i], I[i + 1])))
    return o + [O[-1]], q + [I[-1]]
assert all(abs(p[1]) >= 0 for p in P)
IN = offset_in(P, FRAME_W)
WELL = offset_in(P, FRAME_W + 5)
for Q in (P, IN, WELL):                                      # both halves meet exactly on the centre line
    Q[0], Q[-1] = (Q[0][0], 0.), (Q[-1][0], 0.)
O2, I2 = dense(P, IN)
_, W2 = dense(P, WELL)
def fpt(p, depth): return (p[0], -p[1] if p[1] else 0., zt(p[0], p[1]) - depth)
frame = []
for o, i, w in zip(O2, I2, W2):
    mid = lambda t: tuple(lerp(a, b, t) for a, b in zip(o, i))
    d = FRAME_RECESS
    frame.append([fpt(mid(.05), d + 14), fpt(mid(0.), d + 1.5), fpt(mid(.06), d), fpt(mid(.5), d + 2.), fpt(mid(.93), d + 5.),
                  fpt(i, d + 7.), fpt(tuple(lerp(a, b, .5) for a, b in zip(i, w)), d + 45), fpt(w, WELL_DEPTH)])

# ---------------------------------------------------------------- louvre blades
wl = [(p[0], p[1]) for p in WELL[6:]]                        # inner wall, side part: (s, half width)
wl = [wl[0]] + sorted(wl[1:-1])
def W(s): return interp(wl, s) - 3.
def zig(c, k):
    c = abs(c)
    for a, b in zip(CHEVRON, CHEVRON[1:]):
        if c <= b[0]:
            return lerp(a[k], b[k], (c - a[0]) / (b[0] - a[0]))
    return CHEVRON[-1][k]
CK = spread([q[0] for q in CHEVRON], 16, .007)
CL = [-c for c in CK[:0:-1]] + CK
TL = [0., .12, .3, .5, .7, .86, .97, 1.]
louvres = []
for s0 in LOUVRES:
    rows = []
    for t in TL:
        row = []
        for c in CL:
            s1 = s0 + zig(c, 1)
            s = lerp(max(s0 - LOUVRE_CHORD + .35 * zig(c, 1), WELL[6][0] + 12.), s1, t)
            hw = W(s) - 1.                                   # every blade is cut to the frame, chamfers included
            depth = lerp(LOUVRE_LOW, LOUVRE_HIGH, 1 - (1 - t) ** 1.5) - zig(c, 2) * t
            row.append((s, c * hw, zt(s, c * hw) - depth))
        rows.append(row)
    last = rows[-1]
    for ds, dz in ((.8, -.3), (-1.5, -1.)):
        rows.append([(p[0] + ds, p[1], p[2] + LOUVRE_LIP * dz) for p in last])
    louvres.append(rows)

# ---------------------------------------------------------------- engine glass, strips, backing
gl = []
G0, G1 = WELL[0][0] + 8, WELL[-1][0] - 8
fr = [(p[0], p[1]) for p in WELL]
def half(s):
    """Half width of the well at station s (front corner, side, chamfer)."""
    best = 0.
    for a, b in zip(fr, fr[1:]):
        if min(a[0], b[0]) <= s <= max(a[0], b[0]) and abs(b[0] - a[0]) > 1e-6:
            t = (s - a[0]) / (b[0] - a[0]); best = max(best, lerp(a[1], b[1], t))
    return best - 9
ks = sorted([G0, G0 + 20] + [p[0] for p in WELL[6:8]] + [lerp(WELL[7][0], WELL[17][0], k / 6) for k in range(1, 7)] + [WELL[18][0] - 60, G1])
ks = [s for s in ks if G0 <= s <= G1]
for s in ks:
    gl.append([(s, c * half(s), zt(s, c * half(s)) - GLASS_DEPTH) for c in [k / 8 - 1 for k in range(17)]])
strip = []
NSR = 24
for k in range(NSR + 1):
    t = k / NSR
    s = lerp(*STRIP_S, t)
    w = STRIP_W
    y = Yin(s) - COVER_SIDE_GAP - FRAME_W * .42
    z = lambda yy: zt(s, yy) - FRAME_RECESS + .4
    strip.append([(s, -(y + x * w / 2), z(y + x * w / 2) + h) for x, h in ((-1., 0.), (-.8, STRIP_PROUD + .6), (0., STRIP_PROUD + .9), (.8, STRIP_PROUD + .6), (1., 0.))])
seam = [[(s, -(Yin(s) - 8 - x), zt(s, Yin(s)) - 12) for x in (0., 12., 24.)] for s in [lerp(DECK_FRONT_SIDE + 62, 4216., k / 14) for k in range(15)]]

def build():
    grids = {'Deck': (deck, PANEL_T), 'Deck_Tail': (band, PANEL_T),
             'Cover_Frame_L': (frame, 3.), 'Cover_Frame_R': (mirror_rows(frame), 3.), 'Engine_Glass': (gl, 4.)}
    for i, r in enumerate(louvres):
        grids[f'Louvre_{i + 1}'] = (r, 2.5)
    for k, r, t in (('Cover_Accent', strip, 1.5), ('Deck_Seam', seam, 1.5)):
        grids[k + '_L'] = (r, t); grids[k + '_R'] = (mirror_rows(r), t)
    return write(root, STAGE, grids, {})

if __name__ == '__main__':
    print(build(), 'parts; deck', len(deck), len(deck[0]), 'band', len(band), len(band[0]), 'frame', len(frame))
    print('Y0', round(Y0), 'sail end', [round(c) for c in h0.E(4230)], 'z centre', round(zt(BAND_S, 0)), round(zt(BAND_S, Y0)))
    print('outline', [tuple(round(c) for c in p) for p in P][::3])
    print('well', [tuple(round(c) for c in p) for p in WELL][::3])
