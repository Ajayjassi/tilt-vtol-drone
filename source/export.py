"""Write the manufacturing files.  python3 export.py steps|flat|bom|assembly

../out/cad/assembly/  whole aircraft as one named, coloured STEP
../out/cad/step/      one STEP for each made part
../out/cad/print/     STL for each printed part
../out/cad/flat/      DXF at 1:1 for each part cut from sheet
../out/cad/parts_list.xlsx
"""

import multiprocessing as mp
import re
import sys
from collections import OrderedDict
from pathlib import Path

import cadquery as cq
import trimesh
from blendcolour import COL

from check import load
from parts import MAT
from trimesher import props, triangles

OUT = Path("../out/cad")
MADE = {k for k in MAT if k not in ("buy", "steel", "brass")}
PRINT = {"pa12", "pa12b", "pc", "tpu"}
SHEET = {"cfplate", "ply"}


def made(parts):
    return [p for p in parts if p["mat"] in MADE]


def step(p):
    d = (
        OUT
        / "step"
        / {"cfplate": "sheet", "ply": "sheet", "skin": "shell", "glass": "shell"}.get(
            p["mat"], "part" if p["mat"] not in PRINT else "print"
        )
    )
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{p['name']}.step"
    cq.exporters.export(cq.Workplane(p["shape"]), str(f))
    back = cq.importers.importStep(str(f)).val()
    v0, v1 = props(p["shape"])[0], props(back)[0]
    if abs(v1 / v0 - 1) > 1e-3 or not back.isValid():
        return (
            f"{p['name']}: read-back differs {v0:.1f} {v1:.1f} valid {back.isValid()}"
        )
    if p["mat"] in PRINT:
        g = OUT / "print"
        g.mkdir(parents=True, exist_ok=True)
        v, t = triangles(p["shape"], 0.02, 0.1)
        m = trimesh.Trimesh(v, t, process=False)
        m.merge_vertices(digits_vertex=3)
        m.update_faces(m.nondegenerate_faces())
        m.export(g / f"{p['name']}.stl")
        if not m.is_watertight:
            return f"{p['name']}: STL has open edges"
    return ""


def is_flat(p):
    """True when the largest face is a plane, so the part can be cut from sheet."""
    return p["mat"] in SHEET and max(p["shape"].Faces(), key=lambda q: q.Area()).geomType() == "PLANE"


def dxf_area(f):
    """Area inside the outer loop less the holes, read back from the file."""
    import ezdxf
    from ezdxf import path
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union

    lines = []
    for e in ezdxf.readfile(str(f)).modelspace():
        v = [(round(q.x, 3), round(q.y, 3)) for q in path.make_path(e).flattening(0.002, segments=16)]
        lines.append(LineString(v))
    polys = sorted(polygonize(unary_union(lines)), key=lambda q: -q.area)
    return polys[0].area if polys else 0.0


def flat(p):
    """Largest flat face laid on XY at 1:1, checked against the solid."""
    s = p["shape"]
    f = max((q for q in s.Faces() if q.geomType() == "PLANE"), key=lambda q: q.Area())
    n = f.normalAt()
    along = cq.Vector(1, 0, 0) if abs(n.x) < 0.9 else cq.Vector(0, 1, 0)
    pl = cq.Plane(origin=f.Center(), xDir=along - n * along.dot(n), normal=n)
    inv = cq.Location(pl).inverse
    g = f.moved(inv)
    d = OUT / "flat"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{p['name']}.dxf"
    cq.exporters.exportDXF(cq.Workplane(g), str(out), approx="spline", tolerance=0.01)
    b, t = g.BoundingBox(), s.moved(inv).BoundingBox().zlen
    ratio = dxf_area(out) * t / props(s)[0]
    return p["name"], round(b.xlen, 1), round(b.ylen, 1), round(t, 2), round(ratio, 4)


def assembly(parts):
    a = cq.Assembly(name="dolphin_style_vtol")
    groups = OrderedDict()
    for p in parts:
        groups.setdefault(p["group"], []).append(p)
    for g, ps in groups.items():
        sub = cq.Assembly(name=g)
        for p in ps:
            c = [min(1, q ** (1 / 2.2)) for q in COL.get(p["colour"], COL["grey"])[0]]
            sub.add(p["shape"], name=p["name"], color=cq.Color(*c))
        a.add(sub, name=g)
    d = OUT / "assembly"
    d.mkdir(parents=True, exist_ok=True)
    f = d / "vtol_assembly.step"
    a.export(str(f))
    back = cq.importers.importStep(str(f))
    n = len(back.solids().vals())
    print(
        "assembly: wrote",
        len(parts),
        "parts, read back",
        n,
        "solids,",
        round(f.stat().st_size / 1e6, 1),
        "MB",
    )


