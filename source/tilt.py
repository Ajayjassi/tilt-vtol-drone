"""Tilt unit in local axes: pivot at the origin, motor axis +z (hover), boom towards +x."""

import math

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.gp import gp_Pnt
from OCP.TColgp import TColgp_Array2OfPnt
from scipy.interpolate import PchipInterpolator
from trimesher import props
import numpy as np

from geo import V, box, cyl, extr_xz, rrect, solid, tube
from params import (
    BOOM,
    BOOM_W,
    PROP_R,
    SV_H,
    SV_L,
    SV_SHAFT,
    SV_TAB_L,
    SV_TAB_T,
    SV_TAB_Z,
    SV_W,
)
from parts import ins_hole, insert, screw

Y = (0, 1, 0)
Z = (0, 0, 1)
CASE_TOP = 16.0
CASE_BOT = CASE_TOP - SV_H
TAB = CASE_BOT + SV_TAB_Z
SX0, SX1 = -SV_SHAFT, SV_L - SV_SHAFT
TX0 = (SX0 + SX1) / 2 - SV_TAB_L / 2
TX1 = TX0 + SV_TAB_L
TABX = ((TX0 + SX0) / 2 + 0.1, (TX1 + SX1) / 2 - 0.1)
MOTOR_R = 19.0
BOLT_R = 9.5


def servo_body():
    """Case, tabs and shaft. Shaft along +y at the origin."""
    s = box(SX0, SX1, CASE_BOT, CASE_TOP, -SV_W / 2, SV_W / 2)
    s = cq.Workplane(s).edges("|Y").fillet(1).val()
    s = s.fuse(box(TX0, TX1, TAB, TAB + SV_TAB_T, -SV_W / 2, SV_W / 2))
    for x in TABX:
        for z in (-3, 3):
            s = s.cut(cyl((x, TAB - 1, z), Y, 1.1, 5))
    s = s.fuse(cyl((0, CASE_TOP - 1, 0), Y, 2.5, 5.0))
    return s.cut(cyl((0, CASE_TOP - 4, 0), Y, 1.52, 12))


def slot_profile(r0, r1, z1, y0, y1):
    """Tapered link outline: radius r0 at the origin, r1 at height z1."""
    a = math.asin((r0 - r1) / z1)
    c, s = math.cos(a), math.sin(a)
    pts = [
        (r0 * c, r0 * s),
        (r1 * c, z1 + r1 * s),
        (-r1 * c, z1 + r1 * s),
        (-r0 * c, r0 * s),
    ]
    b = extr_xz(pts, y0, y1)
    return b.fuse(cyl((0, y0, 0), Y, r0, y1 - y0)).fuse(
        cyl((0, y0, z1), Y, r1, y1 - y0)
    )


def motor_bolts():
    return [
        (BOLT_R * math.cos(a), BOLT_R * math.sin(a))
        for a in np.radians([45, 135, 225, 315])
    ]


