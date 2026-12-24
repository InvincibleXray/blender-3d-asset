"""Put test renders side by side: python ../common/grid.py out.png a.png b.png ... (2 columns)"""
import sys
from PIL import Image
W = 1000
ims = [Image.open(p).convert('RGB') for p in sys.argv[2:]]
ims = [i.resize((W, round(i.height * W / i.width))) for i in ims]
rows = [ims[k:k + 2] for k in range(0, len(ims), 2)]
c = Image.new('RGB', (W * 2, sum(max(i.height for i in r) for r in rows))); y = 0
for r in rows:
    for k, i in enumerate(r): c.paste(i, (k * W, y))
    y += max(i.height for i in r)
c.save(sys.argv[1])
