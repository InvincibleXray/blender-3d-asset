"""Body frame, engine mounting, propshaft and fuel tank as plain numbers (numpy + scipy, no Blender).
python frame.py          build all parts -> work/frame.npz and measure the clearance to the 00U car (work/cloud.npz)
Metres; nose -x, left -y. Left parts are built with a = distance from the centre line; the right side is the mirror."""
import numpy as np, sys, time, json
from pathlib import Path
from multiprocessing import Pool
R = Path(__file__).resolve().parent; sys.path[:0] = [str(R), str(R.parent / 'step00t'), str(R.parent)]
import caliper as C
smin, smax = C.smin, C.smax; v3 = lambda *p: np.array(p, float); unit = lambda a: a / max(np.linalg.norm(a), 1e-12)
S = lambda x, a, z: v3(x, -a, z)                                                 # left side
PARTS = {}                                                                       # name -> V, F, material, side ('' centre, 'L' gets a mirror)
def add(name, VF, mat, side='L'): PARTS[name] = (np.asarray(VF[0], float), VF[1], mat, side)

# ---------- extrusions
def soft(pts, r, n=7):
    """Polyline with bent corners of radius about r."""
    P = [np.asarray(p, float) for p in pts]; out = [P[0]]
    if r < 1e-6: return np.array(P)
    for a, b, c in zip(P, P[1:], P[2:]):
        d = min(r, np.linalg.norm(b - a) * .48, np.linalg.norm(c - b) * .48); p, q = b + unit(a - b) * d, b + unit(c - b) * d; out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])
def rect(w, h, r, k=5):
    r = min(r, w * .499, h * .499); o = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)): o += [(cx * (w / 2 - r) + r * np.cos(np.radians(a0 + 90 * i / k)), cy * (h / 2 - r) + r * np.sin(np.radians(a0 + 90 * i / k))) for i in range(k + 1)]
    return np.array(o)
def frames(L, up):
    T = np.array([unit(L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]) for i in range(len(L))]); U = []
    for t in T: s = np.cross(up, t); s = unit(s); U.append((s, np.cross(t, s)))
    return T, U
def ext(pts, w, h, r=.006, up=(0, 0, 1), bend=.06, cap=.0015, n=7, scale=None):
    """Extrusion: section w (sideways) x h (along up) swept along pts; scale: list of factors along the path."""
    L = soft(pts, bend, n); T, U = frames(L, v3(*up)); sec = rect(w, h, r); m = len(sec); V, F = [], []; rows = [(L[0] - 0, .0, 1 - 2 * cap / min(w, h), 0), (L[0] + T[0] * cap, 0, 1, 0)] + [(L[i], 0, 1, i) for i in range(1, len(L) - 1)] + [(L[-1] - T[-1] * cap, 0, 1, len(L) - 1), (L[-1], 0, 1 - 2 * cap / min(w, h), len(L) - 1)]
    for p, _, k, i in rows: s, u = U[i]; q = 1 if scale is None else np.interp(i / (len(L) - 1), np.linspace(0, 1, len(scale)), scale); V += [p + s * a * k * q + u * b * k * q for a, b in sec]
    for j in range(len(rows) - 1): F += [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for i in range(m)]
    F += [tuple(reversed(range(m))), tuple(range((len(rows) - 1) * m, len(rows) * m))]; return np.array(V), F
def tube(pts, r, bend=.06, n=7, k=20):
    L = soft(pts, bend, n); T = np.array([unit(L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]) for i in range(len(L))]); u = unit(np.cross(T[0], v3(.3, .2, 1))); V, F = [], []
    for p, t in zip(L, T): u = unit(u - t * u.dot(t)); w = np.cross(t, u); V += [p + (u * np.cos(2 * np.pi * i / k) + w * np.sin(2 * np.pi * i / k)) * r for i in range(k)]
    for j in range(len(L) - 1): F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    F += [tuple(reversed(range(k))), tuple(range((len(L) - 1) * k, len(L) * k))]; return np.array(V), F
def turn(p, q, prof, n=40):
    """Turned part: prof = (metres from p along p->q, radius)."""
    p, q = np.asarray(p, float), np.asarray(q, float); d = unit(q - p); u = unit(np.cross(d, v3(.31, .2, 1) if abs(d[2]) < .9 else v3(1, .1, 0))); w = np.cross(d, u); V, F = [], []
    for t, r in prof: V += [p + d * t + (u * np.cos(2 * np.pi * i / n) + w * np.sin(2 * np.pi * i / n)) * r for i in range(n)]
    for j in range(len(prof) - 1): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    F += [tuple(reversed(range(n))), tuple(range((len(prof) - 1) * n, len(prof) * n))]; return np.array(V), F
def join(*items):
    V, F, k = [], [], 0
    for v, f in items: V.append(np.asarray(v, float)); F += [tuple(int(i) + k for i in q) for q in f]; k += len(v)
    return np.concatenate(V), F
def bolt(p, d, r=.0052, h=.0052):
    """Flanged hexagon bolt on point p, axis d (outwards)."""
    p, d = np.asarray(p, float), unit(np.asarray(d, float)); return join(turn(p - d * .002, p + d, [(0, r * 1.75), (.0028, r * 1.75), (.0036, r * 1.5)], 24), turn(p, p + d, [(.0005, r), (h - .0008 + .0016, r), (h + .0016, r * .84)], 6))
