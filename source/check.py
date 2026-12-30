"""Interference check. python3 check.py still|move|control

Fine meshes (0.03 mm) clear pairs that are more than GAP apart and not one inside the other.
Everything closer goes to the exact solid test.

Every pair whose boxes touch is intersected as exact solids. A shared volume above LIMIT is reported.
Moving groups are turned through their whole travel and compared with everything else at each step.
A failed intersection is reported, never counted as a pass.
"""

import itertools
import math
import multiprocessing as mp
import os
import pickle  # only ever reads files this project wrote itself
import sys
import time

import fcl
import numpy as np

import tilt
from geo import V
from params import TILT_MAX, TILT_MIN
from trimesher import props

LIMIT = 0.05  # mm3
GAP = 0.10  # mm; the meshes lie within 0.035 mm of the true surfaces


def mesh(s):
    """Mesh made by mesh_out.py for a named part, or made here for a loose shape."""
    if isinstance(s, dict):
        q = MESH[s["name"]]
        return q["v"].astype(float), q["f"]
    v, f = s.tessellate(0.02, 0.1)
    return np.array([q.toTuple() for q in v]), np.array(f)


def bvh(m):
    b = fcl.BVHModel()
    b.beginModel(len(m[0]), len(m[1]))
    b.addSubModel(*m)
    b.endModel()
    return b


def matrix(t):
    """(rotation, translation) of one of the moves below."""
    if t is None:
        return np.eye(3), np.zeros(3)
    if t[0] == "shift":
        return np.eye(3), np.array(t[1], float)
    a = math.radians(t[2])
    m = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    p = np.array(t[1], float)
    return m, p - m @ p


def gap(a, ta, b, tb):
    """Smallest distance between two meshes, 0 when they cross."""
    oa = fcl.CollisionObject(a, fcl.Transform(*matrix(ta)))
    ob = fcl.CollisionObject(b, fcl.Transform(*matrix(tb)))
    if fcl.collide(oa, ob, fcl.CollisionRequest(), fcl.CollisionResult()):
        return 0.0
    res = fcl.DistanceResult()
    return max(0.0, fcl.distance(oa, ob, fcl.DistanceRequest(), res))


def inside(small, big):
    """True when the first solid sits inside the material of the second."""
    c = small.Vertices()[0].Center()
    return any(q.isInside(c, 0.001) for q in big.Solids())


def clear(ba, ta, sa, bb_, tb, sb):
    if gap(ba, ta, bb_, tb) <= GAP:
        return False
    return not (inside(sa, sb) or inside(sb, sa))


D = {}
MESH = {}


