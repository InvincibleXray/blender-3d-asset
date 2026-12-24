"""Rear_Quarter_L/R: the 00K quarter panel with one shoulder line from the quarter window's rear corner to the tail lamp.

Same outline. The surface is one fair sheet through the panel's fixed edges plus one steady crease (round 3; no local corrections):
  - the crease line bends evenly in plan (one parabola), so its highlight does not wobble;
  - the flank under it keeps nearly one angle (FLANK) all the way, and turns out to the arch lip below;
  - the crease has its full length from the window corner on, and eases into the approved rear edge before the lamp."""
import sys
from pathlib import Path
STEP = Path(__file__).resolve().parent.parent / 'step00k'
DECK = STEP.parent / 'step00l'
DECK_FALL = (350., 640.)               # |y| range in which the ducktail kick gives way to an even fall: no hollow where the buttress ends
SEAM_SOFT = (2980., 3120.)              # the seam as a guide: soft beside the window tip, exact further back (the edge itself stays exact)
EDGE_FREE = 1e-4                       # softness of the window and door top edge as guides (the edge itself stays exact)
SEAM_FREE = (1000., 3300., 3600.)      # seam slope guide: how much looser at the front, and where it is back to normal
PATCH = '''
Y_00K = lambda s, z: TP(s, z) + ridge(s, z) + flow(s, z)
def q5(t): t = min(1., max(0., t)); return t * t * t * (t * (6 * t - 15) + 10)
def guides():
    c = []
    for i in thin(range(0, I_C), 18):
        p, d = PO[i], unit((PA[i][0] - PO[i][0], PA[i][2] - PO[i][2]))
        c.append((p[0], p[2], p[1], FIT[0]))
        q = (p[0] + 16 * d[0], p[2] + 16 * d[1])
        if p[2] < 760: c.append((*q, flank(*q), FIT[1] * interp([(480, 1.), (640, 3.), (700, 25.), (760, 60.)], p[2])))
    c.append((C3[0], C3[2], C3[1], FIT[0]))
    for i in thin(range(I_W, I_T), 45):
        p, o = PO[i], shoulder(PO[i][0])
        c.append((p[0], p[2], p[1], lerp(EDGE_FREE, FIT[0], smooth((p[0] - SEAM_SOFT[0]) / (SEAM_SOFT[1] - SEAM_SOFT[0])))))
        if p[0] > W3[0] + 60: c.append((p[0], p[2] + 16 * o[1], p[1] + 16 * o[0], FIT[1] * lerp(SEAM_FREE[0], 1., smooth((p[0] - SEAM_FREE[1]) / (SEAM_FREE[2] - SEAM_FREE[1])))))
    for i in thin(range(I_T, len(COLS)), 22): c.append((PO[i][0], PO[i][2], PO[i][1], FIT[0]))
    for k in range(27):
        q = arch_pt(lerp(A['start'], A['end'], k / 26)); c.append((q[0], q[2], q[1], FIT[0]))
    for x in (2650., 2700., 2750., 2800., 2845.): c.append((x - tt[1] * DOOR_GAP, d0.belt_top(x) + tt[0] * DOOR_GAP, d0.ytop(x), EDGE_FREE))
    for p in win[::2]:
        if p[0] > 2640: c.append((p[0], p[2], p[1], EDGE_FREE))
    for k in range(15):
        a_ = lerp(52., 150., k / 14) * pi / 180; q = arch_pt(a_ * 180 / pi)
        c.append((q[0] + ARCH_SLOPE[0] * cos(a_), q[2] + ARCH_SLOPE[0] * sin(a_), q[1] - ARCH_SLOPE[1], FIT[1]))
    return c
def ends(a, b, t): return a * (1 - smooth(t / .6)) + b * smooth((t - .4) / .6)    # offset of each end stays near that end
SEAM_L = [(p[0], p[2]) for p in PO[I_W:I_T]]
def top_z(s): return interp(SEAM_L, s)
def q5in(s, r): return q5((s - r[0]) / (r[1] - r[0]))
RL = [(RL[0][0] - 400., RL[0][1] + 58.)] + list(RL)      # the line runs on ahead of the window corner, so the crease does not start abruptly
def crease(s, z):
    """Slope break along RIDGE, the same all along it; only its strength follows the sections (front to wheel), then the 00K crease at the lamp."""
    o = q5in(s, LINE['out']); ll = lerp(LINE['reach'], RIDGE_L, o); k = lerp(lerp(LINE['front'], 1., q5in(s, LINE['grow'])) * LINE['k'], RIDGE_K, o); d = z - interp(RL, s); r = lerp(LINE['r'], RIDGE_R, o)
    return k * ll * exp(-sqrt(d * d + r * r) / ll) + scoop(s, d)
def scoop(s, d):
    """Narrow hollow right under the line, the same section all along: the strip below the crest stands nearly upright, so the crest reads."""
    wd = LINE['scoop_at']; a = interp(LINE['scoop'], s) * q5in(s, LINE['scoop_in']) * (1 - q5in(s, LINE['scoop_out']))
    u = (sqrt(d * d + LINE['r'] ** 2) - d) / 2 / wd
    return -a * u * exp(1 - u) if a > 0 else 0.
(_s0, _y0), (_s1, _y1), _pk = LINE['plan']
_h, _n = _pk - _y0, _s1 - _s0; _a = _n * _n / 4 / _h; _m = (_n + _n * sqrt(1 - (_y1 - _y0) / _h)) / 2 / _a
def line_y(s): x = s - _s0; return _y0 + _m * x - _m * _m / 4 / _h * x * x     # plan view: one parabola through both ends
def sheet():
    rear = {(PO[i][0], PO[i][2]): lerp(PO[i][1], Y_00K(PO[i][0], PO[i][2]), smooth((i - I_T) / 8)) for i in range(I_T, len(PO))}
    c = [(p[0], p[1], rear.get((p[0], p[1]), p[2]), p[3]) for p in guides()]
    c += [(PO[i][0] - 25, PO[i][2], Y_00K(PO[i][0] - 25, PO[i][2]), 2e-3) for i in thin(range(I_T, len(PO)), 40)]
    c += [(s, interp(RL, s), line_y(s), 2e-5) for s in range(3060, 4060, 40)]
    from math import tan, radians
    for d, da, soft in FLANK_AT:
        c += [(s, interp(RL, s) - d, line_y(s) + d * tan(radians(interp(FLANK, s) + da)) + scoop(s, -d), soft) for s in range(3060, 3860, 80)]
    return c
FS = Fair([(p[0], p[1], p[2] - crease(p[0], p[1]), p[3]) for p in sheet()])
def Y(s, z):
    w = q5in(s, LINE['lamp'])                             # exactly the approved surface at the lamp corner
    return (0. if w >= 1 else (1 - w) * (FS(s, z) + crease(s, z))) + (0. if w <= 0 else w * Y_00K(s, z))
'''
WELD = '    PO[i] = (PO[i][0], Y(PO[i][0], PO[i][2]), PO[i][2])\n'    # the weld line keeps the small offsets of both its ends, as the strip beside it does
WELD_NEW = '''    f_ = (i - I_C) / (I_W - I_C); PO[i] = (PO[i][0], Y(PO[i][0], PO[i][2]) + ends(C3[1] - Y(C3[0], C3[2]), W3[1] - Y(W3[0], W3[2]), f_), PO[i][2])
'''
STRIP, STRIP_NEW = 'r[k][2]) + lerp(a, b, t))', 'r[k][2]) + ends(a, b, t))'
REAR = '    PO[i] = (PO[i][0], lerp(PO[i][1], Y(PO[i][0], PO[i][2]), smooth((i - I_T) / 8)), PO[i][2])'     # lamp and bumper follow the old rear edge: it stays
REAR2 = 'TC = [(p[0], Y(p[0], p[2]), p[2]) for p in TC]'
# The shoulder line (mm): plan ends and widest |y|; slope break k (its share at the front, where it grows), radius, reach to each side; where it eases into the 00K crease
LINE = dict(plan=((3020., 772.), (4190., 822.), 914.), k=.97, front=.68, grow=(3000., 3600.), r=9., reach=100., out=(3900., 4170.), lamp=(4120., 4215.),
            scoop=[(3000., 29.), (3150., 27.), (3340., 22.), (3480., 24.), (3650., 28.), (4000., 28.)], scoop_at=37., scoop_in=(2980., 3180.), scoop_out=(3820., 4190.))    # hollow: depth along the car, distance of its deepest point under the line; where it starts and ends
