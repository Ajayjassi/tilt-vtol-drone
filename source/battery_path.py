"""Can the battery pack be lifted out through the hatch opening?

Breadth-first search over (x, z, nose angle) with the real part meshes as obstacles.
The hatch, its straps and the hatch screws are off. Prints the path or how far it got.
"""

import math
import pickle  # our own files only
from collections import deque

import fcl
import numpy as np

from check import bvh

with open("../out/mesh.pkl", "rb") as f:
    M = pickle.load(f)["parts"]
pack = next(q for q in M if q["name"] == "battery_pack")
SKIP = ("battery_pack", "battery_hatch", "battery_strap", "hatch_screw")
v0 = pack["v"].astype(float)
c0 = (v0.min(0) + v0.max(0)) / 2
v = (v0 - c0) * np.array(
    [1, 0.985, 0.985]
)  # tiny shrink so resting contact is not a hit
pk = bvh((v, pack["f"]))
obst = []
for q in M:
    if q["name"].startswith(SKIP) or q["group"] != "fixed":
        continue
    w = q["v"]
    if w[:, 0].max() < 60 or w[:, 0].min() > 620 or abs(w[:, 1]).min() > 60:
        continue
    obst.append(
        (
            q["name"],
            fcl.CollisionObject(bvh((w.astype(float), q["f"])), fcl.Transform()),
        )
    )
print(len(obst), "obstacles")
HIT = {}


def hit(x, z, a):
    t = math.radians(a)
    r = np.array(
        [[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]
    )
    o = fcl.CollisionObject(pk, fcl.Transform(r, c0 + np.array([x, 0, z + 0.4])))
    for n, b in obst:
        if fcl.collide(o, b, fcl.CollisionRequest(), fcl.CollisionResult()):
            HIT[n] = HIT.get(n, 0) + 1
            return True
    return False


S = (0, 0, 0)
print("start blocked:", hit(*S), HIT)
seen, q, best, goal = {S: None}, deque([S]), 0, None
while q and len(seen) < 60000:
    s = q.popleft()
    best = max(best, s[1])
    if s[1] >= 135:
        goal = s
        break
    for d in ((3, 0, 0), (-3, 0, 0), (0, 3, 0), (0, -3, 0), (0, 0, 3), (0, 0, -3)):
        n = (s[0] + d[0], s[1] + d[1], s[2] + d[2])
        if n in seen or abs(n[2]) > 60 or abs(n[0]) > 150 or n[1] < 0:
            continue
        if hit(*n):
            continue
        seen[n] = s
        q.append(n)
print("states", len(seen), "highest lift", best, "goal", goal)
print("blocked by", sorted(HIT.items(), key=lambda k: -k[1])[:8])
if goal:
    path = [goal]
    while seen[path[-1]]:
        path.append(seen[path[-1]])
    path = path[::-1]
    print(len(path), "steps:", path[:: max(1, len(path) // 14)])
