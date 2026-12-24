# Quick stage check: QA and test renders side by side, then one combined image. Run inside a step folder: bash ../common/teststage.sh <previous.blend>
python geometry.py > /dev/null || exit 1
python ../common/quickqa.py | cut -c1-700 &
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b "$1" --python-exit-code 1 -P scene.py -- --test 2>&1 | grep -i "error:\|Traceback\|Error " ; wait
python - <<'PY'
import json
from PIL import Image
from pathlib import Path
d = json.load(open('renders/qa.json'))
print('QA errors', d.get('qa_errors'), '| clashes', d.get('clashes'), '| self', {k: (v['visible'], v['hidden']) for k, v in (d.get('self_intersections') or {}).items()})
print('tight gaps', {k: v for k, v in d['gaps_mm'].items() if '_R' not in k and v < 1})
ims = [Image.open(p).convert('RGB') for p in (Path('renders') / n for n in ('test.png', 'test_detail.png', 'test_rear.png', 'test_profile.png', 'test_bay.png')) if p.exists()]
W = 1000
ims = [i.resize((W, round(i.height * W / i.width))) for i in ims]
rows = [ims[k:k + 2] for k in range(0, len(ims), 2)]
c = Image.new('RGB', (W * 2, sum(max(i.height for i in r) for r in rows))); y = 0
for r in rows:
    for k, i in enumerate(r): c.paste(i, (k * W, y))
    y += max(i.height for i in r)
c.save('renders/test_both.png')
PY
