"""Step 00Q grids and lofts (mm)."""
import sys
from math import pi, sqrt, sin, cos, radians
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.append(str(root.parent))
from common.geo import *
from config import *
g0, h0 = load_step('step00g', 'g00g'), load_step('step00h', 'g00h')
F = g0.F
L, G, C = {}, {}, {}
def both(name, spec):
    L[name + '_L'], L[name + '_R'] = spec, mirror_loft(spec)
def frame(d, hint=(0., 0., 1.)):
    d = unit(d)
    if abs(dot(d, unit(hint))) > .98: hint = (1., 0., 0.)
    x = unit(cross(hint, d)); return x, cross(d, x)
def circle(c, r, d, n=20, r2=None, hint=(0., 0., 1.)):
    x, y = frame(d, hint)
    return [add(c, add(mul(x, r * cos(2 * pi * k / n)), mul(y, (r2 or r) * sin(2 * pi * k / n)))) for k in range(n)]
def rod(path, r, n=12, hint=(0., 0., 1.)):
    out = []
    for i, p in enumerate(path):
        d = sub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)])
        out.append(circle(p, r[i] if isinstance(r, (list, tuple)) else r, d, n, hint=hint))
    return loft_data(out)
def drum(c, axis, prof, n=32):
    """Turned part: prof = [(distance along axis, radius)]."""
    a = unit(axis); return loft_data([circle(add(c, mul(a, h)), r, a, n) for h, r in prof])
def slab(c, x, y, w, h, t, r=4., soft=1.5):
    """Flat rounded plate: centre of the front face, unit axes x, y, half sizes w, h, thickness t (behind)."""
    z = unit(cross(x, y))
    ring = lambda k, d: [add(c, add(add(mul(x, a), mul(y, b)), mul(z, d))) for a, b in rounded([(-w + k, -h + k), (w - k, -h + k), (w - k, h - k), (-w + k, h - k)], r, 5, 1)]
    return loft_data([ring(0., -t), ring(0., -soft), ring(soft, 0.)])

# ---------------------------------------------------------------- tub: floor, door cards, bulkhead with shelf
def card_y(s, z):
    """|y| of the inner door panel."""
    a = smooth((s - 1560.) / 130.) * smooth((2440. - s) / 150.)
    rest = 78. * a * smooth((z - 500.) / 62.) * smooth((652. - z) / 40.)
    pocket = 24. * a * smooth((z - 285.) / 30.) * smooth((455. - z) / 40.)
    top = interp([(205., 800.), (480., 806.), (700., 812.), (765., 826.), (860., 826.)], z)
    b = abs(h0.belt(min(s, 2990.))[1])
    return min(top, b - 24.) - rest + pocket * .5
ZC = [205., 240., 285., 300., 330., 400., 455., 480., 500., 520., 545., 562., 585., 612., 625., 640., 655., 690., 725., 750.]
card = []
for s in [lerp(1430., 2700., k / 44) for k in range(45)]:
    top = h0.belt(s)[2] - 13.
    row = [(s, -card_y(s, z), z) for z in ZC if z < top - 8.]
    row = [(s, -card_y(s, lerp(205., top, k / 30)), lerp(205., top, k / 30)) for k in range(31)]
    card.append(row)
G['Door_Card_L'], G['Door_Card_R'] = (card, 2.5), (mirror_rows(card), 2.5)
G['Cabin_Floor'] = ([[(s, 792. * k / 16, FLOOR_Z - 3.) for k in range(-16, 17)] for s in [lerp(1430., 2660., i / 20) for i in range(21)]], 3.)
G['Firewall'] = ([[(lerp(1430., 1426., v), 780. * k / 14, lerp(215., 690., v)) for k in range(-14, 15)] for v in (0., .25, .5, .75, 1.)], 2.5)
def shelf_top(s, y):
    y = abs(y); return min(h0.base(s, y) - 17., lerp(1072., 826., min(1., max(0., (y - 480.) / 312.))))
back = []
for s, z, w in ((2640, 212, 785), (2655, 420, 785), (2672, 640, 792), (2690, 770, 800), (2700, 792, 800), (2722, 800, 806), (2790, 803, 812), (2850, 806, 812), (2868, 812, 812)):
    back.append([(s, w * k / 18, z) for k in range(-18, 19)])