def bead(p, d, w, h, up, r=.0032, sec=.006):
    """Scalloped weld all round a w x h section at p, axis d."""
    d = unit(np.asarray(d, float)); s = unit(np.cross(v3(*up), d)); u = np.cross(d, s); q = rect(w, h, sec, 4); q = np.concatenate([q, q[:1]]); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(24, int(ln[-1] / .0021)); t = np.linspace(0, ln[-1], n, endpoint=False); a = np.interp(t, ln, q[:, 0]); b = np.interp(t, ln, q[:, 1]); k = 8; V, F = [], []
    c = np.asarray(p, float) + a[:, None] * s + b[:, None] * u; o = unit
    for i in range(n):
        g = unit(c[(i + 1) % n] - c[i - 1]); m = unit(np.cross(g, d)); rr = r * (1 + .16 * np.sin(2 * np.pi * i / 3.)); V += [c[i] + (d * np.cos(2 * np.pi * j / k) + m * np.sin(2 * np.pi * j / k)) * rr for j in range(k)]
    for i in range(n): F += [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for j in range(k)]
    return np.array(V), F

# ---------- castings: distance fields in millimetres around the left side (x, a, z)
def limb(p, a, b, wa, ha, wb=None, hb=None, up=(0, 0, 1), r=6., over=0.):
    """Tapered bar with rounded edges from a to b; w sideways, h along up (full sizes, mm)."""
    a, b = v3(*a), v3(*b); L = np.linalg.norm(b - a); d = (b - a) / L; s = unit(np.cross(v3(*up), d)); u = np.cross(d, s); q = [p[i] - a[i] for i in range(3)]; t = sum(q[i] * d[i] for i in range(3)); y = sum(q[i] * s[i] for i in range(3)); z = sum(q[i] * u[i] for i in range(3)); k = np.clip(t / L, 0, 1)
    w = (wa + (wa if wb is None else wb) * 0) / 2 + ((wa if wb is None else wb) - wa) / 2 * k; h = ha / 2 + ((ha if hb is None else hb) - ha) / 2 * k; e = [abs(t - L / 2) - L / 2 - over + r, abs(y) - w + r, abs(z) - h + r]
    return np.sqrt(sum(np.maximum(c, 0) ** 2 for c in e)) + np.minimum(np.maximum.reduce(e), 0) - r
def cyl(p, a, b, r, e=1.5):
    a, b = v3(*a), v3(*b); L = np.linalg.norm(b - a); d = (b - a) / L; q = [p[i] - a[i] for i in range(3)]; t = sum(q[i] * d[i] for i in range(3)); rr = np.sqrt(np.maximum(sum(c * c for c in q) - t * t, 0)); m = [rr - r + e, abs(t - L / 2) - L / 2 + e]; return np.sqrt(sum(np.maximum(c, 0) ** 2 for c in m)) + np.minimum(np.maximum(*m), 0) - e
def blend(k, *d):
    o = d[0]
    for x in d[1:]: o = smin(o, x, k)
    return o
def less(d, k, *cut):
    for c in cut: d = smax(d, -c, k)
    return d

def front_tower(x, a, z):                                                         # joins rail, subframe, damper head and the upper rail
    p = (x, a, z); d = limb(p, (-1400, 463, 408), (-1056, 463, 408), 47, 67, r=7)
    d = blend(16, d, limb(p, (-1376, 462, 425), (-1357, 468, 662), 28, 25, 24, 26, up=(1, 0, 0)), limb(p, (-1178, 462, 425), (-1226, 470, 662), 30, 26, 24, 26, up=(1, 0, 0)), limb(p, (-1366, 474, 666), (-1216, 474, 670), 58, 15, r=5), limb(p, (-1226, 478, 666), (-1222, 486, 713), 44, 22, 34, 20, up=(1, 0, 0), r=6))
    d = blend(14, d, limb(p, (-1222, 484, 713), (-1130, 640, 717), 34, 13.5, 32, 16, r=5), limb(p, (-1130, 640, 718), (-1085, 775, 727), 32, 18, 34, 30, r=6))
    d = less(d, 3, limb(p, (-1330, 440, 408), (-1110, 440, 408), 24, 40, r=8), limb(p, (-1330, 488, 408), (-1100, 488, 408), 20, 40, r=8))         # H section
    for q in (-1384, -1290, -1170, -1076): d = blend(4, d, cyl(p, (q, 440, 408), (q, 487.5, 408), 13))
    return d
def a_node(x, a, z):                                                              # foot of the windscreen pillar
    p = (x, a, z); return less(blend(22, limb(p, (-1100, 782, 727), (-1020, 782, 716), 40, 40, r=9), limb(p, (-1030, 778, 716), (-935, 757, 722), 40, 40, 34, 36, r=9), limb(p, (-1035, 782, 722), (-985, 765, 800), 40, 36, 38, 38, up=(1, 0, 0), r=9), limb(p, (-1060, 775, 722), (-1015, 700, 722), 40, 34, 44, 34, up=(0, 0, 1), r=8)), 3, cyl(p, (-1040, 700, 722), (-1040, 762, 722), 9))
