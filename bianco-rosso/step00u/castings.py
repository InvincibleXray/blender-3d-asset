"""Cast engine parts as distance fields -> assets/<name>.npz.  python castings.py [name ...]   millimetres.
section: one cylinder head slice (x along car, v towards the V, w up the cylinder); cover: cam cover (x, v, w); plenum: intake box (x, y, z world)."""
import sys, time
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent; sys.path.insert(0, str(R.parent / 'step00t'))
import caliper as C
from caliper import smin, smax, box, pill
C.A = R / 'assets'
TILT = np.radians(11); DECK = 222.

def path(pts, rad, n=7):
    """Smooth line through pts (Catmull-Rom) with its radius."""
    P = np.array([[*p, r] for p, r in zip(pts, rad)], float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): a, b, c, d = Q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack([out, P[-1:]])
def tube(p, line, grow=0.):
    d = None
    for a, b in zip(line[:-1], line[1:]):
        u = b[:3] - a[:3]; t = np.clip(sum((x - a[i]) * u[i] for i, x in enumerate(p)) / (u @ u), 0, 1); e = np.sqrt(sum((x - a[i] - u[i] * t) ** 2 for i, x in enumerate(p))) - (a[3] + (b[3] - a[3]) * t) - grow
        d = e if d is None else np.minimum(d, e)
    return d
def seat(s, e): return np.array([17.5 * s, 18. * e, DECK + 6]), np.array([0, e * np.sin(TILT), np.cos(TILT)])
def stem(p, s, e):
    """Distance from a valve's axis and height above its seat."""
    o, n = seat(s, e); q = [x - o[i] for i, x in enumerate(p)]; t = q[1] * n[1] + q[2] * n[2]; return np.sqrt(q[0] ** 2 + (q[1] * n[2] - q[2] * n[1]) ** 2), t
def line(s, e):
    o, n = seat(s, e)
    if e > 0: return path([o + n * 3, o + n * 14, (13 * s, 42, 254), (6 * s, 58, 272), (0, 74, 293), (0, 84, 303)], [14, 14, 14.3, 15.5, 18.5, 18.5])
    return path([o + n * 3, o + n * 11, (13 * s, -40, 251), (6 * s, -57, 251), (0, -74, 246), (0, -86, 241)], [12, 12, 12.6, 14, 16.5, 16.5])
def voids(p):
    x, v, w = p; ch = np.maximum.reduce([np.hypot(x, v) - 41.3, w - (232.8 - abs(v) * .193), 200 - w]); ports = None
    for e in (1, -1):
        for s in (-1, 1): d = tube(p, line(s, e)); ports = d if ports is None else smin(ports, d, 3.)
    for e, rv in ((1, 16.), (-1, 13.7)):
        for s in (-1, 1): r, t = stem(p, s, e); ch = np.minimum(ch, np.maximum(r - rv - .5 + np.clip(t, 0, 9) * .55, np.maximum(-6 - t, t - 5))); ports = np.minimum(ports, np.maximum(r - 2.9, np.maximum(-t, t - 70)))
    plug = np.minimum(np.maximum(np.hypot(x, v) - 5.1, w - 246), np.maximum(np.hypot(x, v) - 8.6, 245 - w)); return ch, ports, plug
KNIFE = lambda x, v: np.minimum(x + 17.5, np.maximum(x - 0, abs(v) - 10.))       # exhibition cut: through the front valves, a little deeper at the plug
def solid(p):
    x, v, w = p; d = box((x, v, w), (-54, -60, DECK + .6), (54, 60, DECK + 34), 5)
    for e in (1, -1):
        for s in (-1, 1): d = smin(d, tube(p, line(s, e), 3.4), 7); r, t = stem(p, s, e); d = smin(d, pill(r - 13.2, t, 6, 49.2, 1.2), 4)
    d = smin(d, pill(np.hypot(x, v) - 12.6, w, 230, 300, 2), 5)
    a = ((v - 74) + (w - 293)) * .7071; b = ((v - 74) - (w - 293)) * .7071; d = smin(d, pill(np.hypot(x, b) - 20 - 6.5 * np.clip(abs(x) / 24, 0, 1) ** 2, a, -7, 0, 1.5), 3)                                # intake flange
    a = -((v + 74) * .92 + (w - 246) * .39); b = (v + 74) * .39 - (w - 246) * .92; return smin(d, pill(np.hypot(x * .82, b) - 24, a, -7, 0, 1.5), 3)
def flat(p):
    x, v, w = p; a = ((v - 74) + (w - 293)) * .7071; e = -((v + 74) * .92 + (w - 246) * .39); return np.maximum(a, e)          # flange faces
