"""Turn the exact CAD into meshes for Blender: ../out/mesh.pkl"""

import multiprocessing as mp
import pickle

import numpy as np

from check import load
from trimesher import props, triangles


def one(p):
    s = p["shape"]
    size = s.BoundingBox().DiagonalLength
    v, f = triangles(s, 0.02 if size < 60 else 0.035, 0.15)
    c = props(s)[1]
    return {
        "v": v.astype(np.float32),
        "f": f.astype(np.int32),
        "c": c,
        **{k: p[k] for k in ("name", "mat", "group", "colour", "mass", "note")},
    }


if __name__ == "__main__":
    d = load()
    with mp.get_context("fork").Pool(4) as pool:
        m = pool.map(one, d["parts"], chunksize=2)
    with open("../out/mesh.pkl", "wb") as h:
        pickle.dump({"parts": m, "motion": d["motion"]}, h)
    print(len(m), "meshes,", sum(len(q["f"]) for q in m), "triangles")