for v in (.25, .5, .75, 1.):
    back.append([(2868. + 30. * v, 812. * k / 18 * (1 - .012 * v), lerp(812., max(shelf_top(2898., 812. * k / 18), 816. + 6. * v), v)) for k in range(-18, 19)])
G['Cabin_Bulkhead'] = (back, 2.5)

# ---------------------------------------------------------------- dashboard
def dash_top_z(s, y): return min(F(s, y) - 24., DASH_TOP - 26. * (abs(y) / 760.) ** 2.2)
PROF = [(1478., 0.), (1512., -5.), (1536., -18.), (1548., -42.), (1546., -78.), (1530., -118.), (1506., -156.), (1476., -184.), (1430., -205.)]
dash = []
YD = [750. * k / 34 for k in range(-34, 35)]
for y in YD:
    u = abs(y) / 750.
    s0 = g0.s_base(y) + 26.
    back_s = 34. * u ** 2 + 26. * smooth((170. - abs(y)) / 70.) * 0.
    edge = 1478. + back_s
    col = [(lerp(s0, edge, t), y) for t in [k / 12 for k in range(12)]]
    row = [(s, y, dash_top_z(s, y)) for s, _ in col]
    zt = dash_top_z(edge, y)
    row += [(s + back_s, y, zt + d) for s, d in PROF]
    dash.append(row)
G['Dash'] = (dash, 3.)
# red trim blade and hexagonal vents on the dash face
def face(y, d, out=0.):
    """Point on the dash face, d mm below the top edge, pushed out toward the seats."""
    u = abs(y) / 750.
    s = interp([(-b, a) for a, b in PROF], d) + 34. * u * u
    return (s + out, y, dash_top_z(1478. + 34. * u * u, y) - d)
for q, sg in (('L', -1), ('R', 1)):
    ys = [sg * y for y in [lerp(188., 718., k / 24) for k in range(25)]]
    L[f'Dash_Blade_{q}'] = loft_data([[face(y, d, o) for d, o in ((96., 2.), (97., 7.), (101., 9.), (108., 8.), (110., 4.), (108., 2.))] for y in ys])
def vent(y, d, w, h):
    c = face(y, d, 3.)
    n = unit((1., 0., -.1)); x = (0., 1., 0.); up = cross(n, x)
    hexa = [(-1., 0.), (-.62, 1.), (.62, 1.), (1., 0.), (.62, -1.), (-.62, -1.)]
    ring = lambda k, o: [add(c, add(add(mul(x, a), mul(up, b)), mul(n, o))) for a, b in rounded([(p * (w - k), q_ * (h - k)) for p, q_ in hexa], 3., 3, 1)]
    return (loft_data([ring(0., -12.), ring(0., 5.), ring(1.2, 6.), ring(4., 6.), ring(5., 4.5), ring(5., -12.)], (False, False)) | {'loop': True},
            loft_data([ring(4.6, -14.), ring(4.6, -3.)]),
            [loft_data([[add(c, add(add(mul(x, a), mul(up, b + e)), mul(n, o))) for a, o in ((-w * k_ + 6., -1.), (w * k_ - 6., -1.))[::1] for _ in (0,)] +
                        [add(c, add(add(mul(x, a), mul(up, b + e)), mul(n, 2.5))) for a in (w * k_ - 6., -w * k_ + 6.)] for e in (-1.1, 1.1)]) for b, k_ in ((-h * .4, .8), (0., .94), (h * .4, .8))])
for nme, y in (('A_L', -655.), ('A_R', 655.), ('B_L', -78.), ('B_R', 78.)):
    r_, p_, sl = vent(y, 62. if 'A' in nme else 60., 58. if 'A' in nme else 52., 25.)
    L['Vent_Ring_' + nme], L['Vent_Throat_' + nme] = r_, p_
    for i, b in enumerate(sl): L[f'Vent_Slat{i}_{nme}'] = b
