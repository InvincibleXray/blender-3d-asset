"""Step 00H grids (mm): roof + rear pillars (one continuous surface), door + quarter glass, B-pillar trim, seals.

The upper body is one surface U(s, lam):
  lam in [0, LAM_R]   -> the crowned roof / deck surface (0G F(s, y), then the press-photo rear centreline)
  lam in [LAM_R, 1]   -> a Hermite roll from that surface down to the outer edge E(s)
E(s) is the window top line, then the quarter-glass rear edge (the buttress), then the rear shoulder line.
The roof grid and the two sail grids share their joint row, and Blender welds them into one mesh.
"""
import sys
from math import sin, cos, pi, sqrt
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))   # after this folder: the old top-level config.py must not shadow ours
from common.geo import *
from config import *
g0 = load_step('step00g', 'g00g')
F = g0.F

# ---------------------------------------------------------------- 0G landmarks
n_left = len(g0.left)
K = g0.CORNERS[0]                                   # left outer header corner (s, y<0, z)
ROLL_E = F(K[0], K[1]) - K[2]
zone = [i for i in range(n_left) if g0.U[g0.K0 + i] > g0.CORNER_ZONE]
second = [i for m, i in enumerate(zone) if (m + 1) / (len(zone) + 1) >= .5]
first = [i for i in range(n_left) if i not in second]

def yedge(s):
    """Roof side edge half width: 0G outline pinned to the corner K, plus extra plan taper to the rear."""
    b = g0.roof_edge_y(s) + (abs(K[1]) - g0.roof_edge_y(K[0])) * max(0., 1 - (s - K[0]) / (ROOF_REAR - K[0]))
    return b - ROOF_TAPER * smooth((s - K[0] - 80) / 800)
def Zcl(s):
    """Centre/silhouette line: the 0G roof up to the crest, then the press-photo fall (parabola into a straight deck)."""
    rise = CREST_RISE * sin(pi * min(1., max(0., (s - 1990) / 960)))
    if s <= CREST:
        return g0.Zc(s) + rise
    x1 = FALL_END - CREST
    if s <= FALL_END:
        return g0.Zc(CREST) - DECK_SLOPE / (2 * x1) * (s - CREST) ** 2 + rise
    return g0.Zc(CREST) - DECK_SLOPE * x1 / 2 - DECK_SLOPE * (s - FALL_END)
def crown_fade(s):
    """The transverse crown relaxes behind the roof so the buttresses carry the silhouette (Huracan sails)."""
    return lerp(1., SAIL_CROWN_KEEP, smooth((s - CROWN_FADE[0]) / (CROWN_FADE[1] - CROWN_FADE[0])))
def base_full(s, y):
    """Fully crowned surface (no fade): defines the window top line."""
    c = g0.crown(y, g0.u_of(s, y) if s < 2300 else 1.) + CROWN_EXTRA * (y / 620.) ** 2 * smooth((s - K[0]) / 260)
    return Zcl(s) - c
def base(s, y):
    """Crowned top surface over the smooth centre line; extra crown away from the header."""
    c = g0.crown(y, g0.u_of(s, y) if s < 2300 else 1.) + CROWN_EXTRA * (y / 620.) ** 2 * smooth((s - K[0]) / 260)
    return Zcl(s) - c * crown_fade(s)

# ---------------------------------------------------------------- window top line (left side, y < 0)
pillar_line = [g0.frame[i][-1] for i in first if g0.frame[i][-1][0] >= DOOR_GLASS['front'] - 12]
roof_line = [(s, -yedge(s), base_full(s, yedge(s)) - ROLL_E) for s in [K[0] + (QUARTER['top_rear'] + 60 - K[0]) * k / 60 for k in range(1, 61)]]
TOP = pillar_line + [K] + roof_line
def top(s):
    return tuple(interp(TOP, s, k) for k in (1, 2))

# ---------------------------------------------------------------- side glass surface Sg(s, w), left side
BELT_S = catmull([tuple(p) for p in BELT], 120)          # smooth belt: no kinks for reflections to ripple on
def belt(s):
    return (s, -interp(BELT_S, s, 1), interp(BELT_S, s, 2))
