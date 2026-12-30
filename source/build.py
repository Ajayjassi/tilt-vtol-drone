"""Build every part of the aircraft. Run: python3 build.py  -> writes ../out/parts.pkl"""

import json
import os
import pickle
import subprocess
import sys
import time

import cadquery as cq

import tilt
from geo import (
    V,
    Wing,
    box,
    cyl,
    extr_xz,
    fuse_body,
    fuse_halfwidth,
    rrect,
    solid,
    tube,
)
from params import (
    BOOM,
    BOOM_W,
    FRONT_PIVOT,
    FSKIN,
    GROUND,
    MAIN,
    REAR,
    REAR_PIVOT,
    SKIN,
    SV_H,
    SV_L,
    SV_SHAFT,
    SV_TAB_L,
    SV_TAB_T,
    SV_TAB_Z,
    SV_W,
)
from parts import PARTS, add, add_pair, ins_hole, insert, screw
from trimesher import props

Y, NY, Z, NZ, X = (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 0, 0)
MOTION = {}  # group -> pivot / axis data for animation and moving checks


def ck(label, s):
    """Report a boolean that went wrong."""
    if not s.isValid() or len(s.Solids()) != 1:
        print("  !", label, s.isValid(), [round(q.Volume()) for q in s.Solids()], flush=True)


def cutter(w, foil):
    """Slightly oversize copy of a wing, used to open a 0.4 mm fit around it."""
    m, p, t = foil
    k = Wing(
        w.le0 - 0.5,
        w.c0 + 1.2,
        w.le1 - 0.5,
        w.c1 + 1.2,
        w.y1,
        w.z0,
        0,
        (m, p, t + 1.0 / w.c0, 40, 0.008),
    )
    k.inc = w.inc
    return k


MCUT = cutter(MAIN, (0.03, 0.4, 0.12)).body(-140, 140)
RCUT = cutter(REAR, (0.02, 0.4, 0.11)).body(-105, 105)


# ============================================================ wings
class Spec:
    """Stations for one wing (main or rear)."""


M = Spec()
M.w, M.n, M.yc, M.ye, M.semi = MAIN, "wing", 150.0, 790.0, 825.0
M.xs, M.rs, M.ts = 372.0, 9.0, 1.0  # spar centre x, outer radius, wall
M.xa, M.ra = 458.0, 4.0
M.jy, M.py = 330.0, 215.0  # joiner and rear pin half lengths
M.surf, M.s0, M.s1, M.xh = "aileron", 480.0, 740.0, 486.0
M.ya, M.xsv = 600.0, 401.0
M.boom, M.sx = 310.0, (341.0, 405.0)
M.ribs = (151.2, 232, 272, 350, 420, 477, 552, 621, 684, 743, 788.8)
M.cribs = (52.0, 148.8)
M.post0, M.post1 = 382.6, 427.0

R = Spec()
R.w, R.n, R.yc, R.ye, R.semi = REAR, "tail", 110.0, 650.0, 675.0
R.xs, R.rs, R.ts = 940.0, 6.5, 1.0
R.xa, R.ra = 1001.0, 3.0
R.jy, R.py = 235.0, 165.0
R.surf, R.s0, R.s1, R.xh = "elevon", 330.0, 600.0, 1030.0
R.ya, R.xsv = 460.0, 965.0
R.boom, R.sx = 210.0, (917.0, 963.0)
R.ribs = (111.2, 155, 180, 240, 285, 327, 412, 481, 540, 603, 648.8)
R.cribs = (32.0, 108.8)
R.post0, R.post1 = 947.4, 990.5


def zc(s, x, y):
    a, b = s.w.z_at(x, y, SKIN)
    return (a + b) / 2


