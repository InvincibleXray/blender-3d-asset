"""Shared build driver: python build_all.py [--geometry|--test] [--sculta]."""
import subprocess, sys, time
from pathlib import Path
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
SCULTA = 'C:/Users/A/AgentSkillsLibrary/blender/sculta/bin/sculta.mjs'
def run(root, args, log):
    cp = subprocess.run([str(a) for a in args], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (root / log).write_bytes(cp.stdout)
    msg = cp.stdout.decode('utf8', errors='replace')
    print(msg[-1200:])
    cp.check_returncode()
    return msg
def main(root, build, previous, output):
    count = build()
    if '--sculta' in sys.argv:                               # optional: the same faults are caught by common/check.py
        sys.argv.remove('--sculta')
        log = run(root, ['node', SCULTA, 'eval', '--strict', '--scene', '--out', 'assets/parts.glb', '--render', 'assets/quad.png',
                         '--view', 'quad', '--size', '900', 'assets/parts.sculta'], 'assets/sculta.log')
        ok = sum(1 for line in log.splitlines() if line.startswith('- ') and 'WT=ok NM=0' in line)
        assert ok == count, f'Sculta solids failed: {ok}/{count}'
    if '--geometry' in sys.argv:
        return
    scene = [BLENDER, '-b', previous, '--python-exit-code', '1', '-P', root / 'scene.py', '--', *sys.argv[1:]]
    if '--test' in sys.argv:
        run(root, scene, 'renders/blender.log')
        return
    # full build: as soon as the stage file is saved, QA (CPU) runs alongside the renders (GPU); a QA failure stops the renders
    log = root / 'renders/blender.log'
    with open(log, 'wb') as f:
        render = subprocess.Popen([str(a) for a in scene], cwd=root, stdout=f, stderr=subprocess.STDOUT)
        while render.poll() is None and b'STAGE SAVED' not in log.read_bytes():
            time.sleep(1)
        if b'STAGE SAVED' not in log.read_bytes():
            print(log.read_text('utf8', errors='replace')[-1500:])
            raise SystemExit('FAIL: scene script stopped before saving')
        try:
            run(root, [BLENDER, '-b', output, '--python-exit-code', '1', '-P', root / 'verify.py'], 'renders/saved_check.txt')
        except subprocess.CalledProcessError:
            render.kill()
            raise
        if render.wait():
            print(log.read_text('utf8', errors='replace')[-1500:])
            raise SystemExit('FAIL: render')
    subprocess.run([sys.executable, 'compare.py'], cwd=root, check=True)