def topg(s):
    t = (s,) + top(s)
    return add(t, mul(unit(sub(belt(s), t)), GLASS_GAP))
def Sg(s, w, out=0.):
    b, t = belt(s), topg(s)
    p = tuple(lerp(x, y, w) for x, y in zip(b, t))
    n = unit(cross(sub(t, b), (1., 0., 0.)))
    if n[1] > 0:
        n = mul(n, -1)
    return add(p, mul(n, GLASS_BOW * sin(pi * w) + out))
def w_at(s, z):
    b, t = belt(s), topg(s)
    return (z - b[2]) / (t[2] - b[2])
def coons(B, T, L, R, NU, NV, out=0.):
    """Coons patch in (s, w) from four boundary functions of a 0..1 parameter, mapped onto Sg."""
    rows = []
    for i in range(NU + 1):
        u = i / NU
        row = []
        for k in range(NV + 1):
            v = k / NV
            p = [(1 - v) * B(u)[c] + v * T(u)[c] + (1 - u) * L(v)[c] + u * R(v)[c]
                 - ((1 - u) * (1 - v) * B(0)[c] + u * (1 - v) * B(1)[c] + (1 - u) * v * T(0)[c] + u * v * T(1)[c]) for c in (0, 1)]
            row.append(Sg(p[0], p[1], out))
        rows.append(row)
    return rows
def line(a, b):
    return lambda t: (lerp(a[0], b[0], t), lerp(a[1], b[1], t))
def panel(c, NR, NW, out=0.):
    fb, ft, rb, rt = c
    return coons(line(fb, rb), line(ft, rt), line(fb, ft), line(rb, rt), NR, NW, out)

d = DOOR_GLASS
door_edge = ((d['rear_bottom'], 0.), (d['rear_top'], 1.))
def shifted(e, ds):
    return ((e[0][0] + ds, e[0][1]), (e[1][0] + ds, e[1][1]))
door = panel(((d['front'], 0.), (d['front'], 1.), *door_edge), 44, 10)
bp0, bp1 = shifted(door_edge, 3.), shifted(door_edge, 3. + B_PILLAR)
bpillar = panel((*bp0, *bp1), 4, 14, out=1.2)
q0 = shifted(door_edge, 6. + B_PILLAR)
QRT = (QUARTER['top_rear'], 1.)
PT = (QUARTER['point'][0], w_at(*QUARTER['point']))
MIDB = (QUARTER['bottom_mid'][0], w_at(*QUARTER['bottom_mid']))
_QB = None
def q_bottom(u):
    """q0 bottom -> mid -> point through the press-photo guide points (Catmull-Rom, arc-length parameter)."""
    global _QB
    if _QB is None:
        mm = lambda p: (p[0], p[1] * 300.)                   # w scaled to ~mm so arc length is fair
        poly = resample(catmull([mm(q0[0]), mm(MIDB), mm(PT)], 80), 201)
        _QB = [(x, y / 300.) for x, y in poly]
    i = min(199, int(u * 200)); t = u * 200 - i
    return tuple(lerp(a, b, t) for a, b in zip(_QB[i], _QB[i + 1]))
QRT_IN = (QRT[0] - QUARTER['corner'], 1.)                 # top-rear corner rounded (glass is never sharp)
def q_rear(v):
    """Point -> top: straight, then a quadratic blend round the corner into the top edge."""
    f = 1 - QUARTER['corner'] / 245.
    if v <= f:
        return line(PT, QRT)(v)
    a, t = line(PT, QRT)(f), (v - f) / (1 - f)
    return tuple((1 - t) ** 2 * a[k] + 2 * (1 - t) * t * QRT[k] + t * t * QRT_IN[k] for k in (0, 1))
quarter = coons(q_bottom, line(q0[1], QRT_IN), line(q0[0], q0[1]), q_rear, 22, 10)