def build_wing(s):
    w, n = s.w, s.n
    zs, za = zc(s, s.xs, 0.5 * s.semi), zc(s, s.xa, 0.45 * s.semi)
    s.zs, s.za = zs, za
    outer = w.body(s.yc + 0.15, s.ye)
    inner = w.body(s.yc - 1, s.ye + 1, SKIN)
    c_outer = w.body(-s.yc + 0.15, s.yc - 0.15)
    c_inner = w.body(-s.yc - 1, s.yc + 1, SKIN)

    # --- control surface geometry
    xh, y0, y1 = s.xh, s.s0, s.s1
    hh = []
    for y in (y0, y1):
        a, b = w.z_at(xh, y)
        hh.append((a, b))
    zh = sum(a + b for a, b in hh) / 4
    s.zh = zh
    hmax = max(max(b - zh, zh - a) for a, b in hh)
    hmin = min(min(b - zh, zh - a) for a, b in hh)
    rc = 1.105 * hmax + 0.9
    s.rc = rc
    cove = cyl((xh, y0, zh), Y, rc, y1 - y0).fuse(box(xh, xh + 200, y0, y1, -80, 80))
    surf = w.body(y0 + 0.8, y1 - 0.8).intersect(
        box(xh, xh + 200, y0 - 5, y1 + 5, -80, 80)
    )
    surf = surf.fuse(cyl((xh, y0 + 0.8, zh), Y, hmin - 0.15, y1 - y0 - 1.6))
    nf = 7
    pitch = (y1 - y0) / nf
    fing = [(y0 + pitch * (i + 0.5) - 8, y0 + pitch * (i + 0.5) + 8) for i in range(nf)]
    rk = min(4.0, hmin - 1.2)
    for a, b in fing:
        surf = surf.cut(box(xh - 20, xh + rk + 1.2, a - 0.5, b + 0.5, -80, 80))
    surf = surf.cut(cyl((xh, y0 - 1, zh), Y, 1.05, y1 - y0 + 2))
    rod = cyl((xh, y0 + 1, zh), Y, 1.0, y1 - y0 - 2)
    # hinge web with fingers, inside the wing skin
    wx = xh - rc - 6
    web = inner.intersect(box(wx, xh - rc * 0.55, y0 + 0.1, y1 - 0.1, -80, 80))
    web = web.cut(cyl((xh, y0, zh), Y, rc, y1 - y0))
    web = web.cut(box(wx - 1, wx + 1.0, y0 - 1, y1 + 1, -80, 80))
    for a, b in fing:
        f = box(xh - rc - 3, xh, a, b, zh - rk, zh + rk).fuse(
            cyl((xh, a, zh), Y, rk, b - a)
        )
        web = web.fuse(f)
    web = web.cut(cyl((xh, y0 - 1, zh), Y, 1.05, y1 - y0 + 2))
    s.wx = wx + 0.9
    print(s.n, 'surface', rc, hmin, flush=True)

    # --- control servo bay (opening in the lower skin)
    ya = s.ya
    ox0, ox1, oy0, oy1 = s.post0 + 1.0, s.post1 + 3, ya - 37, ya + 9
    zsv = zc(s, s.xsv + 8, ya - 18) - 0.2
    arm_l = 21.0 if s is M else 17.0
    S0 = (s.xsv, ya, zsv)
    s.arm_l = arm_l
    opening = box(ox0, ox1, oy0, oy1, -100, zsv - 2)
    skin = outer.cut(inner)
    ck('cut', skin)
    skin = skin.cut(cove)
    ck('cove', skin)
    skin = skin.cut(opening)
    ck('opening', skin)
    lb = box(ox0 - 3.5, ox1 + 3.5, oy0 - 5, oy1 + 5, -100, zsv - 2)
    lip = w.body(oy0 - 8, oy1 + 8, SKIN + 0.05).intersect(lb)
    lip = lip.cut(w.body(oy0 - 9, oy1 + 9, SKIN + 1.4))
    lip = lip.cut(box(ox0 + 3.6, ox1 - 3.6, oy0 + 4, oy1 - 4, -100, 100))
    tray = w.body(oy0 + 0.3, oy1 - 0.3).cut(w.body(oy0 - 1, oy1 + 1, SKIN))
    tray = tray.intersect(box(ox0 + 0.3, ox1 - 0.3, oy0, oy1, -100, zsv - 2))
    case_bot = ya - 6.0 - SV_H
    tab = case_bot + SV_TAB_Z
    x0c, x1c = s.xsv - SV_SHAFT, s.xsv - SV_SHAFT + SV_L
    tx0 = (x0c + x1c) / 2 - SV_TAB_L / 2
    tx1 = tx0 + SV_TAB_L
    in_lo = w.body(oy0 - 1, oy1 + 1, SKIN - 0.4)
    for a, b in (
        (max(ox0 + 3.9, tx0 - 1.2), x0c - 0.3),
        (x1c + 0.3, min(ox1 - 3.9, tx1 + 1.2)),
    ):
        tray = tray.fuse(
            in_lo.intersect(box(a, b, tab - 9, tab - 0.02, -100, zsv + SV_W / 2))
        )
    sx, sz = 6.5 + arm_l * 0.55, 3.0
    tray = tray.cut(box(s.xsv - sx, s.xsv + sx, ya - sz, ya + sz, -100, zsv))
    tray = solid(tray)
    sv = box(x0c, x1c, case_bot, case_bot + SV_H, zsv - SV_W / 2, zsv + SV_W / 2)
    sv = cq.Workplane(sv).edges("|Y").fillet(1).val()
    sv = sv.fuse(box(tx0, tx1, tab, tab + SV_TAB_T, zsv - SV_W / 2, zsv + SV_W / 2))
    xt = ((tx0 + x0c) / 2 + 0.1, (tx1 + x1c) / 2 - 0.1)
    scr = []
    for x in xt:
        for dz in (-3, 3):
            sv = sv.cut(cyl((x, tab - 1, zsv + dz), Y, 1.1, 5))
            if dz < 0:
                tray = tray.cut(cyl((x, tab - 8, zsv + dz), Y, 0.8, 9))
                scr.append(
                    cyl((x, tab - 6, zsv + dz), Y, 0.79, 8.2).fuse(
                        cyl((x, tab + 2.2, zsv + dz), Y, 1.3, 1.2)
                    )
                )
    sv = sv.fuse(cyl((s.xsv, case_bot + SV_H - 1, zsv), Y, 2.5, 5.5)).cut(
        cyl((s.xsv, ya - 8, zsv), Y, 1.02, 14)
    )
    lsc = []
    for x in (ox0 + 1.9, ox1 - 1.9):
        for y in (oy0 + 2.2, oy1 - 2.2):
            zl = w.z_at(x, y)[0]
            hole = cyl((x, y, zl - 2), Z, 1.05, 6)
            tray, lip = tray.cut(hole), lip.cut(hole)
            lsc.append(
                cyl((x, y, zl - 0.7), Z, 1.0, 3.6).fuse(
                    cyl((x, y, zl - 1.5), Z, 1.8, 0.8)
                )
            )
    tag = s.surf
    add_pair(
        f"{tag}_servo", sv, "buy", mass=23.0, colour="servo", note="KM1203MD class"
    )
    add_pair(f"{tag}_servo_tray", tray, "pa12", colour="paint")
    add_pair(f"{tag}_tray_lip", lip, "cfplate")
    for i, q in enumerate(scr):
        add_pair(f"{tag}_servo_screw{i + 1}", q, "steel", note="M1.6x8")
    for i, q in enumerate(lsc):
        add_pair(f"{tag}_tray_screw{i + 1}", q, "steel", note="M2x4")

    # --- linkage: a parallelogram, so the surface turns exactly as far as the arm
    a1 = tilt.slot_profile(4.6, 2.6, arm_l, -1.2, 1.2).fuse(
        cyl((0, -5.0, 0), Y, 4.0, 4.0)
    )
    a1 = (
        a1.cut(cyl((0, -6, 0), Y, 2.52, 4.6))
        .cut(cyl((0, -6, 0), Y, 1.05, 10))
        .cut(cyl((0, -3, arm_l), Y, 0.8, 6))
    )
    for q in (0.4, 0.68):
        a1 = a1.cut(cyl((0, -3, arm_l * q), Y, 0.8, 6))
    a1 = a1.rotate(V(0, 0, 0), V(0, 1, 0), 180).translate(V(*S0))
    add_pair(
        f"{tag}_servo_arm",
        a1,
        "alred",
        f"arm_{tag}",
        note="Spline to suit the bought servo",
    )
    asc = cyl((s.xsv, ya - 5, zsv), Y, 1.0, 6.2).fuse(
        cyl((s.xsv, ya + 1.2, zsv), Y, 1.9, 1.2)
    )
    add_pair(f"{tag}_arm_screw", asc, "steel", f"arm_{tag}", note="M2x6")
    hb = (xh, zh - arm_l)
    zlo = w.z_at(xh + 9, ya)[0]
    zlo2 = w.z_at(xh + 26, ya)[0]
    horn = extr_xz(
        [
            (hb[0] - 2.4, hb[1] - 2.2),
            (hb[0] + 2.6, hb[1] - 2.2),
            (xh + 26, zlo2 - 1),
            (xh + 26, zlo2 + 3),
            (xh + 7, zlo + 4.0),
            (xh + 7, zlo - 1),
            (hb[0] - 2.4, hb[1] + 2.4),
        ],
        ya - 1.0,
        ya + 1.0,
    )
    horn = horn.cut(cyl((hb[0], ya - 3, hb[1]), Y, 0.8, 6))
    surf = surf.cut(horn)  # bonded into a slot
    add_pair(f"{tag}_horn", horn, "cfplate", f"surf_{tag}")
    # pushrod: ball links clip on ball studs on the outboard face
    pa, pb = (s.xsv, zsv - arm_l), hb
    for nm, (bx, bz), g in (("arm", pa, "arm"), ("horn", pb, "surf")):
        yf = 1.2 if nm == "arm" else 1.0
        st = cyl((bx, ya + yf, bz), Y, 1.3, 1.0).fuse(
            cq.Solid.makeSphere(1.9, V(bx, ya + 3.4, bz), V(0, 0, 1), -90, 90, 360)
        )
        st = st.fuse(cyl((bx, ya - yf - 0.9, bz), Y, 0.78, 2 * yf + 1.6))
        add_pair(f"{tag}_{nm}_ball", st, "steel", f"{g}_{tag}", note="M1.6 ball stud")
    d = V(pb[0] - pa[0], 0, pb[1] - pa[1])
    L, u = d.Length, d.normalized()
    P = V(pa[0], ya + 3.4, pa[1])
    Q = V(pb[0], ya + 3.4, pb[1])
    rodl = cq.Solid.makeCylinder(0.95, L - 13, P + u * 6.5, u)
    links = []
    for c, sg in ((P, 1), (Q, -1)):
        k = cyl((c.x, c.y - 1.5, c.z), Y, 3.2, 3.0).fuse(
            cq.Solid.makeCylinder(1.9, 12, c, u * sg)
        )
        k = k.cut(cq.Solid.makeSphere(1.95, c, V(0, 0, 1), -90, 90, 360)).cut(
            cq.Solid.makeCylinder(1.0, 14, c, u * sg)
        )
        k = k.cut(cyl((c.x, c.y - 2.5, c.z), Y, 1.55, 5))
        links.append(solid(k))
    add_pair(
        f"{tag}_pushrod", rodl, "steel", f"rod_{tag}", note=f"M2 rod, {L - 13:.0f} mm"
    )
    add_pair(f"{tag}_link_a", links[0], "pa12b", f"rod_{tag}", note="M2 ball link")
    add_pair(f"{tag}_link_b", links[1], "pa12b", f"rod_{tag}", note="M2 ball link")
    MOTION[tag] = {"hinge": [xh, ya, zh], "servo": [s.xsv, ya, zsv], "arm": arm_l}

    add_pair(tag, surf, "core", f"surf_{tag}", colour="surface")
    add_pair(f"{tag}_hinge_rod", rod, "cfrod")
    add_pair(f"{tag}_hinge_web", web, "pa12", colour="paint")

    # --- spars, joiner, pins
    spar = tube((s.xs, s.yc + 0.2, zs), Y, s.rs, s.rs - s.ts, s.ye - s.yc - 1.2)
    aux = tube((s.xa, s.yc + 0.2, za), Y, s.ra, s.ra - 0.75, s.ye - s.yc - 1.2)
    cs = tube((s.xs, -s.yc + 0.2, zs), Y, s.rs, s.rs - s.ts, 2 * s.yc - 0.4)
    ca = tube((s.xa, -s.yc + 0.2, za), Y, s.ra, s.ra - 0.75, 2 * s.yc - 0.4)
    ri = s.rs - s.ts - 0.05
    jw = 1.5
    join = tube((s.xs, -s.jy, zs), Y, ri, ri - jw, 2 * s.jy)
    pin = tube((s.xa, 2 * s.yc - s.py, za), Y, s.ra - 0.8, 1.0, 2 * (s.py - s.yc))
    ylock = s.yc + 24
    lockz = w.z_at(s.xs, ylock)[0]
    plug = cyl((s.xs, ylock - 9, zs), Y, ri - jw - 0.05, 18)
    drill = cyl((s.xs, ylock, lockz - 3), Z, 1.6, zs - lockz + 7)
    plug = plug.cut(cyl((s.xs, ylock, zs - 20), Z, 1.52, 24))
    spar, join = spar.cut(drill), join.cut(drill).cut(drill.mirror("XZ", V(0, 0, 0)))

    # --- blocks
    def block(x0, x1, ya0, ya1):
        b = w.body(ya0, ya1, SKIN + 0.05).intersect(box(x0, x1, ya0 - 5, ya1 + 5, -80, 80))
        return b.cut(cyl((s.xs, -900, zs), Y, s.rs + 0.1, 1800)).cut(
            cyl((s.xa, -900, za), Y, s.ra + 0.1, 1800)
        )

    lock = block(s.xs - s.rs - 4, s.xs + s.rs + 4, ylock - 8, ylock + 8).cut(
        drill
    )
    ls = cyl((s.xs, ylock, lockz - 0.2), Z, 1.5, zs - lockz + 3.0).fuse(
        cyl((s.xs, ylock, lockz - 2.2), Z, 2.8, 2.0)
    )
    holes = [cyl((s.xs, ylock, lockz - 3), Z, 1.7, 8)]
    add_pair(f"{n}_lock_block", lock, "pa12")
    add_pair(f"{n}_lock_plug", plug, "al")
    add_pair(f"{n}_lock_screw", ls, "steel", note="M3 button head")

    # boom hardpoints with inserts, screwed from below through the saddle
    s.bolts = []
    for i, x in enumerate(s.sx):
        half = 12 if s is M else 9
        b = block(x - half, x + half, s.boom - 23, s.boom + 23)
        b = b.cut(box(x - half + 2.5, x + half - 2.5, s.boom - 9, s.boom + 9, -80, 80))
        for y in (s.boom - 16.5, s.boom + 16.5):
            zl = w.z_at(x, y)[0]
            zi = zl + SKIN + 0.2
            b = b.cut(ins_hole((x, y, zi - 1), Z, 4, 8.1))
            holes.append(cyl((x, y, zl - 4), Z, 2.2, 8))
            add_pair(
                f"{n}_boom_insert{i}{'a' if y < s.boom else 'b'}",
                insert((x, y, zi), Z, 4, 7),
                "brass",
                note="M4x7",
            )
            s.bolts.append((x, y, zl))
        add_pair(f"{n}_boom_block{i + 1}", b, "pa12")

    # --- ribs
    tubes = [
        cyl((s.xs, -900, zs), Y, s.rs + 0.1, 1800),
        cyl((s.xa, -900, za), Y, s.ra + 0.1, 1800),
    ]

    def rib(y):
        r = w.body(y - 1.0, y + 1.0, SKIN + 0.05)
        for t in tubes:
            r = r.cut(t)
        x0 = w.le(y)
        for a, b in (
            (x0 + 14, s.xs - s.rs - 5),
            (s.xs + s.rs + 5, s.xa - s.ra - 5),
            (s.xa + s.ra + 5, x0 + 0.86 * w.chord(y)),
        ):
            x = a
            while True:
                zl, zu = w.z_at(x + 6, y, SKIN)
                rad = min((zu - zl) / 2 - 3.0, 8.0)
                if rad < 2.2 or x + 2 * rad > b:
                    break
                r = r.cut(cyl((x + rad, y - 5, (zl + zu) / 2), Y, rad, 10))
                x += 2 * rad + 4.0
        return r

    for i, y in enumerate(s.ribs):
        r = rib(y)
        if y0 - 1 < y < y1 + 1:
            r = r.cut(box(s.wx - 0.1, xh + 200, y0, y1, -80, 80))
        add_pair(f"{n}_rib{i + 1:02d}", r, "cfplate" if i == 0 else "ply", note="2 mm")
    for i, y in enumerate(s.cribs):
        add_pair(f"{n}_centre_rib{i + 1}", rib(y), "cfplate", note="2 mm")

    # --- centre section mount blocks: (x, y) screws from the top into the body
    c_skin = c_outer.cut(c_inner)
    s.mounts = []
    mnt = (
        [(341.0, 36.0), (341.0, -36.0), (511.0 - 12, 36.0), (511.0 - 12, -36.0)]
        if s is M
        else [(918.0, 0.0), (985.0, 0.0)]
    )
    for i, (x, y) in enumerate(mnt):
        zl, zu = w.z_at(x, y)
        b = block(x - 8, x + 8, y - 8, y + 8).cut(cyl((x, y, -60), Z, 4.05, 120))
        sl = tube((x, y, zl + 0.1), Z, 4.0, 2.15, zu - zl - 3.0)
        c_skin = c_skin.cut(cyl((x, y, zl - 3), Z, 4.05, zu - zl + 6))
        add(f"{n}_mount_block{i + 1}", b, "pa12")
        add(f"{n}_mount_sleeve{i + 1}", sl, "al")
        s.mounts.append((x, y, zl, zu - 2.88))
    s.caps = []
    cap = [(430.0, 36.0), (430.0, -36.0)] if s is M else [(966.0, 0.0)]
    for i, (x, y) in enumerate(cap):
        zu = w.z_at(x, y)[1]
        b = block(x - 7, x + 7, y - 7, y + 7).cut(
            ins_hole((x, y, zu - SKIN + 0.6), NZ, 3, 6.6)
        )
        c_skin = c_skin.cut(cyl((x, y, zu - 4), Z, 1.7, 8))
        add(f"{n}_cap_block{i + 1}", b, "pa12")
        add(
            f"{n}_cap_insert{i + 1}",
            insert((x, y, zu - SKIN - 0.3), NZ, 3, 5.7),
            "brass",
            note="M3x5.7",
        )
        s.caps.append((x, y, zu))
    if s is M:  # wiring passes down into the body
        c_skin = c_skin.cut(cyl((415, 0, -40), Z, 9, 40))
    add(f"{n}_centre_skin", c_skin, "skin")
    add(f"{n}_joiner", join, "cftube")
    add(f"{n}_centre_spar", cs, "cftube")
    add(f"{n}_centre_aux_spar", ca, "cftube")
    add_pair(f"{n}_spar", spar, "cftube")
    add_pair(f"{n}_aux_spar", aux, "cftube")
    add_pair(f"{n}_aux_pin", pin, "cftube")

    # --- motor lead pass-through from the boom, then the tip
    skin = skin.cut(*holes)
    ck("holes", skin)
    add_pair(f"{n}_skin", skin, "skin")
    c = w.chord(s.ye)
    le = w.le(s.ye)
    ws = [w.wire(s.ye + 0.2)]
    for f, k in ((0.35, 0.965), (0.68, 0.87), (0.9, 0.72), (1.0, 0.52)):
        y = s.ye + 0.2 + f * (s.semi - s.ye - 0.2)
        cc = c * k
        # raked, rounded tip that keeps the trailing edge nearly straight
        ww = Wing(
            le + (c - cc) * 0.86,
            cc,
            0,
            cc,
            1e9,
            w.z0 + (1 - k) * 3,
            0,
            (0.02, 0.4, 0.115 * (0.55 + 0.45 * k)),
        )
        ww.inc = w.inc
        ww.le1 = ww.le0
        ws.append(ww.wire(y))
    tip = cq.Solid.makeLoft(ws, False)
    add_pair(f"{n}_tip", tip, "tip")


