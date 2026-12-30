"""Move every control in the delivered .blend and compare the pictures with the originals."""

import glob
import os
import sys

import bpy
import numpy as np
from PIL import Image

D, S = sys.argv[1], sys.argv[2]
for f in sorted(glob.glob(S + "/*.png")):
    g = os.path.join(D, os.path.basename(f))
    a, b = np.asarray(Image.open(f)), np.asarray(Image.open(g))
    print(
        os.path.basename(f),
        os.path.getsize(f),
        os.path.getsize(g),
        "pixels same:",
        np.array_equal(a, b),
    )

bpy.ops.wm.open_mainfile(filepath=D + "/dolphin_vtol.blend")
c = bpy.data.objects["CONTROLS"]
em = [o for o in bpy.data.objects if o.type == "EMPTY" and o != c]


def state():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return {o.name: np.array(o.evaluated_get(dg).matrix_world) for o in em}


for k in [k for k in c.keys() if not k.startswith("_")]:
    v = c[k]
    if not isinstance(v, (int, float)):
        continue
    before = state()
    c[k] = type(v)(v + 10)
    c.update_tag()
    after = state()
    print(
        k,
        v,
        "moves",
        [n for n in before if not np.allclose(before[n], after[n], atol=1e-6)],
    )
    c[k] = v
    c.update_tag()
