"""Print validity and extents of every tilt-unit part."""

import tilt

for n, s, _m, _g, _k in tilt.unit():
    b = s.BoundingBox()
    print(
        n,
        s.isValid(),
        len(s.Solids()),
        round(s.Volume()),
        round(b.zmin, 1),
        round(b.zmax, 1),
    )
