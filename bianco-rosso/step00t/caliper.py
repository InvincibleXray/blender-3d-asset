"""Cast caliper bodies as distance fields -> assets/caliper_<axle>.npz.  python caliper.py  (needs numpy only)"""
import numpy as np, sys, time
from pathlib import Path
from multiprocessing import Pool
from config import CAL, UPRIGHT, VOXEL
A = Path(__file__).resolve().parent / 'assets'
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - abs(a - b), 0) ** 2 / (4 * k)
smax = lambda a, b, k: -smin(-a, -b, k)
def box(p, lo, hi, r):
    """Rounded box in any number of axes; None = endless."""
    d = [abs(x - (a + b) / 2) - (b - a) / 2 + r for x, a, b in zip(p, lo, hi)]
    return np.sqrt(sum(np.maximum(e, 0) ** 2 for e in d)) + np.minimum(np.maximum.reduce(d), 0) - r
def pill(d2, o, lo, hi, r):
    """Flat outline d2 given thickness lo..hi with rounded edges r."""
    a, b = d2 + r, abs(o - (lo + hi) / 2) - (hi - lo) / 2 + r
    return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r
def crown(c, q, r): return 3.5 * ((r - c['rm']) / 50) ** 2 + 4.5 * (q / c['L']) ** 2
def step(x, w): x = np.clip(x / w * .5 + .5, 0, 1); return x * x * (3 - 2 * x)
def field(c, x, y, o):
    r = np.hypot(x, y); q = np.arctan2(y, x) * c['rm']; r0, r1 = c['r']; o0, o1 = c['o']; R, a, b = c['rotor']
    out = r1 - 9 * (abs(q) / c['L']) ** 4                                   # outer edge falls towards the ends
    flat = box((q, (r - r0) / (out - r0) * (r1 - r0)), (-c['L'], 0), (c['L'], r1 - r0), 20)
    band = box((q, r), (-c['band'], c['rm'] - 13), (c['band'], c['rm'] + 13), 9); lobes = np.minimum.reduce([np.hypot(q - s * c['ends'], r - b_) - 13 for s in (-1, 1) for b_ in c['bolts']])
    low = 3.2 * step(np.minimum(band, lobes) - .8, 2.6)                      # name field and bolt lobes stand above the rest of the face
    face = o + np.where(o > 0, crown(c, q, r) + low, 0)
    d = pill(flat, face, o0, o1, 6.5)
    for p in c['pistons']: d = smin(d, pill(np.hypot(q - p, r - c['rp']) - 21, o, c['boss'], o0 + 20, 3.5), 6)          # inner piston housings
    d = smin(d, box((q, r, o), (-c['ends'] - 2, r0 + 2, c['boss'] - 1), (-c['ends'] + 24, r0 + 27, o0 + 10), 4), 6); d = smin(d, box((q, r, o), (c['ends'] - 24, r0 + 2, c['boss'] - 1), (c['ends'] + 2, r0 + 27, o0 + 10), 4), 6)
    d = smax(d, -box((r, o), (-50, a - 4), (R + 4, b + 4), 3), 2.5)           # slot for the disc
    ph = c['pad'][2] + 4; d = smax(d, -box((q, r, o), (-ph, -50, a - 16), (ph, c['pad'][1] + 4, b + 16), 3), 2)          # pad pocket
    win = box((q, r, o), (-ph + 9, 150, a - 14.5), (ph - 9, 400, b + 14.5), 7); d = smax(d, -win, 3)                         # window over the pads
    d = smin(d, box((q, r, o), (-9, r1 - 24, a - 20), (9, r1 - 3.5, b + 20), 4), 5)                                               # rib across the window
    for p in c['pistons']: d = np.maximum(d, -pill(np.hypot(q - p, r - c['rp']) - c['bore'] - .5, o, a - 30, b + 30, .5))
    for s in (-1, 1):
        for b_ in c['bolts']: d = smax(d, -pill(np.hypot(q - s * c['ends'], r - b_) - 8.6, o, o1 - 13.5, o1 + 20, .5), 1.2)                      # bolt seats
    n = c['band']                                                             # cooling ribs on the shoulder above the name
    for g in np.linspace(-n * .72, n * .72, 7): d = smax(d, -box((q, r, o), (g - 2.6, c['rm'] + 19.5, o1 - 11), (g + 2.6, r1 + 20, o1 + 20), 2.3), 1.6)
    mid = (a + b) / 2; d = np.maximum(d, -np.maximum(np.maximum(abs(o - mid) - 1.1, -(d + 1.2)), R + 8 - r)); return d            # joint line of the two halves over the bridge