# defroster strip on the dash top
L['Defroster'] = loft_data([[(s + a, y, dash_top_z(s + a, y) + b) for a, b in ((-15., -2.), (15., -2.), (14., 2.2), (-14., 2.2))] for y, s in [(220. * k / 16, 1120. + 14. * (k / 16) ** 2) for k in range(-16, 17)]])
for k in range(-13, 14):
    y = 15.5 * k; s = 1120. + 14. * (k / 14.2) ** 2
    L[f'Defroster_Rib_{k + 13:02d}'] = loft_data([[(s + a, y + e, dash_top_z(s + a, y) + b) for a, b in ((-11., 2.4), (11., 2.4), (10., 4.), (-10., 4.))] for e in (-2.2, 2.2)])
# instrument hood and display in front of the driver
wy = WHEEL['centre'][1]
hood = []
for s, w, h in ((1405., 128., 4.), (1425., 150., 18.), (1470., 160., 44.), (1530., 162., 58.), (1578., 158., 61.), (1584., 155., 58.)):
    z0 = dash_top_z(min(s, 1478.), wy) - 22.
    hood.append([(s + (6. if z > 20 else 0.), wy + y, z0 + z) for y, z in rounded([(-w, 0.), (-w * .74, h + 22.), (w * .74, h + 22.), (w, 0.)], [10., 34., 34., 10.], 5, 3)])
L['Cluster_Hood'] = loft_data(hood)
L['Cluster_Screen'] = slab((1588., wy, 797.), (0., -1., 0.), unit((-.28, 0., 1.)), 112., 33., 6., 9.)

# ---------------------------------------------------------------- centre console with screen and start switch
con = []
CS = [lerp(CONSOLE[0][0], CONSOLE[-1][0], k / 26) for k in range(27)]
CT, CW = catmull([(a, c) for a, b, c in CONSOLE], 90), catmull([(a, b) for a, b, c in CONSOLE], 90)
for s in CS:
    z, w = interp(CT, s), interp(CW, s)
    con.append([(s, y, q) for y, q in rounded([(-w, FLOOR_Z + 2.), (-w, z - 26.), (-w + 22., z), (w - 22., z), (w, z - 26.), (w, FLOOR_Z + 2.)], [3., 12., 12., 12., 12., 3.], 4, 2)])
L['Console'] = loft_data(con)
def on_console(s, up=0.):
    n = unit((-(interp(CT, s + 8.) - interp(CT, s - 8.)) / 16., 0., 1.)); t = (n[2], 0., -n[0])
    return add((s, 0., interp(CT, s)), mul(n, up)), t, n
c, t, n = on_console(1655., 9.)
L['Centre_Screen'] = slab(c, t, (0., 1., 0.), 78., 108., 12., 8.)
c, t, n = on_console(1812., 3.)
L['Switch_Panel'] = slab(c, t, (0., 1., 0.), 44., 88., 7., 8.)
L['Start_Cover'] = loft_data([[add(c, add(add(mul(t, a), (0., b, 0.)), mul(n, h))) for a, b in rounded([(-17. * k, -15. * k), (17. * k, -15. * k), (21. * k, 0.), (17. * k, 15. * k), (-17. * k, 15. * k), (-21. * k, 0.)], 3., 3, 0)] for k, h in ((1., -2.), (1., 6.), (.86, 10.), (.5, 11.))])
for i in range(3):
    for sg in (-1, 1):
        q = add(c, add(mul(t, 0.), (0., sg * (34. + 17. * i), 0.)))
        L[f'Switch_{i}_{"L" if sg < 0 else "R"}'] = loft_data([[add(q, add(add(mul(t, a), (0., b, 0.)), mul(n, h))) for a, b in rounded([(-16., -5.), (16., -5.), (16., 5.), (-16., 5.)], 2., 3, 0)] for h in (-2., 6.)])
c, t, n = on_console(2330., 6.)
L['Armrest'] = loft_data([[(s, y, interp(CT, s) + h) for y, h in rounded([(-84. * k, -6.), (-84. * k, 30. * k), (84. * k, 30. * k), (84. * k, -6.)], 12., 4, 2)] for s, k in ((2160., .55), (2170., .85), (2200., 1.), (2330., 1.), (2460., 1.), (2490., .85), (2500., .55))])

