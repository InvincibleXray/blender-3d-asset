"""Write assets/wheels.sculta: closed rear wheel, disc and caliper solids (mm). Generalised from 00E.

Each part is built once in the local wheel frame (Z = axle, +Z outward) and placed per side.
Angular features use ang(): the right wheel takes 180 - angle so L and R are exact mirrors
without negative scale.
"""
from math import cos, sin, asin, radians, degrees, atan2, hypot, pi
import json
from config import *

def f(v):
    return f'{v:.4f}'.rstrip('0').rstrip('.')

def pts(seq):
    return '[' + ', '.join(f'({f(a)}, {f(b)})' for a, b in seq) + ']'

def lerp_table(r):
    t = SPOKE_TABLE
    if r <= t[0][0]:
        return t[0][1:]
    for a, b in zip(t, t[1:]):
        if r <= b[0]:
            k = (r - a[0]) / (b[0] - a[0])
            return tuple(x + k * (y - x) for x, y in zip(a[1:], b[1:]))
    return t[-1][1:]

def spoke(a0, a1):
    """Tapered faceted spoke from hub angle a0 to rim angle a1 (degrees, local frame)."""
    A = (SPOKE_ROOT_R * cos(radians(a0)), SPOKE_ROOT_R * sin(radians(a0)))
    B = (SPOKE_TIP_R * cos(radians(a1)), SPOKE_TIP_R * sin(radians(a1)))
    L = hypot(B[0] - A[0], B[1] - A[1])
    heading = degrees(atan2(B[1] - A[1], B[0] - A[0]))
    secs = []
    for t in (0, .1, .25, .42, .6, .78, .92, 1):
        r = hypot(A[0] + t * (B[0] - A[0]), A[1] + t * (B[1] - A[1]))
        zf, zb, w = lerp_table(r)
        c = SPOKE_CHAMFER
        wb = w * SPOKE_BACK
        zm = zb + .38 * (zf - zb)
        secs.append((t * L, [(-wb / 2, zb), (wb / 2, zb), (w / 2, zm), (w / 2, zf - c), (w / 2 - 1.2 * c, zf),
                             (-w / 2 + 1.2 * c, zf), (-w / 2, zf - c), (-w / 2, zm)]))
    body = ', '.join(f'({f(z)}, {pts(p)})' for z, p in secs)
    return (f'loft([{body}]) | rot(90,0,0) | rot(0,0,90) | rot(0,0,{f(heading)}) '
            f'| move({f(A[0])},{f(A[1])},0)')

def kidney(r0, r1, half, n=16, cap=10):
    """Annular sector with fully rounded ends (caliper plan shape), CCW."""
    h = radians(half)
    out = [(r1 * cos(-h + 2 * h * i / n), r1 * sin(-h + 2 * h * i / n)) for i in range(n + 1)]
    rm, rad = (r0 + r1) / 2, (r1 - r0) / 2
    def end(a, sign):
        u = (cos(a), sin(a)); v = (-sin(a), cos(a))
        c = (rm * u[0], rm * u[1])
        res = []
        for i in range(1, cap):
            t = pi * i / cap
            k = sign
            res.append((c[0] + rad * (k * u[0] * cos(t) + v[0] * sin(t) * k),
                        c[1] + rad * (k * u[1] * cos(t) + v[1] * sin(t) * k)))
        return res
    inner = [(r0 * cos(h - 2 * h * i / n), r0 * sin(h - 2 * h * i / n)) for i in range(n + 1)]
    return out + end(h, 1) + inner + end(-h, -1)

def rounded_sector(r0, r1, half, fr, n=20, k=6):
    """Annular sector with flat radial ends and filleted corners, CCW."""
    h = radians(half)
    co, ci = asin(fr / (r1 - fr)), asin(fr / (r0 + fr))
    def P(r, a):
        return (r * cos(a), r * sin(a))
    def arc(c, rad, a0, a1, m):
        return [(c[0] + rad * cos(a0 + (a1 - a0) * i / m), c[1] + rad * sin(a0 + (a1 - a0) * i / m)) for i in range(m + 1)]
    out = [P(r1, -(h - co) + 2 * (h - co) * i / n) for i in range(n + 1)]
    c1, c2 = P(r1 - fr, h - co), P(r0 + fr, h - ci)
    end = arc(c1, fr, h - co, h + pi / 2, k)[1:] + arc(c2, fr, h + pi / 2, h - ci + pi, k)
    inner = [P(r0, (h - ci) - 2 * (h - ci) * i / n) for i in range(n + 1)][1:]
    c3, c4 = P(r0 + fr, -(h - ci)), P(r1 - fr, -(h - co))
    start = arc(c3, fr, -(h - ci) + pi, -h + 3 * pi / 2, k)[1:] + arc(c4, fr, -h - pi / 2, -(h - co), k)[:-1]
    return out + end + inner + start