def nets(f, org, h):
    """Naive surface nets: one vertex per crossed cell, one quad per crossed edge."""
    s = f < 0; c = np.zeros(tuple(n - 1 for n in f.shape) + (3,), np.float32); k = np.zeros(c.shape[:3], np.uint8); sl = lambda b: slice(b, None if b else -1)
    edges = [(ax, u, v) for ax in range(3) for u in (0, 1) for v in (0, 1)]
    for ax, u, v in edges:
        i = [sl(u), sl(v)]; i.insert(ax, slice(None)); g = f[tuple(i)]; lo = [slice(None)] * 3; hi = lo.copy(); lo[ax] = slice(None, -1); hi[ax] = slice(1, None); a, b = g[tuple(lo)], g[tuple(hi)]; x = (a < 0) != (b < 0)
        t = np.where(x, a / np.where(x, a - b, 1), 0); w = [u, v]; w.insert(ax, 0)
        for j in range(3): c[..., j] += np.where(x, t if j == ax else w[j], 0)
        k += x
    m = k > 0; idx = np.full(k.shape, -1); idx[m] = np.arange(m.sum()); V = (np.argwhere(m) + c[m] / k[m][:, None]) * h + org; F = []
    for ax in range(3):
        a, b = [(1, 2), (2, 0), (0, 1)][ax]; lo = [slice(1, -1)] * 3; hi = lo.copy(); lo[ax] = slice(0, -1); hi[ax] = slice(1, None); x = s[tuple(lo)] != s[tuple(hi)]; p = np.argwhere(x); o = np.ones(3, int); o[ax] = 0; p += o; inside = s[tuple(p.T)]
        e = lambda da, db: idx[tuple((p - np.eye(3, dtype=int)[a] * da - np.eye(3, dtype=int)[b] * db).T)]
        q = np.stack([e(1, 1), e(0, 1), e(0, 0), e(1, 0)], 1); q[~inside] = q[~inside][:, ::-1]; F.append(q)
    return V, np.concatenate(F)
def bake(name, f_, lo, hi, h):
    t = time.time(); ax_ = [np.arange(a, b, h) for a, b in zip(lo, hi)]; f = np.concatenate([f_(*np.meshgrid(ax_[0][i:i + 24], ax_[1], ax_[2], indexing='ij')).astype(np.float32) for i in range(0, len(ax_[0]), 24)])
    V, F = nets(f, np.array(lo), h); e = .05
    for _ in range(4):                                                        # pull every vertex onto the true surface
        d = f_(*V.T); g = np.stack([(f_(*(V + e * u).T) - f_(*(V - e * u).T)) / (2 * e) for u in np.eye(3)], 1); n2 = np.maximum((g ** 2).sum(1), .05); V = V - g * np.clip(d / n2, -.5, .5)[:, None]
    np.savez_compressed(A / f'{name}.npz', V=V.astype(np.float32), F=F.astype(np.int32)); return name, f.shape, len(V), 'rest error', round(float(abs(f_(*V.T)).max()), 3), V.min(0).round(1), V.max(0).round(1), round(time.time() - t, 1)
def lugs(ax):
    """Where the caliper is bolted to the upright: (x, y) twice."""
    c = CAL[ax]; r = c['r'][0] + 14.5; return [(r * np.cos(g), r * np.sin(g)) for s in (-1, 1) for g in [np.radians(c['angle']) + s * (c['ends'] - 11) / c['rm']]]
def upright(ax, x, y, o):
    """Cast bearing housing: ring, two tapered legs with pockets, steering arm and two ears for the caliper."""
    u, c = UPRIGHT[ax], CAL[ax]; r = np.hypot(x, y); d = pill(r - 67, o, -72, -36, 3.)
    for y0, y1, w in ((-40, u['low'], 17.), (40, u['up'], 15.5)):
        t = np.clip((y - y0) / (y1 - y0), 0, 1); half = 36 + (w - 36) * t ** .75; s = np.sign(y1); q = s * y; e = abs(y1)
        leg = pill(np.maximum(abs(x) - half, np.maximum(q - e, 30 - q)), o, u['o'] - 11.4, u['o'] + 11.4, 2.5); d = smin(d, leg, 5)
        for side in (1, -1):                                                  # weight pocket on both faces
            k = np.maximum(abs(x) - (half - 7), np.maximum(q - (e - 15), 74 - q)); d = smax(d, -pill(k, o, *((u['o'] + 5, u['o'] + 40) if side > 0 else (u['o'] - 40, u['o'] - 5)), 2), 2.5)
    lx, ly, lo = u['link']; p, a, b = np.stack([x, y, o], -1), np.array((lx * .42, -45, u['o'])), np.array((lx, ly + 2, lo + 1)); ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); d = smin(d, np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (12 - 1.5 * t), 7)
    d = smin(d, pill(np.hypot(x - lx, o - lo) - 13.4, y, ly, ly + 13, 1.5), 4)
    z1 = c['boss'] - 1.3; z0 = z1 - 14
    for x1, y1 in lugs(ax):
        n = np.hypot(x1, y1); a, b = np.array((x1, y1)) / n * 58, np.array((x1, y1)); ab = b - a; t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1); d = smin(d, pill(np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1]) - (17 - 4.5 * t), o, z0, z1, 2.5), 7)
    return np.maximum(d, 45 - r)
def make(k):
    kind, ax = k; c = CAL[ax]
    if kind == 'caliper': half = c['L'] / c['rm'] + .06; return bake(f'caliper_{ax}', lambda x, y, o: field(c, x, y, o), (c['r'][0] * np.cos(half) - 5, -c['r'][1] * np.sin(half) - 5, c['boss'] - 5), (c['r'][1] + 6, c['r'][1] * np.sin(half) + 5, c['o'][1] + 6), VOXEL)
    u = UPRIGHT[ax]; X = [p[0] for p in lugs(ax)] + [u['link'][0], -68, 68]; Y = [p[1] for p in lugs(ax)] + [u['low'], u['up'], -68, 68]; return bake(f'upright_{ax}', lambda x, y, o: upright(ax, x, y, o), (min(X) - 20, min(Y) - 20, -106), (max(X) + 20, max(Y) + 20, -30), 1.5)
if __name__ == '__main__':
    jobs = [(k, ax) for k in ('caliper', 'upright') for ax in CAL if len(sys.argv) < 2 or k in sys.argv]
    with Pool(2) as p: [print(*r) for r in p.imap(make, jobs)]
