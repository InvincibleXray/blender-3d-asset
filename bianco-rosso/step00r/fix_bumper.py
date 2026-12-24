"""00R bumper: the 0C grid (87 sections x 10 points, refined once) with a fair side wall ahead of each front wheel and an even gap to the fender.
Only sections 1..LAST-1 next to each wheel arch change; nose, ducts, lamp edge, and arch line keep their 0C points; the lower edge moves by at most 1 mm in y."""
from math import sqrt, radians, cos, sin
GAP = 3.5                        # mm to the fender edge
GAP_FROM = (592., 650.)          # station range over which the top edge leaves the 0C line and takes the even gap
ARCH_TOP = 118.1                 # degrees: the arch line runs this far up to the fender corner (0C: 118.7)
DROP = (.62, .78)                # direction from the fender edge to the bumper edge (outward, down)
LAST = 11                        # first untouched section
MERGE = (18.5, 21.)               # refined sections over which the fair surface runs into the 0C surface
SOFT = dict(edge=1e-7, low=1e-3, front=1e-6)
# contacts the 0C bumper already had on purpose: duct lining, wing feet and the badge rim are seated in it
SEATED = {('Front_Bumper', n) for n in ('Airway', 'Wing_L', 'Wing_R', 'Badge_Rim')}
# intake strut (replaces the flat 0C Vane): leading edge from the lower blade up to the bumper, front width at foot and top, corner radius
STRUT = dict(foot=(192., 674., 202.), top=(267., 742., 408.), width=(43., 32.), radius=8., sweep=.30)
BLADE = [(630., 199.), (655., 201.), (673., 203.), (684., 201.), (699., 194.), (714., 187.)]    # |y|, z along the middle of Wing
SEATED |= {(f'Intake_Strut_{s}', n) for s in 'LR' for n in ('Airway', f'Wing_{s}')}

def _spline(P, n=24):
    """Uniform cubic B-spline through the boundary controls, as Subsurf draws a panel edge."""
    import numpy as np
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(len(P) - 3):
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(np.array([(1 - t) ** 3, 3 * t ** 3 - 6 * t * t + 4, -3 * t ** 3 + 3 * t * t + 3 * t + 1, t ** 3]) / 6 @ P[i:i + 4])
    return np.array(o + [P[-2]])

def _limit(C):
    """Subsurf limit position of every control point of a regular grid (edges follow their own spline; corners stay)."""
    import numpy as np
    def f(A):
        B = A.copy(); B[1:-1] = (A[:-2] + 4 * A[1:-1] + A[2:]) / 6; return B
    return f(f(C).transpose(1, 0, 2)).transpose(1, 0, 2)

def _basis(n, q):
    """Rows: weights of n controls at parameter q for a uniform cubic B-spline whose ends are mirrored outward (Subsurf edge rule)."""
    import numpy as np
    W = np.zeros((len(q), n + 2))
    for r, u in enumerate(q):
        i = min(int(u), n - 2); t = u - i
        W[r, i:i + 4] = np.array([(1 - t) ** 3, 3 * t ** 3 - 6 * t * t + 4, -3 * t ** 3 + 3 * t * t + 3 * t + 1, t ** 3]) / 6
    B = W[:, 1:-1].copy()
    B[:, 0] += 2 * W[:, 0]; B[:, 1] -= W[:, 0]; B[:, -1] += 2 * W[:, -1]; B[:, -2] -= W[:, -1]
    return B

def _refine(C):
    """One Catmull-Clark step on a regular grid."""
    import numpy as np
    def f(A):
        B = np.empty((2 * len(A) - 1, *A.shape[1:])); B[::2] = A; B[1::2] = (A[:-1] + A[1:]) / 2
        B[2:-2:2] = (A[:-2] + 6 * A[1:-1] + A[2:]) / 8; return B
    return f(f(C).transpose(1, 0, 2)).transpose(1, 0, 2)