def sill_front(x, a, z):                                                          # hinge pillar, sill and floor bar meet
    p = (x, a, z); return blend(12, limb(p, (-815, 735, 190), (-815, 735, 300), 50, 27, 47, 26, up=(1, 0, 0), r=5), limb(p, (-812, 700, 184), (-778, 852, 183), 52, 10.5, 52, 10.5, r=4), limb(p, (-797, 843.5, 176), (-700, 843.5, 176), 28, 56, r=5))
def ring_top(x, a, z):                                                            # ring, hoop and upper rail meet
    p = (x, a, z); return blend(20, limb(p, (632, 690, 748), (720, 616, 778), 60, 60, 54, 64, r=9), limb(p, (640, 705, 770), (668, 698, 880), 40, 36, 34, 33, up=(1, 0, 0), r=9), limb(p, (700, 611, 778), (800, 611, 778), 54, 64, r=8))
def ring_low(x, a, z):
    p = (x, a, z); d = blend(12, limb(p, (480, 843.5, 176), (600, 843.5, 176), 28, 56, r=5), limb(p, (540, 850, 203), (590, 735, 203), 90, 11, 90, 11, r=4), limb(p, (630, 740, 212), (630, 600, 212), 58, 20, r=5)); return less(d, 2, cyl(p, (556, 800, 150), (556, 800, 260), 12))
def bay_front(x, a, z):                                                           # carries the front foot of the brace and the torque link
    p = (x, a, z); d = blend(16, limb(p, (775, 378, 452), (775, 378, 500), 70, 56, 60, 50, up=(0, 1, 0), r=6), limb(p, (775, 380, 495), (778, 468, 600), 50, 34, 46, 32, up=(0, 1, 0), r=6), limb(p, (778, 468, 590), (781, 474, 884), 46, 34, 44, 40, up=(0, 1, 0), r=6), limb(p, (781, 474, 890), (781, 474, 897), 62, 62, up=(0, 1, 0), r=3.2))
    d = blend(14, d, limb(p, (781, 480, 862), (786, 600, 838), 44, 22, 50, 22, r=6), limb(p, (786, 604, 850), (786, 612, 800), 52, 26, 60, 44, up=(0, 1, 0), r=6), limb(p, (778, 470, 740), (800, 412, 742), 30, 34, 26, 30, r=6))
    return less(d, 3, limb(p, (778, 452, 620), (780, 452, 850), 26, 20, 26, 20, up=(0, 1, 0), r=6), limb(p, (778, 494, 620), (780, 500, 835), 26, 22, 26, 22, up=(0, 1, 0), r=6), cyl(p, (802, 412, 700), (802, 412, 790), 7))
def bay_rear(x, a, z):                                                            # from the rear subframe up to the rear foot of the brace
    p = (x, a, z); d = blend(14, limb(p, (1561, 440, 492), (1561, 500, 498), 56, 20, 52, 20, r=5), limb(p, (1561, 496, 494), (1561, 542, 560), 46, 24, 40, 23, up=(0, 1, 0), r=6), limb(p, (1561, 542, 550), (1561, 542, 830), 40, 23, 44, 23, up=(0, 1, 0), r=6), limb(p, (1561, 512, 838), (1561, 606, 838), 60, 24, 60, 22, r=6), limb(p, (1561, 612, 842), (1561, 612, 800), 62, 40, 66, 52, up=(0, 1, 0), r=6))
    return less(d, 3, limb(p, (1561, 527, 600), (1561, 527, 800), 22, 12, up=(0, 1, 0), r=4))
def tail_node(x, a, z):
    p = (x, a, z); return blend(18, limb(p, (1830, 611, 778), (1896, 607, 774), 54, 64, 46, 54, r=8), limb(p, (1893, 604, 772), (1906, 560, 640), 42, 34, 32, 28, up=(1, 0, 0), r=7))
def beam_node(x, a, z):
    p = (x, a, z); return blend(16, limb(p, (1908, 545, 560), (1924, 496, 440), 30, 26, 40, 34, up=(1, 0, 0), r=7), limb(p, (1850, 377, 454), (1925, 377, 442), 52, 72, 52, 64, r=6), limb(p, (1928, 500, 434), (1928, 350, 434), 38, 60, r=6))
def engine_arm(x, a, z):                                                          # block flank -> rubber mount; stays on the engine
    p = (x, a, z); n = unit(v3(0, .77, -.64)); c = v3(920, 121, 468); d = limb(p, tuple(c + n * 2.), tuple(c + n * 15), 152, 84, 146, 78, up=(0, .64, .77), r=4)
    eye = cyl(p, (920, 300, 458), (920, 300, 494), 30, 2); d = blend(12, d, eye, limb(p, (858, 132, 470), (912, 292, 478), 18, 50, 18, 30, r=5), limb(p, (982, 132, 470), (928, 292, 478), 18, 50, 18, 30, r=5)); d = blend(8, d, limb(p, (920, 130, 462), (920, 290, 470), 104, 9, 34, 9, r=3))
    return less(d, 2.5, cyl(p, (920, 178, 400), (920, 178, 540), 17), cyl(p, (920, 224, 400), (920, 224, 540), 10), cyl(p, (920, 300, 440), (920, 300, 520), 9, .5))