# ============================================================ tilt units and booms
def build_tilt(s, pivot, name):
    px, py = pivot
    x_end = s.sx[1] + (32 if s is M else 24)
    x_beg = px + 48.2
    lows = [
        s.w.z_at(x, py + d)[0]
        for x in range(int(s.sx[0]) - 12, int(x_end) + 1, 4)
        for d in (-10, 10)
    ]
    zb = min(lows) - 1.6 - BOOM / 2
    s.zb = zb
    MOTION[f"tilt_{name}"] = {"pivot": [px, py, zb]}
    d = V(px, py, zb)
    for n, shp, m, g, k in tilt.unit():
        grp = {"fixed": "fixed", "tilt": f"tilt_{name}", "prop": f"prop_{name}"}[g]
        add_pair(f"{name}_{n}", shp.translate(d), m, grp, **k)
    # boom
    b = rrect(x_beg, x_end, BOOM, BOOM, 1.5, py, zb).cut(
        rrect(x_beg - 1, x_end + 1, BOOM - 2 * BOOM_W, BOOM - 2 * BOOM_W, 0.8, py, zb)
    )
    b = b.cut(cyl((px + 63, py - 20, zb), Y, 1.6, 40))
    for i in range(3):  # cooling slots over and under the speed controller
        x = px + 88 + 13 * i
        b = b.cut(box(x, x + 6, py - 4, py + 4, zb - 15, zb + 15))
    b = b.cut(box(s.sx[1] + 14, s.sx[1] + 26, py - 5, py + 5, zb, zb + 15))
    esc = box(px + 86, px + 122, py - 7.7, py + 7.7, zb - 2.8, zb + 2.8)
    pad = [
        box(px + 90, px + 118, py - 8.4, py + 8.4, zb - 5.2, zb - 2.85).cut(
            box(px + 94, px + 114, py - 6, py + 6, zb - 9, zb + 9)
        )
    ]
    add_pair(
        f"{name}_boom",
        b,
        "cftube",
        note=f"20x20x{BOOM_W} square, {x_end - x_beg:.0f} mm",
    )
    add_pair(
        f"{name}_esc", esc, "buy", mass=9.0, colour="pcb", note="Holybro Tekko32 F4 45A"
    )
    add_pair(f"{name}_esc_pad", pad[0], "tpu")
    hw = BOOM / 2 - BOOM_W - 0.1
    cp = rrect(x_end - 8, x_end + 0.5, 2 * hw, 2 * hw, 0.5, py, zb).fuse(
        rrect(x_end + 0.05, x_end + 3, BOOM, BOOM, 1.5, py, zb)
    )
    cp = cp.cut(cyl((x_end - 9, py, zb), X, 3, 14))
    add_pair(f"{name}_boom_cap", cp, "pa12b")
    s1 = screw((px + 63, py + BOOM / 2, zb), NY, 3, 25)
    add_pair(f"{name}_boom_cross_screw", s1, "steel", note="M3x25")
    nut = (
        cq.Workplane(
            cq.Plane(origin=(px + 63, py - BOOM / 2 - 2.5, zb), normal=(0, 1, 0))
        )
        .polygon(6, 6.35)
        .extrude(2.5)
        .val()
    )
    add_pair(
        f"{name}_boom_cross_nut",
        nut.cut(cyl((px + 63, py - 20, zb), Y, 1.52, 40)),
        "steel",
        note="M3 thin nut",
    )

    # saddle
    x0, x1 = s.sx[0] - (13 if s is M else 9), s.sx[1] + (13 if s is M else 11)
    w_out = cutter(s.w, (0.03, 0.4, 0.12) if s is M else (0.02, 0.4, 0.11)).body(
        py - 40, py + 40
    )
    top = s.w.z0 - 1
    sd = box(x0, x1, py - 12.6, py + 12.6, zb - BOOM / 2 - 2.6, top)
    for x in s.sx:
        sd = sd.fuse(box(x - 7, x + 7, py - 22.5, py + 22.5, zb - 3, top))
    if s is R:
        for x in s.sx:
            sd = sd.fuse(box(x - 5, x + 5, py - 20, py + 20, zb - BOOM / 2 - 2.6, zb))
    sd = sd.cut(w_out).cut(rrect(x0 - 1, x1 + 1, BOOM + 0.2, BOOM + 0.2, 1.4, py, zb))
    for x in range(int(x0) + 22, int(x1) - 20, 14):
        if all(abs(x - q) > 14 for q in s.sx):
            sd = sd.cut(box(x - 4, x + 4, py - 7, py + 7, zb - 30, zb))
    i = 0
    for x, y, zl in s.bolts:
        i += 1
        zhd = zb - 3 + 3.2
        sd = sd.cut(cyl((x, y, zb - 30), Z, 2.15, 60)).cut(
            cyl((x, y, zb - 30), Z, 3.7, 30 + 0.2)
        )
        L = 5 * round((zl + SKIN + 6 - zhd) / 5 + 0.2)
        L = min(L, zl + SKIN + 0.2 + 8 - zhd)
        add_pair(
            f"{name}_saddle_screw{i}",
            screw((x, y, zhd), Z, 4, L),
            "steel",
            note=f"M4x{L:.0f}",
        )
    if s is R:
        build_skid(sd, name, py, zb, s)
    else:
        add_pair(f"{name}_saddle", sd, "pa12")


