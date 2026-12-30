"""crop.py name x0 y0 x1 y1 (fractions) -> ../out/render/crop.png"""

import sys

from PIL import Image

im = Image.open(f"../out/render/{sys.argv[1]}.png").convert("RGB")
a = [float(q) for q in sys.argv[2:6]]
w, h = im.size
c = im.crop((int(a[0] * w), int(a[1] * h), int(a[2] * w), int(a[3] * h)))
k = 1400 / c.size[0]
c.resize((1400, int(c.size[1] * k))).save("../out/render/crop.png")
