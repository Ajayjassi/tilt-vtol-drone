"""Part registry and hardware helpers."""

import cadquery as cq

from geo import V, box, cyl, mirror_y, solid, tube
from trimesher import props

# key: (density g/cm3, material text, process, colour group)
MAT = {
    "skin": (
        0.42,
        "Carbon/foam sandwich, 1.5-1.8 mm",
        "Vacuum laid in moulds",
        "paint",
    ),
    "glass": (0.55, "Glass/foam sandwich, 1.8 mm", "Vacuum laid in moulds", "paint"),
    "core": (
        0.075,
        "XPS/Rohacell core, 80 gsm carbon skin",
        "CNC or hot-wire core, then skinned",
        "paint",
    ),
    "tip": (
        0.075,
        "XPS/Rohacell core, 80 gsm carbon skin",
        "CNC core, then skinned",
        "tip",
    ),
    "cfplate": (1.55, "Carbon fibre plate", "CNC cut, dust extraction", "carbon"),
    "ply": (0.55, "Aircraft birch/balsa ply", "CNC or laser cut", "ply"),
    "cftube": (1.55, "Roll-wrapped carbon tube", "Cut to length", "carbon"),
    "cfrod": (1.55, "Pultruded carbon rod", "Cut to length", "carbon"),
    "pa12": (1.10, "PA12-CF", "Powder-bed print", "grey"),
    "pa12b": (1.10, "PA12-CF", "Powder-bed print", "black"),
    "al": (2.81, "7075-T6 aluminium, hard anodised grey", "CNC mill", "alu"),
    "alblk": (2.81, "7075-T6 aluminium, anodised black", "CNC mill", "alublack"),
    "alred": (2.81, "7075-T6 aluminium, anodised red", "CNC mill", "red"),
    "steel": (7.85, "A2-70 stainless / 12.9 steel", "Bought", "steel"),
    "brass": (8.4, "Brass heat-set insert", "Bought", "brass"),
    "tpu": (1.2, "TPU 95A", "Filament print", "rubber"),
    "pc": (1.2, "Polycarbonate", "Powder-bed print", "dome"),
    "buy": (0, "Bought assembly", "Bought", "black"),
}
PARTS = []


def add(name, shape, mat, group="fixed", mass=None, colour=None, note=""):
    s = solid(shape)
    if not s.isValid():
        s = s.fix()
    PARTS.append(
        {
            "name": name,
            "shape": s,
            "mat": mat,
            "group": group,
            "colour": colour or MAT[mat][3],
            "mass": props(s)[0] / 1000 * MAT[mat][0] if mass is None else mass,
            "note": note,
        }
    )
    return s


def add_pair(name, shape, mat, group="fixed", **k):
    """Right-hand part plus its mirrored left-hand part."""
    s = add(name + "_R", shape, mat, group + ("_R" if group != "fixed" else ""), **k)
    add(name + "_L", mirror_y(s), mat, group + ("_L" if group != "fixed" else ""), **k)


HEAD = {
    2: (3.8, 2.0, 1.5),
    2.5: (4.5, 2.5, 2.0),
    3: (5.5, 3.0, 2.5),
    4: (7.0, 4.0, 3.0),
}


def screw(p, d, dia, length):
    """Socket-head screw; p is under the head, d points along the shank."""
    v = V(*d).normalized()
    hd, hh, hx = HEAD[dia]
    q = V(*p) - v * hh
    s = cyl(p, v.toTuple(), dia / 2, length).fuse(
        cyl(q.toTuple(), v.toTuple(), hd / 2, hh)
    )
    pl = cq.Plane(origin=q.toTuple(), normal=v.toTuple())
    return solid(
        s.cut(cq.Workplane(pl).polygon(6, hx * 1.1547).extrude(hh * 0.55).val())
    )


def insert(p, d, dia, length):
    return tube(p, d, dia / 2 + 0.8, dia / 2 + 0.01, length)


def ins_hole(p, d, dia, length):
    """Hole for insert(): clears the insert and lets the screw run on."""
    return cyl(p, d, dia / 2 + 0.82, length + 0.05).fuse(
        cyl(p, d, dia / 2 + 0.15, length + 6)
    )


def slab(y, t, x0=-50, x1=1200):
    return box(x0, x1, y - t / 2, y + t / 2, -200, 200)