def gear_arm(x, a, z):
    p = (x, a, z); d = limb(p, (1772, 70, 405), (1772, 96, 405), 100, 92, 96, 86, r=5); eye = cyl(p, (1772, 292, 390), (1772, 292, 424), 28, 2); d = blend(12, d, eye, limb(p, (1735, 90, 405), (1764, 284, 407), 16, 56, 16, 30, r=5), limb(p, (1809, 90, 405), (1780, 284, 407), 16, 56, 16, 30, r=5)); d = blend(8, d, limb(p, (1772, 90, 403), (1772, 280, 404), 70, 9, 30, 9, r=3))
    return less(d, 2.5, cyl(p, (1772, 0, 408), (1772, 0.1, 408), 1), cyl(p, (1772, 160, 340), (1772, 160, 470), 14), cyl(p, (1772, 292, 370), (1772, 292, 450), 9, .5))
def mount_seat(cx, top):                                                          # bracket on the rail under the rubber
    def f(x, a, z):
        p = (x, a, z); d = blend(9, limb(p, (cx, 356, top - 8), (cx, 262, top - 8), 92, 14, 74, 14, r=4), limb(p, (cx, 356.5, 452), (cx, 344, 452), 112, 66, 108, 62, r=4)); 
        for s in (-1, 1): g = limb(p, (cx + s * 34, 350, top - 30), (cx + s * 28, 275, top - 14), 9, 52, 9, 20, r=3); d = smin(d, g, 7)
        return less(d, 1.5, cyl(p, (cx, 300 if cx < 1200 else 292, top - 40), (cx, 300 if cx < 1200 else 292, top + 20), 9, .5))
    return f
def tank(x, a, z):                                                                # centre part: a may be negative
    p = (x, a, z); lean = (z - 225) / 475 * 32; d = C.box((x - lean * .5, a, z), (462, -606, 226), (578, 606, 706), 26)
    d = less(d, 10, C.box((x, a, z), (300, -58, 100), (900, 58, 392), 30))
    for q in (-420, -210, 210, 420): d = smax(d, -limb(p, (590 + 10, q, 300), (600 + 10, q, 640), 34, 26, up=(0, 1, 0), r=8), 4)
    return d
CAST = dict(Front_Tower=(front_tower, (-1410, 425, 366), (-1050, 800, 750), 2.6), A_Node=(a_node, (-1125, 690, 690), (-915, 815, 830), 2.4), Sill_Node=(sill_front, (-850, 685, 140), (-690, 870, 312), 2.4), Ring_Node_Top=(ring_top, (585.3, 575.4, 700.6), (812, 735, 895), 2.3), Ring_Node_Low=(ring_low, (470, 590, 140), (670, 870, 232), 2.2),
            Bay_Tower_Front=(bay_front, (738, 342, 440), (836, 650, 906), 2.2), Bay_Tower_Rear=(bay_rear, (1520, 425, 470), (1602, 650, 866), 2.2), Tail_Node=(tail_node, (1820, 535, 620), (1935, 650, 820), 2.4), Beam_Node=(beam_node, (1840, 335, 390), (1960, 575, 580), 2.4),
            Engine_Arm=(engine_arm, (832.3, 85.4, 415.2), (1006, 340, 520), 1.7), Gearbox_Arm=(gear_arm, (1710, 62, 345), (1834, 330, 465), 1.8), Engine_Mount_Seat=(mount_seat(920, 402), (855, 250, 330), (985, 362, 492), 1.8), Gearbox_Mount_Seat=(mount_seat(1772, 340), (1708, 240, 280), (1836, 362, 492), 1.8), Fuel_Tank=(tank, (440, -620, 214), (612, 620, 720), 4.4))
def job(n):
    f, lo, hi, h = CAST[n]
    for k in range(8):                                                            # shift the grid a little until every edge has exactly two faces
        axs = [np.arange(a - 3 * h + k * .23 * h, b + 3 * h, h) for a, b in zip(lo, hi)]; g = f(*np.meshgrid(*axs, indexing='ij')).astype(np.float32); V, F = C.nets(g, np.array([t[0] for t in axs]), h); E = np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1); c = np.unique(E[:, 0].astype(np.int64) * len(V) + E[:, 1], return_counts=True)[1]
        if (c == 2).all(): break
    else: print('WARN open edges', n)
    e = .08
    for _ in range(4): d = f(*V.T); gr = np.stack([(f(*(V + e * u).T) - f(*(V - e * u).T)) / (2 * e) for u in np.eye(3)], 1); V = V - gr * np.clip(d / np.maximum((gr ** 2).sum(1), .05), -.5, .5)[:, None]
    V = V / 1000
    if n != 'Fuel_Tank': V[:, 1] *= -1; F = F[:, ::-1]
    return n, V, F

ALU, CAST_, CF, STEEL, RUB, DARK, BOLT = 'extrusion', 'casting', 'carbon', 'steel', 'rubber', 'dark', 'bolt'
def relax(L, r, tree, gap=.005, it=60):
    """Push a tube path away from the panels round it until it is clear, keep it smooth."""
    P = np.array(L, float); ends = P[[0, -1]].copy()
    for _ in range(it):
        d, i = tree.query(P); q = P - tree.data[i]; need = np.clip(r + gap - d, 0, .01); P += q / np.maximum(d, 1e-5)[:, None] * need[:, None]; P[1:-1] = P[1:-1] * .7 + (P[:-2] + P[2:]) * .15; P[[0, -1]] = ends
    return P
