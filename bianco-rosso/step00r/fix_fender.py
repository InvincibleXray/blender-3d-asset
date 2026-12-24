"""00R front fender: one fair surface between the approved seams (replaces the two-hump 0B skin).
The edges come from the evaluated 0B panel (reference/fender_edges.npz). The inside is the surface with the least
change of curvature that meets the bonnet, door, bumper and arch at set angles. A small flare is added at the lip."""
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROWS, COLS = 72, 22                 # control rows along the car / columns from seam to arch
BONNET_LIFT = (.04, 800., 1000.)    # extra upward slope at the bonnet seam over the wheel, and where it fades in
BUMPER_FOLLOW = (610., 720.)        # station where the surface starts to continue the bumper side
DOOR_FADE = (760., 560.)            # height below which the surface continues the door face
LIP_LEAN = (.02, .20)               # inward lean of the flank at the lip: rear/front end, top of the arch
FLARE, FLARE_W = 2.6, 15.           # lip flare (mm) and its width
FLARE_IN = (119., 106.)             # degrees round the wheel: none at the bumper seam -> full
FLARE_END = (-18., 25., .25)        # the flare thins out towards the sill: end angle, full angle, share left
W_SEAM, W_DOOR, W_BUMP, W_LIP = 1., .01, .03, .005
AX, AZ, ARCH = 1040., 327.5, 352.5
SEATED = set()

def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def flare(p):
    """Outward (|y|) offset of the lip at a point."""
    r = np.hypot(p[..., 0] - AX, p[..., 2] - AZ) - ARCH
    a = np.degrees(np.arctan2(p[..., 2] - AZ, p[..., 0] - AX))
    t = np.clip(1 - r / FLARE_W, 0, 1)
    return FLARE * t * t * (1.6 - .6 * t) * sm((FLARE_IN[0] - a) / (FLARE_IN[0] - FLARE_IN[1])) * (FLARE_END[2] + (1 - FLARE_END[2]) * sm((a - FLARE_END[0]) / (FLARE_END[1] - FLARE_END[0])))