# ---------------------------------------------------------------- steering wheel (modelled in its own plane)
wc, wr, gr, rk = WHEEL['centre'], WHEEL['r'], WHEEL['grip'], radians(WHEEL['rake'])
wn = (cos(rk), 0., sin(rk))                                  # axis toward the driver
wu = (-sin(rk), 0., cos(rk)); wx = (0., 1., 0.)
def wpt(a, b, d=0.): return add(wc, add(add(mul(wx, a), mul(wu, b)), mul(wn, d)))
def rim(a):
    x, y = wr * cos(a), wr * sin(a)
    f = -wr * .80                                            # flat bottom
    return x, (y if y > f else f - .10 * (f - y))
rp = resample([rim(2 * pi * k / 160) + (0.,) for k in range(161)], 73)[:-1]
sec = []
for k, p in enumerate(rp):
    a, b = rp[k - 1], rp[(k + 1) % len(rp)]
    d = unit((b[0] - a[0], b[1] - a[1], 0.)); o = (d[1], -d[0])
    fat = 1 + .16 * smooth((abs(p[0]) - wr * .80) / (wr * .16))
    sec.append([wpt(p[0] + o[0] * gr * fat * cos(q), p[1] + o[1] * gr * fat * cos(q), gr * 1.08 * sin(q)) for q in [2 * pi * j / 14 for j in range(14)]])
L['Wheel_Rim'] = loft_data(sec, (False, False)) | {'loop': True}
hub = [(-62., 34.), (-40., 46.), (40., 46.), (62., 34.), (52., -34.), (26., -58.), (-26., -58.), (-52., -34.)]
L['Wheel_Hub'] = loft_data([[wpt(a * k, b * k, d) for a, b in rounded(hub, 10., 4, 1)] for k, d in ((.8, -46.), (1., -34.), (1., -14.), (.93, -7.), (.6, -4.))])
def spoke(p, q, w0, w1):
    out = []
    for k in range(7):
        u = k / 6; c_ = (lerp(p[0], q[0], u), lerp(p[1], q[1], u)); d = unit((q[0] - p[0], q[1] - p[1], 0.)); o = (-d[1], d[0])
        w, z = lerp(w0, w1, u), lerp(-20., -3., smooth(u))
        out.append([wpt(c_[0] + o[0] * a, c_[1] + o[1] * a, z + b) for a, b in rounded([(-w, -6.), (w, -6.), (w * .8, 6.), (-w * .8, 6.)], 3., 3, 0)])
    return loft_data(out)
L['Wheel_Spoke_L'], L['Wheel_Spoke_R'] = spoke((-50., 14.), (-wr + 4., 10.), 25., 15.), spoke((50., 14.), (wr - 4., 10.), 25., 15.)
L['Wheel_Spoke_B'] = spoke((0., -44.), (0., -wr * .80 + 2.), 23., 15.)
L['Wheel_Mark'] = loft_data([[wpt(a, wr + b, d) for a, b in ((-9., 0.), (9., 0.))] + [wpt(a, wr + b, d) for a, b in ((9., gr + .8), (-9., gr + .8))] for d in (-5., 5.)])
L['Wheel_Column'] = loft_data([[add(p, add((0., a, 0.), mul(wu, b))) for a, b in rounded([(-w, -h), (w, -h), (w, h), (-w, h)], 14., 4, 1)] for p, w, h in ((wpt(0., -4., -44.), 34., 30.), (wpt(0., -6., -90.), 52., 40.), (wpt(0., -12., -190.), 58., 46.), (wpt(0., -16., -250.), 58., 46.))])
for q, sg in (('L', -1), ('R', 1)):
    L[f'Paddle_{q}'] = loft_data([[wpt(sg * a, b, d) for a, b in rounded([(60., -26.), (128., -8.), (132., 62.), (104., 74.), (74., 40.)], 8., 4, 1)] for d in (-41., -37.)])

# ---------------------------------------------------------------- seats
SP = [resample(catmull([tuple(map(float, r)) for r in SEAT], 120), 46)][0]
def seat_ring(i, yc):
    s, z, w, b, t = SP[i]
    a, c_ = SP[max(i - 1, 0)], SP[min(i + 1, len(SP) - 1)]
    d = unit((c_[0] - a[0], c_[1] - a[1], 0.)); n = (d[1], -d[0]) if d[0] * 0 + 1 else 0
    n = (-d[1], d[0])                                        # toward the occupant (up / forward)
    front, VF = [], [k / 10 for k in range(-10, 11)]
    for v in VF:
        q = abs(v)
        lift = b * smooth((q - .50) / .34) * (1 - .55 * smooth((q - .86) / .14)) - 5. * (1 - q * q)
        front.append((v * w, lift))
    rear = [(w * k, -t * f) for k, f in ((1.0, .30), (.97, .72), (.84, .97), (.42, 1.03), (0., 1.05), (-.42, 1.03), (-.84, .97), (-.97, .72), (-1.0, .30))]
    return [(s + n[0] * h, yc + x, z + n[1] * h) for x, h in front + rear]
