"""Drive the car along any path: key `drive` (m) and `steer` (deg) on CAR_Control, then run this.
Blender:  blender -b file.blend -P drive.py -- 1 240      or, in the Text Editor,  import drive; drive.bake(1, 240)
It works out where the rear axle really goes and keys CAR_Path. `clear()` returns to the plain controls.
For a steady bend no bake is needed: set `turn` (deg) and key `drive`.
A drive recorded with the car physics (sim/, "Save drive" or record.mjs) comes in with  drive.play('drive.json', 1).
Blender:  blender -b file.blend -P drive.py -- play sim/drive.json 1 out.blend"""
import bpy, json, math, sys
L, TRACK_F, TRACK_R, REAR = 2.62, .834, .810, 1.40
KEYS = ('px', 'py', 'ph', 'roll_FL', 'roll_FR', 'roll_RL', 'roll_RR')

def step(st, ds, k):
    """Move the car's state ds metres at curvature k (left positive); exact for a constant k."""
    x, y, h = st['x'], st['y'], st['ph']; m = h + k * ds / 2; c = ds * (math.sin(k * ds / 2) / (k * ds / 2) if abs(k * ds) > 1e-9 else 1)
    st['x'], st['y'], st['ph'] = x - c * math.cos(m), y - c * math.sin(m), h + k * ds
    for s, q in (('L', -1), ('R', 1)):
        st['roll_R' + s] += ds * (1 + k * q * TRACK_R); st['roll_F' + s] += ds * math.hypot(1 + k * q * TRACK_F, k * L)
    st['px'], st['py'] = st['x'] - REAR * math.cos(st['ph']), st['y'] - REAR * math.sin(st['ph'])

def clear():
    p = bpy.data.objects['CAR_Path']; p['baked'] = 0.0
    if p.animation_data: p.animation_data.action = None
    for k in KEYS: p[k] = 0.0
    p.update_tag()

def bake(f0, f1):
    sc = bpy.context.scene; c, p = bpy.data.objects['CAR_Control'], bpy.data.objects['CAR_Path']; clear(); st = dict.fromkeys(('x', 'y') + KEYS, 0.); st['x'] = REAR; T = []
    for f in range(f0, f1 + 1): sc.frame_set(f); T.append((c['drive'], math.tan(math.radians(c['steer'] + c['turn'])) / L))
    step(st, T[0][0], 0)
    for i, f in enumerate(range(f0, f1 + 1)):
        if i: step(st, T[i][0] - T[i - 1][0], (T[i][1] + T[i - 1][1]) / 2)
        for k in KEYS: p[k] = st[k]; p.keyframe_insert(f'["{k}"]', frame=f)
    p['baked'] = 1.0; p.update_tag(); sc.frame_set(f0); return st

def play(path, f0=1):
    """Put a recorded physics drive on the car: path, wheel spin, steering, body movement and brake lamps."""
    from pathlib import Path
    R = json.loads(Path(path).read_text()); sc = bpy.context.scene; c, p = bpy.data.objects['CAR_Control'], bpy.data.objects['CAR_Path']; clear(); F = R['frames']; b, RF, RR = R['cg'], R['RF'], R['RR']; a = F[0]
    if R['fps'] != sc.render.fps: raise ValueError(f"drive has {R['fps']} fps, the scene {sc.render.fps}")
    co, si = math.cos(a['yaw']), math.sin(a['yaw']); x0, y0 = a['x'] - b * co, a['y'] - b * si              # rear axle at the start
    for i, q in enumerate(F):
        dx, dy = q['x'] - b * math.cos(q['yaw']) - x0, q['y'] - b * math.sin(q['yaw']) - y0; h = q['yaw'] - a['yaw']; X, Y = REAR - (dx * co + dy * si), -(dy * co - dx * si)
        val = dict(px=X - REAR * math.cos(h), py=Y - REAR * math.sin(h), ph=h, **{k: (q['spin'][j] - a['spin'][j]) * (RF if j < 2 else RR) for j, k in enumerate(('roll_FL', 'roll_FR', 'roll_RL', 'roll_RR'))})
        for k, v in val.items(): p[k] = v; p.keyframe_insert(f'["{k}"]', frame=f0 + i)
        lim = lambda v, m: max(-m, min(m, v))                                # nose dive already includes the part the brake control adds
        for k, v in dict(steer=math.degrees(q['steer']), brake=q['brake'], pitch=lim(q['pitch'] - .5 * q['brake'], 1), roll=lim(-q['roll'], 1), heave=max(-20., min(25., q['heave'])), reverse=float(q.get('reverse', 0))).items(): c[k] = float(v); c.keyframe_insert(f'["{k}"]', frame=f0 + i)
    p['baked'] = 1.0; p.update_tag(); sc.frame_end = max(sc.frame_end, f0 + len(F) - 1); sc.frame_set(f0); return len(F)

if __name__ == '__main__' and '--' in sys.argv and 'play' in sys.argv:
    j, f, out = sys.argv[sys.argv.index('play') + 1:][:3]; print('PLAYED', play(j, int(f)), 'frames'); bpy.ops.wm.save_as_mainfile(filepath=str(__import__('pathlib').Path(out).resolve()), copy=True)
elif __name__ == '__main__' and '--' in sys.argv:
    a, b = map(int, sys.argv[sys.argv.index('--') + 1:][:2]); print('BAKED', bake(a, b)); bpy.ops.wm.save_mainfile()