def bom(parts):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    std = {
        2: (4, 5, 6, 8, 10, 12, 16),
        3: (4, 5, 6, 8, 10, 12, 16, 20, 25, 30),
        4: (6, 8, 10, 12, 16, 20, 25, 30, 35, 40),
        2.5: (5, 6, 8, 10),
        1.6: (4, 5, 6, 8),
    }
    rows = OrderedDict()
    for p in parts:
        base = re.sub(r"_(R|L)$", "", p["name"])
        note = p["note"]
        key = base
        if p["mat"] in ("steel", "brass"):
            key = ("hw", p["mat"], note or base)
            if not note or note in ("4", "M2", "M3", "M1.6"):
                key = ("hw", p["mat"], re.sub(r"\d+[ab]?$", "", base))
        r = rows.setdefault(
            key,
            {
                "names": [],
                "mat": p["mat"],
                "n": 0,
                "m": 0.0,
                "note": note,
                "shape": p["shape"],
                "sides": set(),
            },
        )
        if base not in r["names"]:
            r["names"].append(base)
        r["n"] += 1
        r["m"] += p["mass"]
        r["sides"].add(p["name"][-2:] if p["name"][-2:] in ("_R", "_L") else "")
    wb = Workbook()
    head = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="2B3A4A")

    def sheet(title, cols, widths):
        w = wb.create_sheet(title)
        w.append(cols)
        for c, k in zip(w[1], widths):
            c.font, c.fill, c.alignment = (
                head,
                fill,
                Alignment(wrap_text=True, vertical="center"),
            )
            w.column_dimensions[c.column_letter].width = k
        w.freeze_panes = "B2"
        return w

    wb.remove(wb.active)
    a = sheet(
        "Made parts",
        [
            "Part",
            "Qty",
            "Hand",
            "Material",
            "How it is made",
            "Size mm",
            "Mass each g",
            "Mass total g",
            "Files",
            "Note",
        ],
        (26, 6, 14, 34, 30, 18, 11, 11, 34, 34),
    )
    b = sheet(
        "Bought parts",
        ["Item", "Qty", "Type", "Used for", "Mass each g", "Mass total g"],
        (26, 6, 38, 44, 11, 11),
    )
    c = sheet(
        "Hardware",
        ["Item", "Qty", "Material", "Used for", "Mass total g", "Buying note"],
        (26, 6, 28, 70, 11, 40),
    )
    for r in rows.values():
        d = MAT[r["mat"]]
        if r["mat"] in ("steel", "brass"):
            t = r["note"] or r["names"][0]
            m = re.match(r"M([\d.]+)x([\d.]+)", t)
            tip = ""
            if m and r["mat"] == "steel":
                dia, ln = float(m[1]), float(m[2])
                up = [q for q in std.get(dia, ()) if q >= ln]
                if up and up[0] != ln:
                    tip = f"Buy {m[1]}x{up[0]} and cut to {ln:g} mm"
            c.append(
                [
                    t if len(t) > 2 else f"{r['names'][0]} {t}",
                    r["n"],
                    d[1],
                    ", ".join(r["names"]),
                    round(r["m"], 1),
                    tip,
                ]
            )
        elif r["mat"] == "buy":
            b.append(
                [
                    r["names"][0],
                    r["n"],
                    r["note"],
                    "",
                    round(r["m"] / r["n"], 1),
                    round(r["m"], 1),
                ]
            )
        else:
            bb = r["shape"].BoundingBox()
            files = (
                "STEP"
                + (" + STL" if r["mat"] in PRINT else "")
                + (" + DXF" if is_flat(r) else "")
            )
            hand = "1 right, 1 left" if "_R" in r["sides"] else ""
            a.append(
                [
                    r["names"][0],
                    r["n"],
                    hand,
                    d[1],
                    d[2],
                    f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}",
                    round(r["m"] / r["n"], 2),
                    None,
                    files,
                    r["note"],
                ]
            )
    for i in range(2, a.max_row + 1):
        a[f"H{i}"] = f"=B{i}*G{i}"
    s = sheet("Mass", ["Group", "Mass g"], (40, 14))
    nb, nc = b.max_row, c.max_row
    s.append(["Made parts", f"=SUM('Made parts'!H2:H{a.max_row})"])
    s.append(["Bought parts", f"=SUM('Bought parts'!F2:F{nb})"])
    s.append(["Hardware", f"=SUM(Hardware!E2:E{nc})"])
    s.append(["Wiring, glue, paint (allowance, not modelled)", 250])
    s.append(["Take-off mass", "=SUM(B2:B5)"])
    s["A6"].font = s["B6"].font = Font(bold=True)
    OUT.mkdir(parents=True, exist_ok=True)
    wb.save(OUT / "parts_list.xlsx")
    tot = sum(p["mass"] for p in parts)
    print(
        "parts list:",
        a.max_row - 1,
        "made,",
        nb - 1,
        "bought,",
        nc - 1,
        "hardware lines; model mass",
        round(tot),
        "qty",
        sum(r["n"] for r in rows.values()),
    )


if __name__ == "__main__":
    parts = load()["parts"]
    mode = sys.argv[1]
    if mode == "steps":
        with mp.get_context("fork").Pool(4) as pool:
            r = pool.map(step, made(parts), chunksize=2)
        bad = [q for q in r if q]
        print(
            len(r),
            "made parts written and read back;",
            len(bad),
            "problems",
            *bad,
            sep="\n  ",
        )
    elif mode == "flat":
        r = [flat(p) for p in parts if is_flat(p)]
        print(
            len(r),
            "flat patterns",
            *[q for q in r if not q[0].endswith("_L")],
            sep="\n  ",
        )
    elif mode == "bom":
        bom(parts)
    elif mode == "assembly":
        assembly(parts)