def sector(r0, r1, half, n=24):
    h = radians(half)
    a = [(r1 * cos(-h + 2 * h * i / n), r1 * sin(-h + 2 * h * i / n)) for i in range(n + 1)]
    b = [(r0 * cos(h - 2 * h * i / n), r0 * sin(h - 2 * h * i / n)) for i in range(n + 1)]
    return a + b

def polar(r, deg, z):
    return f'({f(r * cos(radians(deg)))}, {f(r * sin(radians(deg)))}, {f(z)})'

def build():
    lines = ['units("mm")',
             f'# {STAGE} {AXLE.lower()} running gear. Local frame: Z = axle, +Z = outward face.']
    parts = {}
    for side, sign in (('L', -1), ('R', 1)):
        ang = (lambda a: a) if side == 'L' else (lambda a: 180 - a)
        place = (f'rot(90,0,0) | move({f(AXLE_X)},{f(-TRACK_HALF)},{f(CENTRE_Z)})' if side == 'L' else
                 f'rot(0,0,180) | rot(-90,0,0) | move({f(AXLE_X)},{f(TRACK_HALF)},{f(CENTRE_Z)})')
        k = '_' + AXLE + side
        groups = [90 + 360 / SPOKE_PAIRS * i for i in range(SPOKE_PAIRS)]
        spokes = []
        for g in groups:
            for s in (-1, 1):
                spokes.append(spoke(ang(g + s * SPOKE_ROOT_SPLIT), ang(g + s * SPOKE_TIP_SPLIT)))
        lugs = [polar(PCD / 2, ang(g + 180 / SPOKE_PAIRS), 0) for g in groups]
        lug_xy = [l[1:-1].split(', ')[:2] for l in lugs]
        recess = ', '.join(f'({x}, {y}, {f(LUG_FLOOR_Z + 20)})' for x, y in lug_xy)
        through = ', '.join(f'({x}, {y}, {f(MOUNT_Z)})' for x, y in lug_xy)
        v = ang(VALVE_ANGLE)
        lines += [
            f'# ---------------- {side} ----------------',
            f'_barrel{side} = revolve({pts(BARREL)}, segs={SEGS})',
            f'_hub{side} = revolve({pts(HUB)}, segs={SEGS})',
            f'_spokes{side} = union([' + ', '.join(spokes) + '])',
            f'_valve{side} = union([cyl(4.2, 20, segs=16, axis=x, at=(232,0,{f(VALVE_Z)})), cyl(5.2, 7, segs=16, axis=x, at=(222.5,0,{f(VALVE_Z)}))]) | rot(0,0,{f(v)})',
            f'Wheel{k} = union([_barrel{side}, _hub{side}, _spokes{side}, _valve{side}])',
            f'  | cut(cyl({LUG_RECESS_R}, 40, segs=32), at=[{recess}])',
            f'  | cut(cyl(7.5, 80, segs=24), at=[{through}])',
            f'  | {place} | mat("wheel_graphite", color=(0.05,0.055,0.06), metallic=0.7, roughness=0.3)',
            # Lug bolts: hex head seated 0.2 mm into the pocket floor, shank in a 1 mm clear hole.
            f'Lugs{k} = union([' + ', '.join(
                f'cyl(10.5, 12.2, segs=6, at=({x},{y},{f(LUG_FLOOR_Z - .2 + 6.1)})), cyl(6.5, 22, segs=20, at=({x},{y},{f(LUG_FLOOR_Z - 11)}))'
                for x, y in lug_xy) + f']) | {place} | mat("lug_chrome", color=(0.3,0.32,0.35), metallic=1, roughness=0.2)',
            f'Cap{k} = revolve([(0, 59), (30, 59), (31.2, 61), (31.2, 70), (28.5, 74), (0, 75.5)], segs=64) | move(0,0,{f(CAP_LIFT)})',
            f'  | cut(pipe(22.5, 21, 3, segs=64), at=(0,0,{f(75 + CAP_LIFT)}))',
            f'  | {place} | mat("cap_black", color=(0.02,0.02,0.022), metallic=0.2, roughness=0.15)',
            f'Badge{k} = revolve([(0, 74.6), (17.5, 74.6), (18, 75.4), (17.4, 76.2), (0, 76.6)], segs=64) | move(0,0,{f(CAP_LIFT)})',
            f'  | {place} | mat("badge", color=(0.6,0.5,0.3), metallic=1, roughness=0.3)',
        ]
        # Rotor: two friction plates, radial vanes, hat, drilled through-holes.
        z0, z1 = ROTOR_Z - ROTOR_T / 2, ROTOR_Z + ROTOR_T / 2
        p1 = [(ROTOR_IN + 1, z0), (ROTOR_R - 1, z0), (ROTOR_R, z0 + 1), (ROTOR_R, z0 + PLATE_T),
              (ROTOR_IN, z0 + PLATE_T), (ROTOR_IN, z0 + 1), (ROTOR_IN + 1, z0)]
        p2 = [(ROTOR_IN, z1 - PLATE_T), (ROTOR_R, z1 - PLATE_T), (ROTOR_R, z1 - 1), (ROTOR_R - 1, z1),
              (ROTOR_IN + 1, z1), (ROTOR_IN, z1 - 1), (ROTOR_IN, z1 - PLATE_T)]
        gap0, gap1 = z0 + PLATE_T - .5, z1 - PLATE_T + .5
        vanes = ', '.join(f'box({f(ROTOR_R - ROTOR_IN - 1)}, 5, {f(gap1 - gap0)}, at=({f((ROTOR_R + ROTOR_IN) / 2)},0,{f((gap0 + gap1) / 2)})) | rot(0,0,{f(ang(10 * i))})'
                          for i in range(VANES))
        hat = [(36, MOUNT_Z - 8), (108, MOUNT_Z - 8), (108, z0 + PLATE_T + 1), (ROTOR_IN + 4, z0 + PLATE_T + 1),
               (ROTOR_IN + 4, z1 - PLATE_T - 1), (116, z1 - PLATE_T - 1), (116, MOUNT_Z - .5), (36, MOUNT_Z - .5), (36, MOUNT_Z - 8)]
        drills = ', '.join(polar(r, ang(5 + 10 * i + st), ROTOR_Z) for r, st in DRILL_RINGS for i in range(VANES))
        hat_holes = ', '.join(polar(PCD / 2, ang(g + 180 / SPOKE_PAIRS), MOUNT_Z) for g in groups)
        lines += [
            f'Disc{k} = union([revolve({pts(p1)}, segs={SEGS}), revolve({pts(p2)}, segs={SEGS}), {vanes}, revolve({pts(hat)}, segs={SEGS})])',
            f'  | cut(cyl({DRILL_R}, 80, segs=16), at=[{drills}])',
            f'  | cut(cyl(8, 30, segs=24), at=[{hat_holes}])',
            f'  | {place} | mat("carbon_ceramic", color=(0.12,0.12,0.125), metallic=0.2, roughness=0.5)',
        ]
        # Caliper: rounded monoblock, rotor slot, inspection window.
        c0, c1 = CALIPER_Z
        s0, s1 = z0 - PAD_T - 1, z1 + PAD_T + 1
        ca = ang(CALIPER_ANGLE)
        lines += [
            f'Caliper{k} = union([extrude2d({pts(rounded_sector(*CALIPER_R, CALIPER_HALF, CALIPER_FILLET))}, {f(c0)}, {f(c1 - CALIPER_SHOULDER[1])}), '
            f'extrude2d({pts(rounded_sector(CALIPER_R[0] + CALIPER_SHOULDER[0], CALIPER_R[1] - CALIPER_SHOULDER[0], CALIPER_HALF - degrees(CALIPER_SHOULDER[0] / (sum(CALIPER_R) / 2)), CALIPER_FILLET - 6))}, {f(c1 - CALIPER_SHOULDER[1] - .5)}, {f(c1)}), '
            + ', '.join(f'revolve([(0, 0), (18, 0), (18, 1.4), (15, 3.8), (0, 4.5)], segs=48) | move({f((sum(CALIPER_R) / 2 - 3) * cos(radians(b)))},{f((sum(CALIPER_R) / 2 - 3) * sin(radians(b)))},{f(c1 - .5)})' for b in PISTON_BOSSES) + '])',
            f'  | cut(extrude2d({pts(sector(100, ROTOR_R + 5, 60))}, {f(s0)}, {f(s1)}))',
            f'  | cut(extrude2d({pts(sector(ROTOR_R + 10, CALIPER_R[1] + 10, 10, 10))}, {f(s0 + 10)}, {f(s1 - 10)}))',
            f'  | rot(0,0,{f(ca)}) | {place} | mat("caliper_red", color={CALIPER_RED}, metallic=0, roughness=0.25)',
            f'Pads{k} = union([extrude2d({pts(sector(*PAD_R, PAD_HALF, 16))}, {f(z1 + RUNNING_GAP)}, {f(z1 + RUNNING_GAP + PAD_T - .5)}), '
            f'extrude2d({pts(sector(*PAD_R, PAD_HALF, 16))}, {f(z0 - RUNNING_GAP - PAD_T + .5)}, {f(z0 - RUNNING_GAP)})])',
            f'  | rot(0,0,{f(ca)}) | {place} | mat("pad", color=(0.06,0.06,0.06), metallic=0, roughness=0.8)',
        ]
        for name, mat_key, rotating, bevel in (('Wheel', 'Wheel', True, 0), ('Lugs', 'Lug', True, .4),
                                               ('Cap', 'Cap', True, 0), ('Badge', 'Badge', True, 0), ('Disc', 'Disc', True, 0),
                                               ('Caliper', 'Caliper', False, 3.5), ('Pads', 'Pad', False, 0)):
            parts[name + k] = dict(material=mat_key, rotating=rotating, bevel=bevel, side=side)
    (BASE / 'assets/wheels.sculta').write_text('\n'.join(lines) + '\n')
    (BASE / 'assets/names.json').write_text(json.dumps(parts, indent=2))
    return len(parts)

if __name__ == '__main__':
    print(build())
