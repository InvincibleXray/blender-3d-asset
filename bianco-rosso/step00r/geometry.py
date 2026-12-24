"""Write assets/<tag>.json from the part modules. tag = 'parts' for the full stage, or one module name while developing."""
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root)); sys.path.append(str(root.parent))
from config import STAGE
import parts, shutil, tempfile
from common.geo import write
def build(only=None):
    g, c, l = {}, {}, {}
    for m in parts.load(only).values():
        d = m.geometry()
        for dst, k in ((g, 'grids'), (c, 'curves'), (l, 'lofts')):
            assert not set(dst) & set(d.get(k, {})), 'duplicate part name'
            dst.update(d.get(k, {}))
    if only is None: return write(root, STAGE, g, c, extra={'lofts': l})
    tmp = Path(tempfile.mkdtemp())
    n = write(tmp, STAGE, g, c, extra={'lofts': l})
    shutil.copy(tmp / 'assets/parts.json', root / f'assets/{only[0]}.json')
    return n
if __name__ == '__main__': print(build(sys.argv[1:] or None), 'parts')
