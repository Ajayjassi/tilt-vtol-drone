"""Shared geometry helpers. Units mm. x aft from nose datum, y right, z up."""

import functools
import itertools
import math

import cadquery as cq
import numpy as np
from scipy.interpolate import PchipInterpolator

V = cq.Vector


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(p, d, r, h):
    """Cylinder of radius r from point p along direction d for length h."""
    return cq.Solid.makeCylinder(r, h, V(*p), V(*d))


def tube(p, d, ro, ri, h):
    return cyl(p, d, ro, h).cut(cyl(p, d, ri, h))


def solid(s):
    """Return the shape as a clean Shape (largest solid if a boolean left slivers)."""
    if isinstance(s, cq.Workplane):
        s = s.val()
    sol = s.Solids()
    if not sol:
        raise ValueError("empty solid")
    if len(sol) == 1:
        return sol[0]
    big = max(x.Volume() for x in sol)
    keep = [x for x in sol if x.Volume() > 0.02 * big]
    return keep[0] if len(keep) == 1 else cq.Compound.makeCompound(keep)


def rrect(x0, x1, w, h, r, y=0.0, z=0.0):
    """Rounded rectangular bar along x, centred on (y, z)."""
    wp = cq.Workplane("YZ", origin=(x0, y, z)).rect(w, h).extrude(x1 - x0)
    return (wp.edges("|X").fillet(r) if r else wp).val()


def extr_xz(pts, y0, y1):
    """Extrude an xz polygon from y0 to y1."""
    w = cq.Wire.makePolygon([V(x, y0, z) for x, z in pts], close=True)
    return cq.Solid.extrudeLinear(w, [], V(0, y1 - y0, 0))


def mirror_y(s):
    return s.mirror("XZ", V(0, 0, 0))


# ---------------------------------------------------------------- aerofoils
def naca4(m, p, t, n=36, te=0.004):
    b = np.linspace(0, math.pi, n)
    x = 0.5 * (1 - np.cos(b))
    yt = (
        5
        * t
        * (
            0.2969 * np.sqrt(x)
            - 0.1260 * x
            - 0.3516 * x**2
            + 0.2843 * x**3
            - 0.1036 * x**4
        )
    )
    yt = yt + te / 2 * x
    yc = np.where(
        x < p,
        m / p**2 * (2 * p * x - x**2),
        m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x**2),
    )
    dy = np.where(x < p, 2 * m / p**2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x))
    th = np.arctan(dy)
    up = np.c_[x - yt * np.sin(th), yc + yt * np.cos(th)]
    lo = np.c_[x + yt * np.sin(th), yc - yt * np.cos(th)]
    return up, lo