def end_ring(r, k):
    m = mul(tuple(sum(p[j] for p in r) for j in range(3)), 1 / len(r)); return [tuple(lerp(a, b, k) for a, b in zip(p, m)) for p in r]
def seat(yc):
    R = [seat_ring(i, yc) for i in range(len(SP))]
    push = lambda r, a, b, k: [add(p, mul(unit(sub(a[10], b[10])), k)) for p in r]
    return [push(end_ring(R[0], .14), R[0], R[1], 8.)] + R + [push(end_ring(R[-1], .16), R[-1], R[-2], 8.)]
def on_seat(i, v, up, yc):
    """Point on the seat's front surface: i = profile index (float), v across -1..1, `up` mm above it."""
    i0 = min(int(i), len(SP) - 2); f = i - i0
    def at(j):
        r = seat_ring(j, yc); k = (v + 1) * 10; k0 = min(int(k), 19)
        return tuple(lerp(a, b, k - k0) for a, b in zip(r[k0], r[k0 + 1])), r
    p = tuple(lerp(a, b, f) for a, b in zip(at(i0)[0], at(i0 + 1)[0]))
    a, c_ = SP[max(i0 - 1, 0)], SP[min(i0 + 2, len(SP) - 1)]
    d = unit((c_[0] - a[0], c_[1] - a[1], 0.))
    return add(p, (-d[1] * up, 0., d[0] * up))
nS = len(SP) - 1
def pad(i0, i1, w0, w1, yc, n=12, up=5.):
    """Raised insert panel on the seat surface between two profile positions."""
    rings = []
    for k in range(n + 1):
        u = k / n; i = lerp(i0, i1, u); w = lerp(w0, w1, u); e = min(1., .25 + 7 * min(u, 1 - u))
        rings.append([on_seat(i, v * w, h * (e if h > 0 else 1.), yc) for v, h in [(-1., -4.), (-.5, -4.), (0., -4.), (.5, -4.), (1., -4.), (1., up * .5), (.94, up), (.5, up), (0., up), (-.5, up), (-.94, up), (-1., up * .5)]])
    return loft_data(rings)
def idx(z_or_s, key): return min(range(len(SP)), key=lambda j: abs(SP[j][key] - z_or_s) + (0 if (key == 1) == (j > 20) else 1e4))
bk = lambda z: idx(z, 1); cu = lambda s: idx(s, 0)
for q, yc in (('L', -SEAT_Y), ('R', SEAT_Y)):
    L['Seat_' + q] = loft_data(seat(yc))
    L['Seat_Cushion_' + q] = pad(cu(1990.), cu(2290.), .48, .50, yc)
    L['Seat_Back_' + q] = pad(bk(470.), bk(770.), .50, .47, yc)
    L['Seat_Tab_' + q] = pad(bk(800.), bk(842.), .34, .24, yc, 5, 6.)
    for sg, e in ((-1, 'a'), (1, 'b')):
        C[f'Seat_Piping_{e}_{q}'] = ([on_seat(lerp(cu(1960.), bk(860.), k / 60), sg * (-1 if q == 'R' else 1) * lerp(.56, .58, k / 60), 1.6, yc) for k in range(61)], False, 1.9)