def _side():
    """Right-hand half, station/|y|/z, section 0 at the wheel arch."""
    import numpy as np
    from common.geo import load_step, smooth, lerp
    f0 = load_step('step00c', 'r_fascia', 'fascia.py'); p0 = load_step('step00b', 'r_panels', 'panels.py')
    S = np.array(f0.surfaces()['Bumper'], float)[::-1]       # arch first
    C = S[:20].copy(); old = C.copy()
    fe = _spline(np.array([r[-1] for r in p0.fender()], float)[:12])
    # top edge: even gap below the fender edge
    t = np.gradient(fe, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    d = np.tile([0., DROP[0], -DROP[1]], (len(fe), 1)); d -= (d * t).sum(1)[:, None] * t; d /= np.linalg.norm(d, axis=1)[:, None]
    line = fe + GAP * d
    a = radians(ARCH_TOP); corner = np.array([f0.WHEEL_X + f0.ARCH * cos(a), 956., f0.TYRE + f0.ARCH * sin(a)])
    def want(x):
        p = np.array([np.interp(x, line[:, 0], line[:, k]) for k in range(3)])
        o = _spline(old[::-1, 0]); q = np.array([np.interp(x, o[:, 0], o[:, k]) for k in range(3)])
        return q + (p - q) * smooth((x - GAP_FROM[0]) / (GAP_FROM[1] - GAP_FROM[0]))
    C[0, 0] = corner
    for _ in range(60):                                      # edge controls so that the drawn edge lies on the wanted line
        L = C[:, 0].copy(); L[1:-1] = (C[:-2, 0] + 4 * C[1:-1, 0] + C[2:, 0]) / 6
        for i in range(1, 8): e = want(L[i, 0]) - L[i]; e[0] = 0; C[i, 0] += e
    for i in range(LAST):                                    # carry the edge shift into the section
        C[i, 1:9] += (C[i, 0] - old[i, 0]) * ((1 - np.linspace(0, 1, 10)[1:9]) ** 2)[:, None]
    # one fair surface |y| = f(station, z) through the edges and the untouched front part
    k0 = load_step('step00k', 'r_quarter'); lim = _limit(np.array(C))
    b0, b1 = _basis(LAST + 4, np.array([LAST - .25, LAST, LAST + .5, LAST + 1.])), _basis(10, np.arange(.5, 8.6, .5))
    front = np.einsum('ai,ijk,bj->abk', b0, C[:LAST + 4], b1)                                 # the drawn 0C surface where the new part ends
    def fit(low):
        con = []
        def put(P, lam, step):
            last = None
            for p in P:
                if last is None or np.linalg.norm(p - last) >= step: con.append((p[0], p[2], p[1], lam)); last = p
        put(_spline(C[:LAST + 1, 0]), SOFT['edge'], 22); put(_spline(C[:LAST + 1, 9]), low, 22); put(_spline(C[0])[2:-2], SOFT['edge'], 25)
        for r in front: put(r, SOFT['front'], 10)
        return k0.Fair(con)
    F = fit(SOFT['low'])                                     # the 0C lower edge waves by about 1 mm: let it follow the fair surface that far
    for i in range(1, 8): C[i, 9, 1] += min(1., (8 - i) / 2) * (F(lim[i, 9, 0], lim[i, 9, 2]) - lim[i, 9, 1])
    F = fit(SOFT['edge'])
    # one exact subdivision step (same surface, finer controls), then a least-squares fit at quarter steps: no ripple between control lines
    G = _refine(np.vstack([C, S[20:]])); G0 = _refine(np.vstack([old, S[20:]])); n, m = 2 * LAST + 4, G.shape[1]
    qu, qv = np.arange(0, 2 * LAST - 1.49, .25), np.arange(0, m - .99, .25)
    Bu, Bv = _basis(n, qu), _basis(m, qv)
    X, Z = Bu @ G[:n, :, 0] @ Bv.T, Bu @ G[:n, :, 2] @ Bv.T
    Q = np.c_[X.ravel(), Z.ravel()] / 1000.; T = (F.k(Q) @ F.w[:-6] + F.poly(Q) @ F.w[-6:]).reshape(X.shape)
    w = np.array([smooth((u - MERGE[0]) / (MERGE[1] - MERGE[0])) for u in qu])[:, None]      # run into the untouched front part
    T = T * (1 - w) + (Bu @ G0[:n, :, 1] @ Bv.T) * w
    free = [(i, j) for i in range(1, 2 * LAST - 2) for j in range(1, m - 1)]
    fixed = G[:n, :, 1].copy()
    for i, j in free: fixed[i, j] = 0.
    A = np.array([np.outer(Bu[:, i], Bv[:, j]).ravel() for i, j in free]).T
    y = np.linalg.lstsq(A, (T - Bu @ fixed @ Bv.T).ravel(), rcond=None)[0]
    for (i, j), v in zip(free, y): G[i, j, 1] = v
    _side.dev = (F.k(Q) @ F.w[:-6] + F.poly(Q) @ F.w[-6:]).reshape(X.shape) - Bu @ G0[:n, :, 1] @ Bv.T
    _side.map = T - Bu @ G[:n, :, 1] @ Bv.T
    return C, old, G, fe

def _strut():
    from common.geo import lerp, smooth, interp, rounded, loft_data
    rings = []
    for h in (0., .03, .10, .22, .40, .60, .80, 1.):
        b = [lerp(p, q, h) for p, q in zip(STRUT['foot'], STRUT['top'])]
        w = lerp(STRUT['width'][1], STRUT['width'][0], (1 - h) ** 1.6) / 2; s = STRUT['sweep'] * w
        poly = [(-s, -w), (s, w), (50., .86 * w + 5.), (128., 14.), (184., 8.), (184., -4.), (128., 0.), (58., -.72 * w + 5.)]
        ring = []
        for x, y in rounded(poly, STRUT['radius'], 4, 1):
            rise = interp([(-9., 0.), (25., 2 - 2 * h), (82., 6 - 11 * h), (183., 9 - 32 * h)], x)           # foot and top follow the blade and the duct roof
            foot = interp(BLADE, b[1] + y) - STRUT['foot'][2]
            ring.append((b[0] + x, b[1] + y, b[2] + rise + foot * (1 - h)))
        rings.append(ring)
    def end(r, dz):                                          # buried ends close on their middle line: a flat cap would cross the curved rim
        n = len(r); return [tuple(lerp(p, q, .5) for p, q in zip(r[i], r[(n - i) % n]))[:2] + ((r[i][2] + r[(n - i) % n][2]) / 2 + dz,) for i in range(n)]
    return loft_data([end(rings[0], -1.)] + rings + [end(rings[-1], 1.)], (False, False))

def geometry():
    S = _side()[2]
    rows = [[tuple(float(v) for v in p) for p in r] for r in S]
    n = len(rows)
    for i in range(n // 2): rows[n - 1 - i] = [(x, -y, z) for x, y, z in rows[i]]
    from common.geo import mirror_loft
    r = _strut()
    return dict(grids={'Front_Bumper': (rows, 3.4)}, lofts={'Intake_Strut_R': r, 'Intake_Strut_L': mirror_loft(r)})

def add(sc, P, coll, kit):
    import bpy
    o = kit.skin('Front_Bumper', P['grids']['Front_Bumper'], sc.objects['Bumper'].data.materials[0], 3.4, coll, '00R', offset=0, subdiv=1)
    o.modifiers['Rolled edges'].width = .00017; o.modifiers['Rolled edges'].segments = 2
    w = o.modifiers.new('Corner cleanup', 'WELD'); w.merge_threshold = .000012; w.mode = 'CONNECTED'
    new = [o]
    for s in 'LR': new.append(kit.loft(f'Intake_Strut_{s}', P['extra']['lofts'][f'Intake_Strut_{s}'], o.data.materials[0], coll, '00R', subdiv=0, sharp=40))
    return new, ['Bumper', 'Vane_L', 'Vane_R']