class Wing:
    """Straight-tapered wing; LE and chord vary linearly with |y|."""

    def __init__(s, le0, c0, le1, c1, y1, z0, inc, foil):
        s.le0, s.c0, s.le1, s.c1, s.y1, s.z0, s.inc = (
            le0,
            c0,
            le1,
            c1,
            y1,
            z0,
            math.radians(inc),
        )
        s.up, s.lo = naca4(*foil)

    def chord(s, y):
        return s.c0 + (s.c1 - s.c0) * abs(y) / s.y1

    def le(s, y):
        return s.le0 + (s.le1 - s.le0) * abs(y) / s.y1

    def _curves(s, y, off=0.0):
        c, le = s.chord(y), s.le(y)
        up, lo = s.up * c, s.lo * c
        full = np.r_[up[::-1], lo[1:]]  # TE upper -> LE -> TE lower
        if off:
            d = np.gradient(full, axis=0)
            nrm = np.c_[-d[:, 1], d[:, 0]]
            nrm /= np.linalg.norm(nrm, axis=1)[:, None]
            full = full + nrm * off  # inward
            n = len(up)
            u, l = full[:n][::-1], full[n - 1 :]
            xs = off + 0.5 * (1 - np.cos(np.linspace(0, math.pi * 0.86, 34))) * (
                c - off
            )
            i = np.argsort(u[:, 0])
            j = np.argsort(l[:, 0])
            x0 = full[:, 0].min()
            xs = np.r_[x0, xs[xs > x0 + 0.7]]
            zu = np.interp(xs, u[i, 0], u[i, 1])
            zl = np.interp(xs, l[j, 0], l[j, 1])
            zle = full[full[:, 0].argmin(), 1]
            zu[0] = zl[0] = zle
            ok = np.r_[True, (zu - zl)[1:] > 0.7]
            xs, zu, zl = xs[ok], zu[ok], zl[ok]
            full = np.r_[np.c_[xs, zu][::-1], np.c_[xs, zl][1:]]
        q = 0.25 * c
        ca, sa = math.cos(-s.inc), math.sin(-s.inc)
        X = (full[:, 0] - q) * ca - full[:, 1] * sa + q + le
        Z = (full[:, 0] - q) * sa + full[:, 1] * ca + s.z0
        return X, Z

    def wire(s, y, off=0.0):
        X, Z = s._curves(y, off)
        P = [V(float(a), y, float(b)) for a, b in zip(X, Z)]
        e = cq.Edge.makeSpline(P)
        return cq.Wire.assembleEdges([e, cq.Edge.makeLine(P[-1], P[0])])

    def body(s, ya, yb, off=0.0):
        ys = [ya, 0.0, yb] if ya < 0 < yb else [ya, yb]
        parts = [
            cq.Solid.makeLoft([s.wire(a, off), s.wire(b, off)], True)
            for a, b in itertools.pairwise(ys)
        ]
        return parts[0] if len(parts) == 1 else parts[0].fuse(parts[1])

    def z_at(s, x, y, off=0.0):
        """(lower, upper) surface height at x, y."""
        X, Z = s._curves(y, off)
        k = X.argmin()
        zu = np.interp(x, X[: k + 1][::-1], Z[: k + 1][::-1])
        zl = np.interp(x, X[k:], Z[k:])
        return float(zl), float(zu)


# ---------------------------------------------------------------- fuselage
#        x    halfw  top   bottom
FUSE = [
    (2, 7, -55, -69),
    (12, 19, -43, -81),
    (40, 36, -24, -94),
    (100, 55, 1, -109),
    (180, 68, 23, -122),
    (280, 74, 33, -130),
    (400, 74, 36, -130),
    (520, 66, 36, -117),
    (640, 52, 34, -92),
    (760, 38, 33, -62),
    (880, 26, 35, -32),
    (980, 17, 33, -13),
    (1050, 8, 22, 0),
    (1078, 4, 16, 5),
]
_f = np.array(FUSE, float)
_w, _t, _b = (PchipInterpolator(_f[:, 0], _f[:, i]) for i in (1, 2, 3))


def fuse_dims(x, off=0.0):
    w, t, b = float(_w(x)), float(_t(x)), float(_b(x))
    return w - off, t - off, b + off


def fuse_section(x, off=0.0, n=44, e=2.35):
    w, t, b = fuse_dims(x, off)
    zc = b + 0.55 * (t - b)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    y = w * np.sign(c) * np.abs(c) ** (2 / e)
    z = np.where(
        s >= 0,
        zc + (t - zc) * np.abs(s) ** (2 / e),
        zc - (zc - b) * np.abs(s) ** (2 / e),
    )
    return y, z


@functools.lru_cache(64)
def fuse_body(off=0.0, x0=None, x1=None):
    st = [
        2,
        5,
        12,
        24,
        40,
        68,
        100,
        140,
        180,
        230,
        280,
        340,
        400,
        460,
        520,
        580,
        640,
        700,
        760,
        820,
        880,
        930,
        980,
        1020,
        1050,
        1078,
    ]
    lo = 2 if off == 0 else 2 + off * 1.6
    hi = 1078 if off == 0 else 1040
    st = [lo] + [q for q in st if lo + 2 < q < hi - 2] + [hi]
    ws = []
    for x in st:
        y, z = fuse_section(x, off)
        ws.append(
            cq.Wire.assembleEdges(
                [
                    cq.Edge.makeSpline(
                        [V(x, float(a), float(b)) for a, b in zip(y, z)], periodic=True
                    )
                ]
            )
        )
    return cq.Solid.makeLoft(ws, False)


def fuse_halfwidth(x, z, off=0.0):
    """Outer half width of the body at station x, height z."""
    y, zz = fuse_section(x, off, 400)
    k = y >= 0
    i = np.argsort(zz[k])
    return float(np.interp(z, zz[k][i], y[k][i]))
