"""Step 00N grids (mm). All parts follow the lamp band surface of 00M."""
import sys
from math import sqrt, pi, sin, cos
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
m0 = load_step('step00m', 'g00m')
SF = m0.k0.Fair([(p[1], p[2], p[0], 1e-7) for r in m0.half for p in r[::2]])   # band station over (|y|, z)
def on(y, z, rise):
    """Point on the band at (|y|, z), raised outward."""
    e = 3.
    gy, gz = (SF(y + e, z) - SF(y - e, z)) / (2 * e), (SF(y, z + e) - SF(y, z - e)) / (2 * e)
    n = unit((1., -gy, -gz))
    return (SF(y, z) + rise * n[0], y + rise * n[1], z + rise * n[2])

# ---------------------------------------------------------------- light guides: faceted bars, mitred at the forks
def bar(a, b, taper=1., start=0.):
    d = unit(sub(b, a)); q = (-d[1], d[0])
    L = sqrt(dot(sub(b, a), sub(b, a)))
    rows = []
    for t in [0., 3 / L] + [k / 6 for k in range(1, 6)] + [1 - 3 / L, 1.]:
        w = GUIDE_W / 2 * lerp(1., taper, t)
        c = add(a, mul(d, start + t * (L - start)))
        rows.append([on(c[0] + q[0] * x * w, c[1] + q[1] * x * w, GUIDE_RISE + h) for x, h in
                     ((-1., 0.), (-1., GUIDE_H * .55), (-.55, GUIDE_H), (0., GUIDE_H * 1.06), (.55, GUIDE_H), (1., GUIDE_H * .55), (1., 0.))])
    return rows
guides = {'Bar': bar(add(BAR[0], (4., -.2)), add(BAR[1], (-4., .2)))}
for i, (a, b) in enumerate(FORKS):
    guides[f'Fork{i + 1}'] = bar(a, b, END_TAPER, -3.)   # runs through the node: one unbroken light signature

def ledge(a, b, rise, ext):
    """Flat reflector band under a guide; each piece sits a hair higher so the joints never share a plane."""
    d = unit(sub(b, a)); q = (-d[1], d[0]); L = sqrt(dot(sub(b, a), sub(b, a)))
    rows = []
    for t in [0., 2 / L] + [k / 6 for k in range(1, 6)] + [1 - 2 / L, 1.]:
        c = add(a, mul(d, t * (L + ext)))
        rows.append([on(c[0] + q[0] * x * LEDGE_W / 2, c[1] + q[1] * x * LEDGE_W / 2, rise + h) for x, h in ((-1., 0.), (-1., LEDGE_H * .6), (-.94, LEDGE_H), (0., LEDGE_H), (.94, LEDGE_H), (1., LEDGE_H * .6), (1., 0.))])
    return rows
guides['Ledge0'] = ledge(*BAR, .30, 0.)
for i, (a, b) in enumerate(FORKS):
    guides[f'Ledge{i + 1}'] = ledge(a, b, .42 + .12 * i, 9.)

# ---------------------------------------------------------------- lens: Coons-free fan grid over the housing outline
H = HOUSING
def edge(p, q, n): return [tuple(lerp(a, b, k / n) for a, b in zip(p, q)) for k in range(n + 1)]
lowr = edge(H[0], H[5], 14) + edge(H[5], H[4], 10)[1:]
uppr = edge(H[1], H[2], 14) + edge(H[2], H[3], 10)[1:]
lens = []
for a, b in zip(lowr, uppr):
    lens.append([on(lerp(a[0], b[0], v), lerp(a[1], b[1], v), LENS_RISE - 3. * (abs(2 * v - 1) ** 6)) for v in [0., .03, .15, .3, .45, .6, .75, .88, .97, 1.]])

# ---------------------------------------------------------------- honeycomb under the light bar
def below(y, z):
    """Inside the housing, under the bar and clear of the lower forks."""
    lo = interp(sorted([(H[0][0], H[0][1]), (H[5][0], H[5][1]), (H[4][0], H[4][1])]), y)
    hi = interp(sorted([(437., 748.), (530., 793.), (735., 781.), (792., 720.)]), y) - 17.
    return 440. < y < 790. and lo + 5 < z < hi
def cells():
    r, out = MESH_PITCH / sqrt(3), []
    for j in range(16):
        z = 670. + j * r * 1.5
        for i in range(0, 60):
            y = MESH_PITCH * (i + (j % 2) * .5)
            o = [(y + r * cos(a * pi / 180), z + r * sin(a * pi / 180)) for a in range(30, 390, 60)]
            if all(below(*p) for p in o):
                q = [(y + .80 * r * cos(a * pi / 180), z + .80 * r * sin(a * pi / 180)) for a in range(30, 390, 60)]
                out.append([[on(a, b, .9 + MESH_T) for a, b in s] for s in (o, q)])
    return out
CELLS = cells()
def build():
    g = {}
    for s, f in (('R', lambda r: r), ('L', mirror_rows)):
        for k, r in guides.items():
            g[f'Guide_{k}_{s}'] = (f(r), 1.2)
        g[f'Lens_{s}'] = (f(lens), LENS_T)
    flat = lambda q, sg: [blender((p[0], sg * p[1], p[2])) for p in q]
    return write(root, STAGE, g, {}, {'cells_R': [[flat(q, 1) for q in c] for c in CELLS], 'cells_L': [[flat(q, -1) for q in c] for c in CELLS]})
if __name__ == '__main__':
    print(build(), 'parts', len(CELLS), 'cells')
    err = max(abs(SF(p[1], p[2]) - p[0]) for r in m0.half for p in r)
    print('band fit error', round(err, 2), 'bar', [round(c) for c in guides['Bar'][0][3]])
