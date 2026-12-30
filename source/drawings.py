"""A3 drawing set from the checked geometry -> ../out/cad/drawings.pdf

Views are true projections of the CAD meshes at the printed scale.
"""

import multiprocessing as mp
import pickle

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MP
from shapely import get_parts, polygons, union_all

from check import load

A3 = (420 / 25.4, 297 / 25.4)
INK, GREY, RED = "#111820", "#66717d", "#b3202a"
DRESS = {"paint": "#eef2f6", "surface": "#d9e1ea", "tip": "#9aa5b1", "red": "#e9a5a9"}
AX = {
    "top": (1, 0, 2, 1),
    "side": (0, 2, 1, -1),
    "front": (1, 2, 0, -1),
}  # across, up, depth, sign


def outline(job):
    """Silhouette and sharp edges of one part seen along one axis."""
    v, f, view = job
    a, b, d, sg = AX[view]
    p = v[:, [a, b]]
    t = p[f]
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    ar = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-9
    n[ok] /= ln[ok, None]
    keep = np.abs(ar) > 1e-6
    keep &= n[:, d] * sg > 0
    if not keep.any():
        return None
    u = union_all(polygons(t[keep]), grid_size=0.005).buffer(0.02).buffer(-0.02)
    # edges between two faces meeting at more than 30 degrees, on the visible side
    q = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    who = np.tile(np.arange(len(f)), 3)
    o = np.lexsort((q[:, 1], q[:, 0]))
    q, who = q[o], who[o]
    s = np.flatnonzero((q[1:] == q[:-1]).all(1))
    i, j = who[s], who[s + 1]
    m = ((n[i] * n[j]).sum(1) < 0.866) & ((n[i, d] * sg > 0.02) | (n[j, d] * sg > 0.02))
    return get_parts(u), p[q[s][m]], float((v[:, d] * sg).max())


def draw(ax, parts, view, pool, lw=0.35):
    jobs = [(p["v"], p["f"], view) for p in parts]
    rs = [(r, p) for r, p in zip(pool.map(outline, jobs, chunksize=1), parts) if r]
    for (polys, seg, _), p in sorted(rs, key=lambda q: q[0][2]):
        fc = DRESS.get(p["colour"], "#c3cbd4")
        for g in polys:
            if g.is_empty or g.area < 0.05:
                continue
            vs, cs = [], []
            for ring in (g.exterior, *g.interiors):
                c = np.asarray(ring.coords)
                vs.append(c)
                cs += [MP.MOVETO] + [MP.LINETO] * (len(c) - 2) + [MP.CLOSEPOLY]
            ax.add_patch(
                PathPatch(MP(np.concatenate(vs), cs), fc=fc, ec=INK, lw=lw, zorder=2)
            )
        ax.add_collection(
            LineCollection(seg, colors=INK, linewidths=lw * 0.6, zorder=2)
        )




def page(title, no, scale, note=""):
    fig = plt.figure(figsize=A3)
    bg = fig.add_axes([0, 0, 1, 1])
    bg.set(xlim=(0, 420), ylim=(0, 297))
    bg.axis("off")
    bg.plot([10, 410, 410, 10, 10], [10, 10, 287, 287, 10], color=INK, lw=0.8)
    bg.plot([270, 270, 410], [10, 36, 36], color=INK, lw=0.8)
    bg.plot([270, 410], [23, 23], color=INK, lw=0.5)
    bg.text(273, 28, title, fontsize=11, weight="bold", color=INK)
    bg.text(273, 15, f"Scale {scale}   Dimensions in mm   A3", fontsize=8, color=INK)
    bg.text(407, 15, f"Sheet {no}", fontsize=8, ha="right", color=INK)
    if note:
        bg.text(14, 13, note, fontsize=7.5, color=GREY, va="bottom", linespacing=1.45)
    return fig, bg


def view_ax(fig, x, y, w, h, scale, cx, cy, flipx=False, flipy=False):
    """Axes placed in sheet mm, centred on model point (cx, cy) at 1:scale."""
    ax = fig.add_axes([x / 420, y / 297, w / 420, h / 297])
    hw, hh = w * scale / 2, h * scale / 2
    ax.set(xlim=(cx - hw, cx + hw), ylim=(cy - hh, cy + hh))
    if flipx:
        ax.invert_xaxis()
    if flipy:
        ax.invert_yaxis()
    ax.axis("off")
    return ax


