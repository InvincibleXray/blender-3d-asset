"""00R corner: door skin whose shoulder runs forward to the A-pillar foot in one piece, flat black corner panel, mirror shell without the pinch at its tip, louvre end seats, darker window posts."""
from math import sin, pi
REPLACED = [f'{k}_{s}' for s in 'LR' for k in ('Corner_Cap', 'Mirror_Head', 'Door_Glass', 'Door', 'Mirror_Arm', 'Mirror_Arm_Upper', 'Mirror_Arm_Joint')]
SEATED = {(f'Mirror_Shell_{s}', f'{k}_{s}') for s in 'LR' for k in ('Mirror_Stalk_Upper', 'Mirror_Bezel')} | {(f'Door_Panel_{s}', f'{k}_{s}') for s in 'LR' for k in ('Mirror_Stalk', 'Mirror_Gasket')} | {
    (f'Mirror_Stalk_{s}', f'{k}_{s}') for s in 'LR' for k in ('Mirror_Gasket', 'Mirror_Stalk_Joint')} | {(f'Mirror_Stalk_Upper_{s}', f'Mirror_Stalk_Joint_{s}') for s in 'LR'}
FOOT = dict(tip=1240., rear=1346.5, meet=(1274., 796.5, 800.), door=(1346.5, 836.6, 794.6), slope=(.36, -.06), gap=3.6)   # meet: where its top edge reaches the pillar
NOSE = dict(s0=1500., depth=176., power=2.3)                  # plan outline of the mirror nose: a rounded outer end
VL, VG = 6, 14