def dense(pts, step=.03): pts = [np.asarray(p, float) for p in pts]; return np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / step)), endpoint=False) for a, b in zip(pts, pts[1:])] + [pts[-1][None]])
def build(tree):
    # nose
    y_ = [.497, .455, .40, .37, .345, .30, .20, .10]; x_ = [-1.8985, -1.9140, -1.9385, -1.9540, -1.9635, -1.9720, -1.9860, -1.9920]; c = [S(x, y, .371) for x, y in zip(x_, y_)]
    add('Bumper_Beam', join(ext(c + [q * [1, -1, 1] for q in c[::-1]], .012, .042, .004, bend=.0), *[ext([S(-1.8955, s * .468, .354), S(-1.8955, s * .468, .440)], .056, .010, .004, up=(1, 0, 0)) for s in (-1, 1)]), ALU, '')
    crash = ext([S(-1.898, .463, .404), S(-1.69, .463, .404)], .044, .064, .006); ribs = [ext([S(x, .463, .404), S(x + .010, .463, .404)], .050, .070, .007, cap=.003) for x in (-1.862, -1.832, -1.802, -1.772, -1.742)]; plate = ext([S(-1.699, .463, .404), S(-1.689, .463, .404)], .062, .090, .008); add('Crash_Box', join(crash, *ribs, plate, *[bolt(S(-1.699, .463 + i * .024, .404 + j * .037), (-1, 0, 0), .0042) for i in (-1, 1) for j in (-1, 1)]), ALU)
    add('Front_Rail', join(ext([S(-1.688, .463, .404), S(-1.39, .463, .408), S(-.852, .463, .408)], .040, .060, .006), bead(S(-1.4025, .463, .408), (1, 0, 0), .043, .063, (0, 0, 1)), bead(S(-1.0535, .463, .408), (1, 0, 0), .043, .063, (0, 0, 1))), ALU)
    add('Upper_Rail_Front', tube(relax(dense(soft([S(-1.075, .784, .729), S(-1.22, .800, .7265), S(-1.41, .800, .676), S(-1.51, .797, .600), S(-1.585, .785, .520), S(-1.632, .735, .455), S(-1.672, .60, .418), S(-1.690, .485, .406)], .06), .02), .0150, tree), .0150, .0), ALU)
    # firewall frame, floor
    fw = [ext([S(-.862, .505, z), S(-.862, -.505, z)], .022, .034, .005) for z in (.224, .668)] + [ext([S(-.862, s * .505, .207), S(-.862, s * .505, .685)], .034, .022, .005, up=(1, 0, 0)) for s in (-1, 1)] + [bead(S(-.862, s * .487, z), (0, 1, 0), .022, .034, (0, 0, 1), .0026, .005) for s in (-1, 1) for z in (.224, .668)] + [ext([S(-.862, s * .468, .240), S(-.862, s * .10, .650)], .014, .012, .004) for s in ()]
    add('Firewall_Frame', join(*fw), ALU, ''); add('Torque_Bar', ext([S(-.836, .47, .1865), S(-.827, .56, .1855), S(-.812, .73, .184)], .032, .0125, .004, bend=.05), ALU)
    add('Hinge_Pillar', join(ext([S(-.95, .760, .722), S(-.868, .742, .722), S(-.815, .735, .665), S(-.815, .735, .220)], .044, .023, .006, up=(.45, 0, .9), bend=.05), bead(S(-.815, .735, .302), (0, 0, 1), .046, .025, (1, 0, 0), .003)), ALU)
    add('Cross_Car_Beam', join(tube([S(-1.012, .705, .722), S(-.99, .55, .722), S(-.99, -.55, .722), S(-1.012, -.705, .722)], .0175, .10), *[ext([S(-.99, s * .19, .708), S(-.93, s * .19, .67), S(-.868, s * .19, .672)], .030, .008, .003, bend=.02) for s in (-1, 1)]), ALU, '')
    add('Sill_Beam', ext([S(-.790, .843, .1765), S(.602, .843, .1765)], .0245, .052, .005), ALU)
    for i, x in enumerate((-.60, -.29, .02, .30)):
        seg = [ext([S(x, a, .1875), S(x, b, .1875)], .062, .0175, .003) for a, b in ((.829, .313), (.287, -.287), (-.313, -.829))]; add(f'Floor_Cross_{i + 1}', join(*seg, *[ext([S(x, s * .34, .1938), S(x, s * .26, .1938)], .050, .0052, .0015, cap=.0006) for s in (-1, 1)]), ALU, '')
    # tunnel: carbon trough with flanges
    o = [(-.108, .2105), (-.086, .2105), (-.070, .365), (-.052, .382), (.052, .382), (.070, .365), (.086, .2105), (.108, .2105)]; i_ = [(.108, .2145), (.0896, .2145), (.0738, .3662), (.0535, .3862), (-.0535, .3862), (-.0738, .3662), (-.0896, .2145), (-.108, .2145)]; sec = np.array([(y, z) for y, z in o] + i_); xs = (-.782, -.780, .338, .340); m = len(sec); V = np.array([(x, y, z) for x in xs for y, z in sec]); F = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(3) for i in range(m)]
    q = [(i, i + 1, m - 2 - i, m - 1 - i) for i in range(7)]; F += [tuple(reversed(f)) for f in q] + [tuple(k + 3 * m for k in f) for f in q]; add('Tunnel', (V, F), CF, '')
    # roof cage
    rail = [S(-1.008, .772, .765), S(-.985, .762, .800), S(-.86, .715, .885), S(-.62, .655, .985), S(-.38, .59, 1.065), S(-.12, .55, 1.105), S(.18, .535, 1.108), S(.45, .545, 1.075), S(.655, .575, 1.018)]; L = relax(dense(rail), .0165, tree); add('Roof_Rail', tube(L, .0165, .0), ALU); RL = L
    at = lambda x: L[np.argmin(abs(L[:, 0] - x))]
    for n, x, r in (('Roof_Bow_Front', -.335, .0125), ('Roof_Bow_Mid', .10, .0125)):
        a = at(x); y = np.linspace(a[1], -a[1], 25); P_ = np.stack([np.full(25, a[0]), y, a[2] + .022 * (1 - (y / a[1]) ** 2)], 1); P_ = relax(P_, r, tree, .006); add(n, tube(P_, r, .0), ALU, '')
    hoop = [S(.668, .694, .882), S(.668, .640, .965), S(.655, .575, 1.018), S(.6545, .50, 1.042), S(.6545, 0, 1.044)]; H = relax(dense(hoop), .0125, tree, .003); H[-1] = hoop[-1]; H = np.concatenate([H, (H[:-1] * [1, -1, 1])[::-1]]); add('Rear_Hoop', tube(H, .0125, .0), ALU, '')
    # carbon ring behind the cabin
    def loop(y, z0, z1, r, n=10): return [(sy * (y - r) + r * np.cos(np.radians(a0 + 90 * i / n)) * 1, (z1 - r if up else z0 + r) + r * np.sin(np.radians(a0 + 90 * i / n))) for sy, up, a0 in ((1, 1, 0), (-1, 1, 90), (-1, 0, 180), (1, 0, 270)) for i in range(n + 1)]
    A, B, A2, B2 = loop(.762, .216, .780, .075), loop(.665, .296, .700, .060), loop(.758, .220, .776, .072), loop(.669, .292, .704, .064); rows = [(.605, A2), (.609, A), (.651, A), (.655, A2), (.655, B2), (.651, B), (.609, B), (.605, B2)]; m = len(A); V = np.array([(x, y, z) for x, s in rows for y, z in s]); F = [(j * m + i, j * m + (i + 1) % m, (j + 1) % 8 * m + (i + 1) % m, (j + 1) % 8 * m + i) for j in range(8) for i in range(m)]; add('Ring_Frame', (V, F), CF, '')
    # rear frame
    add('Upper_Rail_Rear', join(ext([S(.70, .611, .778), S(1.86, .611, .778)], .050, .060, .006), bead(S(.8025, .611, .778), (1, 0, 0), .053, .063, (0, 0, 1)), bead(S(1.8275, .611, .778), (1, 0, 0), .053, .063, (0, 0, 1))), ALU)
    add('Engine_Rail', join(ext([S(.656, .378, .454), S(1.190, .378, .454)], .044, .068, .006), ext([S(1.182, .378, .454), S(1.194, .378, .454)], .066, .088, .006), ext([S(.656, .378, .454), S(.668, .378, .454)], .070, .100, .006), *[bolt(S(x, .378 + i * .026, .454 + j * .040), (d, 0, 0), .0045) for x, d in ((1.182, -1), (.668, 1)) for i in (-1, 1) for j in (-1, 1)]), ALU)
    add('Engine_Rail_Rear', join(ext([S(1.606, .377, .454), S(1.885, .377, .454)], .044, .066, .006), ext([S(1.604, .377, .454), S(1.616, .377, .454)], .066, .088, .006), *[bolt(S(1.616, .377 + i * .026, .454 + j * .037), (1, 0, 0), .0045) for i in (-1, 1) for j in (-1, 1)]), ALU)
    add('Lower_Rail', join(ext([S(.612, .375, .240), S(.70, .375, .236), S(1.194, .375, .236)], .038, .038, .006), ext([S(1.606, .375, .236), S(1.80, .375, .246), S(1.91, .380, .390)], .036, .036, .006, up=(-.3, 0, .95), bend=.07)), ALU)
    add('Side_Truss', join(*[tube([S(x0, .377, z0), S(x1, .377, z1)], .0105, 0) for x0, z0, x1, z1 in ((.70, .250, .885, .424), (.935, .424, 1.165, .252), (.910, .252, .910, .424))]), ALU)
    add('X_Brace', join(tube([S(.690, .345, .236), S(1.200, -.245, .236)], .0125, 0), tube([S(.690, -.345, .2365), S(1.200, .245, .2365)], .0125, 0), turn((.988, 0, .214), (.988, 0, .3), [(0, .040), (.003, .044), (.040, .044), (.043, .040)], 48), *[bolt((.988 + .028 * np.cos(t), .028 * np.sin(t), .257), (0, 0, 1), .0042) for t in np.arange(6) * np.pi / 3]), ALU, '')
    add('Engine_Cross_Bar', ext([S(.690, .355, .446), S(.690, -.355, .446)], .032, .044, .006), ALU, '')
    add('Rear_Beam', ext([S(1.928, .505, .434), S(1.928, -.505, .434)], .030, .052, .006), ALU, ''); add('Tail_Strut', tube([S(1.900, .585, .705), S(1.920, .512, .470)], .0125, 0), ALU); add('Gearbox_Cross_Bar', join(ext([S(1.772, .357, .250), S(1.772, -.357, .250)], .044, .034, .006)), ALU, '')
    # mounts
    def rubber(x, a, z0, z1): h = z1 - z0; return turn(S(x, a, z0), S(x, a, z1), [(0, .030), (.002, .033), (h * .30, .034), (h * .42, .029), (h * .55, .0315), (h * .70, .026), (h * .85, .0275), (h - .002, .024), (h, .022)], 56)
    for n, x, a, z0, z1, ztop in (('Engine', .920, .300, .402, .4585, .494), ('Gearbox', 1.772, .292, .340, .3905, .424)):
        add(f'{n}_Mount_Rubber', rubber(x, a, z0 + .010, z1), RUB); add(f'{n}_Mount_Cup', turn(S(x, a, z0), S(x, a, z1), [(0, .034), (.0015, .0365), (.020, .0365), (.0215, .0350), (.0215, .0335), (.004, .0325), (.004, .010)][:6], 56), STEEL)
        add(f'{n}_Mount_Bolt', join(turn(S(x, a, z0 - .028), S(x, a, 1), [(0, .0062), (.001, .0072), (ztop - z0 + .036, .0072), (ztop - z0 + .038, .0062)], 24), turn(S(x, a, ztop), S(x, a, 1), [(0, .0185), (.0028, .0185), (.0034, .0175)], 32), turn(S(x, a, ztop + .0032), S(x, a, 1), [(0, .0118), (.0085, .0118), (.0095, .0105)], 6), turn(S(x, a, z0 - .024), S(x, a, 1), [(0, .0105), (.001, .0118), (.0095, .0118)], 6)), BOLT)
    n = unit(v3(0, .77, -.64)); c = v3(.920, .121, .468) + n * .015; t = v3(0, .64, .77); add('Engine_Arm_Bolts', join(*[bolt(S(*(c + v3(i * .061, 0, 0) + t * j * .029)), S(*n), .0056) for i in (-1, 1) for j in (-1, 1)]), BOLT)
    add('Gearbox_Arm_Bolts', join(*[bolt(S(1.772 + i * .040, .096, .405 + j * .034), S(0, 1, 0), .0050) for i in (-1, 1) for j in (-1, 1)]), BOLT)
    add('Mount_Seat_Bolts', join(*[bolt(S(x + i * .046, .344, .452 + j * .022), S(0, -1, 0), .0046) for x in (.920, 1.772) for i in (-1, 1) for j in (-1, 1)]), BOLT)
    def ends(p, q, r): d = unit(np.asarray(q) - p); return turn(p - v3(0, 0, .013), p + v3(0, 0, 1), [(0, r - .001), (.001, r), (.025, r), (.026, r - .001)], 32)
    p, q = S(.802, .412, .742), S(.815, .343, .742); add('Torque_Link', join(ends(p, q, .0165), ends(q, p, .0150), ext([p, q], .014, .018, .004)), CAST_); add('Torque_Link_Bolts', join(*[bolt(u + v3(0, 0, .013), (0, 0, 1), .0056) for u in (p, q)], *[bolt(u - v3(0, 0, .013), (0, 0, -1), .0056) for u in (p, q)]), BOLT)
    add('Torque_Link_Pad', join(ext([S(.8165, .3165, .742), S(.8165, .326, .742)], .029, .060, .004), ext([S(.8165, .324, .7585), S(.8155, .352, .7585)], .030, .006, .002), ext([S(.8165, .324, .7255), S(.8155, .352, .7255)], .030, .006, .002)), CAST_)
    # propshaft and tank
    pr = [(0, .030), (.004, .036), (.040, .036), (.052, .030), (.075, .0245), (.085, .0235), (2.105, .0235), (2.115, .0245), (2.138, .030), (2.150, .036), (2.186, .036), (2.190, .030)]; a, b = v3(-.852, 0, .327), v3(1.338, 0, .336); add('Propshaft', turn(a, b, [(t * np.linalg.norm(b - a) / 2.190, r) for t, r in pr[3:9]], 48), CF, ''); add('Propshaft_Joints', join(turn(a, b, pr[:5], 48), turn(b, a, pr[:5], 48), *[bolt(a + v3(.040, .031 * np.cos(t) * .8, .031 * np.sin(t) * .8), (1, 0, 0), .0034) for t in ()]), STEEL, '')
    add('Propshaft_Grommets', join(*[turn(v3(x - .006, 0, .327 + (x + .852) * .0041), v3(1, 0, .327 + (x + .852) * .0041), [(0, .0300), (.001, .0340), (.004, .0360), (.008, .0360), (.011, .0340), (.012, .0300)], 48) for x in (-.833, -.789, .349, .385)]), RUB, '')
    def strap(y): lean = lambda z: (z * 1000 - 225) / 475 * 32 * .5 / 1000; return ext([v3(.576 + lean(.24), y, .232), v3(.583 + lean(.26), y, .262), v3(.583 + lean(.68), y, .676), v3(.560 + lean(.70), y, .7085), v3(.490 + lean(.70), y, .7085), v3(.458 + lean(.68), y, .676), v3(.458 + lean(.26), y, .262), v3(.466, y, .232)], .030, .0022, .0008, up=(0, 1, 0), bend=.02, cap=.0004)
    for i, y in enumerate((.30,)): add('Tank_Strap', strap(-y), STEEL)
    c = v3(.524, .16, .7045); add('Tank_Pump', join(turn(c, c + v3(0, 0, 1), [(0, .058), (.0015, .060), (.007, .060), (.0085, .058)], 64), turn(c + v3(0, 0, .0084), c + v3(0, 0, 1), [(0, .040), (.010, .038), (.012, .036)], 48), turn(c + v3(.012, .018, .018), c + v3(.012, .018, 1), [(0, .0065), (.018, .0065), (.019, .0055)], 20), turn(c + v3(-.012, .018, .018), c + v3(-.012, .018, 1), [(0, .0065), (.018, .0065), (.019, .0055)], 20), *[bolt(c + v3(.050 * np.cos(t), .050 * np.sin(t), .0082), (0, 0, 1), .0036) for t in np.arange(12) * np.pi / 6]), STEEL, '')
    return RL