def unit():
    """List of (name, shape, material, motion, kwargs). motion: fixed / tilt / prop."""
    out = []

    def put(n, s, m, g="fixed", **k):
        out.append((n, solid(s), m, g, k))

    # --- arm head -----------------------------------------------------------
    head = box(-15, 28, -18, 18, -10.5, 10.5)
    head = cq.Workplane(head).edges("|Y and <X").fillet(6).val()
    trans = (
        cq.Workplane("YZ", origin=(28, 0, 0))
        .rect(36, 21)
        .workplane(offset=20)
        .rect(BOOM, BOOM)
        .loft(ruled=True)
        .val()
    )
    head = head.fuse(trans)
    inner = BOOM - 2 * BOOM_W - 0.2
    head = head.fuse(rrect(48, 78, inner, inner, 1.0))
    head = head.cut(
        box(SX0 - 0.3, SX1 + 0.3, CASE_BOT - 0.3, 19, -SV_W / 2 - 0.3, SV_W / 2 + 0.3)
    )
    head = head.cut(box(TX0 - 0.3, TX1 + 0.3, TAB, 19, -SV_W / 2 - 0.3, SV_W / 2 + 0.3))
    head = head.cut(rrect(30, 79, 12.5, 12.5, 2)).cut(
        box(17, 34, -8, 4, -4.5, 4.5)
    )  # wire tunnel
    head = head.cut(box(31, 43, -5, 5, 0, 20))  # motor lead slot, top
    for x in TABX:
        for z in (-3, 3):
            head = head.cut(cyl((x, TAB - 9, z), Y, 0.8, 10))
    head = head.cut(ins_hole((0, -18.05, 0), Y, 4, 5.8))
    head = head.cut(cyl((63, -15, 0), Y, 1.6, 30))
    put("arm_head", head, "pa12")
    put(
        "tilt_servo",
        servo_body(),
        "buy",
        mass=23.0,
        colour="servo",
        note="KM1203MD class, 9.5 kg.cm at 7.4 V",
    )
    k = 0
    for x in TABX:
        for z in (-3, 3):
            k += 1
            p = (x, TAB + SV_TAB_T, z)
            s = cyl((x, TAB - 6, z), Y, 0.79, 6 + SV_TAB_T).fuse(cyl(p, Y, 1.3, 1.4))
            put(f"tilt_servo_screw{k}", s, "steel", note="M1.6x8 thread-forming")
    put("pivot_insert", insert((0, -18, 0), Y, 4, 5.7), "brass", note="M4x5.7")

    # --- yoke ---------------------------------------------------------------
    arm_z, br = 40.0, 5.0

    def arm(y0, y1):
        return cyl((0, y0, 0), Y, 12, y1 - y0).fuse(box(-12, 12, y0, y1, 0, arm_z + br))

    yoke = (
        arm(19, 25).fuse(arm(-25, -19)).fuse(box(-12, 12, -25, 25, arm_z, arm_z + br))
    )
    for sy in (-1, 1):  # gussets inside the bridge
        yoke = yoke.fuse(
            cq.Workplane("YZ", origin=(-12, 0, 0))
            .polyline(
                [
                    (sy * 19.5, arm_z + 0.5),
                    (sy * 14, arm_z + 0.5),
                    (sy * 19.5, arm_z - 5),
                ]
            )
            .close()
            .extrude(24)
            .val()
        )
    yoke = yoke.cut(slot_profile(6.8, 4.3, 29, 22, 26))  # horn pocket
    yoke = yoke.cut(cyl((0, 18, 0), Y, 4.8, 8))
    yoke = yoke.cut(cyl((0, -26, 0), Y, 4.51, 5)).cut(cyl((0, -26, 0), Y, 3.6, 8))
    yoke = yoke.cut(cyl((0, 0, arm_z - 1), Z, 4.5, 8))  # lead and shaft clearance
    for a, b in motor_bolts():
        yoke = yoke.cut(cyl((a, b, arm_z - 1), Z, 1.65, 8))
    for z in (17, 27):
        yoke = yoke.cut(cyl((0, 18, z), Y, 0.85, 6))
    yoke = yoke.cut(cyl((0, -26, 24), Y, 6.5, 8))  # lightening hole, pin side
    put("yoke", yoke, "al", "tilt")

    horn = slot_profile(6.5, 4.0, 29, 22.05, 24.8).fuse(cyl((0, 17, 0), Y, 4.5, 5.2))
    horn = horn.cut(cyl((0, 16, 0), Y, 2.52, 4.2)).cut(cyl((0, 16, 0), Y, 1.6, 10))
    for z in (17, 27):
        horn = horn.cut(cyl((0, 22, z), Y, 1.1, 4))
    for z in (11.5, 22):
        horn = horn.cut(cyl((0, 22, z), Y, 1.2, 4))
    put("tilt_horn", horn, "alred", "tilt", note="Spline to suit the bought servo")
    put(
        "tilt_horn_screw",
        screw((0, 24.8, 0), (0, -1, 0), 3, 11),
        "steel",
        "tilt",
        note="M3x11",
    )
    for i, z in enumerate((17, 27)):
        s = cyl((0, 19.6, z), Y, 0.84, 5.2).fuse(cyl((0, 24.8, z), Y, 1.6, 0.9))
        put(f"horn_yoke_screw{i + 1}", s, "steel", "tilt", note="M1.6x5")
    put(
        "pivot_bearing",
        tube((0, -25, 0), Y, 4.5, 2.01, 4),
        "steel",
        "tilt",
        note="684ZZ 4x9x4",
    )
    put(
        "pivot_shim",
        tube((0, -21, 0), Y, 2.9, 2.05, 2.95),
        "steel",
        "tilt",
        note="4 mm shim stack",
    )
    put(
        "pivot_screw",
        screw((0, -25.02, 0), Y, 4, 12),
        "steel",
        "tilt",
        note="M4x12 shoulder",
    )

    # --- mount and motor ----------------------------------------------------
    zb = arm_z + br
    mount = cyl((0, 0, zb), Z, 15, 4).cut(cyl((0, 0, zb - 1), Z, 4.5, 6))
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        mount = mount.cut(
            cyl((16.5 * math.cos(a), 16.5 * math.sin(a), zb - 1), Z, 3, 6)
        )
    for a, b in motor_bolts():
        mount = mount.cut(cyl((a, b, zb - 1), Z, 1.65, 6))
    put("motor_mount", mount, "alblk", "tilt")
    z0 = zb + 4
    stator = (
        cyl((0, 0, z0), Z, 13, 3.0)
        .fuse(cyl((0, 0, z0 + 3), Z, 9, 23.5))
        .cut(cyl((0, 0, z0 - 1), Z, 4, 32))
    )
    for i in range(6):
        a = math.radians(60 * i)
        stator = stator.cut(
            cyl((15.5 * math.cos(a), 15.5 * math.sin(a), z0 - 1), Z, 4, 5)
        )
    for a, b in motor_bolts():
        stator = stator.cut(cyl((a, b, z0 - 1), Z, 1.52, 4.1))
    put(
        "motor_base",
        stator,
        "buy",
        "tilt",
        mass=45.0,
        colour="alublack",
        note="Hobbywing XRotor 3115 900KV",
    )
    wind = None
    for i in range(12):
        t = box(9.1, 15.6, -2.6, 2.6, z0 + 5.5, z0 + 20.5)
        t = (
            cq.Workplane(t)
            .edges("|X")
            .fillet(1.6)
            .val()
            .rotate(V(0, 0, 0), V(0, 0, 1), 30 * i)
        )
        wind = t if wind is None else wind.fuse(t)
    put(
        "motor_windings",
        cq.Compound.makeCompound(wind.Solids()),
        "buy",
        "tilt",
        mass=30.0,
        colour="copper",
    )
    for i, (a, b) in enumerate(motor_bolts()):
        put(
            f"motor_screw{i + 1}",
            screw((a, b, arm_z), Z, 3, 12),
            "steel",
            "tilt",
            note="M3x12",
        )

    bell = cyl((0, 0, z0 + 6), Z, MOTOR_R, 18).cut(cyl((0, 0, z0 + 5), Z, 16.4, 20))
    put("motor_bell", bell, "buy", "prop", mass=32.0, colour="bell")
    cap = cyl((0, 0, z0 + 24), Z, MOTOR_R + 0.3, 6)
    cap = (
        cq.Workplane(cap)
        .faces(">Z")
        .edges()
        .fillet(2.5)
        .val()
        .cut(cyl((0, 0, z0 + 23.9), Z, 16.4, 3.4))
    )
    for i in range(10):
        c = box(10.5, 23, -1.9, 1.9, z0 + 25.5, z0 + 32).rotate(
            V(0, 0, 0), V(0, 0, 1), 36 * i
        )
        cap = cap.cut(c)
    cap = cap.fuse(cyl((0, 0, z0 + 27.2), Z, 9.5, 4.2)).cut(
        cyl((0, 0, z0 + 20), Z, 2.5, 20)
    )
    put("motor_cap", cap, "buy", "prop", mass=13.0, colour="red")
    put(
        "motor_shaft",
        cyl((0, 0, z0 + 1), Z, 2.5, 48),
        "buy",
        "prop",
        mass=5.0,
        colour="steel",
    )

    # --- propeller ----------------------------------------------------------
    zp = z0 + 31.4
    put(
        "propeller",
        propeller().translate(V(0, 0, zp)),
        "buy",
        "prop",
        mass=16.0,
        colour="prop",
        note="aero-naut CAMcarbon Light 10x7",
    )
    nut = (
        cq.Workplane("XY", origin=(0, 0, zp + 10.1)).polygon(6, 9.2).extrude(4.5).val()
    )
    nut = nut.fuse(cyl((0, 0, zp + 10.1), Z, 5.6, 1.2)).cut(
        cyl((0, 0, zp + 9), Z, 2.51, 8)
    )
    put("prop_nut", nut, "steel", "prop", note="M5 flange nyloc")
    return out


