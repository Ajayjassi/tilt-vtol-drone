"""Small vortex-lattice check of the tandem wing: neutral point and trim. Flat-wake horseshoes."""

import itertools
import math

import numpy as np

from params import MAIN, MAIN_SPAN, REAR, REAR_SPAN


def panels(w, semi, ny=36, nx=4):
    ys = semi * np.sin(np.linspace(-math.pi / 2, math.pi / 2, ny + 1))
    out = []
    for a, b in itertools.pairwise(ys):
        for i in range(nx):
            f, g = (i + 0.25) / nx, (i + 0.75) / nx
            m = (a + b) / 2
            out.append(
                (
                    [w.le(a) + f * w.chord(a), a, w.z0],
                    [w.le(b) + f * w.chord(b), b, w.z0],
                    [w.le(m) + g * w.chord(m), m, w.z0],
                    w,
                    (i + 0.75) / nx,
                )
            )
    return out


def camber_slope(w, xc):
    c = (w.up[:, 1] + w.lo[:, 1]) / 2
    return float(
        np.interp(xc, w.up[:, 0], np.gradient(c, w.up[:, 0] + 1e-9 * np.arange(len(c))))
    )


def seg(p, a, b):
    r1, r2 = p - a, p - b
    cr = np.cross(r1, r2)
    n1, n2 = np.linalg.norm(r1, axis=-1), np.linalg.norm(r2, axis=-1)
    d = n1 * n2 * (n1 * n2 + np.einsum("...i,...i", r1, r2))
    return (
        cr
        * ((n1 + n2) / (4 * math.pi * np.where(np.abs(d) < 1e-6, np.inf, d)))[..., None]
    )


def solve(alpha, elev=0.0):
    P = panels(MAIN, MAIN_SPAN / 2) + panels(REAR, REAR_SPAN / 2)
    A, B, C = (np.array([p[i] for p in P], float) / 1000 for i in range(3))
    far = np.array([50.0, 0, 0])
    c = C[:, None]
    w = (
        seg(c, A[None], B[None])
        + seg(c, (A + far)[None], A[None])
        + seg(c, B[None], (B + far)[None])
    )
    s = np.array(
        [
            math.radians(alpha)
            + p[3].inc
            - camber_slope(p[3], p[4])
            + (math.radians(elev) if p[3] is REAR else 0)
            for p in P
        ]
    )
    g = np.linalg.solve(w[..., 2], -s)
    l = 2 * g * (B - A)[:, 1]  # lift / q
    x = (A + B)[:, 0] / 2 * 1000
    main = np.array([p[3] is MAIN for p in P])
    return l, x, main


def report():
    S = (MAIN.c0 + MAIN.chord(MAIN_SPAN / 2)) / 2 * MAIN_SPAN / 1e6
    Sr = (REAR.c0 + REAR.chord(REAR_SPAN / 2)) / 2 * REAR_SPAN / 1e6
    l0, x, m = solve(0)
    l4, _, _ = solve(4)
    dl = l4 - l0
    if dl.sum() < 0:
        raise SystemExit("sign error in lattice")
    xnp = (dl * x).sum() / dl.sum()
    return {
        "S_main": S,
        "S_rear": Sr,
        "x_np": xnp,
        "CLa": dl.sum() / (S + Sr) / math.radians(4),
        "l0": l0.sum(),
        "m0": (l0 * x).sum(),
        "dl": dl.sum() / 4,
        "dm": (dl * x).sum() / 4,
        "share": l4[m].sum() / l4.sum(),
    }


def trim(W, xcg, v, r):
    """angle of attack for lift = W and pitching imbalance as rear wing incidence change (deg)."""
    q = 0.6125 * v * v
    le, x, _m = solve(0, 1)
    l0, _, _ = solve(0)
    d = le - l0
    M = np.array([[r["dl"], d.sum()], [r["dm"], (d * x).sum()]])
    b = np.array([W / q - r["l0"], W / q * xcg - r["m0"]])
    return np.linalg.solve(M, b)


if __name__ == "__main__":
    r = report()
    print({k: round(float(v), 4) for k, v in r.items()})
    for xcg in (420, 430, 440, 450):
        print(
            xcg,
            "SM %.1f%%" % ((r["x_np"] - xcg) / 245 * 100),
            "alpha, rear wing setting change",
            trim(57, xcg, 17, r).round(2),
        )