# ---------------------------------------------------------------- door card details and cabin mirror
for q, sg in (('L', -1), ('R', 1)):
    f = lambda s, z, o: (s, sg * (card_y(s, z) - o), z)
    L['Door_Blade_' + q] = loft_data([[f(s, z0 + a, o) for a, o in ((-5., -1.), (-5., 4.), (0., 6.), (5., 4.), (5., -1.))] for s, z0 in [(lerp(1440., 2420., k / 30), lerp(672., 706., k / 30)) for k in range(31)]])
    L['Door_Strap_' + q] = loft_data([[f(s, 640. + 34. * sin(pi * u) * 0. + a, o + 16. * sin(pi * u)) for a, o in ((-11., 1.), (11., 1.), (11., 5.), (-11., 5.))] for u, s in [(k / 12, lerp(2230., 2370., k / 12)) for k in range(13)]])
    L['Speaker_' + q] = drum((1575., sg * (card_y(1575., 345.) + 3.), 345.), (0., -sg, 0.), [(0., 74.), (6., 74.), (9., 70.), (9., 62.), (5., 58.), (5., 20.), (8., 8.)], 36)
mc = (1752., 0., F(1752., 0.) - 64.)
mx, mu = (0., 1., 0.), unit((-.16, 0., 1.))
L['Cabin_Mirror'] = loft_data([[add(mc, add(add(mul(mx, a * k), mul(mu, b * k)), (d, 0., 0.))) for a, b in rounded([(-112., 12.), (-98., 31.), (98., 31.), (112., 12.), (100., -28.), (-100., -28.)], 12., 4, 2)] for k, d in ((.45, -34.), (.8, -26.), (1., -8.), (1., 4.), (.96, 6.))])
L['Cabin_Mirror_Glass'] = loft_data([[add(mc, add(add(mul(mx, a * k), mul(mu, b * k)), (d, 0., 0.))) for a, b in rounded([(-112., 12.), (-98., 31.), (98., 31.), (112., 12.), (100., -28.), (-100., -28.)], 12., 4, 2)] for k, d in ((.90, 5.), (.90, 7.), (.88, 7.5))])
ft = (1716., 0., F(1716., 0.) - 7.5)
L['Cabin_Mirror_Stalk'] = rod([ft, (1718., 0., ft[2] - 20.), (1724., 0., mc[2] + 22.), (1730., 0., mc[2] + 4.)], [17., 9., 8., 9.], 16, (1., 0., 0.))

# ---------------------------------------------------------------- engine bay
l0 = load_step('step00l', 'g00l')
D_ = [(3000., 1000.), (3300., 952.), (3600., 905.), (3900., 858.), (4050., 837.)]       # underside of the engine glass (measured)
def lid(s): return interp(D_, s)
bay = []
for s in [lerp(2936., 4098., k / 24) for k in range(25)]:
    w = 566.
    zt = min(lid(max(s, 3000.)) - 30., 822.)
    zt = min(zt, 818.)
    bay.append([(s, y, z) for y, z in [(-w, zt), (-w, lerp(zt, 540., .33)), (-w, lerp(zt, 540., .66)), (-w + 4., 545.), (-w + 30., 520.)] + [((w - 60.) * k / 8, 516.) for k in range(-8, 9)] + [(w - 30., 520.), (w - 4., 545.), (w, lerp(zt, 540., .66)), (w, lerp(zt, 540., .33)), (w, zt)]])
G['Engine_Bay'] = (bay, 2.5)
G['Engine_Firewall'] = ([[(2944. - 8. * v, 556. * k / 12, lerp(525., 1000. if abs(k) < 11 else 960., v)) for k in range(-12, 13)] for v in (0., .25, .5, .75, 1.)], 2.5)
e0, e1 = ENGINE_S
ple = []
for k in range(25):
    u = k / 24; s = lerp(e0, e1, u); zt = lid(s) - 78. - 8. * u
    k_ = .55 + .45 * smooth(u / .07) * smooth((1 - u) / .07)
    rib = 4. if k % 4 == 2 else 0.
    ple.append([(s, y * k_, z) for y, z in rounded([(-165., zt - 92.), (-150., zt - 24.), (-104., zt + rib), (-30., zt + rib), (0., zt - 12.), (30., zt + rib), (104., zt + rib), (150., zt - 24.), (165., zt - 92.)], 12., 3, 1)])