def finish_parts():
    for k in list(PARTS):
        if k == 'Tail_Node_x': PARTS.pop(k)
ALLOW = dict(Propshaft=['Firewall', 'Cabin_Bulkhead', 'Console'], Propshaft_Grommets=['Firewall', 'Cabin_Bulkhead', 'Console'], Propshaft_Joints=['Front_Differential', 'Gearbox', 'Firewall', 'Console'], Engine_Arm=['Engine_Block_V10'], Gearbox_Arm=['Gearbox'], Front_Tower=['Front_Subframe'], Front_Rail=['Front_Subframe', 'Front_Hose_Bracket_L'], Sill_Node=['Cabin_Floor', 'A_Post_L'], Bay_Tower_Rear=['Rear_Subframe', 'Brace_Foot_Rear_L', 'Brace_Ends_Rear_L'], Bay_Tower_Front=['Brace_Foot_Front_L', 'Brace_Ends_Front_L'], Engine_Rail=['Rear_Subframe'], Engine_Rail_Rear=['Rear_Subframe'], Lower_Rail=['Rear_Subframe'], X_Brace=['Rear_Subframe'], Torque_Link_Pad=['Timing_Case'], Sill_Beam=['Sill_Tread_L'])
def sample(V, F, step=.004):
    T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)]); A, B, D = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = np.linalg.norm(np.cross(B - A, D - A), axis=1) / 2; rng = np.random.default_rng(0); k = max(200, int(ar.sum() / step ** 2)); i = rng.choice(len(T), k, p=ar / ar.sum()); r = np.sqrt(rng.random(k)); s = rng.random(k); return np.concatenate([A[i] * (1 - r)[:, None] + B[i] * (r * (1 - s))[:, None] + D[i] * (r * s)[:, None], V])