FLANK = [(3000., 24.), (3300., 20.), (3700., 19.), (3850., 22.), (3980., 24.), (4150., 18.)]         # angle of the flank under the line (deg from upright) along the car
FLANK_AT = ((45., 0., 3e-4), (75., 0., 3e-4), (110., 0., 5e-4))          # guides: distance under the line, angle change, softness
DOOR_OPEN = 1.5                        # extra clearance to the door's top edge (it measured 2.0 mm)
SEATED = set()

RING = 'last, lf = ring[-1], poly(TC[I_L:])[0]'
RING_NEW = '''def even_columns(ring, rounds=40):
    """The outline corners need columns 3 mm apart; inside the panel (behind the door, not round the intake tip) such pairs left faint steps in the reflection. Spread them evenly there (they slide in the surface)."""
    n = len(ring); out = [list(r) for r in ring]
    for k in range(1, NT):
        wk = smooth(row_at(0, k) / .22) * (1 - smooth((row_at(0, k) - .86) / .14))
        w = [wk * smooth((i - 24) / 10) * (1 - smooth((i - I_T + 10) / 8)) for i in range(n)]
        c = [(ring[i][k][0], ring[i][k][2], -ring[i][k][1] - Y(ring[i][k][0], ring[i][k][2])) for i in range(n)]
        for _ in range(rounds):
            c = [c[i] if w[i] <= 0 else tuple(lerp(c[i][j], .5 * (c[i - 1][j] + c[i + 1][j]), w[i] * .9) for j in range(3)) for i in range(n)]
        for i in range(n):
            if w[i] > 0: out[i][k] = (c[i][0], -(Y(c[i][0], c[i][1]) + c[i][2]), c[i][1])
    return out
ring = even_columns(ring)
def along_crest(ring, kc=9):
    """Slide the rows so that one runs exactly on the crest, with a close row each side: the line stays clean instead of stepping across the mesh."""
    out = [list(r) for r in ring]
    for i in range(I_C + 2, len(ring)):
        P = [(p[0], p[2], -p[1] - Y(p[0], p[2])) for p in ring[i][:NT + 1]]
        L = [0.]
        for a, b in zip(P, P[1:]): L.append(L[-1] + sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2))
        T = [x / L[-1] for x in L]; tab = [(t, *p) for t, p in zip(T, P)]
        D = [p[1] - interp(RL, p[0]) for p in P]
        k = next((k for k in range(NT) if D[k] > 0 >= D[k + 1]), None)
        if k is None: continue
        tc = lerp(T[k], T[k + 1], D[k] / (D[k] - D[k + 1])); a_ = smooth((interp(tab, tc, 1) - 3020.) / 100.)
        if a_ <= 0: continue
        new = [x * tc / T[kc] if j <= kc else 1 - (1 - x) * (1 - tc) / (1 - T[kc]) for j, x in enumerate(T)]
        for m, mm in ((1, 6.), (2, 17.)):
            new[kc - m] = max(new[kc - m], tc - mm / L[-1]) if tc * L[-1] > 2.5 * mm else new[kc - m]
            new[kc + m] = tc + mm / L[-1]
        for j in range(1, NT):
            if j <= kc - 3: new[j] = new[kc - 2] * T[j] / T[kc - 2]
            elif j >= kc + 3: new[j] = 1 - (1 - new[kc + 2]) * (1 - T[j]) / (1 - T[kc + 2])
        for j in range(1, NT):
            q = [interp(tab, lerp(T[j], new[j], a_), c) for c in (1, 2, 3)]
            out[i][j] = (q[0], -(Y(q[0], q[1]) + q[2]), q[1])
    return out
ring = along_crest(ring)
''' + RING
OFF = 'off = (-tt[1] * DOOR_GAP, tt[0] * DOOR_GAP)'
OFF_NEW = 'off = (-tt[1] * (DOOR_GAP + DOOR_OPEN), tt[0] * (DOOR_GAP + DOOR_OPEN))'
CORN = 'DOOR_LINE[-1] = CORNER\n'
CORN_NEW = 'CORNER = (CORNER[0] + td[0] * DOOR_OPEN, CORNER[1] + td[1] * DOOR_OPEN)\n' + CORN
D_FRONT = "        return (BAND_S, y, h0.U(s0, hi)[2] - 1.)\n"
D_FRONT_NEW = """        if _STEP[0] is None: _STEP[0] = 0.; _STEP[0] = tail_front(Y0 + .5)[2] - zt(BAND_S, Y0)      # the 1 mm jump beside the deck's corner
        return (BAND_S, y, h0.U(s0, hi)[2] - 1. - _STEP[0] * (1 - smooth((y - Y0) / 45.)))
"""
D_M1 = "        m1 = TAIL_KICK * ds\n"
D_M1_NEW = """        ya = abs(y)
        m0 = lerp(m0, -.17 * ds, smooth((ya - Y0) / 60.) * (1 - smooth((ya - 738.) / 60.)))        # runs on from the buttress
        m1 = lerp(TAIL_KICK * ds, b[2] - a[2], smooth((ya - DECK_FALL[0]) / (DECK_FALL[1] - DECK_FALL[0])) * (1 - smooth((ya - 800.) / 40.)))
"""