def propeller(pitch=177.8, d=PROP_R):
    """Counter-clockwise from above; the mirrored unit is clockwise."""
    hub = cyl((0, 0, 0), Z, 9.5, 10)
    hub = cq.Workplane(hub).faces(">Z").edges().fillet(2).val()
    # radius: chord, thickness, blade angle (true 7 inch pitch from 42 mm outward)
    kr = [4, 14, 24, 42, 68, 92, 112, 122, d - 0.4]
    chord = PchipInterpolator(kr, [15, 15.5, 19, 25, 24, 19.5, 14, 9.5, 4.5])
    thick = PchipInterpolator(kr, [7.5, 6.4, 4.7, 3.2, 2.4, 1.9, 1.4, 1.0, 0.6])
    ang = [math.degrees(math.atan(pitch / (2 * math.pi * r))) for r in kr[3:]]
    angle = PchipInterpolator(kr, [20, 27, 33, *ang])
    nr, nc = 30, 41
    grid = TColgp_Array2OfPnt(1, nr, 1, nc)
    for i in range(nr):
        k = i / (nr - 1)
        r = 4 + (d - 4.4) * (0.55 * k + 0.45 * math.sin(math.pi / 2 * k))  # closer to the tip
        c, t, q = float(chord(r)), float(thick(r)), math.radians(float(angle(r)))
        cb, sb = math.cos(q), math.sin(q)
        sweep = -0.10 * c - 5.0 * max(0, (r - 90) / 37) ** 2
        for j in range(nc):
            w = 2 * math.pi * (j % (nc - 1)) / (nc - 1)
            x = 0.5 * math.cos(w)  # -0.5 leading edge, 0.5 trailing edge
            y = 0.5 * t * math.sin(w) * (1 - 0.7 * x) / 1.05 + 0.045 * c * (1 - 4 * x * x)
            # leading edge faces +y for the blade on +x, turning counter-clockwise
            y_, z_ = -(x * c * cb - y * sb) + sweep, 4.8 - x * c * sb + y * cb
            grid.SetValue(i + 1, j + 1, gp_Pnt(r, y_, z_))
    srf = GeomAPI_PointsToBSplineSurface()
    srf.Interpolate(grid)
    skin = cq.Face(BRepBuilderAPI_MakeFace(srf.Surface(), 1e-6).Face())
    ends = [e for e in skin.Edges() if e.BoundingBox().xlen < 1e-3]
    caps = [cq.Face.makeFromWires(cq.Wire.assembleEdges([e])) for e in ends]
    blade = cq.Solid.makeSolid(cq.Shell.makeShell([skin, *caps]))
    if props(blade)[0] < 0:
        blade = cq.Shape.cast(blade.wrapped.Reversed())
    blade = blade.cut(cyl((0, 0, -20), Z, 8.6, 60))
    s = hub.fuse(blade).fuse(blade.rotate(V(0, 0, 0), V(0, 0, 1), 180))
    return s.cut(cyl((0, 0, -5), Z, 2.51, 30))


def swept_disc():
    """Space the turning propeller can occupy."""
    return cyl((0, 0, 49 + 31.4 - 3.5), Z, PROP_R + 1, 17)
