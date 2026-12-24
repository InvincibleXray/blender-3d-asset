"""Step 00O grids (mm)."""
import sys
from math import pi, sqrt, sin, cos
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
m0 = load_step('step00m', 'g00m')
def rear(table, y, z, ds=0.):
    """Point of the rear plan curve with the given centre-line stations, moved straight back by ds."""
    p = m0.plan(m0.phi_y(y), z, table)
    return (p[0] + ds, y, z)

# ---------------------------------------------------------------- surround: one strip from the outside edge to the tunnel opening
KC = [0., .40, .64, 1.]
CC = spread(KC, 30, .006)
def corner(P, c):
    for a, b, p, q in zip(KC, KC[1:], P, P[1:]):
        if c <= b + 1e-9:
            t = (c - a) / (b - a); return tuple(lerp(x, y, t) for x, y in zip(p, q))
rim = []
for c in CC:
    o, t = corner(OUTSIDE, c), corner(OPENING, c)
    L = sqrt(dot(sub(o, t), sub(o, t)))
    at_ = lambda d: tuple(lerp(a, b, d / L) for a, b in zip(o, t))       # d mm from the outside edge
    back = lerp(26., 150., smooth((c - .34) / .10))                      # the sides stand clear of the corner vents
    deep = rear(TUNNEL_REAR, *t)[0] - rear(RIM_REAR, *t)[0]
    rim.append([rear(RIM_REAR, *o, -back), rear(RIM_REAR, *o, -back * .5), rear(RIM_REAR, *o, -5.), rear(RIM_REAR, *at_(2.), -1.), rear(RIM_REAR, *at_(6.), 0.),
                rear(RIM_REAR, *at_(L / 2), 0.), rear(RIM_REAR, *at_(L - 5.), 0.), rear(RIM_REAR, *at_(L - 1.5), -1.), rear(RIM_REAR, *t, -5.),
                rear(RIM_REAR, *t, deep * .5), rear(RIM_REAR, *t, deep - 8.)])

# ---------------------------------------------------------------- red line on the opening's edge
c0 = KC[1] * RED_START / OPENING[1][0]
KR = [c0, .40, .64, .985]
red = []
for c in spread(KR, 30, .005):
    o, t = corner(OUTSIDE, c), corner(OPENING, c)
    L = sqrt(dot(sub(o, t), sub(o, t)))
    red.append([rear(RIM_REAR, *[lerp(a, b, d / L) for a, b in zip(t, o)], h) for d, h in
                ((3., 1.1), (3., RED_RISE * .7), (4.2, RED_RISE), (2. + RED_W, RED_RISE), (3.2 + RED_W, RED_RISE * .7), (3.2 + RED_W, 1.1))])

# ---------------------------------------------------------------- tunnel floor
def half_width(z): return interp([(196., 686.), (310., 680.), (440., 559.)], z)
ZT = [440., 437.] + [lerp(440., 198., k / 13) for k in range(1, 13)] + [201., 198.]
YT = [0., .004] + [k / 12 for k in range(1, 12)] + [.996, 1.]
tunnel = []
for z in ZT:
    w = half_width(z)
    r = [rear(TUNNEL_REAR, w * u, z) for u in YT]
    tunnel.append([(p[0], -p[1], p[2]) for p in r[:0:-1]] + r)
lip = [(4124., p[1], p[2] - 3.) for p in tunnel[-1]]                # the floor runs on forward to meet the undertray
tunnel.append(lip)

# ---------------------------------------------------------------- strakes
ZS = [441., 437.] + [lerp(441., 196., k / 12) for k in range(1, 12)] + [200., 196.]
def blade(y):
    rows = []
    for z in (ZS if y else [z for z in ZS if z < SLOT[1] - 8.]):      # the centre blade starts under the lamp slot
        a, b = rear(TUNNEL_REAR, y, z, -2.), rear(RIM_REAR, y, z, -STRAKE_INSET)
        b = (max(b[0], a[0] + 26.), y, z)
        rows.append([tuple(lerp(p, q, t) for p, q in zip(a, b)) for t in (0., .25, .5, .75, .97, 1.)])
    return rows