def whole(x, v, w): p = (x, v, w); return np.maximum(np.maximum(solid(p), flat(p)), -np.minimum.reduce(voids(p)))
def section(x, v, w): return np.maximum(whole(x, v, w), -20.5 - x)              # the clean cut itself is made in Blender

LET = (965., 1300.)                                                              # room for the name on the covers
def cover(x, v, w):
    d = box((x, v, w), (836.5, -79.5, 352.), (1427.5, 79.5, 408.), 9.); d = smax(d, (abs(v) - 79.5) * .7071 + (w - 389) * .7071, 9)
    for e in (-1, 1): d = smin(d, np.maximum(np.hypot(v - 42 * e, w - 374.) - 43.5, np.maximum(838.5 - x, x - 1425.5)), 8.)
    d = smax(d, -pill(abs(v) - 13, w, 415., 460., 1.), 3.)                          # flat valley of the coils
    for k in range(5): d = smin(d, pill(np.hypot(x - (906.8 + 115 * k), v) - 21, w, 380, 417.2, 1.5), 3.)
    g = abs((x - 836) % 11.5 - 5.75) - 1.7; fins = np.maximum(np.maximum(g, 26 - v), np.maximum(866 - x, x - 1398)); d = smax(d, -np.maximum(fins, -(d + 3.6)), 1.)                   # cooling grooves on the V side
    s = abs(v + 68) - 1.3; d = smax(d, -np.maximum(np.maximum(s, np.maximum(866 - x, x - 1398)), -(d + 1.6)), .8)
    for k in range(7):
        for e in (-1, 1): d = smin(d, pill(np.hypot(x - (852.5 + 93 * k), v - 70.5 * e) - 8.6, w, 352, 372, 1.), 4.)
    room = np.maximum(np.maximum(abs(v) - 70.5, (abs(v) - 70.5) * .85 + (w - 364) * .53), np.maximum(w - 392, np.maximum(852 - x, x - 1408))); d = np.maximum(d, -room)
    for e in (-1, 1): d = np.maximum(d, -(np.hypot(v - 40.4 * e, w - 343.) - 12.7))
    return np.maximum(d, 352.4 - w)
def cover_cut(x, v, w): return np.maximum(cover(x, v, w), -np.maximum(v, np.maximum(850 - x, x - 1415)))
def plenum(x, y, z):
    a = abs(y); d = None
    for s in (-1, 1): e = smin(tube((x, y, z), np.array([[888, 66 * s, 797, 66.], [1372, 66 * s, 797, 66.]])), tube((x, y, z), path([(1370, 67 * s, 796), (1405, 78 * s, 768), (1440, 84 * s, 741)], [60, 56, 52], 4)), 14); d = e if d is None else smin(d, e, 24)
    d = smin(d, box((x, y, z), (850, -58, 752), (1412, 58, 857), 14), 13)
    d = smax(d, x - 1441, 1.); g = abs((x - 850) % 17 - 8.5) - 2.1; zone = np.minimum(np.maximum(abs(x - 958) - 58, a - 62), np.maximum(abs(x - 1312) - 66, a - 62))                                                          # plain fields for the emblem and V10
    fins = np.maximum(np.maximum(g, 790 - z), np.maximum(866 - x, x - 1388)); d = smax(d, -np.maximum(np.maximum(fins, -zone), -(d + 4.2)), 1.2)
    d = smax(d, -np.maximum(np.maximum(abs(z - 789) - 1.2, x - 1395), -(d + 2.)), .8)                                                                                                                      # joint of upper and lower half
    for k in range(7):
        for x_ in (872 + 83 * k,): d = smin(d, pill(np.hypot(x - x_, a - 134) - 7.5, z, 780, 797, 1.), 4.)
    for q in (-1, 1):
        for i in range(5): X = 895.5 + 115 * i - q * 11.3; r = np.hypot(x - X, 0 * z); d = smin(d, tube((x, y * q, z), np.array([[X, 153, 766, 23.5], [X, 126, 794, 23.5]])), 5.)                                          # sockets of the ten runners
    return d
JOBS = {'section': (section, (-22, -100, 218), (58, 100, 316), 1.), 'cover': (cover, (832, -84, 348), (1432, 84, 422), 1.6), 'cover_cut': (cover_cut, (832, -84, 348), (1432, 84, 422), 1.6), 'plenum': (plenum, (815, -185, 725), (1446, 185, 885), 1.9)}
def job(n): return C.bake(n, *JOBS[n])
if __name__ == '__main__':
    from multiprocessing import Pool
    names = sys.argv[1:] or list(JOBS)
    with Pool(min(4, len(names))) as p:
        for r in p.imap_unordered(job, names): print(*r, flush=True)