def geometry():
    from common.geo import load_step, lerp, smooth, interp, mirror_rows, mirror_loft, loft_data, sub, mul, unit, add, cross
    p = load_step('step00p', 'g00p_r')
    h = p.h0; flat = h.Sg
    def Sg(s, w, out=0.):                                    # the 0H glass bows 9 mm even where it is only 70 mm tall: ease the bow in from the front corner
        k = lerp(.12, 1., smooth((s - 1340.) / 185.)); q = flat(s, w, out); a = flat(s, w, out + h.GLASS_BOW * sin(pi * w) * (k - 1))
        return a if k < 1 else q
    h.Sg = Sg
    G, L = {}, {}
    d = h.DOOR_GLASS
    glass = h.panel(((d['front'], 0.), (d['front'], 1.), *h.door_edge), 44, 10)
    fe = lambda s: (interp(p.FE, s, 1), interp(p.FE, s, 2))
    pil = lambda s: (interp(p.PIL, s, 1), interp(p.PIL, s, 2))
    f = FOOT; (s0, ya, za), (s1, yb, zb) = f['meet'], f['door']
    def top(s):                                              # upper edge of the painted foot: door shoulder line -> pillar edge
        if s <= s0:
            t = (s - f['tip']) / (s0 - f['tip']); y, z = fe(f['tip'])
            return (lerp(y - 2.4, ya, t), lerp(z + f['gap'] + 1.2, za, t))
        t = (s - s0) / (s1 - s0); D = s1 - s0
        h = (2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2)
        y = h[0]*ya + h[1]*D*.42 + h[2]*yb + h[3]*D*f['slope'][0]
        z = h[0]*za + h[1]*D*(-.02) + h[2]*zb + h[3]*D*f['slope'][1]
        return (y, z)
    def low(s): y, z = fe(s); return (y - 1.2, z + f['gap'])
    d_ = load_step('step00i', 'g00i_r'); T0, T1 = d_.tongue[0], d_.tongue[1]; sT = T0[0][0]
    ch = lambda a, b, v: (lerp(a[0], b[0], v), lerp(a[1], b[1], v))
    cols = [(p_[2] - T0[0][2]) / (T0[-1][2] - T0[0][2]) for p_ in T0]
    ext = []
    for k in range(14):                                      # front extension of the door skin; its last row is the old front edge
        s = lerp(f['tip'], sT, k / 14); a, b = low(s), top(s); A, Bt = low(sT), top(sT); w = smooth((s - sT + 62.) / 62.)
        row = []
        for q, e, v in zip(T0, T1, cols):
            y, z = ch(a, b, v); y += 1.5 * sin(pi * min(1., v * .8 + .1)) * smooth(k / 9)
            g = [(q[c] - e[c]) / (q[0] - e[0]) * (s - sT) + q[c] for c in (1, 2)]           # straight on from the door's own surface
            row.append((s, lerp(-y, g[0], w), lerp(z, g[1], w)))
        ext.append(row)
    G['Door_Panel'] = (d_.door, d_.PANEL_T); G['Door_Panel_Tongue'] = (ext + [list(x) for x in d_.tongue], d_.PANEL_T)
    # slimmer mirror stalk: tapers toward the head, same foot on the door
    p.ARM_CHORD, p.ARM_THICK = (84., 134.), (22., 34.); sp = p.ARM_SPLIT; ar = p.arm_ring
    L['Mirror_Stalk_Upper'] = loft_data([ar(0.), ar(sp - .02), ar(sp - .012)], (True, True))
    L['Mirror_Stalk_Joint'] = loft_data([ar(sp - .03, -2.5), ar(sp + .03, -2.5)], (True, True))
    L['Mirror_Stalk'] = loft_data([ar(sp + .012), ar(sp + .02)] + [p.toward(p.foot, sp + .02, u) for u in (.3, .6, .85, .97, 1.)], (True, True))
    # black panel: behind the painted foot below, flat from its upper edge to the pillar above, then over the glass as a black border
    gs = lambda s, w: p.h0.Sg(s, w, 4.9)
    s2 = p.CAP[2]
    def section(s):
        a, t = low(s), top(s)
        a = (a[0] - 7., a[1] - 1.); t = (t[0] - 6.6, t[1] - 2.)
        e = smooth((s - 1292.) / 40.)
        b = (pil(s)[0] - 1., pil(s)[1] - 4.); g = gs(p.s1c, p.W1); g0 = gs(p.s1c, p.wl)
        b = tuple(lerp(x, y, smooth((s - 1312.) / 22.)) for x, y in zip(b, (-g[1], g[2])))
        t = tuple(lerp(x, y, e) for x, y in zip(t, (-g0[1], g0[2])))
        t = (min(t[0], top(s)[0] - 5.6), t[1])               # always behind the painted foot
        a = tuple(lerp(x, y, .96 * smooth((s - 1306.) / 24.)) for x, y in zip(a, t))      # clear of the glass's lower front corner
        row = [(s, -lerp(a[0], t[0], k / VL), lerp(a[1], t[1], k / VL)) for k in range(VL)]
        for k in range(VG + 1):
            v = k / VG; q = gs(p.s1c, lerp(p.wl, p.W1, v))
            bx, bz = -q[1] - lerp(-g0[1], -g[1], v), q[2] - lerp(g0[2], g[2], v)          # the glass's own bow, growing toward the glass
            m = max(0., min(1., (b[1] - t[1]) / (g[2] - g0[2])))
            row.append((s, -(lerp(t[0], b[0], v) + bx * m), lerp(t[1], b[1], v) + bz * m))
        return row
    cap = [section(lerp(1258., p.s1c, k / 12)) for k in range(13)]
    G['Corner_Panel'] = (cap, 1.)
    rear = [[gs(s, lerp(p.w_low(s), p.W1, k / VG)) for k in range(VG + 1)] for s in [lerp(p.s1c, s2, i / 6) for i in range(7)]]
    rear[0] = cap[-1][VL:]
    L_extra = {'Corner_Panel': rear}
    # mirror shell: same opening, nose line with a rounded outer end
    def nose(k):
        k = k if k <= p.H else p.N - k
        ym = (p.R2[k][0] + p.R2[(p.N - k) % p.N][0]) / 2; v = p.vf(ym); n = NOSE['power']
        turn = 46. * max(0., 1 - v / .22) ** 2
        return (NOSE['s0'] + NOSE['depth'] * (1 - (1 - min(v, .9995) ** n) ** (1 / n)) + turn, lerp(*p.NOSE_Y, v), lerp(*p.NOSE_Z, v))
    old = p.nose; p.nose = nose
    shell = [p.head_ring(t) for t in p.TT]; p.nose = old
    L['Mirror_Shell'] = loft_data([p.back(p.rear_ring(p.GLASS_LIP + .8), 15.), p.back(p.lip, 13.), p.back(p.lip, 1.), p.back(p.rear_ring(3.2), -.2)] + shell, (True, False))
    g = {}
    G['Side_Glass'] = (glass, h.GLASS_T if hasattr(h, 'GLASS_T') else 4.)
    for n, (r, t) in G.items(): g[n + '_L'], g[n + '_R'] = (r, t), (mirror_rows(r), t)
    for n, r in L_extra.items(): g[n + '_Glass_L'], g[n + '_Glass_R'] = (r, 1.), (mirror_rows(r), 1.)
    l = {}
    for n, v in L.items(): l[n + '_L'], l[n + '_R'] = v, mirror_loft(v)
    return dict(grids=g, lofts=l)