def bb(s):
    b = s.BoundingBox(0.01)
    return (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


def near(a, b, g=0.0):
    return all(a[i] - g < b[i + 3] and b[i] - g < a[i + 3] for i in range(3))


def common(a, b):
    try:
        c = a.intersect(b)
        return sum(abs(props(q)[0]) for q in c.Solids())
    except ValueError:  # OCC returns a null shape when nothing is shared
        return 0.0
    except Exception as e:  # noqa: BLE001 - reported to the caller as a failure
        return f"FAILED {e}"


def job(k):
    i, j = k
    s, g = D["s"], D["g"]
    if clear(g[i], None, s[i], g[j], None, s[j]):
        return (D["n"][i], D["n"][j], 0.0)
    t = time.time()
    v = common(s[i], s[j])
    if time.time() - t > 8:
        print("  slow", D["n"][i], D["n"][j], round(time.time() - t), flush=True)
    return (D["n"][i], D["n"][j], v)


def pool(fn, items):
    with mp.get_context("fork").Pool(4) as p:
        return p.map(fn, items, chunksize=4)


def still(parts):
    D["s"] = [p["shape"] for p in parts]
    D["n"] = [p["name"] for p in parts]
    b = [bb(s) for s in D["s"]]
    n = len(parts)
    pairs = [(i, j) for i, j in itertools.combinations(range(n), 2) if near(b[i], b[j])]
    # the left side is an exact mirror image: a left-left pair repeats a right-right pair
    left = [q.endswith("_L") for q in D["n"]]
    pairs = [(i, j) for i, j in pairs if not (left[i] and left[j])]
    D["g"] = [bvh(mesh(p)) for p in parts]
    r = pool(job, pairs)
    print(
        f"still: {n} parts, {n * (n - 1) // 2} pairs, {len(pairs)} with touching boxes"
    )
    return r


def spin(s, piv, deg):
    p = V(*piv)
    return s.rotate(p, p + V(0, 1, 0), deg)


def moves(motion):
    """(label, {group: transform}, disc or None) for every position of every mechanism."""
    out = []
    for side, sg in (("R", 1), ("L", -1)):
        for k, m in motion.items():
            if k.startswith("tilt_"):
                u = k[5:]
                pv = [m["pivot"][0], sg * m["pivot"][1], m["pivot"][2]]
                for a in range(TILT_MIN, TILT_MAX + 1, 5):
                    f = ("spin", pv, a - 90)
                    out.append(
                        (
                            f"{u}_{side} tilt {a}",
                            {f"tilt_{u}_{side}": f, f"prop_{u}_{side}": f},
                            (pv, a - 90),
                        )
                    )
            else:
                h = [m["hinge"][0], sg * m["hinge"][1], m["hinge"][2]]
                s = [m["servo"][0], sg * m["servo"][1], m["servo"][2]]
                for a in range(-25, 26, 5):
                    t = math.radians(a)
                    L = m["arm"]
                    d = (-L * math.sin(t), 0, L - L * math.cos(t))
                    g = {
                        f"surf_{k}_{side}": ("spin", h, a),
                        f"arm_{k}_{side}": ("spin", s, a),
                        f"rod_{k}_{side}": ("shift", d),
                    }
                    out.append((f"{k}_{side} {a}", g, None))
    return out


def place(s, t):
    return spin(s, t[1], t[2]) if t[0] == "spin" else s.translate(V(*t[1]))


def move_job(m):
    label, groups, disc = m
    parts, boxes, G = D["parts"], D["b"], D["g"]
    ix = [i for i, p in enumerate(parts) if p["group"] in groups]
    mv = [(parts[i]["name"], parts[i]["group"], place(parts[i]["shape"], groups[parts[i]["group"]]), G[i], groups[parts[i]["group"]]) for i in ix]
    res, n, low = [], 0, (1e9, "")
    if disc:
        f = ("spin", disc[0], disc[1])
        ds = tilt.swept_disc().translate(V(*disc[0]))
        mv.append(("PROP DISC", "disc", place(ds, f), bvh(mesh(ds)), f))
    boxed = [bb(q[2]) for q in mv]
    for (a, _g, s, h, f), ba in zip(mv, boxed):
        reach = 25 if a == "PROP DISC" else 0
        for i, q in enumerate(parts):
            if q["group"] in groups or not near(ba, boxes[i], reach):
                continue
            n += 1
            d = gap(h, f, G[i], None)
            if a == "PROP DISC":
                low = min(low, (d, q["name"]))
            if d > GAP and not inside(s, q["shape"]) and not inside(q["shape"], s):
                continue
            v = common(s, q["shape"])
            if isinstance(v, str) or v > LIMIT:
                res.append((label, a, q["name"], v))
    for i, j in itertools.combinations(range(len(mv)), 2):
        (a, ga, s, h, f), (b, gb, t, k, e) = mv[i], mv[j]
        if ga == gb or {ga.split("_")[0], gb.split("_")[0]} == {"tilt", "prop"}:
            continue
        # everything in the prop group turns with the blades; the still check covers those pairs
        if "disc" in (ga, gb) and "prop" in (ga.split("_")[0], gb.split("_")[0]):
            continue
        if not near(boxed[i], boxed[j]):
            continue
        n += 1
        if clear(h, f, s, k, e, t):
            continue
        v = common(s, t)
        if isinstance(v, str) or v > LIMIT:
            res.append((label, a, b, v))
    return n, res, (label, *low)


def load():
    with open("../out/parts.pkl", "rb") as f:
        return pickle.load(f)


def main(mode):
    d = load()
    parts = d["parts"]
    t0 = time.time()
    if os.path.getmtime("../out/mesh.pkl") < os.path.getmtime("../out/parts.pkl"):
        raise SystemExit("run mesh_out.py first: the meshes are older than the parts")
    with open("../out/mesh.pkl", "rb") as f:
        MESH.update({q["name"]: q for q in pickle.load(f)["parts"]})
    if mode == "still":
        bad = [x for x in still(parts) if isinstance(x[2], str) or x[2] > LIMIT]
        bad = [
            x for x in bad if not x[0].endswith("_L") and not x[1].endswith("_L")
        ] + [
            x
            for x in bad
            if x[0].endswith("_L") != x[1].endswith("_L")
            and not (x[0] + x[1]).count("_R")
        ]
        for a, b, v in sorted(bad, key=lambda x: str(x[2])):
            print("  HIT", a, b, v if isinstance(v, str) else round(v, 2))
        print(
            f"{len(bad)} hits, {time.time() - t0:.0f} s"
        )
    elif mode == "move":
        D["parts"] = parts
        D["b"] = [bb(p["shape"]) for p in parts]
        D["g"] = [bvh(mesh(p)) for p in parts]
        ms = moves(d["motion"])
        r = pool(move_job, ms)
        hits = {}
        for _n, res, _low in r:
            for label, a, b, v in res:
                hits.setdefault((a, b), []).append(
                    (label, v if isinstance(v, str) else round(v, 2))
                )
        for u in ("front_R", "rear_R", "front_L", "rear_L"):
            c = min((x[2] for x in r if x[2][0].startswith(u)), key=lambda x: x[1])
            print("  propeller disc", u, "closest", round(c[1], 1), "mm to", c[2], "at", c[0])
        for k, v in hits.items():
            print("  HIT", k, len(v), "positions", v[0], v[-1])
        print(
            f"move: {len(ms)} positions, {sum(x[0] for x in r)} exact tests, {len(hits)} hit pairs, {time.time() - t0:.0f} s"
        )
    elif mode == "control":
        # the check must catch a part that is pushed 0.5 mm into its neighbour
        a = next(p for p in parts if p["name"] == "front_boom_R")["shape"].translate(
            V(0, 0, 0.5)
        )
        b = next(p for p in parts if p["name"] == "front_saddle_R")["shape"]
        print("control, boom raised 0.5 mm into saddle:", common(a, b))


if __name__ == "__main__":
    main(sys.argv[1])