def d_loop(x0, x1, zt, zb, t0, y, wid, lean):
    """D-shaped landing loop in the xz plane."""

    def prof(k):
        xa, xb = x0 + k, x1 - k
        zz0, zz1 = zt - (k if k else 0), zb + k
        r = min(16, (xb - xa) / 3)
        wp = (
            cq.Workplane("XZ", origin=(0, y + wid / 2, 0))
            .polyline([(xa, zz0), (xb, zz0), (xb - lean, zz1), (xa + lean * 0.6, zz1)])
            .close()
            .extrude(wid)
        )
        return wp.edges("|Y").edges("<Z").fillet(r).val()

    return prof(0).cut(prof(t0))


def build_skid(sd, name, py, zb, s):
    zt = zb - BOOM / 2 - 2.65
    xa, xb = s.sx[0] - 6, s.sx[1] + 6
    sk = d_loop(xa, xb, zt - 3, GROUND + 3, 7, py, 9, 9)
    sk = sk.fuse(box(xa, xb, py - 20, py + 20, zt - 4, zt))
    foot_z = GROUND + 3
    n = 0
    for x in (s.sx[0], s.sx[1]):
        for y in (py - 10.0, py + 10.0):
            n += 1
            # thread into the web under the saddle floor
    n = 0
    for x in s.sx:
        for y in (py - 13.4, py + 13.4):
            n += 1
            hole = cyl((x, y, zt - 10), Z, 1.65, 30)
            sk = sk.cut(hole)
            sd = sd.cut(
                ins_hole((x, y, zt - 0.01), Z, 3, 5.8).intersect(
                    box(x - 9, x + 9, y - 9, y + 9, zt - 1, zt + 9)
                )
            )
            add_pair(
                f"skid_insert{n}",
                insert((x, y, zt + 0.06), Z, 3, 5.7),
                "brass",
                note="M3x5.7",
            )
            add_pair(
                f"skid_screw{n}", screw((x, y, zt - 4), Z, 3, 9), "steel", note="M3x9"
            )
    add_pair(f"{name}_saddle", sd, "pa12")
    add_pair("rear_skid", sk, "pa12")
    xf0, xf1 = xa + 0.6 * 9 + 13, xb - 9 - 13
    ft = box(xf0, xf1, py - 5.5, py + 5.5, foot_z - 3, foot_z - 0.02)
    add_pair(
        "rear_skid_foot", cq.Workplane(ft).edges("|Y and <Z").fillet(2).val(), "tpu"
    )


