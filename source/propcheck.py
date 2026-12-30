"""Bounds of the propeller against the space the moving check reserves for it."""

from tilt import propeller, swept_disc
from trimesher import props

p = propeller()
b, d = p.BoundingBox(), swept_disc().BoundingBox()
print("valid", p.isValid(), "solids", len(p.Solids()), "volume", round(props(p)[0]))
print(
    "z",
    round(b.zmin, 2),
    round(b.zmax, 2),
    "disc relative z",
    round(d.zmin - 80.4, 2),
    round(d.zmax - 80.4, 2),
)
print("reach x", round(b.xmin, 2), round(b.xmax, 2), "disc", round(d.xmax, 2))
