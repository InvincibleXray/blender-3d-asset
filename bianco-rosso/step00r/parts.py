"""Part modules of 00R. Each fix_<name>.py holds its own parameters and geometry:
    geometry() -> dict(grids={name: (rows_mm, thickness_mm)}, curves={...}, lofts={...})      (system python, mm)
    add(sc, P, coll, kit) -> (list of new objects, list of replaced old object names)        (inside Blender)
Only these modules know which old part they replace. New objects never reuse an old name."""
import importlib, importlib.util
NAMES = ('fender', 'bumper', 'roof', 'quarter', 'corner', 'wheel')
def load(only=None):
    return {n: importlib.import_module(f'fix_{n}') for n in NAMES if (only is None or n in only) and importlib.util.find_spec(f'fix_{n}')}