# ---------------------------------------------------------------- seals and glass-edge offsets
def loop_normals(rows):
    m, n = len(rows), len(rows[0])
    idx = [(0, k) for k in range(n)] + [(i, n - 1) for i in range(1, m)] + \
          [(m - 1, k) for k in range(n - 2, -1, -1)] + [(i, 0) for i in range(m - 2, 0, -1)]
    pts, nrm = [], []
    for i, k in idx:
        du = sub(rows[min(i + 1, m - 1)][k], rows[max(i - 1, 0)][k])
        dv = sub(rows[i][min(k + 1, n - 1)], rows[i][max(k - 1, 0)])
        nn = unit(cross(du, dv))
        pts.append(rows[i][k]); nrm.append(mul(nn, -1) if nn[1] > 0 else nn)
    return pts, nrm, idx
def expand(rows, dist):
    """Boundary loop moved dist mm outward within the glass surface (mitred corners)."""
    pts, nrm, idx = loop_normals(rows)
    c = mul(tuple(sum(p[k] for p in pts) for k in range(3)), 1 / len(pts))
    L = len(pts)
    def side(a, b, nn):
        if sqrt(dot(sub(b, a), sub(b, a))) < 1e-6:
            return None
        o = unit(cross(unit(sub(b, a)), nn))
        return o if dot(o, sub(mul(add(a, b), .5), c)) > 0 else mul(o, -1)
    out = []
    for i, p in enumerate(pts):
        n1 = side(pts[i - 1], p, nrm[i]) or side(pts[i - 2], p, nrm[i])
        n2 = side(p, pts[(i + 1) % L], nrm[i]) or side(p, pts[(i + 2) % L], nrm[i])
        o = unit(add(n1, n2))
        out.append(add(p, mul(o, min(3.2 * dist, dist / max(dot(o, n1), .2)))))
    return out, idx
top_seal = []
for s in [DOOR_GLASS['front'] + (bp0[1][0] + B_PILLAR / 2 - DOOR_GLASS['front']) * k / 90 for k in range(91)]:
    t = (s,) + top(s)
    top_seal.append(add(t, mul(unit(sub(belt(s), t)), SEAL_DROP)))
quarter_seal, _ = expand(quarter, SEAL_R + SEAL_CLEAR)
edge_loop, edge_idx = expand(quarter, GLASS_GAP + 3.)     # window top-line offset + room for subsurf rounding
NQ, NV = len(quarter) - 1, len(quarter[0]) - 1
rear_edge = sorted([p for p, (i, k) in zip(edge_loop, edge_idx) if i == NQ], key=lambda p: p[0])
corner_top = [p for p, (i, k) in zip(edge_loop, edge_idx) if k == NV and i < NQ and p[0] > QUARTER['top_rear'] - 70]

# ---------------------------------------------------------------- outer edge E(s) and the upper surface U(s, lam)
s_top_end = min(p[0] for p in corner_top) - 6
E_PATH = [(p[0], abs(p[1]), p[2]) for p in TOP if K[0] - 1 < p[0] < s_top_end] + \
         [(p[0], abs(p[1]), p[2]) for p in corner_top + rear_edge]
E_PATH = sorted(E_PATH, key=lambda p: p[0])
tip = E_PATH[-1]
dv = unit(sub(tip, E_PATH[-4]))
ctrl = (tip[0] + TIP_BLEND, lerp(tip[1], SAIL_OUTER[0][1], .35), tip[2] - 6.)   # level run-out: no sag behind the tip
end = SAIL_OUTER[0]
E_PATH += [tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for a, b, c in zip(tip, ctrl, end)) for t in [k / 10 for k in range(1, 11)]]
E_PATH += catmull(list(SAIL_OUTER), 20)[1:]
S_P = rear_edge[-1][0]
def E(s):
    return interp(E_PATH, s, 1), interp(E_PATH, s, 2)
def d_out(s):
    """Tangent of the section where it reaches E: into the side glass plane, turning to the shoulder roll."""
    sg = min(s, S_P)
    b, t = belt(sg), (sg,) + top(min(sg, QUARTER['top_rear']))
    g = unit((abs(b[1]) - abs(t[1]), b[2] - t[2]))
    q = smooth((s - QUARTER['top_rear']) / (S_P + 160 - QUARTER['top_rear']))
    sh = unit(SHOULDER_DIR)
    return unit((lerp(g[0], sh[0], q), lerp(g[1], sh[1], q)))
