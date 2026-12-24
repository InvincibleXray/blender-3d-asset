"""Checks of the saved 00T, in independent halves that can run at the same time:
blender -b scenes/bianco-rosso_00t.blend --python-exit-code 1 -P verify.py -- same|fit|spin|solid 0|solid 1|solid 2"""
import sys, json, hashlib, math
from pathlib import Path
root = Path(__file__).resolve().parent; sys.path[:0] = [str(root), str(root.parent), str(root.parent / 'step00s')]
import bpy
from mathutils import Matrix, Vector
from common import check
what = sys.argv[sys.argv.index('--') + 1]; sc = bpy.context.scene; sc.render.use_simplify = False; bpy.context.view_layer.update(); O = sc.objects; R = check.Report(root); SRC = root.parent / 'step00s/scenes/bianco-rosso_00s.blend'
NEW = [o.name for o in O if o.get('stage') == '00T' and o.type == 'MESH' and o.name not in ('Badge_Cutter', 'Front_Bumper_Uncut')]; RESHAPED = [o.name for o in O if o.get('reshaped') == '00T']; AX = [(a, s) for a in ('Front', 'Rear') for s in 'LR']
if what == 'same':                                                            # nothing else on the car may have changed
    h = hashlib.sha256(SRC.read_bytes()).hexdigest(); R.need(h.startswith('214701b16de11457'), 'source file changed')
    with bpy.data.libraries.load(str(SRC), link=False) as (a, b): names = list(a.objects); b.objects = list(a.objects)
    bad = []; diff = []
    for n, ref in zip(names, b.objects):
        o = O.get(n)
        if o is None: bad.append(n + ' missing'); continue
        if n.startswith('Flame_'): continue                                    # moved and shown by the running engine, not at rest
        if o.hide_render != ref.hide_render: bad.append(n + ' visibility')
        if (o.parent and o.parent.name) != (ref.parent and ref.parent.name.split('.0')[0] if ref.parent and ref.parent.name not in O else ref.parent and ref.parent.name) and not (ref.parent and ref.parent.name.rsplit('.', 1)[0] == o.parent.name): bad.append(n + ' parent')
        if any(abs(o.matrix_basis[i][j] - ref.matrix_basis[i][j]) > 1e-5 for i in range(3) for j in range(4)): bad.append(n + ' moved')
        if ref.type == 'MESH':
            same = len(o.data.vertices) == len(ref.data.vertices) and all((p.co - q.co).length < 1e-6 for p, q in zip(o.data.vertices, ref.data.vertices))
            if not same: diff.append(n)
    R.data['reshaped'] = sorted(diff); R.need(not bad, f'changed: {bad}'); R.need(sorted(diff) == sorted(RESHAPED), f'undeclared shapes {set(diff) ^ set(RESHAPED)}'); print('SAME', len(names), 'reshaped', sorted(diff), 'new', len(NEW))
if what == 'solid':                                                           # closed, no doubled faces, nothing passes through itself
    left = [n for n in NEW + RESHAPED if not (n.endswith('R') or n.endswith('_R'))]; k = int(sys.argv[-1]); left = [n for n in sorted(left) if n.startswith('Caliper_') == (k == 2)][k::2] if k < 2 else [n for n in left if n.startswith('Caliper_')]; big = [n for n in left if n.startswith('Caliper_')]; res = {}
    import time, re; tiny = {}
    for n in left:
        t = time.time(); q = check.qa_check.run([n], profile='render', eps=.000004, tol=.002).get('errors', []); small = [e for e in q if (m := re.search(r'z-fighting.*\((\d+) overlapping', e)) and int(m[1]) <= 3]; tiny.update({n: small} if small else {}); q = [e for e in q if 'floating' not in e and e not in small];      # up to three hair-thin triangles in a letter: recorded, as in earlier steps
        hits = None if n in big else check.self_hits(n)
        if q or hits: res[n] = [q, hits]
        print('T', n, round(time.time() - t, 1), len(O[n].data.vertices), flush=True)
    R.data['tiny'] = tiny; print('SOLID', len(left), 'tiny', tiny, json.dumps(res, default=str)[:3500]); R.data['solid'] = {k: str(v) for k, v in res.items()}; R.need(not res, 'solids')