def dim(ax, a, b, off, text=None, horiz=True):
    """Dimension between coordinates a and b, line at off, witness lines from given points."""
    (x0, y0), (x1, y1) = a, b
    k = {"color": RED, "lw": 0.45, "zorder": 50}
    if horiz:
        ax.plot([x0, x0], [y0, off], **k)
        ax.plot([x1, x1], [y1, off], **k)
        p, q, mid, rot = (x0, off), (x1, off), ((x0 + x1) / 2, off), 0
        val = abs(x1 - x0)
    else:
        ax.plot([x0, off], [y0, y0], **k)
        ax.plot([x1, off], [y1, y1], **k)
        p, q, mid, rot = (off, y0), (off, y1), (off, (y0 + y1) / 2), 90
        val = abs(y1 - y0)
    ax.annotate(
        "",
        p,
        q,
        arrowprops=dict(
            arrowstyle="<|-|>",
            color=RED,
            lw=0.45,
            shrinkA=0,
            shrinkB=0,
            mutation_scale=6,
        ),
        zorder=51,
    )
    ax.text(
        *mid,
        text or f"{val:.0f}",
        rotation=rot,
        fontsize=7.5,
        color=RED,
        ha="center",
        va="center",
        zorder=52,
        bbox={"fc": "white", "ec": "none", "pad": 0.8},
    )


def box(ps):
    lo = np.min([p["v"].min(0) for p in ps], axis=0)
    hi = np.max([p["v"].max(0) for p in ps], axis=0)
    return lo, hi


