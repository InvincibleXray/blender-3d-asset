"""Step 00J grids (mm): black wedge, red accent, body-colour sill rail, intake duct.

Outlines live in the side view (s, z); depth comes from flank(s, z): the approved 0I door section, extended rearward
with the swell toward the rear wheel, so every new part sits on the same body side as the doors.
"""
import sys
from math import sin, pi
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
d0 = load_step('step00i', 'g00i')

def flank(s, z):
    return d0.Y(s, z) + FLARE * smooth((s - FLARE_AT[0]) / (FLARE_AT[1] - FLARE_AT[0]))

def sill_flank(s, z):
    """Flank for the sill parts: same body side, but the door's scoop set-in grows evenly, so the sill line stays straight."""
    k = d0.CREASE_DEPTH * (1 - d0.CREASE_EASE)
    return flank(s, z) + d0.crease_inset(s, z) - k * smooth((s - d0.CREASE_START[0]) / (2700 - d0.CREASE_START[0]))

def edge_samples(pts, counts, tight=4.0):
    """Polyline sampled per segment; extra points hug each corner so Subsurf keeps it crisp."""
    out = [pts[0]]
    for j, (a, b) in enumerate(zip(pts, pts[1:])):
        L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5
        ts = [k / counts[j] for k in range(1, counts[j])]
        if j > 0: ts = [tight / L] + ts
        if j < len(pts) - 2: ts = ts + [1 - tight / L]
        out += [(lerp(a[0], b[0], t), lerp(a[1], b[1], t)) for t in ts] + [b]
    return out
def ruled(lo, hi, n, depth):
    """Rows between two matching side-view chains; depth(s, z, t) -> |y|."""
    rows = []
    for a, b in zip(lo, hi):
        row = []
        for k in range(n + 1):
            t = k / n
            s, z = lerp(a[0], b[0], t), lerp(a[1], b[1], t)
            row.append((s, -depth(s, z, t), z))
        rows.append(row)
    return rows

# ---------------------------------------------------------------- red accent
COUNTS = [56, 12, 9]
acc_in, acc_out = edge_samples(ACC_IN, COUNTS), edge_samples(ACC_OUT, COUNTS)
def inward(pts, d):
    """Polyline moved d mm to its left (into the opening), mitred."""
    N = [unit((-(q[1] - p[1]), q[0] - p[0])) for p, q in zip(pts, pts[1:])]
    out = [add(pts[0], mul(N[0], d * .4))]
    for i in range(1, len(pts) - 1):
        n = add(N[i - 1], N[i]); c = 1 + dot(N[i - 1], N[i])
        out.append(add(pts[i], mul(n, d / max(c, .35))))
    return out + [add(pts[-1], mul(N[-1], d * .35))]
acc_fold = edge_samples(inward(ACC_IN, ACCENT_FOLD[0]), COUNTS)
accent = ruled(acc_out, acc_in, 3, lambda s, z, t: sill_flank(s, z) + ACCENT_PROUD)
for i, (row, e, f) in enumerate(zip(accent, acc_in, acc_fold)):       # crisp fold into the opening
    grow = min(1., .8 + i / 40, .5 + (len(accent) - 1 - i) / 12)
    for t in (.12, .55, 1.):
        s_, z_ = lerp(e[0], f[0], t), lerp(e[1], f[1], t)
        row.append((s_, -(sill_flank(s_, z_) + ACCENT_PROUD - ACCENT_FOLD[1] * grow * t), z_))

# ---------------------------------------------------------------- black wedge under the door
def wedge_top(s):
    if s <= 2700:
        return d0.zl(s) - SHUT
    return interp([(2700.0, d0.zl(2700) - SHUT), (A_FB[0], A_FB[1] - 3), (A_KNEE[0], A_KNEE[1] - 3)], s)
def acc_low(s):
    return interp(ACC_OUT[:2], s)
W_S = [1482 + (WEDGE_END - 1482) * k / 56 for k in range(57)]
W_S = sorted(set(W_S + [2700.0, A_FB[0]]))
def wedge_inset(s, z):
    """Deep behind the accent's fold, then a straight facet up to the door's lower edge."""
    z0 = interp(ACC_IN[:2], max(s, 1500.)) + ACCENT_FOLD[0] + 3
    return lerp(*WEDGE_INSET, max(0., min(1., (z - z0) / max(wedge_top(s) - z0, 1.))))
wedge = ruled([(s, acc_low(max(s, 1500.)) - 1) for s in W_S], [(s, wedge_top(s)) for s in W_S], 8,
              lambda s, z, t: lerp(sill_flank(s, z), flank(s, z), t) - wedge_inset(s, z))

# ---------------------------------------------------------------- sill rail
def rail_top(s):
    return acc_low(max(s, 1500.)) - RAIL_GAP
R_S = [1482 + (RAIL_END - 1482) * k / 56 for k in range(57)]
def rail_tuck(t):
    return RAIL_TUCK * (max(0., .5 - t) / .5) ** 2
rail = ruled([(s, interp(RAIL_BOTTOM, s)) for s in R_S], [(s, rail_top(s)) for s in R_S], 6,
             lambda s, z, t: sill_flank(s, z) - rail_tuck(t))
_end = rail[56]                                              # closed end flange for the 0K rear quarter to butt against
for f in (.5, 1.):
    rail.append([(p[0] + .5 * f, lerp(p[1], _end[0][1] + 18, f), p[2]) for p in _end])

# ---------------------------------------------------------------- intake duct
NU, NV, KNEE_I = 28, 14, 9
def piece(pts, idx):
    def f(i):
        for (a, b), (i0, i1) in zip(zip(pts, pts[1:]), zip(idx, idx[1:])):
            if i <= i1:
                t = (i - i0) / (i1 - i0)
                return tuple(lerp(p, q, t) for p, q in zip(a, b))
    return f
lowf = piece([A_FB, A_KNEE, A_TIP], [0, KNEE_I, NU])
topf = piece([A_FT, A_TR, tuple(lerp(p, q, .22) for p, q in zip(A_TIP, A_TR))], [0, KNEE_I, NU])
duct = []
for i in range(NU + 1):
    a, b, row = lowf(i), topf(i), []
    for k in range(NV + 1):
        t = k / NV
        s, z = lerp(a[0], b[0], t), lerp(a[1], b[1], t)
        wall = min(1., (sin(pi * i / NU) * 1.25) ** .5) * min(1., (sin(pi * t) * 1.25) ** .5)
        depth = INTAKE_DEPTH * wall * lerp(1., .45, i / NU)          # shallower toward the tip
        row.append((s, -(flank(s, z) - INTAKE_RIM - depth), z))
    duct.append(row)

def build():
    grids = {}
    for name, rows, t in (('Sill_Wedge', wedge, 2.5), ('Sill_Accent', accent, ACCENT_T), ('Sill_Rail', rail, PANEL_T),
                          ('Intake_Duct', duct, 2.5)):
        grids[name + '_L'] = (rows, t)
        grids[name + '_R'] = (mirror_rows(rows), t)
    return write(root, STAGE, grids, {})

if __name__ == '__main__':
    print(build(), 'parts')
    print('flank', [(s, z, round(flank(s, z))) for s, z in ((1500, 180), (2400, 180), (2810, 200), (3098, 305), (3286, 180))])