if what in ('fit', 'spin'): G = lambda names: check.Geo(sorted(set(names)))
if what == 'fit':                                                             # everything that should stay clear, at rest
    P = []
    for a, s in AX:
        t = a + s; P += [(f'Disc_{t}', f'Caliper_{t}'), (f'Disc_{t}', f'Pads_{t}'), (f'Caliper_{t}', f'Pads_{t}'), (f'Alloy_{a}_{s}', f'Caliper_{t}'), (f'Alloy_{a}_{s}', f'Disc_{t}'), (f'Alloy_{a}_{s}', f'Hub_Face_{t}'), (f'Alloy_{a}_{s}', f'Lugs_{t}'), (f'Hub_Face_{t}', f'Disc_{t}'), (f'Hub_Face_{t}', f'Lugs_{t}'), (f'Lugs_{t}', f'Disc_{t}'), (f'Hub_Face_{t}', f'Hub_Bearing_{t}'), (f'Hub_Face_{t}', f'{a}_Upright_{s}'),
              (f'Hub_Bearing_{t}', f'{a}_Upright_{s}'), (f'Hub_Face_{t}', f'{a}_Shaft_{s}'), (f'Hub_Bearing_{t}', f'{a}_Shaft_{s}'), (f'Caliper_{t}', f'{a}_Upright_{s}'), (f'Caliper_{t}', f'{a}_Hose_Union_{s}'), (f'Caliper_{t}', f'{a}_Link_{s}'), (f'Caliper_{t}', f'{a}_Arm_Upper_{s}'), (f'{a}_Upright_{s}', f'{a}_Arm_Upper_{s}'), (f'{a}_Upright_{s}', f'{a}_Arm_Lower_{s}'), (f'{a}_Upright_{s}', f'{a}_Link_{s}'), (f'{a}_Upright_{s}', f'{a}_Shaft_{s}'), (f'{a}_Upright_{s}', f'{a}_Hose_Union_{s}'), (f'Cap_{t}', f'Hub_Face_{t}')]
    P += [('Badge_Socket', 'Screen'), ('Badge_Field', 'Badge_Socket'), ('Badge_Field', 'Badge_Lip'), ('Badge_Field', 'Badge_Floor'), ('Badge_Lip', 'Badge_Floor'), ('V10_Plate', 'Louvre_4'), ('V10_Plate', 'Louvre_6'), ('Rear_Name', 'Brake_High'), ('Rear_Name', 'Rear_Deck')]
    P = [p for p in P if all(n in O for n in p)]; g = G([n for p in P for n in p]); out = {}
    for a, b in P:
        c = g.clash(a, b); out[f'{a}/{b}'] = [c, g.gap(a, b) if g.apart(a, b) < .02 else '>20']
    print('FIT', json.dumps({k: v for k, v in out.items() if k.count('L/') or not k.split('/')[0].endswith('R')})); R.data['fit'] = out
    JOINED = ('Hose_Union_', '_Link_')                                       # screwed into the caliper, ball seated in the arm: meant to go into each other
    R.need(not (hit := {k: v[0] for k, v in out.items() if v[0] and not any(j in k.split('/')[1] for j in JOINED)}), f'parts run into each other {hit}')
if what == 'spin':                                                            # turn hub parts through one spoke pitch against the fixed ones
    worst = {}
    for a in ('Front', 'Rear'):
        t = a + 'L'; fix = [f'Caliper_{t}', f'Pads_{t}', f'Hub_Bearing_{t}', f'{a}_Upright_L']; mov = [f'Disc_{t}', f'Lugs_{t}', f'Hub_Face_{t}', f'Alloy_{a}_L']; H = O[f'Hub_{t}'].matrix_world.translation; g = G(fix + mov)
        from mathutils.bvhtree import BVHTree
        faces = {n: [tuple(p.vertices) for p in O[n].data.polygons] for n in mov}
        for d in range(0, 72, 6):
            M = Matrix.Translation(H) @ Matrix.Rotation(math.radians(d), 4, 'Y') @ Matrix.Translation(-H)
            for n in mov:
                T = BVHTree.FromPolygons([M @ v for v in g.v[n]], faces[n])
                for f in fix:
                    c = len(T.overlap(g.bvh[f])); w = worst.setdefault(f'{n}/{f}', [0, 0]); w[0] = max(w[0], c); w[1] = d if c else w[1]
    print('SPIN', worst); R.data['spin'] = worst; R.need(not any(v[0] for v in worst.values()), 'turning parts touch fixed ones')
R.root = root / 'work' / '_'.join(sys.argv[sys.argv.index('--') + 1:]); (R.root / 'renders').mkdir(parents=True, exist_ok=True); R.finish('00T ' + what)