def surface():
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    D = np.load(HERE / 'reference/fender_edges.npz')
    I, O = D['inner'], D['outer'].copy()
    s = np.r_[0, np.cumsum(.5 * np.linalg.norm(np.diff(I, axis=0), axis=1) + .5 * np.linalg.norm(np.diff(O, axis=0), axis=1))]
    u = np.linspace(0, s[-1], ROWS)
    at = lambda A: np.stack([np.interp(u, s, A[:, k]) for k in range(A.shape[1])], 1)
    I, O, nbo, ndo, nbu = at(I), at(O), at(D['bonnet']), at(D['door']), at(D['bumper'])
    O0 = O.copy(); O[:, 1] += flare(O)                         # left side: y < 0, the flare is added back at the end
    # columns: even, with a few close ones at the lip
    near = np.array([0, 3.5, 7., 10.5, 14., 19.])
    W = np.linalg.norm(O - I, axis=1)
    V = []
    for w in W:
        k = min(1., w / 190.); e = 1 - near * k / w
        g = np.r_[np.linspace(0, e[-1], COLS - 5)[:-1], e[::-1]]; V.append(g + (np.linspace(0, 1, len(g)) - g) * (1 - sm((w - 60.) / 90.)))   # even columns at the narrow front tip
    V = np.array(V); n = V.shape[1]; m = ROWS; N = m * n
    base = I[:, None] * (1 - V[..., None]) + O[:, None] * V[..., None]
    along = np.gradient(base.mean(1), axis=0); cn = np.cross(O - I, along); cn /= np.linalg.norm(cn, axis=1)[:, None]
    cn *= np.sign(cn @ np.array([0, -1., 1.]))[:, None]
    for _ in range(6): cn[1:-1] = (cn[:-2] + 2 * cn[1:-1] + cn[2:]) / 4
    X = base + (4 * V * (1 - V) * (W * .26 * np.clip(cn[:, 2], 0, 1))[:, None])[..., None] * cn[:, None]   # rough start: a round shoulder where the panel turns
    X = X.reshape(-1, 3)
    id_ = np.arange(N).reshape(m, n)
    bd = np.zeros((m, n), bool); bd[0] = bd[-1] = True; bd[:, 0] = bd[:, -1] = True; bd = bd.ravel()
    a, b, c, d = id_[:-1, :-1].ravel(), id_[1:, :-1].ravel(), id_[1:, 1:].ravel(), id_[:-1, 1:].ravel()
    T = np.vstack([np.c_[a, b, c], np.c_[a, c, d], np.c_[a, b, d], np.c_[b, c, d]])      # both diagonals: no direction bias
    # seam normals
    rows = []
    th = np.degrees(np.arctan2(O[:, 2] - AZ, O[:, 0] - AX)); rad = np.hypot(O[:, 0] - AX, O[:, 2] - AZ)
    for i in range(1, m - 1):
        if nbo[i, 3] > .5:
            lift = BONNET_LIFT[0] * sm((I[i, 0] - BONNET_LIFT[1]) / (BONNET_LIFT[2] - BONNET_LIFT[1]))
            rows.append((id_[i, 0], id_[i, 1], nbo[i, :3] + np.array([0, lift, 0]), W_SEAM))
        if ndo[i, 3] > .5 and I[i, 0] > 1440: rows.append((id_[i, 0], id_[i, 1], ndo[i, :3], W_DOOR * max(1e-6, sm((DOOR_FADE[0] - I[i, 2]) / (DOOR_FADE[0] - DOOR_FADE[1])))))
        if rad[i] > ARCH + 4 and O[i, 0] > BUMPER_FOLLOW[0]:
            rows.append((id_[i, -1], id_[i, -2], nbu[i, :3], W_BUMP * sm((O[i, 0] - BUMPER_FOLLOW[0]) / (BUMPER_FOLLOW[1] - BUMPER_FOLLOW[0]))))
        if rad[i] <= ARCH + 4:
            l = LIP_LEAN[0] + (LIP_LEAN[1] - LIP_LEAN[0]) * max(0, np.sin(np.radians(th[i]))) ** 2
            rows.append((id_[i, -1], id_[i, -2], np.array([0, -1., l]), W_LIP * (1 + 40 * sm((10. - th[i]) / 25.))))   # firmer near the sill: keeps clear of the wheel-house liner
    for it in range(14):
        P = X[T]; e = [P[:, 2] - P[:, 1], P[:, 0] - P[:, 2], P[:, 1] - P[:, 0]]
        A2 = np.linalg.norm(np.cross(e[0], e[1]), axis=1) + 1e-9
        K = sp.csr_matrix((N, N)); M = np.zeros(N)
        for k in range(3):
            i1, i2 = T[:, (k + 1) % 3], T[:, (k + 2) % 3]
            w = -(e[(k + 1) % 3] * e[(k + 2) % 3]).sum(1) / A2 * .25
            K = K + sp.coo_matrix((np.r_[w, w], (np.r_[i1, i2], np.r_[i2, i1])), (N, N)).tocsr()
            np.add.at(M, T[:, k], A2 / 12)
        Lp = sp.diags(np.asarray(K.sum(1)).ravel()) - K
        inn = np.where(~bd)[0]
        H = sp.diags(1 / M[inn]) @ Lp[inn]                      # mean-curvature vector at the inner points
        Kii = K[inn][:, inn]; Lii = sp.diags(np.asarray(Kii.sum(1)).ravel()) - Kii
        E = H.T @ Lii @ H
        E3 = sp.block_diag([E] * 3).tolil().tocsr()
        sc = 1e-3
        r_, c_, v_ = [], [], []
        for q, (p0, p1, nn, w) in enumerate(rows):
            nn = nn / np.linalg.norm(nn); h = np.linalg.norm(X[p1] - X[p0]); area = h * 20.
            f = np.sqrt(w * sc * area) / h
            for k in range(3): r_ += [q, q]; c_ += [p1 + k * N, p0 + k * N]; v_ += [f * nn[k], -f * nn[k]]
        C = sp.csr_matrix((v_, (r_, c_)), (len(rows), 3 * N))
        Q = (E3 + C.T @ C).tocsc()
        x = X.T.ravel().copy()
        Y = X.reshape(m, n, 3); nr = np.cross(np.gradient(Y, axis=0), np.gradient(Y, axis=1)).reshape(-1, 3)   # move along the surface normal only: the grid keeps its spacing
        nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-12; nr[bd] = 0
        Z = sp.csr_matrix((nr.T.ravel(), (np.arange(3 * N), np.tile(np.arange(N), 3))), (3 * N, N))[:, inn]
        h = sl.spsolve((Z.T @ Q @ Z).tocsc(), -(Z.T @ (Q @ x))); x = x + Z @ h * min(1., 12. / np.abs(h).max())
        Xn = x.reshape(3, N).T; step = np.abs(Xn - X).max(); X = Xn
        if __name__ == '__main__': print('  step', step.round(3))
    G = X.reshape(m, n, 3)
    ang = [np.degrees(np.arcsin(np.clip((X[p1] - X[p0]) @ (nn / np.linalg.norm(nn)) / np.linalg.norm(X[p1] - X[p0]), -1, 1))) for p0, p1, nn, w in rows]
    G = G.copy(); G[..., 1] -= flare(G); G[:, -1] = O0
    return G, step, rows, ang, I

def geometry():
    G = surface()[0]
    left = [[tuple(float(c) for c in p) for p in r] for r in G]
    return dict(grids={'Front_Fender_L': (left, 3.), 'Front_Fender_R': ([[(x, -y, z) for x, y, z in r] for r in left], 3.)})

def add(sc, P, coll, kit):
    import bpy
    paint, jamb = bpy.data.materials['Satin silver study.001'], bpy.data.materials['Jamb | shadow black']
    new = []
    for s in 'LR':
        o = kit.skin(f'Front_Fender_{s}', P['grids'][f'Front_Fender_{s}'], paint, 3., coll, '00R')
        me = o.data
        if sum(p.center.y * p.normal.y * p.area for p in me.polygons) < 0: me.flip_normals()
        me.materials.append(jamb); th = o.modifiers['Inward return']; th.material_offset = 1; th.material_offset_rim = 0
        o.modifiers['Rolled edges'].width = .00012             # the front tip is only 14 mm wide
        new.append(o)
    return new, ['Fender_L', 'Fender_R']

if __name__ == '__main__':
    G, step, rows, ang, I = surface()
    print('last step mm', step.round(3), 'shape', G.shape, 'max seam angle error', np.abs(ang).max().round(1))
    for i in range(0, ROWS, 6): print(I[i].round(), 'top z', G[i, :, 2].max().round(1), 'at y', G[i, G[i, :, 2].argmax(), 1].round(), 'max |y|', np.abs(G[i, :, 1]).max().round(1), 'lip y', G[i, -1, 1].round(1))