def run(step, name, changes, extra):
    """Run an older stage's geometry.py with a few declared changes; the file itself is not touched."""
    src = (step / 'geometry.py').read_text(encoding='utf8')
    for a, b in changes:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    saved = sys.modules.pop('config', None); sys.path.insert(0, str(step))
    try:
        g = {'__name__': name, '__file__': str(step / 'geometry.py'), **extra}
        exec(compile(src, f'{step.name}/geometry.py+00R', 'exec'), g)
    finally:
        sys.path.remove(str(step)); sys.modules.pop('config', None)
        if saved is not None: sys.modules['config'] = saved
    return g
def load():
    old = 'def Y(s, z): return TP(s, z) + ridge(s, z) + flow(s, z)\n'
    return run(STEP, 'quarter_00r', [(old, PATCH), (WELD, WELD_NEW), (STRIP, STRIP_NEW), (RING, RING_NEW), (OFF, OFF_NEW), (CORN, CORN_NEW), (REAR, REAR.replace('Y(', 'Y_00K(')), (REAR2, REAR2.replace('Y(', 'Y_00K('))],
               dict(EDGE_FREE=EDGE_FREE, SEAM_FREE=SEAM_FREE, SEAM_SOFT=SEAM_SOFT, LINE=LINE, FLANK=FLANK, FLANK_AT=FLANK_AT, DOOR_OPEN=DOOR_OPEN))
