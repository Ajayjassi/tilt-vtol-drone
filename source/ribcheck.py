"""List the faces of one rib and one tray lip."""

from check import load
from trimesher import props

P = {p["name"]: p["shape"] for p in load()["parts"]}
for n in ("wing_rib02_R", "tail_rib01_R", "aileron_tray_lip_R"):
    s = P[n]
    b = s.BoundingBox()
    print(
        n,
        "vol",
        round(props(s)[0], 1),
        "box y",
        round(b.ymin, 2),
        round(b.ymax, 2),
        "z",
        round(b.zmin, 2),
        round(b.zmax, 2),
    )
    for f in sorted(s.Faces(), key=lambda q: -q.Area())[:8]:
        c = f.Center()
        q = f.normalAt()
        print(
            "  ",
            f.geomType(),
            round(f.Area(), 1),
            [round(v, 2) for v in c.toTuple()],
            [round(v, 2) for v in q.toTuple()],
        )