def add(sc, P, coll, kit):
    import bpy
    B = bpy.data.materials; G, F = P['grids'], P['extra']['lofts']
    body, satin = sc.objects['Door_L'].data.materials[0], B['Trim | satin black']
    new = []
    for s, side in (('L', -1), ('R', 1)):
        was = sc.objects[f'Door_{s}']; w0 = was.modifiers['Inward return']
        o = kit.skin(f'Door_Panel_{s}', G[f'Door_Panel_{s}'], body, w0.thickness * 1000, coll, '00R', extra=[G[f'Door_Panel_Tongue_{s}']]); new.append(o)
        th = o.modifiers['Inward return']; th.use_even_offset = w0.use_even_offset
        o.data.materials.append(was.data.materials[1]); th.material_offset, th.material_offset_rim = w0.material_offset, w0.material_offset_rim
        c = kit.skin(f'Corner_Panel_{s}', G[f'Corner_Panel_{s}'], satin, 1., coll, '00R', bevel=False, receivers=False, extra=[G[f'Corner_Panel_Glass_{s}']]); new.append(c)
        c.modifiers['Inward return'].use_even_offset = False
        for x in (o, c): kit.flip_outward(x)
        old = sc.objects[f'Door_Glass_{s}']
        g = kit.skin(f'Side_Glass_{s}', G[f'Side_Glass_{s}'], old.data.materials[0], 4., coll, '00R', bevel=False, receivers=False, offset=0); kit.flip_outward(g); new.append(g)
        for c_ in bpy.data.collections:                      # same light groups as the glass it replaces
            if c_.name.startswith('Light link') and old.name in c_.objects:
                c_.objects.link(g); i = c_.objects.find(old.name)
                c_.collection_objects[c_.objects.find(g.name)].light_linking.link_state = c_.collection_objects[i].light_linking.link_state
        for k in ('Mirror_Stalk', 'Mirror_Stalk_Upper', 'Mirror_Stalk_Joint'):
            new.append(kit.loft(f'{k}_{s}', F[f'{k}_{s}'], B['Jamb | shadow black'] if 'Joint' in k else body, coll, '00R', 0, 50))
        new.append(kit.loft(f'Mirror_Shell_{s}', F[f'Mirror_Shell_{s}'], body, coll, '00R', 2))
    # window posts and black trim read grey because the body key lights reach them: take them out of that light group (shape untouched)
    r = bpy.data.collections['Body key receivers']
    black = kit.material('Trim | window post black', (.0025, .0025, .003), .55, spec=.06)[0]
    for n in [f'{k}_{s}' for s in 'LR' for k in ('B_Pillar_Trim', 'Quarterlight_Bar')]: sc.objects[n].data.materials[0] = black
    for n in [f'{k}_{s}' for s in 'LR' for k in ('B_Pillar_Trim', 'Quarterlight_Bar')]:
        if n in r.objects: r.objects.unlink(sc.objects[n])
    return new, list(REPLACED)
