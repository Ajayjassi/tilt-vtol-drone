"""Unique parts with material, count, size and mass."""

from check import load

seen = {}
for p in load()["parts"]:
    n = p["name"]
    if n.endswith("_L"):
        continue
    b = p["shape"].BoundingBox()
    k = 2 if n.endswith("_R") else 1
    print(
        p["mat"],
        n,
        f"x{k}",
        f"{b.xlen:.0f}x{b.ylen:.0f}x{b.zlen:.0f}",
        f"{p['mass']:.1f}g",
        p["note"],
    )