# ============================================================ fuselage
def build_fuselage():
    outer, inner = fuse_body(), fuse_body(FSKIN)
    shell = outer.cut(inner)
    hb = lambda a, b, z0, z1: box(a, b, -200, 200, z0, z1)
    lower = shell.intersect(hb(-10, 1200, -200, 0)).fuse(
        shell.intersect(hb(-10, 108, -5, 100))
    )
    lower = lower.cut(MCUT).cut(RCUT)
    uppers = {
        "battery_hatch": shell.intersect(hb(108.3, 284.7, 0.15, 100)),
        "wing_fairing": shell.intersect(hb(285.0, 576.0, 0.15, 100)),
        "rear_deck": shell.intersect(hb(576.3, 868.0, 0.15, 100)),
        "tail_cap": shell.intersect(hb(868.3, 1090, 0.15, 100)),
    }
    for k in uppers:
        uppers[k] = uppers[k].cut(MCUT).cut(RCUT)

    # lip that locates the hatch and deck
    lipb = fuse_body(FSKIN + 0.4).cut(fuse_body(FSKIN + 2.0))
    lips = {"battery_hatch": (113, 281), "rear_deck": (580, 864)}
    side = {"battery_hatch": (140, 255), "rear_deck": (606, 820)}
    for k, (a, b) in lips.items():
        lp = lipb.intersect(hb(a, b, -10, 7.5))
        halves = [q for q in lp.Solids() if q.Volume() > 200]
        right = max(halves, key=lambda q: q.Center().y)
        for x in side[k]:
            yo = fuse_halfwidth(x, 3.6)
            yi = yo - FSKIN - 1.0
            right = right.fuse(
                cyl((x, yi - 6.2, 3.6), Y, 3.6, 6.2)
                .intersect(fuse_body(FSKIN + 0.4))  # follow the skin, which leans in
                .cut(
                    cyl((x, yi - 10, 3.6), Y, 0.2, 1)
                )
            )
            right = right.cut(cyl((x, yi - 8, 3.6), Y, 1.06, 20))
            for sg in (1, -1):
                uppers[k] = uppers[k].cut(
                    cyl((x, sg * (yo - 6), 3.6), (0, sg, 0), 1.35, 12)
                )
            scw = cyl((x, yo - 9.2, 3.6), Y, 1.05, 9.4).fuse(
                cyl((x, yo + 0.05, 3.6), Y, 2.4, 1.4)
            )
            add_pair(f"{k}_screw_x{x}", scw, "steel", note="M2.5x8 thread-forming")
            uppers[k] = (
                uppers[k]
                .cut(cyl((x, yo - 0.5, 3.6), Y, 2.6, 8))
                .cut(cyl((x, -yo + 0.5, 3.6), NY, 2.6, 8))
            )
        add_pair(f"{k}_lip", right, "pa12")

    # frames
    def frame(x, t, z1, hole):
        f = fuse_body(FSKIN + 0.08).intersect(hb(x, x + t, -200, z1)).cut(MCUT)
        h = (
            cq.Workplane("YZ", origin=(x - 1, 0, (hole[2] + hole[3]) / 2))
            .rect(hole[1] - hole[0], hole[3] - hole[2])
            .extrude(t + 2)
            .edges("|X")
            .fillet(9)
            .val()
        )
        return f.cut(h)

    fz = -72.0
    f1, f2 = 328.0, 486.0
    frames = {
        "nose_frame": frame(114, 2.5, -10.5, (-30, 30, -62, -22)),
        "front_wing_frame": frame(f1, 2.5, -1.0, (-24, 24, -64, -22)),
        "rear_wing_frame": frame(f2, 2.5, -1.0, (-24, 24, -64, -22)),
        "aft_frame": frame(640, 2.5, -10.5, (-26, 26, -58, -20)),
    }
    floor = fuse_body(FSKIN + 0.08).intersect(hb(110.5, 646, fz, fz + 2))
    for x in (180, 280):  # strap slots
        for y in (-43, 43):
            floor = floor.cut(box(x - 11, x + 11, y - 1.8, y + 1.8, fz - 1, fz + 3))
    for x in (380, 420, 460, 540, 590):
        floor = floor.cut(cyl((x, 48 if x < 500 else 36, fz - 1), Z, 6, 4)).cut(
            cyl((x, -48 if x < 500 else -36, fz - 1), Z, 6, 4)
        )
    fw = {}
    for k, x in (("nose_frame", 114), ("front_wing_frame", f1), ("rear_wing_frame", f2), ("aft_frame", 640)):
        fw[k] = min(fuse_halfwidth(q, fz + 1, FSKIN) for q in (x, x + 2.5)) - 7
        for sg in (1, -1):
            a, b = sorted((sg * (fw[k] - 0.1), sg * 100))
            floor = floor.cut(box(x - 0.1, x + 2.6, a, b, fz - 1, fz + 3))
    slot = floor
    for k, f in frames.items():
        add(k, f.cut(box(100, 700, -fw[k], fw[k], fz - 0.05, fz + 2.05)), "cfplate", note="2.5 mm")
    add(
        "equipment_floor",
        slot,
        "cfplate",
        note="2 mm carbon/foam panel",
        mass=props(slot)[0] / 1000 * 0.6,
    )

    # wing mounting blocks behind each frame
    for i, (x, y, _zl, zt) in enumerate(M.mounts):
        fx = f1 if x < 400 else f2
        b = box(fx + 2.55, fx + 22, y - 9, y + 9, -30, MAIN.z_at(fx + 12, y)[0] + 4).cut(MCUT)
        zb0 = MAIN.z_at(x, y)[0] - 0.9
        b = b.cut(ins_hole((x, y, zb0), NZ, 4, 8)).cut(cyl((x, y, zb0 - 1), Z, 2.9, 20))
        fr = cq.Workplane(solid(b)).edges("|Y and <Z").fillet(5).val()
        add(f"wing_support{i + 1}", fr, "pa12")
        add(
            f"wing_support_insert{i + 1}",
            insert((x, y, zb0 - 0.1), NZ, 4, 7),
            "brass",
            note="M4x7",
        )
        L = zt - zb0 + 8
        add(
            f"wing_bolt{i + 1}",
            screw((x, y, zt), NZ, 4, L),
            "steel",
            note=f"M4x{L:.0f}",
        )

    # tail block
    tb = fuse_body(FSKIN + 0.08).intersect(hb(903, 1004, -60, 6)).cut(RCUT)
    tb = tb.cut(box(930, 972, -60, 60, -60, 60).intersect(fuse_body(FSKIN + 3.5)))
    for i, (x, y, _zl, zt) in enumerate(R.mounts):
        zb0 = REAR.z_at(x, y)[0] - 0.9
        tb = tb.cut(ins_hole((x, y, zb0), NZ, 4, 8)).cut(
            cyl((x, y, zb0 - 1), Z, 2.9, 20)
        )
        add(
            f"tail_insert{i + 1}",
            insert((x, y, zb0 - 0.1), NZ, 4, 7),
            "brass",
            note="M4x7",
        )
        L = zt - zb0 + 8
        add(
            f"tail_bolt{i + 1}",
            screw((x, y, zt), NZ, 4, L),
            "steel",
            note=f"M4x{L:.0f}",
        )
    add("tail_block", tb, "pa12")

    # cap bosses
    for s, key in ((M, "wing_fairing"), (R, "tail_cap")):
        for i, (x, y, zu) in enumerate(s.caps):
            boss = (
                fuse_body(FSKIN - 0.5)
                .intersect(cyl((x, y, zu - 6), Z, 5.0, 40))
                .cut(MCUT if s is M else RCUT)
            )
            up = [q for q in boss.Solids() if q.Center().z > zu - 1]
            top = max(q.BoundingBox().zmax for q in up)
            for q in up:
                uppers[key] = uppers[key].fuse(q)
            zh = top - 1.9
            uppers[key] = (
                uppers[key]
                .cut(cyl((x, y, zu - 9), Z, 1.65, 60))
                .cut(cyl((x, y, zh), Z, 3.0, 40))
            )
            L = zh - (zu - SKIN - 0.3) + 5
            add(
                f"{key}_screw{i + 1}",
                screw((x, y, zh), NZ, 3, L),
                "steel",
                note=f"M3x{L:.0f}",
            )

    # GPS cover on the fairing
    zg = 36.2
    gx = 385.0
    uppers["wing_fairing"] = uppers["wing_fairing"].cut(cyl((gx, 0, 28), Z, 21.2, 40))
    zb = MAIN.z_at(gx, 0)[1] + 0.4
    dome = cq.Solid.makeSphere(58, V(gx, 0, zg + 7 - 58), V(0, 0, 1), -90, 90, 360)
    dome = dome.cut(
        cq.Solid.makeSphere(56.6, V(gx, 0, zg + 7 - 58), V(0, 0, 1), -90, 90, 360)
    )
    dome = dome.intersect(cyl((gx, 0, zb + 2.0), Z, 20.8, 40)).fuse(
        tube((gx, 0, zb + 2.0), Z, 20.8, 19.4, zg + 2.0 - zb - 2.0)
    )
    add("gps_cover", dome, "pc")
    gb = cyl((gx, 0, zb + 0.6), Z, 20.8, 1.3).cut(MCUT)
    add("gps_base", gb, "pa12b")
    add(
        "gps_module",
        box(gx - 12.5, gx + 12.5, -12.5, 12.5, zb + 2.0, zb + 8.5),
        "buy",
        mass=18,
        colour="pcb",
        note="M10 GNSS with compass",
    )

    # --- lower shell openings and equipment
    gx, gz = 74.0, -121.0
    lower = lower.cut(cyl((gx, 0, -140), Z, 33, 63))
    plate = fuse_body(FSKIN + 0.08).intersect(hb(36, 113, -78.0, -76.0))
    mountpad = [(gx - 22, 0), (gx + 22, 0), (gx, 22), (gx, -22)]
    plate = plate.cut(cyl((gx, 0, -90), Z, 9, 30))
    for a, b in mountpad:
        plate = plate.cut(cyl((a, b, -90), Z, 2.0, 30))
    add("gimbal_plate", plate, "cfplate", note="2 mm")
    ring = cyl((gx, 0, -86), Z, 26, 2).cut(cyl((gx, 0, -90), Z, 9, 30))
    for a, b in mountpad:
        ring = ring.cut(cyl((a, b, -90), Z, 2.0, 30))
    add("gimbal_top_plate", ring, "cfplate", note="2 mm")
    for i, (a, b) in enumerate(mountpad):
        g = (
            cyl((a, b, -83.95), Z, 4.0, 5.9)
            .fuse(cyl((a, b, -88.0), Z, 1.95, 14))
            .fuse(cyl((a, b, -75.9), Z, 3.2, 1.8))
            .fuse(cyl((a, b, -88.0), Z, 3.2, 1.9))
        )
        add(f"gimbal_damper{i + 1}", g, "tpu", colour="rubber")
    add(
        "gimbal_yaw_motor",
        cyl((gx, 0, -94.5), Z, 16, 8.4),
        "buy",
        mass=25,
        colour="alublack",
        note="Ball gimbal camera, up to 200 g",
    )
    arm = (
        box(gx - 9, gx + 9, 0, 29.8, -98.6, -94.6)
        .fuse(box(gx - 9, gx + 9, 26.5, 29.8, gz, -94.6))
        .fuse(cyl((gx, 26.5, gz), Y, 11, 3.3))
    )
    add("gimbal_arm", arm, "buy", mass=15, colour="alublack")
    ball = cq.Solid.makeSphere(22.0, V(gx, 0, gz), V(0, 0, 1), -90, 90, 360)
    ball = ball.cut(cyl((gx - 40, 0, gz + 3), X, 10.5, 24)).fuse(
        cyl((gx, 15, gz), Y, 7, 11.3)
    )
    ball = ball.cut(cyl((gx - 40, -11, gz - 8), X, 3.2, 28))
    add("gimbal_ball", ball, "buy", mass=85, colour="black")
    lens = cyl((gx - 21, 0, gz + 3), X, 10.4, 4.9)
    add("gimbal_lens", lens, "buy", mass=8, colour="glass")
    add(
        "gimbal_ir_lens",
        cyl((gx - 17.5, -11, gz - 8), X, 3.1, 5.4),
        "buy",
        mass=2,
        colour="glass",
    )

    # front skid
    sx = 212.0
    zt = -119.0
    sk = (
        d_loop(sx - 28, sx + 28, zt - 4, GROUND + 3, 7.5, 0, 10, 8)
        .fuse(box(sx - 34, sx + 34, -13, 13, -136, zt))
        .cut(fuse_body(-0.15))
    )
    pad = fuse_body(FSKIN + 0.08).intersect(box(sx - 34, sx + 34, -13, 13, -140, -114))
    for i, x in enumerate((sx - 24, sx + 24)):
        h = cyl((x, 0, -150), Z, 1.65, 60)
        sk = sk.cut(cyl((x, 0, -160), Z, 1.65, 60)).cut(cyl((x, 0, -160), Z, 3.0, 28.6))
        lower = lower.cut(h)
        pad = pad.cut(cyl((x, 0, -150), Z, 2.35, 60))
        zi = -119.9
        add(
            f"front_skid_insert{i + 1}",
            insert((x, 0, zi), Z, 3, 5.7),
            "brass",
            note="M3x5.7",
        )
        add(
            f"front_skid_screw{i + 1}",
            screw((x, 0, -131.4), Z, 3, 16),
            "steel",
            note="M3x16",
        )
    add("front_skid", sk, "pa12")
    add("front_skid_pad", pad, "pa12")
    ft = box(sx - 28 + 5 + 14, sx + 28 - 8 - 14, -6.5, 6.5, GROUND, GROUND + 2.98)
    add("front_skid_foot", cq.Workplane(ft).edges("|Y and <Z").fillet(2).val(), "tpu")

    # pitot
    lower = lower.cut(cyl((-20, 0, -62), X, 3.0, 60))
    add(
        "pitot_tube",
        tube((-52, 0, -62), X, 2.0, 1.2, 100),
        "steel",
        colour="alu",
        note="4 mm pitot-static",
    )
    add("pitot_grommet", tube((0.5, 0, -62), X, 2.95, 2.05, 9), "tpu")

    for k, u in uppers.items():
        add(k, u, "glass")
    # drain and cooling outlets
    for x in (560, 580, 600):
        for sg in (1, -1):
            lower = lower.cut(
                box(x - 5, x + 5, 0 if sg > 0 else -100, 100 if sg > 0 else 0, -48, -44)
            )
    add("lower_shell", lower, "skin")

    # --- equipment on the floor
    ft = fz + 2.05
    bx = CFG["battery_x"]
    pk = (
        cq.Workplane(box(bx, bx + 196, -36.5, 36.5, ft + 1.6, ft + 47))
        .edges("|X")
        .fillet(6)
        .val()
    )
    add(
        "battery_pack",
        pk,
        "buy",
        mass=1400,
        colour="battery",
        note="Molicel P50B 6S3P, 324 Wh",
    )
    add("battery_mat", box(bx, bx + 196, -28, 28, ft, ft + 1.5), "tpu", mass=8)
    for i, x in enumerate((180, 280)):
        o = (
            cq.Workplane(box(x - 10, x + 10, -43.9, 43.9, fz - 1.3, ft + 48.6))
            .edges("|X and >Z")
            .fillet(8)
            .val()
        )
        q = box(x - 11, x + 11, -42.3, 42.3, fz - 0.1, ft + 47.2)
        q = cq.Workplane(q).edges("|X and >Z").fillet(6.5).val()
        add(
            f"battery_strap{i + 1}",
            o.cut(q).cut(box(x - 11, x + 11, -41.2, 41.2, fz - 0.05, ft - 0.01)),
            "tpu",
            mass=6,
            colour="black",
        )
    fcx = 345.0
    for i, (dx, dy) in enumerate(((6, -16), (6, 16), (78, -16), (78, 16))):
        add(
            f"fc_pad{i + 1}",
            box(fcx + dx - 5, fcx + dx + 5, dy - 5, dy + 5, ft, ft + 3.5),
            "tpu",
            mass=0.5,
        )
    fc = (
        cq.Workplane(box(fcx, fcx + 84.8, -22, 22, ft + 3.55, ft + 15.95))
        .edges("|Z")
        .fillet(4)
        .val()
    )
    add(
        "flight_controller",
        fc,
        "buy",
        mass=59,
        colour="alublack",
        note="Holybro Pixhawk 6C",
    )
    # shelf in the nose: heavy electronics forward to balance the aircraft
    zs = -59.95
    shelf = fuse_body(FSKIN + 0.08).intersect(hb(40, 113.9, zs - 2.05, zs - 0.05))
    shelf = shelf.cut(box(39, 53, -2.6, 2.6, -70, -50))  # pitot tube and hose
    shelf = shelf.cut(cyl((82, 38, -70), Z, 6, 20)).cut(cyl((82, -38, -70), Z, 6, 20))
    add("nose_shelf", shelf, "cfplate", note="2 mm carbon/foam panel", mass=props(shelf)[0] / 1000 * 0.6)
    add(
        "power_module",
        box(47, 109, -27, -3, zs, zs + 14),
        "buy",
        mass=42,
        colour="pcb",
        note="6S, 120 A continuous",
    )
    add(
        "servo_supply",
        box(57, 109, 2, 24, zs, zs + 12),
        "buy",
        mass=30,
        colour="alu",
        note="7.4 V, 10 A continuous",
    )
    add(
        "receiver",
        box(570, 602, 8, 26, ft, ft + 8),
        "buy",
        mass=10,
        colour="pcb",
        note="ELRS/Crossfire receiver",
    )
    add(
        "telemetry_radio",
        box(570, 612, -22, 2, ft, ft + 9),
        "buy",
        mass=22,
        colour="pcb",
        note="SiK/ELRS telemetry",
    )
    add(
        "airspeed_sensor",
        box(446, 468, -10, 10, ft, ft + 9),
        "buy",
        mass=8,
        colour="pcb",
        note="MS4525 class",
    )
    # tail bay cover for the rear motor wiring exit is the rear deck itself


