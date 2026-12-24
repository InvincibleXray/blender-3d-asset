"""00R roof: the 0H roof panel with fair lengthwise arcs. Replaces Roof_Skin.

In 0H the crown, the start of the side roll and the window edge each changed along the car on their own, so sections
beside the centre dipped at station 2610 and rose again at 2800. Here three guide arcs (centre, 300, 440 mm) are faired
first; every cross section is an even curve through them, then one roll into the window line.
The quarter window's top rear corner is one long fair curve here (0H had a tight corner with a 4 mm jog beside it, which
made a bump in the panel); quarter glass and seal follow it. All other outer edges are the 0H ones."""
import sys
from math import sqrt
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import load_step, lerp, smooth, mirror_rows, interp, catmull, unit

SEATED = {(f'Rear_Glass_Seal_{s}', f'B_Pillar_Trim_{s}') for s in 'LR'}     # the 0H seal was pressed into the trim in the same way
GUIDES = [(0., 0.), (300., .06), (440., .38)]    # distance from the centre line, share of a pure end-to-end arc mixed into the 0H section
GUIDE_S, DEG = (1990., 2940.), 8                 # fitted stations; polynomial degree of the guide arcs
ROLL_START = [(1946., 474.), (2200., 468.), (2450., 468.), (2700., 486.), (2850., 498.), (2950., 506.)]   # where the side roll begins (s, |y|)
ROLL_T = (1.1, .75)
FRONT_DIR, FRONT_TURN = (.93, -.37), 600.         # edge direction of the header at its outer corner; mm over which the roof leaves it
BLEND = (3060., 3330.)                           # stations where the sails return to the 0H surface
CORNER = (2610., 2920.)                          # stations where the window's top line and rear line leave for the fair corner curve
SWEEP = (2420., 3160., 420.)                     # first and last station, inner |y| of the faired patch over the window corner
LINE_END, SOFT = 3040., 1e-4
LINES = [(480., -.035, -.09, -3.), (520., -.06, -.07, -5.)]                 # |y|, start and end slope, height offset at the end
FADE = 70.
RIM = 1e-2                                         # 0 = sail rim exact, larger = softer
EDGE_FAIR, EDGE_ZONE = 16., 60.               # mm: smoothing of the window edge seen by the sections; the true edge returns over the last EDGE_ZONE mm