def load_deck():
    return run(DECK, 'deck_00r', [(D_FRONT, D_FRONT_NEW), (D_M1, D_M1_NEW)], dict(_STEP=[None], DECK_FALL=DECK_FALL))

def geometry():
    g = load(); grids = {}
    for n, k in (('Rear_Quarter', 'ring'), ('Rear_Quarter_Shoulder', 'spike'), ('Rear_Quarter_Turn', 'turn'), ('Rear_Quarter_Turn_Low', 'turn_low'), ('Rear_Quarter_Seam', 'seam')):
        grids[n + '_L'] = (g[k], g['PANEL_T']); grids[n + '_R'] = (g['mirror_rows'](g[k]), g['PANEL_T'])
    d = load_deck(); grids['Rear_Deck'] = (d['deck'], d['PANEL_T']); grids['Rear_Deck_Tail'] = (d['band'], d['PANEL_T'])
    return dict(grids=grids)

def add(sc, P, coll, kit):
    import bpy
    new = []
    for s in 'LR':
        G = lambda k: P['grids'][f'Rear_Quarter{k}_{s}']
        o = kit.skin(f'Rear_Quarter_{s}', G(''), bpy.data.materials['Satin silver study.001'], 3., coll, '00R', bevel=False, extra=[G('_Shoulder'), G('_Turn'), G('_Turn_Low')])
        th = o.modifiers['Inward return']; th.use_even_offset = False
        o.data.materials.append(bpy.data.materials['Jamb | shadow black']); th.material_offset = 1; th.material_offset_rim = 0
        new += [o, kit.skin(f'Rear_Quarter_Seam_{s}', P['grids'][f'Rear_Quarter_Seam_{s}'], bpy.data.materials['Satin silver study.001'], 1.2, coll, '00R', bevel=False)]
    o = kit.skin('Rear_Deck', P['grids']['Rear_Deck'], bpy.data.materials['Satin silver study.001'], 3., coll, '00R', bevel=False, extra=[P['grids']['Rear_Deck_Tail']])
    old = sc.objects['Deck'].modifiers['Inward return']
    th = o.modifiers['Inward return']; th.use_even_offset = old.use_even_offset
    o.data.materials.append(bpy.data.materials['Jamb | shadow black']); th.material_offset = 1; th.material_offset_rim = 0
    new.append(o)
    return new, ['Deck', 'Quarter_L', 'Quarter_R', 'Quarter_Seam_L', 'Quarter_Seam_R']