def main():
    with open("../out/mesh.pkl", "rb") as f:
        parts = pickle.load(f)["parts"]
    info = load()
    P = {p["name"]: p for p in parts}
    outer = [
        p
        for p in parts
        if (p["mat"] not in ("steel", "brass", "ply") or p["name"] == "pitot_tube")
        and not any(
            k in p["name"]
            for k in (
                "spar",
                "joiner",
                "pin",
                "insert",
                "sleeve",
                "block",
                "lip",
                "floor",
                "frame",
                "esc",
                "battery_pack",
                "battery_mat",
                "strap",
            )
        )
    ]
    lo, hi = box(parts)
    craft = box([p for p in parts if "propeller" not in p["name"]])
    span_a, span_b = P["wing_tip_R"], P["tail_tip_R"]
    with (
        mp.get_context("fork").Pool(4) as pool,
        PdfPages("../out/cad/drawings.pdf") as pdf,
    ):
        # 1 plan view
        fig, bg = page(
            "General arrangement, plan view",
            "1 of 3",
            "1:6",
            "Shown in hover, propellers at the angle used in the model.\nAll views are projected from the checked CAD.",
        )
        ax = view_ax(fig, 12, 38, 300, 246, 6, 0, 600, flipy=True)
        draw(ax, outer, "top", pool)
        s0, s1 = span_a["v"][:, 1].max(), span_b["v"][:, 1].max()
        ytip, yt = span_a["v"][:, 0].min(), span_b["v"][:, 0].max()
        dim(ax, (-s0, ytip), (s0, ytip), -60, f"{2 * s0:.0f}  main wing span")
        dim(ax, (-s1, yt), (s1, yt), 1165, f"{2 * s1:.0f}  rear wing span")
        dim(
            ax,
            (0, craft[0][0]),
            (0, craft[1][0]),
            -872,
            f"{craft[1][0] - craft[0][0]:.0f}  nose probe to tail",
            horiz=False,
        )
        dim(ax, (-310, 150), (310, 150), 40, "620  front motors")
        dim(ax, (-210, 727), (210, 727), 640, "420  rear motors")
        dim(ax, (310, 150), (210, 727), 868, "577  motor rows", horiz=False)
        g = [p["mass"] for p in info["parts"]]
        cg = info["cg"][0] if "cg" in info else 448.9
        ax.plot([0], [cg], marker="P", ms=8, mfc=RED, mec="white", zorder=60)
        ax.text(
            30,
            cg,
            f"centre of gravity, {cg:.0f} aft of nose datum",
            fontsize=7.5,
            color=RED,
            va="center",
            zorder=60,
        )
        rows = [
            ("Parts", f"{len(parts)}"),
            ("Mass, modelled parts", f"{sum(g) / 1000:.2f} kg"),
            ("Mass with 250 g for wiring", f"{sum(g) / 1000 + 0.25:.2f} kg"),
            ("Main wing chord", "268 root, 220 tip"),
            ("Rear wing chord", "210 root, 186 tip"),
            ("Wing area, both", "0.67 m²"),
            ("Motors", "4 × 3115 900 KV"),
            ("Propellers", "10×7, 2 CW + 2 CCW"),
            ("Battery", "6S3P 21700, 324 Wh"),
            ("Servos", "8 × KM1203MD class"),
            ("Tilt travel", "-5° to 105°"),
            ("Aileron, elevon travel", "±25°"),
        ]
        bg.text(318, 278, "Main data", fontsize=10, weight="bold", color=INK)
        for i, (a, b) in enumerate(rows):
            bg.text(318, 270 - 7 * i, a, fontsize=7.5, color=GREY)
            bg.text(407, 270 - 7 * i, b, fontsize=7.5, color=INK, ha="right")
            bg.plot([318, 407], [267.6 - 7 * i] * 2, color="#cfd6dd", lw=0.4)
        pdf.savefig(fig)
        plt.close(fig)

        # 2 side and front
        fig, bg = page(
            "General arrangement, side and front",
            "2 of 3",
            "1:5",
            "Seen from the left and from the front, standing on its skids, tilt units in hover.",
        )
        z0, z1 = lo[2], hi[2]
        ax = view_ax(fig, 12, 165, 396, 118, 5, 520, (z0 + z1) / 2)
        draw(ax, outer, "side", pool)
        dim(
            ax,
            (craft[0][0], 0),
            (craft[1][0], 0),
            z0 - 45,
            f"{craft[1][0] - craft[0][0]:.0f}  overall length",
        )
        dim(
            ax,
            (727, z0),
            (727, z1),
            craft[1][0] + 90,
            f"{z1 - z0:.0f}  overall height",
            horiz=False,
        )
        ax.plot([-60, 1120], [z0, z0], color=GREY, lw=0.6, ls=(0, (8, 3)))
        ax = view_ax(fig, 12, 45, 396, 110, 5, 0, (z0 + z1) / 2, flipx=True)
        draw(ax, outer, "front", pool)
        dim(ax, (-s0, 0), (s0, 0), z0 - 45, f"{2 * s0:.0f}")
        ax.plot([-860, 860], [z0, z0], color=GREY, lw=0.6, ls=(0, (8, 3)))
        pdf.savefig(fig)
        plt.close(fig)

        # 3 tilt unit
        unit = [
            p
            for p in parts
            if p["name"].startswith("front_")
            and p["name"].endswith("_L")
            and "wing_frame" not in p["name"]
        ]
        fig, bg = page(
            "Front left tilt unit",
            "3 of 3",
            "1:2",
            "Seen from the left and from the front. Right units are mirrored, rear units are the same with a 212 mm boom.  Yoke 7075-T6, boom carbon tube 20×20×1.25, arm head and saddle PA12-CF.\nMeasure the bought servo before printing the arm head: the maker does not publish its full dimensions.",
        )
        px, py, pz = (
            info["mech"]["tilt_front"]["pivot"]
            if "mech" in info
            else (150, 310, -21.09)
        )
        ax = view_ax(fig, 12, 40, 256, 244, 2, px + 72, pz + 30)
        draw(ax, unit, "side", pool, 0.5)
        top = P["front_propeller_R"]["v"][:, 2].max()
        base = P["front_motor_base_R"]["v"][:, 2].min()
        end = P["front_boom_cap_R"]["v"][:, 0].max()
        dim(ax, (px, pz), (px, base), px - 40, f"{base - pz:.1f}", horiz=False)
        dim(
            ax,
            (px, pz),
            (px, top),
            px - 146,
            f"{top - pz:.0f}  pivot to propeller top",
            horiz=False,
        )
        dim(ax, (px, pz), (end, pz), pz - 45, f"{end - px:.0f}  pivot to boom end")
        ax.plot([px], [pz], marker="+", ms=14, mec=RED, zorder=60)
        ax = view_ax(fig, 268, 40, 140, 244, 2, -py, pz + 30, flipx=True)
        draw(ax, unit, "front", pool, 0.5)
        yk = P["front_yoke_L"]["v"]
        dim(
            ax,
            (yk[:, 1].min(), pz),
            (yk[:, 1].max(), pz),
            pz - 45,
            f"{np.ptp(yk[:, 1]):.1f}  yoke width",
        )
        pdf.savefig(fig)
        plt.close(fig)
    print("3 sheets")


if __name__ == "__main__":
    main()