def cap(y):
    rows = []
    for r in blade(y):
        s, _, z = r[-1]; h = STRAKE_T / 2 + 1.6
        rows.append([(s + d, y + x, z) for x, d in ((-h, -11.), (-h, 2.4), (-h + 1.6, 4.), (h - 1.6, 4.), (h, 2.4), (h, -11.))])
    return rows

# ---------------------------------------------------------------- centre slot
hw, z0, z1 = SLOT
slot = []
for z, d in ((z0, -3.), (z0, 3.), (z0 + 2, 5.), (z1 - 2, 5.), (z1, 3.), (z1, -3.)):
    slot.append([rear(TUNNEL_REAR, hw * u, z, 7. + d + 6. * (1 - abs(u) ** 8)) for u in [k / 8 for k in range(-8, 9)]])

# ---------------------------------------------------------------- corner vents
NL = 6
low = [p for p in m0.bump[0][NL:]]                                      # bumper's lower edge, arch -> grille
top = resample([(p[0], p[1], p[2] - VENT_GAP) for p in low], 41)
US = [0., .012] + [k / 12 for k in range(1, 12)] + [.988, 1.]
US = sorted(set(US) | {.20, .215, .245, .26, .80, .815, .845, .86})
VS = [0., .015, .10, .20, .28, .295, .335, .35, .5, .65, .78, .795, .835, .85, .94, .985, 1.]
def arch_s(z): return m0.k0.AXLE_S + sqrt(m0.R_OUT ** 2 - (z - m0.k0.AXLE_Z) ** 2)
ti = poly_top = lambda u: top[min(int(u * 40), 39)] if u >= 1 else tuple(lerp(a, b, u * 40 - int(u * 40)) for a, b in zip(top[int(u * 40)], top[int(u * 40) + 1]))
def vent_pt(u, v):
    a = ti(u)
    y = lerp(VENT_OUT, VENT_IN[0][1], u)
    s0, s1 = arch_s(VENT_LOW), 4216.
    b = (lerp(s0, s1, u ** .72), y, VENT_LOW)
    p = list(lerp(x, w, v) for x, w in zip(a, b))
    p[1] += (interp(VENT_IN, p[2]) - lerp(ti(1.)[1], VENT_IN[0][1], v)) * smooth((u - .5) / .5)   # inner edge runs beside the surround
    if u < .5:                                                          # the first columns follow the wheel arch
        p[0] += (arch_s(p[2]) - lerp(a[0] if u == 0 else ti(0)[0], s0, v)) * (1 - smooth(u / .5))
    r = min(smooth((u - .21) / .045), smooth((.85 - u) / .045), smooth((v - .285) / .06), smooth((.845 - v) / .06))
    p[0] -= VENT_RECESS * r
    return tuple(p)
vent = []
for v in VS:
    r = [vent_pt(u, v) for u in US]
    a, z = r[0], r[-1]
    vent.append([(a[0], a[1] - 26., a[2]), (a[0], a[1] - 4., a[2])] + r)

# ---------------------------------------------------------------- exhaust pipes
TH = m0.TH
def pipe(t0, t1):
    k, w = PIPE_IN, PIPE_WALL
    return [[m0.hexpt(t, q, d) for q, d in ((-k, PIPE_DEPTH), (-k, PIPE_TIP + 3), (-k - 1., PIPE_TIP + .6), (-k - 2.4, PIPE_TIP), (-k - w + 1.4, PIPE_TIP), (-k - w, PIPE_TIP + 2), (-k - w, PIPE_DEPTH))] for t in TH if t0 <= t <= t1]
pipe_a, pipe_b = pipe(0., 3.), pipe(3., 6.)
def baffle():
    """Dark plug deep in the pipe."""
    rows = []
    for j in range(7):
        b = j / 3 - 1
        half = (1 - .44 * abs(b))
        rows.append([m0.at(-(m0.ey + (m0.ew - PIPE_IN - PIPE_WALL - 3.) * half * a), m0.ez + (m0.eh - PIPE_IN - PIPE_WALL - 3.) * b, m0.BLACK_REAR, PIPE_DEPTH - 5.) for a in [k / 4 - 1 for k in range(9)]])
    return rows