def window(h):
    """Fair corner for the quarter window: new glass grid, seal line and panel edge (h.E). Nothing moves below CORNER[1]."""
    import numpy as np
    T = np.array(h.TOP, float); k = T[:, 0] > 2560            # ease the small kink of the 0H top line at station 2700
    for c in (1, 2): T[k, c] += [np.exp(-((s - 2701.) / 45.) ** 2) * (np.mean([interp(h.TOP, s + d, c) for d in range(-42, 43, 6)]) - z) for s, z in zip(T[k, 0], T[k, c])]
    h.TOP = [tuple(p) for p in T]
    f = (CORNER[1] - h.PT[0]) / (h.QRT[0] - h.PT[0]); A, C, D = (CORNER[0], 1.), h.QRT, h.line(h.PT, h.QRT)(f)
    bez = lambda u: tuple((1 - u) ** 2 * a + 2 * u * (1 - u) * c + u * u * d for a, c, d in zip(A, C, D))
    q0 = h.q0[1]
    path = [(q0[0] + (A[0] - q0[0]) * k / 12, 1.) for k in range(12)] + [bez(k / 60) for k in range(61)] + [h.line(h.PT, h.QRT)(f * (1 - k / 20)) for k in range(1, 21)]
    P = np.array([h.Sg(*p) for p in path]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; path = np.array(path)
    mid = L[12 + 24]                                           # patch corner: a point on the curve, no corner in the outline
    at = lambda d: (float(np.interp(d, L, path[:, 0])), float(np.interp(d, L, path[:, 1])))
    h.quarter = h.coons(h.q_bottom, lambda u: at(mid * u), h.line(h.q0[0], h.q0[1]), lambda v: at(L[-1] + (mid - L[-1]) * v), 30, 18)
    h.quarter_seal, _ = h.expand(h.quarter, h.SEAL_R + h.SEAL_CLEAR)
    loop, idx = h.expand(h.quarter, h.GLASS_GAP + 3.)
    NQ, NV = len(h.quarter) - 1, len(h.quarter[0]) - 1
    run = [(p[0], abs(p[1]), p[2]) for p, (i, k) in zip(loop, idx) if k == NV and i > 1] + [(p[0], abs(p[1]), p[2]) for p, (i, k) in sorted(zip(loop, idx), key=lambda q: -q[1][1]) if i == NQ and k < NV]
    last = max(p[0] for p in h.rear_edge)
    run = [p for p in run if p[0] < last - 30.]
    old = h.E_PATH; new = []
    for s in np.arange(2560., run[-1][0], 6.):                # panel edge: from the 0H window line onto the line around the new glass
        w = smooth((s - 2565.) / 130.)
        new.append((s,) + tuple(lerp(interp(h.TOP, s, c) if c == 2 else abs(interp(h.TOP, s, 1)), interp(run, s, c), w) for c in (1, 2)))
    h.E_PATH = [p for p in old if p[0] < 2558.] + new + [p for p in old if p[0] > new[-1][0] + 4.]
    for e in h.roof[1:]:
        s = e[0][0]
        if 2555. < s: y, z = h.E(s); e[0], e[-1] = (s, -y, z), (s, y, z)

def sweep(h, base):
    """One minimum curvature-variation patch from the roof side into the buttress. It is held by the roof's inner part, the
    sections before and behind, and the window edge (position only: the slope at the edge follows from fairness)."""
    import numpy as np
    s0, s1, yi = SWEEP; con = []
    for s in np.arange(s0 - 60, s1 + 61, 40.):
        for y in (yi - 40., yi - 20., yi): con.append((s, y, base(s, y), 1e-9))
        con.append((s,) + tuple(h.E(s)) + (0.,))
        if abs(s - (s0 + s1) / 2) < (s1 - s0) / 2 - 1: con.append((s + 20.,) + tuple(h.E(s + 20.)) + (0.,)); continue
        for v in (.2, .4, .6, .8, .92): y = lerp(yi, h.E(s)[0], v); con.append((s, y, base(s, y), 1e-9))
    for s in np.arange(2965., s1, 35.): y = interp(h.SAIL_INNER, s); con.append((s, y, base(s, y), RIM))     # the sail keeps its inner rim
    for y, g0, g1, z1 in LINES:                               # even falling guide lines along the car, one slow change of curvature
        za, zb, L = base(s0, y), base(LINE_END, y) + z1, LINE_END - s0
        for s in np.arange(s0 + 40, LINE_END - 20, 40.):
            u = (s - s0) / L; con.append((s, y, (2*u**3-3*u*u+1)*za + (u**3-2*u*u+u)*L*g0 + (3*u*u-2*u**3)*zb + (u**3-u*u)*L*g1, SOFT))
    P = np.array([c[:2] for c in con], float) / 1000.; n = len(P)
    def k(Q): r2 = ((Q[:, None] - P[None]) ** 2).sum(-1); return .5 * r2 * r2 * np.log(r2 + 1e-14)
    def poly(Q): return np.c_[np.ones(len(Q)), Q, Q[:, 0] ** 2, Q[:, 0] * Q[:, 1], Q[:, 1] ** 2]
    A = np.zeros((n + 6, n + 6)); A[:n, :n] = k(P) - np.diag([c[3] for c in con]); A[:n, n:] = poly(P); A[n:, :n] = A[:n, n:].T
    w = np.linalg.solve(A, np.r_[[c[2] / 1000. for c in con], np.zeros(6)])
    def f(s, y):
        m = smooth((s - s0 + 30) / 60.) * smooth((s1 + 30 - s) / 60.) * smooth((y - yi + 30) / 30.)
        if m <= 0: return base(s, y)
        Q = np.array([[s, y]]) / 1000.
        z = (k(Q) @ w[:-6] + poly(Q) @ w[-6:])[0] * 1000.
        if rim is not None:                                   # the rim of the rear opening stays: its small offset fades out over FADE mm
            i = int(np.argmin(((rim[:, :2] - (s, y)) ** 2).sum(1))); z += rim[i, 2] * (1 - smooth(sqrt(((rim[i, :2] - (s, y)) ** 2).sum()) / FADE))
        return float(lerp(base(s, y), z, m))
    rim = None; line = [(s0_, y_) for s0_, y_ in zip(np.linspace(2935., 2964., 12), np.linspace(400., 508., 12))] + [(s, interp(h.SAIL_INNER, s)) for s in np.arange(2966., s1 + 30, 6.)]
    rim = np.array([(s, y, base(s, y) - f(s, y)) for s, y in line])
    return f

def build():
    import numpy as np
    h = load_step('step00h', 'h0_roof')
    window(h)
    roof, sail, NH = h.roof, h.sail, h.NH
    def old(s, y):                                            # 0H height at (s, y)
        lo, hi = 0., 1.
        for _ in range(36):
            m = (lo + hi) / 2
            if -h.U(s, m)[1] < y: lo = m
            else: hi = m
        return h.U(s, lo)[2]
    s0, s1 = GUIDE_S; H = s1 - s0
    def guide(y, share):
        ends = [(old(s, y), (old(s + 8, y) - old(s - 8, y)) / 16 * H) for s in GUIDE_S]
        (p0, v0), (p1, v1) = ends
        arc = lambda u: (2*u**3 - 3*u*u + 1) * p0 + (u**3 - 2*u*u + u) * v0 + (3*u*u - 2*u**3) * p1 + (u**3 - u*u) * v1
        U = np.linspace(0, 1, 41); Z = np.array([lerp(old(lerp(s0, s1, u), y), arc(u), share) for u in U])
        B = np.array([u ** k for u in U for k in range(DEG + 1)]).reshape(41, -1)
        D = np.array([[k * u ** (k - 1) if k else 0. for k in range(DEG + 1)] for u in (0., 1.)])
        E = np.r_[B[[0, -1]], D]                              # ends and end slopes exact, least squares between
        n, m = DEG + 1, 4
        K = np.block([[B.T @ B + 1e-9 * np.eye(n), E.T], [E, np.zeros((m, m))]])
        c = np.linalg.solve(K, np.r_[B.T @ Z, p0, p1, v0, v1])[:n]
        return lambda s: float(sum(c[k] * ((s - s0) / H) ** k for k in range(n)))
    g = [(y, guide(y, q)) for y, q in GUIDES]
    RS = catmull(ROLL_START, 80)
    ES = np.arange(1900., 3700., 4.); EP = np.array([h.E(s) for s in ES])
    w = np.exp(-.5 * (np.arange(-30, 31) * 4. / EDGE_FAIR) ** 2); w /= w.sum()
    pad = np.vstack([2 * EP[0] - EP[30:0:-1], EP, 2 * EP[-1] - EP[-2:-32:-1]])
    EF = np.c_[np.convolve(pad[:, 0], w, 'valid'), np.convolve(pad[:, 1], w, 'valid')]
    def Ef(s): return float(np.interp(s, ES, EF[:, 0])), float(np.interp(s, ES, EF[:, 1]))
    def d_edge(s):
        """Section direction at the window edge: the header frame's own at the front corner, then the side glass plane."""
        q = smooth((s - 1955.) / FRONT_TURN); d = h.d_out(s)
        return unit((lerp(FRONT_DIR[0], d[0], q), lerp(FRONT_DIR[1], d[1], q)))
    def top(s, y):
        """Crowned top: even curve a + b y^2 + c y^4 through the guides; the 0H surface outside the fitted stations."""
        if s >= s1: return h.base(s, y), (h.base(s, y + .5) - h.base(s, y - .5))
        s_ = max(s, s0)
        z0, z1, z2 = (f(s_) for _, f in g); y1, y2 = g[1][0] ** 2, g[2][0] ** 2
        c = ((z2 - z0) / y2 - (z1 - z0) / y1) / (y2 - y1); b = (z1 - z0) / y1 - c * y1
        z, d = z0 + b * y * y + c * y ** 4, 2 * b * y + 4 * c * y ** 3
        return (z + h.base(s, y) - h.base(s_, y) if s < s0 else z), d
    def section(s, y):
        yR = interp(RS, s) if s < 2950 else interp(h.SAIL_INNER, s)
        if y <= yR: return top(s, y)[0]
        zR, d = top(s, yR); Ey, Ez = Ef(s)
        span = sqrt((Ey - yR) ** 2 + (Ez - zR) ** 2); t0, t1 = unit((1., d)), d_edge(s)
        f = lambda u, a, b, c, e: (2*u**3 - 3*u*u + 1) * a + (u**3 - 2*u*u + u) * b + (3*u*u - 2*u**3) * c + (u**3 - u*u) * e
        Ty, Tz = h.E(s); k = smooth(1 - (Ty - y) / EDGE_ZONE)
        y = y - (Ty - Ey) * k
        lo, hi = 0., 1.
        for _ in range(40):
            m = (lo + hi) / 2
            if f(m, yR, t0[0] * span * ROLL_T[0], Ey, t1[0] * span * ROLL_T[1]) < y: lo = m
            else: hi = m
        return f(lo, zR, t0[1] * span * ROLL_T[0], Ez, t1[1] * span * ROLL_T[1]) + (Tz - Ez) * k
    if SWEEP: section = sweep(h, section)
    KI = h.K_IN; row = list(roof[-1])                         # behind the window the last row is an inner line of the panel: new section there too
    for j in range(1, NH - KI):
        s, y, _ = row[j]; row[j] = (s, y, section(s, abs(y))); row[-1 - j] = (s, -y, row[j][2])
    R = len(roof) - 1; a, b = roof[0], row; new = []
    lift0 = [a[j][2] - section(a[j][0], abs(a[j][1])) for j in range(NH + 1)]      # exact header and rear rows, offsets fade out
    lift1 = [b[j][2] - section(b[j][0], abs(b[j][1])) for j in range(NH + 1)]
    for i, row in enumerate(roof):
        if i in (0, R): new.append(list(a if i == 0 else b)); continue
        e = abs(row[0][1]); out = [row[0]]
        for j in range(1, NH + 1):
            s = row[j][0]; t = (s - a[j][0]) / (b[j][0] - a[j][0])
            y = e * lerp(abs(a[j][1] / a[0][1]), abs(b[j][1] / b[0][1]), smooth(t))
            out.append((s, -y, section(s, y) + lift0[j] * (1 - smooth(t / .2)) + lift1[j] * smooth((t - .85) / .15)))
        new.append(out + [(s, -y, z) for s, y, z in out[-2::-1]])
    ns = [list(q) for q in sail]
    for k in range(KI, NH + 1): ns[0][2 + k - KI] = b[NH - k]
    for q in ns[1:-2]:                                        # front of the sails: same sections, handed over to 0H behind
        for k in range(3, len(q) - 1):
            s, y, z = q[k]; w = smooth((s - BLEND[0]) / (BLEND[1] - BLEND[0]))
            if w < 1: q[k] = (s, y, lerp(section(s, abs(y)), z, w))
    return h, section, new, ns, h.ret, (lift0, lift1)

def geometry():
    h, f, roof, sail, ret, _ = build()
    t = h.PANEL_T
    return dict(grids={'Roof_Panel': (roof, t), 'Roof_Sail_L': (sail, t), 'Roof_Sail_R': (mirror_rows(sail), t), 'Roof_Return': (ret, t),
                'Rear_Side_Glass_L': (h.quarter, h.GLASS_T), 'Rear_Side_Glass_R': (mirror_rows(h.quarter), h.GLASS_T)},
                curves={'Rear_Glass_Seal_L': (h.quarter_seal, True, h.SEAL_R), 'Rear_Glass_Seal_R': ([(x, -y, z) for x, y, z in h.quarter_seal], True, h.SEAL_R)})

def add(sc, P, coll, kit):
    import bpy
    G = P['grids']; B = bpy.data.materials
    o = kit.skin('Roof_Panel', G['Roof_Panel'], B['Satin silver study.001'], 3., coll, '00R', extra=(G['Roof_Sail_L'], G['Roof_Sail_R'], G['Roof_Return']), bevel=False)
    old = sc.objects['Roof_Skin']
    for a, b in zip(o.modifiers, old.modifiers):             # same thickness and corner handling as the panel it replaces
        if a.type == 'SOLIDIFY': a.use_even_offset, a.thickness, a.offset = b.use_even_offset, b.thickness, b.offset
    o.data.materials.append(B['Jamb | shadow black'])
    m = o.modifiers['Inward return']; m.material_offset = 1; m.material_offset_rim = 0
    new = [o]
    for s in 'LR':
        ref = sc.objects[f'Quarter_Glass_{s}']
        g = kit.skin(f'Rear_Side_Glass_{s}', G[f'Rear_Side_Glass_{s}'], ref.data.materials[0], 4., coll, '00R', bevel=False, receivers=False, offset=0); kit.flip_outward(g)
        for c in bpy.data.collections:                        # same light groups as the glass it replaces
            if c.name.startswith('Light link') and ref.name in c.objects:
                c.objects.link(g); i = c.objects.find(ref.name)
                c.collection_objects[c.objects.find(g.name)].light_linking.link_state = c.collection_objects[i].light_linking.link_state
        new += [g, kit.tube(f'Rear_Glass_Seal_{s}', P['curves'][f'Rear_Glass_Seal_{s}'], B['Seal | EPDM rubber'], coll, '00R')]
    return new, ['Roof_Skin'] + [f'{k}_{s}' for s in 'LR' for k in ('Quarter_Glass', 'Quarter_Seal')]

if __name__ == '__main__':
    h, f, roof, sail, ret, lift = build()
    S = list(range(1960, 2930, 40)); print(S)
    for y in (0, 200, 300, 400, 440, 480, 500, 520):
        z = [f(s, y) for s in S]; k = z.index(max(z)); d = [q - p for p, q in zip(z, z[1:])]
        print(y, [round(v, 1) for v in z], 'RISES' if any(v > .02 for v in d[k:]) else 'monotone', 'curv', [round(q - p, 1) for p, q in zip(d, d[1:])])
    print('header / rear offsets', [round(v, 1) for v in lift[0]], [round(v, 1) for v in lift[1]])
    print('max change mm', max(abs(p[2] - q[2]) for r, t in zip(roof, h.roof) for p, q in zip(r, t)))