YR_SPLIT = (1 - ROOF_ROLL_BAND) * yedge(ROOF_REAR)
def y_r(s):
    if s <= ROOF_REAR:
        return (1 - ROOF_ROLL_BAND) * yedge(s)
    return lerp(YR_SPLIT, YR_TAIL, smooth((s - ROOF_REAR) / (SAIL_END - ROOF_REAR)))
def U(s, lam):
    """Left-side point (s, -y, z) of the upper surface at station s and section parameter lam (0 centre .. 1 edge)."""
    yr = y_r(s)
    if lam <= LAM_R:
        y = lam / LAM_R * yr
        return (s, -y, base(s, y))
    h = (lam - LAM_R) / (1 - LAM_R)
    # Behind the roof the roll starts at the sail's inner edge, so the sail top stays on the crowned surface.
    a = smooth((s - SAIL_LIFT[0]) / (SAIL_LIFT[1] - SAIL_LIFT[0]))
    h0 = a * H_IN
    yR = lerp(yr, interp(SAIL_INNER, s), a)
    if h0 > 0 and h <= h0:
        y = lerp(yr, yR, h / h0)
        return (s, -y, base(s, y))
    hh = (h - h0) / (1 - h0)
    R = (yR, base(s, yR))
    slope = base(s, yR + .5) - base(s, yR - .5)
    Ey, Ez = E(s)
    span = sqrt((Ey - yR) ** 2 + (Ez - R[1]) ** 2)
    T0 = mul(unit((1., slope)), span * ROLL_T[0])
    T1 = mul(d_out(s), span * ROLL_T[1])
    h2, h3 = hh * hh, hh * hh * hh
    a_, b, c, e = 2 * h3 - 3 * h2 + 1, h3 - 2 * h2 + hh, -2 * h3 + 3 * h2, h3 - h2
    return (s, -(a_ * R[0] + b * T0[0] + c * Ey + e * T1[0]), a_ * R[1] + b * T0[1] + c * Ez + e * T1[1])

HALF = [LAM_R * k / 6 for k in range(7)] + [LAM_R + (1 - LAM_R) * h for h in ROLL_H[1:]]
K_IN = 9                                                       # sail inner column (HALF index)
H_IN = ROLL_H[K_IN - 6]
LAMS = [-l for l in HALF[:0:-1]] + HALF                       # -1 (left edge) .. +1 (right edge)

def header_front():
    pts = [K] + [g0.frame[i][-1] for i in second] + [g0.frame[i][-1] for i in range(n_left, len(g0.frame) - n_left)]
    left = sorted([p for p in pts if p[1] <= 1e-9], key=lambda p: p[1])
    yk = abs(K[1])
    def at(lam):
        y = -abs(lam) * yk
        s0 = interp([(q[1], q[0]) for q in left], y)
        z0 = interp([(q[1], q[2]) for q in left], y)
        p = (s0 + JOINT, y, z0 + F(s0 + JOINT, y) - F(s0, y))
        return p if lam <= 0 else (p[0], -p[1], p[2])
    return [at(l) for l in LAMS]

def sym(p, lam):
    return p if lam <= 0 else (p[0], -p[1], p[2])
def roof_rows(NR=44):
    front = header_front()
    rows = []
    for i in range(NR + 1):
        t = .5 - .5 * cos(pi * i / NR)
        row = []
        for lam, f in zip(LAMS, front):
            l = abs(lam)
            s = lerp(f[0], ROOF_REAR - REAR_BOW * (1 - l * l), t)
            p = sym(U(s, l), lam)
            q = sym(U(f[0], l), lam)
            row.append(add(p, mul(sub(f, q), 1 - smooth(t / .16))))
        rows.append(row)
    return rows