# ---------------------------------------------------------------- undertray
SU = spread([q[0] for q in TRAY], 34, 4.)
tray = []
for s in SU:
    w = interp(TRAY, s)
    row = []
    for k in range(-24, 25):
        u = k / 24
        rib = TRAY_RIB * (1 if k % 6 == 0 and abs(k) < 24 else 0) * smooth((s - TRAY[0][0]) / 80.) * smooth((TRAY[-1][0] - s) / 80.)
        row.append((s, w * u, TRAY_Z - rib + TRAY_RISE[1] * smooth((s - TRAY_RISE[0]) / (TRAY[-1][0] - TRAY_RISE[0]))))
    tray.append(row)

# ---------------------------------------------------------------- bulkhead: closes the view through the panel gaps
sd, sw, zc, zo = SHIELD
shield = [[m0.at(sw * u, lerp(428., lerp(zc, zo, abs(u) ** 2.5), v), m0.BODY_REAR, sd) for u in [k / 12 for k in range(-12, 13)]] for v in [k / 8 for k in range(9)]]

# upstand behind the top of the lamp band: closes the view up into the body under the trailing edge
upstand = []
for k in range(-20, 21):
    y = 704. * k / 20
    r, q, z = m0.lip_under(abs(y)); b = m0.band_top(abs(y))
    e = smooth((abs(y) - 540.) / 170.)                       # the band wraps forward at its ends: stay clear behind it
    top_z = r[2] - 9. - 4. * q - 9. * e
    upstand.append([(b[0] - lerp(11., 13., q) - 17. * e, y, lerp(b[2] - 13., top_z, v)) for v in (0., .25, .5, .75, 1.)])

# side closing plates: one behind the bumper / fascia corner, one along the undertray edge behind the tyre
def closeouts(sg):
    a = []
    for k in range(6):
        z = lerp(452., 552., k / 5); s0 = m0.at(585., z, m0.BODY_REAR, sd)[0] + 9.
        a.append([(lerp(s0, lerp(4352., 4312., k / 5), u), sg * 585., z) for u in (0., .25, .5, .75, 1.)])
    b = []
    for k in range(6):
        row = []
        for s in (3890., 3930., 3970., 4010., 4050., 4090., 4120., 4148.):
            low = TRAY_Z + 7. + TRAY_RISE[1] * smooth((s - TRAY_RISE[0]) / (TRAY[-1][0] - TRAY_RISE[0])) + 13. * smooth((s - 4090.) / 30.)
            row.append((s, sg * 548., lerp(low, 420., k / 5)))
        b.append(row)
    if sg > 0: a, b = [r[::-1] for r in a], [r[::-1] for r in b]   # mirrored facing, so the thickness mirrors too
    return a, b

def build():
    g = {'Tunnel': (tunnel, 3.), 'Slot': (slot, 2.), 'Tray': (tray, 3.), 'Shield': (shield, 2.), 'Upstand': (upstand, 2.), 'Close_A_L': (closeouts(-1)[0], 2.), 'Close_A_R': (closeouts(1)[0], 2.), 'Close_B_L': (closeouts(-1)[1], 2.), 'Close_B_R': (closeouts(1)[1], 2.)}
    for s, f in (('R', lambda r: r), ('L', mirror_rows)):
        g['Rim_' + s], g['Red_' + s], g['Vent_' + s] = (f(rim), 3.), (f(red), .7), (f(vent), 3.)
        for i, y in enumerate(STRAKES):
            if y or s == 'R':
                g[f'Strake{i}_{s}'] = (f(blade(y)), STRAKE_T)
            if y: g[f'Edge{i}_{s}'] = (f(cap(y)), 1.2)
        h = mirror_rows if s == 'R' else (lambda r: r)
        g['Pipe_' + s], g['Pipe_Low_' + s], g['Baffle_' + s] = (h(pipe_a), 1.5), (h(pipe_b), 1.5), (h(baffle()), 2.)
    return write(root, STAGE, g, {})

if __name__ == '__main__':
    R = lambda p: tuple(round(c) for c in p)
    print(build(), 'parts')
    print('rim', R(rim[0][5]), R(rim[-1][5]), 'tunnel', R(tunnel[0][14]), R(tunnel[-1][14]))
    print('vent corners', R(vent[0][2]), R(vent[0][-1]), R(vent[-1][2]), R(vent[-1][-1]))
