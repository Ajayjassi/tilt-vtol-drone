"""Contact sheet of test renders: python3 sheet.py name name ..."""

import sys

from PIL import Image

n = sys.argv[1:]
o = Image.new("RGB", (1600, 450 * ((len(n) + 1) // 2)))
for i, k in enumerate(n):
    o.paste(
        Image.open(f"../out/render/{k}.png").convert("RGB").resize((800, 450)),
        (i % 2 * 800, i // 2 * 450),
    )
o.save("../out/render/sheet.png")