CFG = {"battery_x": 122.0}


def plan(s):
    """Hole positions shared between stages, so that stages can run side by side."""
    s.bolts = [(x, y, s.w.z_at(x, y)[0]) for x in s.sx for y in (s.boom - 16.5, s.boom + 16.5)]
    m = [(341.0, 36.0), (341.0, -36.0), (499.0, 36.0), (499.0, -36.0)] if s is M else [(918.0, 0.0), (985.0, 0.0)]
    s.mounts = []
    for x, y in m:
        a, b = s.w.z_at(x, y)
        s.mounts.append((x, y, a, b - 2.88))
    c = [(430.0, 36.0), (430.0, -36.0)] if s is M else [(966.0, 0.0)]
    s.caps = [(x, y, s.w.z_at(x, y)[1]) for x, y in c]


STAGES = {
    "main_wing": lambda: build_wing(M),
    "rear_wing": lambda: build_wing(R),
    "front_tilt": lambda: build_tilt(M, FRONT_PIVOT, "front"),
    "rear_tilt": lambda: build_tilt(R, REAR_PIVOT, "rear"),
    "fuselage": build_fuselage,
}


def run(stage):
    os.makedirs("../out", exist_ok=True)
    plan(M)
    plan(R)
    t0 = time.time()
    STAGES[stage]()
    bad = [q["name"] for q in PARTS if not q["shape"].isValid()]
    multi = [(q["name"], len(q["shape"].Solids())) for q in PARTS if len(q["shape"].Solids()) != 1]
    print(f"== {stage}: {len(PARTS)} parts, {time.time() - t0:.0f} s, invalid {bad}, multi-solid {multi}", flush=True)
    with open(f"../out/{stage}.pkl", "wb") as f:
        pickle.dump({"parts": PARTS, "motion": MOTION}, f)


def merge():
    parts, motion = [], {}
    for k in STAGES:
        with open(f"../out/{k}.pkl", "rb") as f:
            d = pickle.load(f)
        parts += d["parts"]
        motion.update(d["motion"])
    m = sum(q["mass"] for q in parts)
    centres = [props(q["shape"])[1] for q in parts]
    cg = [sum(q["mass"] * c[i] for q, c in zip(parts, centres)) / m for i in range(3)]
    with open("../out/parts.pkl", "wb") as f:
        pickle.dump({"parts": parts, "motion": motion, "cg": cg, "mass": m}, f)
    print(f"{len(parts)} parts, {m:.0f} g before wiring, CG {[round(c, 1) for c in cg]}")
    by = {}
    for q in parts:
        by[q["mat"]] = by.get(q["mat"], 0) + q["mass"]
    print({k: round(v) for k, v in by.items()})
    print(json.dumps(motion))


if __name__ == "__main__":
    a = sys.argv[1:] or list(STAGES)
    if a == ["merge"]:
        merge()
    elif len(a) == 1:
        run(a[0])
    else:
        ps = [subprocess.Popen([sys.executable, __file__, k]) for k in a]
        if not any([q.wait() for q in ps]):
            merge()