if __name__ == '__main__':
    from scipy.spatial import cKDTree
    t = time.time(); D = np.load(R / 'work/cloud.npz'); P, L_, N = D['P'], D['L'], D['N']; bay = list(N).index('Engine_Bay'); cut = (L_ == bay) & (P[:, 2] < .535) & (np.abs(P[:, 1]) < .537) & (P[:, 0] > .70) & (P[:, 0] < 1.815); k = (P[:, 1] < .12) & ~cut; P, L_ = P[k], L_[k]; tree = cKDTree(P); print('tree', round(time.time() - t, 1))
    with Pool(6) as pool: cast = pool.map(job, CAST)
    build(tree); print('members', round(time.time() - t, 1))
    for n, V, F in cast: PARTS[n] = (V, F, 'casting' if n != 'Fuel_Tank' else 'dark', '' if n == 'Fuel_Tank' else 'L')
    lowest = {}
    for n, (V, F, m, side) in PARTS.items():
        q = sample(V, F); q = q[q[:, 1] < .02] if side == '' else q; d, i = tree.query(q, distance_upper_bound=.03); ok = np.isfinite(d); al = [list(N).index(a) for a in ALLOW.get(n, []) if a in list(N)]; ok[ok] &= ~np.isin(L_[i[ok]], al); d, i, q = d[ok], i[ok], q[ok]; hit = {}
        for l in np.unique(L_[i]): w = L_[i] == l; j = np.argmin(d[w]); hit[str(N[l])] = (round(float(d[w][j]) * 1000, 1), int((d[w] < .0035).sum()), np.round(q[w][j], 3).tolist())
        bad = sorted([(v[0], a, v[1], v[2]) for a, v in hit.items() if v[0] < 4.0]); print(f"{'BAD' if any(b[0] < 2.4 for b in bad) else 'ok ':4}{n:20}{len(V):7}", bad[:5])
    np.savez_compressed(R / 'work/frame.npz', **{f'{n}|V': p[0].astype(np.float32) for n, p in PARTS.items()}, **{f'{n}|F': np.array([i for f in p[1] for i in f], np.int32) for n, p in PARTS.items()}, **{f'{n}|K': np.array([len(f) for f in p[1]], np.int32) for n, p in PARTS.items()}); json.dump({n: (p[2], p[3]) for n, p in PARTS.items()}, open(R / 'work/frame.json', 'w')); print('done', len(PARTS), round(time.time() - t, 1))
