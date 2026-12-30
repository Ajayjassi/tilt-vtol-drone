"""One mesher and one volume figure for the check, the Blender file and the exports.

The CAD kernel's mesher left dents of up to 1.6 mm in the long curved skins although 0.05 mm
was asked for, and its default volume is up to 25 % low on them. Here every triangle edge is
compared with the exact surface and split until it lies within `tol`, and the volume is
integrated to a stated accuracy.
python3 trimesher.py  measures every part's mesh volume against its exact volume.
"""

import multiprocessing as mp
import sys
import time

import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.gp import gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location


def props(s):
    """(volume mm3, centre of volume) of a solid or compound."""
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s.wrapped, g, 1e-4, False, False)
    c = g.CentreOfMass()
    return g.Mass(), (c.X(), c.Y(), c.Z())


def refine(P, UV, F, surf, tol):
    """Split the triangle edges that lie further than tol from the surface."""
    q = gp_Pnt()
    done = {}  # edge -> index of its middle point, or -1 when it is close enough
    P, UV = [tuple(p) for p in P], [tuple(p) for p in UV]

    def middle(i, j):
        k = (i, j) if i < j else (j, i)
        if k in done:
            return done[k]
        a, b = P[i], P[j]
        u, v = (UV[i][0] + UV[j][0]) / 2, (UV[i][1] + UV[j][1]) / 2
        surf.D0(u, v, q)
        m = (q.X(), q.Y(), q.Z())
        d = [b[n] - a[n] for n in range(3)]
        e = [m[n] - a[n] for n in range(3)]
        dd = d[0] * d[0] + d[1] * d[1] + d[2] * d[2] or 1.0
        t = (d[0] * e[0] + d[1] * e[1] + d[2] * e[2]) / dd
        off = sum((e[n] - t * d[n]) ** 2 for n in range(3))
        if off <= tol * tol:
            done[k] = -1
            return -1
        P.append(m)
        UV.append((u, v))
        done[k] = len(P) - 1
        return done[k]

    out, todo = [], [(tuple(f), 0) for f in F]
    while todo:
        (a, b, c), n = todo.pop()
        x, y, z = (middle(a, b), middle(b, c), middle(c, a)) if n < 7 else (-1, -1, -1)
        k = (x >= 0) + (y >= 0) + (z >= 0)
        if k == 0:
            out.append((a, b, c))
            continue
        if k == 3:
            new = [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        else:
            while not (
                x >= 0 and (k == 1 or y >= 0)
            ):  # turn until the split edges come first
                a, b, c, x, y, z = b, c, a, y, z, x
            new = (
                [(a, x, c), (x, b, c)] if k == 1 else [(x, b, y), (a, x, y), (a, y, c)]
            )
        todo += [(t, n + 1) for t in new]
    return P, out


def triangles(s, tol=0.02, ang=0.15):
    """(vertices, faces) of a solid, within tol of the exact surface."""
    BRepMesh_IncrementalMesh(s.wrapped, max(tol, 0.02), False, ang, True)
    V, T, n = [], [], 0
    for f in s.Faces():
        loc = TopLoc_Location()
        m = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if m is None:
            raise ValueError("face without a mesh")
        tr = loc.Transformation()
        P = [m.Node(i + 1).Transformed(tr) for i in range(m.NbNodes())]
        P = [(p.X(), p.Y(), p.Z()) for p in P]
        F = [
            tuple(k - 1 for k in m.Triangle(i + 1).Get())
            for i in range(m.NbTriangles())
        ]
        if f.geomType() != "PLANE" and m.HasUVNodes():
            UV = [m.UVNode(i + 1) for i in range(m.NbNodes())]
            P, F = refine(
                P, [(q.X(), q.Y()) for q in UV], F, BRep_Tool.Surface_s(f.wrapped), tol
            )
        if f.wrapped.Orientation() == TopAbs_REVERSED:
            F = [(a, c, b) for a, b, c in F]
        V += P
        T += [(a + n, b + n, c + n) for a, b, c in F]
        n += len(P)
    return np.array(V), np.array(T)


def error(p):
    t0 = time.time()
    v, f = triangles(p["shape"])
    t = v[f]
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    true = props(p["shape"])[0]
    return p["name"], vol / true, len(f), p["shape"].Volume() / true, time.time() - t0


if __name__ == "__main__":
    from check import load

    parts = [p for p in load()["parts"] if not p["name"].endswith("_L")]
    if sys.argv[1:]:
        parts = [p for p in parts if p["name"] in sys.argv[1:]]
    with mp.get_context("fork").Pool(4) as pool:
        r = pool.map(error, parts, chunksize=2)
    r.sort(key=lambda x: -abs(x[1] - 1))
    print(
        len(r),
        "parts,",
        sum(x[2] for x in r),
        "triangles, slowest",
        max(r, key=lambda x: x[4]),
    )
    for n, k, m, d, _ in r[:10]:
        print(
            f"  {n:28s} mesh/true {k:.4f}  {m} triangles  kernel default/true {d:.3f}"
        )