roof = roof_rows()
NH = len(HALF) - 1
def fillet(rows):
    """Plan fillet: the roof's rear edge curves rearward into the sail's inner edge."""
    last = rows[-1]
    yin = abs(last[NH - K_IN][1])
    for j, p in enumerate(last):
        d = yin - abs(p[1])
        if 0 <= d < CORNER_FILLET:
            ds = CORNER_FILLET - sqrt(max(0., CORNER_FILLET ** 2 - (CORNER_FILLET - d) ** 2))
            q = U(p[0] + ds, abs(LAMS[j]))
            last[j] = q if p[1] < 0 else (q[0], -q[1], q[2])
    return rows
roof = fillet(roof)

# The sails reuse the roof's outer columns, from the engine-deck edge outward.
def sail_rows(NR=44):
    cols = HALF[K_IN:]
    rows = [[roof[-1][NH - k] for k in range(K_IN, len(HALF))]]
    for i in range(1, NR + 1):
        f = (i / NR) ** 1.1
        rows.append([U(lerp(rows[0][j][0], SAIL_END, f), l) for j, l in enumerate(cols)])
    # inboard flange: the wall the engine deck will sit against
    out = []
    for r in rows:
        I = r[0]
        out.append([(I[0], I[1] + 6, I[2] - FLANGE), (I[0], I[1] + 3.5, I[2] - FLANGE * .45)] + r)
    # tail: the skin turns down so the blade reads as a thick panel edge; the flange just runs on (no fold onto itself)
    last = out[-1]
    for ds, f in ((4, .45), (6, 1.)):
        out.append([(p[0] + ds, p[1], p[2] - (0 if j < 2 else TAIL_DROP * f)) for j, p in enumerate(last)])
    return out
sail = sail_rows()

def rear_return():
    """Turned-down return along the roof's rear edge between the sails; its ends are the sail flanges' first points."""
    edge = roof[-1][NH - K_IN:NH + K_IN + 1]
    rows = [edge]
    for f, inset in ((.45, 3.5), (1., 6.)):
        row = [(p[0] - inset, p[1], p[2] - FLANGE * f) for p in edge]
        row[0] = sail[0][1] if f < 1 else sail[0][0]
        row[-1] = (row[0][0], -row[0][1], row[0][2])
        rows.append(row)
    return rows
ret = rear_return()

def build():
    grids = {'Roof_Skin': (roof, PANEL_T),
             'Sail_L': (sail, PANEL_T), 'Sail_R': (mirror_rows(sail), PANEL_T), 'Roof_Rear_Return': (ret, PANEL_T),
             'Door_Glass_L': (door, GLASS_T), 'Door_Glass_R': (mirror_rows(door), GLASS_T),
             'Quarter_Glass_L': (quarter, GLASS_T), 'Quarter_Glass_R': (mirror_rows(quarter), GLASS_T),
             'B_Pillar_Trim_L': (bpillar, 2.), 'B_Pillar_Trim_R': (mirror_rows(bpillar), 2.)}
    m = lambda pts: [(x, -y, z) for x, y, z in pts]
    curves = {'Window_Seal_L': (top_seal, False, SEAL_R), 'Window_Seal_R': (m(top_seal), False, SEAL_R),
              'Quarter_Seal_L': (quarter_seal, True, SEAL_R), 'Quarter_Seal_R': (m(quarter_seal), True, SEAL_R)}
    return write(root, STAGE, grids, curves)  # Roof_Skin + Sail_L/R + Roof_Rear_Return are welded in Blender

if __name__ == '__main__':
    print(build(), 'parts')
    print('K', [round(c) for c in K], 'ROLL_E', round(ROLL_E, 1), 'S_P', round(S_P), 'K_IN', K_IN)
    for s in (2000, 2500, 2790, 2870, 2950, 3300, 3800, 4230):
        print(s, 'E', [round(c) for c in E(s)], 'y_r', round(y_r(s)), 'sail inner', [round(c) for c in U(s, HALF[K_IN])[1:]],
              'lamR', [round(c) for c in U(s, LAM_R)[1:]])
    print('rear row ends', [tuple(round(c) for c in p) for p in (roof[-1][0], roof[-1][NH])])
    print('quarter point', [round(c) for c in quarter[-1][0]], [round(c) for c in quarter[-1][-1]])