L['Plenum'] = loft_data(ple)
block = [(-250., 530.), (-330., 640.), (-250., 716.), (250., 716.), (330., 640.), (250., 530.)]
L['Engine_Block'] = loft_data([[(s, y * k, z) for y, z in rounded(block, 18., 4, 2)] for s, k in ((e0 - 6., .9), (e0 + 10., 1.), (e1 - 10., 1.), (e1 + 6., .9))])
def head(sg):
    out = []
    for k in range(29):
        u = k / 28; s = lerp(e0 + 24., e1 - 14., u)
        lift = 4. if k % 3 == 1 else 0.
        e = .84 + .16 * smooth(min(u, 1 - u) / .05)
        c_, a = (sg * 300., 740.), radians(34.)
        x, zv = (cos(a) * sg, -sin(a)), (sin(a) * sg, cos(a))
        out.append([(s, c_[0] + x[0] * p * e + zv[0] * q * e, c_[1] + x[1] * p * e + zv[1] * q * e) for p, q in rounded([(-88., -34.), (-88., 22.), (-70., 36. + lift), (70., 36. + lift), (88., 22.), (88., -34.)], 9., 3, 1)])
    return loft_data(out)
for q, sg in (('L', -1), ('R', 1)):
    L['Cam_Cover_' + q] = head(sg)
    for i in range(5):
        s = lerp(e0 + 85., e1 - 85., i / 4); zt = lid(s) - 78.
        L[f'Runner_{i}_{q}'] = rod(catmull([(s, sg * 132., zt - 52.), (s, sg * 186., zt - 40.), (s + 1., sg * 234., zt - 58.), (s + 1., sg * 270., 756.)], 13), 15., 16, (1., 0., 0.))
        L[f'Coil_{i}_{q}'] = drum((s + 60. if i < 4 else s - 60., sg * 326., 766.), (0., sg * sin(radians(34.)), cos(radians(34.))), [(0., 17.), (12., 17.), (15., 14.), (15., 8.), (22., 7.)], 18)
    L['Throttle_' + q] = drum((e1 + 2., sg * 84., lid(e1) - 138.), (1., 0., -.12), [(0., 46.), (26., 46.), (28., 54.), (40., 54.), (42., 46.), (96., 50.), (100., 58.), (124., 58.), (126., 52.)], 32)
    L['Airbox_' + q] = loft_data([[(s, sg * (150. + y), z) for y, z in rounded([(-118. * k, 640.), (-118. * k, 640. + 110. * k), (-84. * k, 640. + 142. * k), (84. * k, 640. + 142. * k), (118. * k, 640. + 110. * k), (118. * k, 640.)], 14., 4, 1)] for s, k in ((3830., .8), (3842., 1.), (3960., 1.), (4060., .80), (4072., .64))])
    A, B_ = (3040., sg * 474., lid(3040.) - 34.), (3820., sg * 478., lid(3820.) - 34.)
    M = (3420., sg * 40., lid(3420.) - 36.)
    for nme, P_ in (('Front', A), ('Rear', B_)):
        d = unit(sub(M, P_)); x, y = frame(d)
        L[f'Brace_{nme}_{q}'] = loft_data([[add(add(P_, mul(sub(M, P_), u)), add(mul(x, a), mul(y, b))) for a, b in rounded([(-15., -6.), (15., -6.), (12., 6.), (-12., 6.)], 4., 3, 0)] for u in (0., .02, .5, .98, 1.)])
        L[f'Brace_Foot_{nme}_{q}'] = drum(add(P_, (0., 0., -14.)), (-.157, 0., 1.), [(-44., 22.), (2., 22.), (4., 26.), (9., 26.), (9., 13.), (17., 12.), (18., 8.)], 24)
L['Brace_Hub'] = drum((3420., 0., lid(3420.) - 46.), (.157, 0., 1.), [(0., 60.), (16., 60.), (20., 54.), (20., 24.), (23., 22.), (23., 6.)], 36)
L['Oil_Cap'] = drum((e0 + 60., 212., 800.), (0., .2, 1.), [(-50., 24.), (0., 24.), (2., 31.), (14., 31.), (16., 28.)], 24)

def build():
    for k in L: L[k].setdefault('loop', False)
    return write(root, STAGE, G, C, {'lofts': L}) + len(L)
if __name__ == '__main__':
    print(build(), 'parts')
    print('seat idx', cu(1990.), cu(2290.), bk(470.), bk(770.), 'glass s base', round(g0.s_base(0)), 'dash', [tuple(round(c) for c in p) for p in dash[34][::4]])
