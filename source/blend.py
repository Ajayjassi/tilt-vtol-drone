"""Build the Blender file from the CAD meshes.

python3 blend.py save              -> ../out/dolphin_vtol.blend
python3 blend.py shot NAME [WxH] [samples]  -> ../out/render/NAME.png
All motion is driven by the custom properties of the object named CONTROLS.
"""

import math
import os
import pickle
import sys

import bpy
import numpy as np
from blendcolour import COL
from mathutils import Vector

S = 0.001
TAU = math.tau
ARGS = sys.argv[1:]

def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    c, met, ro, coat = COL.get(name, COL["grey"])
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = met
    b.inputs["Roughness"].default_value = ro
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.2
    m.diffuse_color = (*c, 1)
    if name in (
        "paint",
        "surface",
        "tip",
    ):  # fine satin texture so large faces are not flat
        n = m.node_tree
        t = n.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 900
        k = n.nodes.new("ShaderNodeBump")
        k.inputs["Strength"].default_value = 0.035
        k.inputs["Distance"].default_value = 0.0002
        co = n.nodes.new("ShaderNodeTexCoord")
        n.links.new(co.outputs["Object"], t.inputs["Vector"])
        n.links.new(
            t.outputs["Fac"] if "Fac" in t.outputs else t.outputs[0], k.inputs["Height"]
        )
        n.links.new(k.outputs["Normal"], b.inputs["Normal"])
    return m


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.02
    coll("Rig").objects.link(e)
    e.location = Vector(loc) * S - (parent["world"] if parent else Vector())
    if parent:
        e.parent = parent["ob"]
    return {"ob": e, "world": Vector(loc) * S}


def drive(ob, path, idx, expr, prop):
    d = ob.driver_add(path, idx).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "a"
    v.targets[0].id = bpy.data.objects["CONTROLS"]
    v.targets[0].data_path = f'["{prop}"]'
    d.expression = expr


def section(q):
    n, g = q["name"], q["group"]
    if g != "fixed":
        return (
            "Tilt units" if g.split("_")[0] in ("tilt", "prop") else "Control surfaces"
        )
    if q["mat"] in ("steel", "brass"):
        return "Fasteners"
    if q["mat"] == "buy":
        return "Electronics"
    if n in ("battery_hatch", "wing_fairing", "rear_deck", "tail_cap", "lower_shell"):
        return "Body shells"
    return "Structure"


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "MILLIMETERS"
    with open("../out/mesh.pkl", "rb") as f:  # written by mesh_out.py in this folder
        d = pickle.load(f)
    ctl = bpy.data.objects.new("CONTROLS", None)
    ctl.empty_display_type = "SPHERE"
    ctl.empty_display_size = 0.05
    ctl.location = (0.4, 0, 0.3)
    coll("Rig").objects.link(ctl)

    def prop(n, v, lo, hi, tip):
        ctl[n] = float(v)
        ctl.id_properties_ui(n).update(
            min=lo, max=hi, soft_min=lo, soft_max=hi, description=tip
        )

    rig = {}
    for sd, sg in (("R", 1), ("L", -1)):
        for k, m in d["motion"].items():
            if k.startswith("tilt_"):
                u = f"{k[5:]}_{sd}"
                prop(
                    f"tilt_{u}",
                    90,
                    -5,
                    105,
                    "Motor tilt in degrees: 90 hover, 0 forward flight",
                )
                prop(f"spin_{u}", 0, -1e6, 1e6, "Propeller angle in degrees")
                p = m["pivot"]
                e = empty(f"pivot_{u}", (p[0], sg * p[1], p[2]))
                drive(e["ob"], "rotation_euler", 1, "radians(a - 90)", f"tilt_{u}")
                h = empty(f"spin_{u}", (p[0], sg * p[1], p[2]), e)
                drive(h["ob"], "rotation_euler", 2, "radians(a)", f"spin_{u}")
                rig[f"tilt_{u}"], rig[f"prop_{u}"] = e, h
            else:
                u = f"{k}_{sd}"
                prop(
                    u,
                    0,
                    -25,
                    25,
                    "Surface angle in degrees, positive raises the trailing edge",
                )
                a, b, L = m["hinge"], m["servo"], m["arm"] * S
                e = empty(f"hinge_{u}", (a[0], sg * a[1], a[2]))
                f = empty(f"servo_{u}", (b[0], sg * b[1], b[2]))
                r = empty(f"rod_{u}", (b[0], sg * b[1], b[2] - m["arm"]))
                for q in (e, f):
                    drive(q["ob"], "rotation_euler", 1, "radians(-a)", u)
                z0 = r["ob"].location.copy()
                drive(
                    r["ob"], "location", 0, f"{z0.x:.6f} + {L:.6f}*sin(radians(a))", u
                )
                drive(
                    r["ob"],
                    "location",
                    2,
                    f"{z0.z:.6f} + {L:.6f}*(1-cos(radians(a)))",
                    u,
                )
                rig[f"surf_{u}"], rig[f"arm_{u}"], rig[f"rod_{u}"] = e, f, r
    for q in d["parts"]:
        c = Vector(q["c"]) * S
        me = bpy.data.meshes.new(q["name"])
        me.from_pydata((q["v"] * S - np.array(c)).tolist(), [], q["f"].tolist())
        me.validate()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(28))
        col = q["colour"]
        if "propeller" in q["name"]:
            col = "prop"
        me.materials.append(material(col))
        o = bpy.data.objects.new(q["name"], me)
        o["material"] = q["mat"]
        o["mass_g"] = round(q["mass"], 2)
        o["note"] = q["note"]
        coll(section(q)).objects.link(o)
        if q["group"] != "fixed":
            r = rig[q["group"]]
            o.parent = r["ob"]
            o.location = c - r["world"]
        else:
            o.location = c
    return ctl


# ------------------------------------------------------------ scenes
def emit(name, col, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    n.nodes.clear()
    e = n.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*col, 1)
    e.inputs[1].default_value = strength
    o = n.nodes.new("ShaderNodeOutputMaterial")
    n.links.new(e.outputs[0], o.inputs[0])
    return m


def plane(name, loc, size, mat, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    a, b = size[0] / 2, size[1] / 2
    me.from_pydata([(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = loc, rot
    coll("Set").objects.link(o)
    return o


def area(loc, target, size, power, col=(1, 1, 1), sy=None):
    li = bpy.data.lights.new("key", "AREA")
    li.energy, li.size, li.color = power, size, col
    if sy:
        li.shape, li.size_y = "RECTANGLE", sy
    o = bpy.data.objects.new("light", li)
    o.location = loc
    o.rotation_euler = (
        (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    )
    coll("Set").objects.link(o)
    return o


def world(col, k):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    b = w.node_tree.nodes["Background"]
    b.inputs[0].default_value = (*col, 1)
    b.inputs[1].default_value = k


def simple(name, c, ro, met=0.0):
    COL[name] = (c, met, ro, 0.0)
    return material(name)


def studio():
    """Bright grey sweep, as in the reference top views."""
    world((0.55, 0.62, 0.72), 0.55)
    plane(
        "floor", (0.5, 0, -0.9), (14, 14), simple("backdrop", (0.36, 0.39, 0.43), 0.65)
    )
    area((-1.2, -1.4, 2.6), (0.5, 0, 0), 1.6, 95, (0.93, 0.96, 1))
    area((1.8, 1.8, 2.2), (0.5, 0.2, 0), 1.0, 45, (1, 0.96, 0.92))


def hangar():
    """Dark hangar with light strips."""
    world((0.018, 0.026, 0.042), 0.8)
    plane(
        "floor",
        (0.5, 0, -0.55),
        (160, 160),
        simple("dark floor", (0.014, 0.018, 0.026), 0.55),
    )
    w, r = emit("strip", (0.92, 0.96, 1), 9), emit("strip red", (1, 0.04, 0.03), 7)
    for i in range(-3, 5):
        plane(
            "strip",
            (3.9, i * 1.7, -0.02),
            (0.05, 1.05),
            w,
            (0, -math.pi / 2, 0),
        )
        plane(
            "strip red",
            (3.9, i * 1.7 + 0.85, -0.02),
            (0.05, 0.22),
            r,
            (0, -math.pi / 2, 0),
        )
    for y, lean in ((-1.2, 0.18), (1.5, -0.14), (3.6, 0.2)):
        plane("light bar", (4.6, y, 0.9), (2.4, 0.07), w, (lean, -math.pi / 2, 0))
    for i in range(3):
        plane("ceiling strip", (-0.8 + 1.6 * i, 0, 3.2), (0.10, 5), w, (math.pi, 0, 0))
    g = emit("window", (0.30, 0.42, 0.62), 0.16)
    for i in range(11):
        for j in range(3):
            plane(
                "window",
                (6.4, -5.2 + 1.35 * i, 0.55 + 1.02 * j),
                (0.92, 1.22),
                g,
                (0, -math.pi / 2, 0),
            )
    area((-1.6, -1.6, 2.0), (0.4, 0, 0), 1.0, 85, (0.85, 0.92, 1))
    area((2.2, 1.6, 1.1), (0.5, 0, 0), 0.7, 40, (0.70, 0.83, 1))
    area((0.4, 0, 2.6), (0.5, 0, 0), 1.8, 60, (0.9, 0.95, 1))


def camera(loc, target, lens, focus=None, stop=None, roll=0.0):
    c = bpy.data.cameras.new("Camera")
    c.lens = lens
    c.clip_start = 0.005
    o = bpy.data.objects.new("Camera", c)
    o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    o.rotation_euler = q.to_euler()
    o.rotation_euler.rotate_axis("Z", roll)
    coll("Set").objects.link(o)
    if stop:
        c.dof.use_dof = True
        c.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
        c.dof.aperture_fstop = stop
    bpy.context.scene.camera = o


FP = (0.150, -0.310, -0.021)  # front left pivot


def tilt_all(c, a, spin=(20, 65, 110, 35)):
    for u, s in zip(("front_R", "front_L", "rear_R", "rear_L"), spin):
        c[f"tilt_{u}"], c[f"spin_{u}"] = float(a), float(s)


def shot(name, c):
    if name == "hero_hover":
        hangar()
        tilt_all(c, 90)
        camera((-1.50, -1.62, 0.56), (0.46, 0.0, 0.0), 42, (0.15, -0.3, 0), 8)
    elif name == "hero_cruise":
        hangar()
        tilt_all(c, 0)
        c["aileron_R"], c["aileron_L"] = 9.0, -9.0
        camera((-1.25, -1.15, 1.55), (0.50, 0.0, 0), 38, None, 8, math.radians(12))
    elif name == "top_view":
        studio()
        tilt_all(c, 60)
        camera((0.35, -0.55, 3.3), (0.52, 0, 0), 50, None, 11, math.radians(-72))
    elif name == "tilt_hover":
        hangar()
        area((-0.35, -0.95, 0.35), FP, 0.25, 5, (0.95, 0.97, 1))
        tilt_all(c, 90)
        camera(
            (0.02, -0.80, 0.07), (0.172, -0.31, 0.018), 58, (0.15, -0.335, 0.02), 4.5
        )
    elif name == "tilt_transition":
        hangar()
        area((-0.35, -0.95, 0.35), FP, 0.25, 5, (0.95, 0.97, 1))
        tilt_all(c, 45)
        camera(
            (-0.10, -0.76, 0.09), (0.150, -0.31, 0.005), 58, (0.13, -0.335, 0.02), 4.5
        )
    elif name == "aileron_linkage":
        hangar()
        area((0.70, -1.0, -0.40), (0.45, -0.6, 0), 0.30, 9, (1, 0.94, 0.87))
        area((0.15, -0.75, -0.45), (0.45, -0.6, 0), 0.4, 6, (0.75, 0.86, 1))
        c["aileron_L"] = -16.0
        camera(
            (0.31, -0.86, -0.235),
            (0.452, -0.605, -0.012),
            55,
            (0.44, -0.6, -0.015),
            5.6,
        )
    elif name == "side_view":
        hangar()
        tilt_all(c, 90)
        camera((-0.15, -3.0, 0.12), (0.50, 0, -0.04), 62, None, 8)
    elif name == "underside":
        studio()
        tilt_all(c, 0)
        bpy.data.objects["floor"].hide_render = True
        area((-0.8, -1.2, -2.0), (0.5, 0, 0), 1.6, 90)
        camera((-0.75, -1.25, -1.55), (0.50, 0, 0), 42, None, 11)
    elif name == "inside":
        studio()
        tilt_all(c, 90)
        for n in (
            "battery_hatch",
            "wing_fairing",
            "rear_deck",
            "tail_cap",
            "wing_centre_skin",
            "wing_skin_L",
            "tail_skin_L",
            "tail_centre_skin",
            "gps_cover",
        ):
            bpy.data.objects[n].hide_render = True
        camera((-0.55, -1.35, 1.65), (0.42, -0.12, 0), 42, None, 11)
    else:
        raise SystemExit(f"unknown shot {name}")


def render(name, size, spp):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.filepath = os.path.abspath(f"../out/render/{name}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    ctl = build()
    if ARGS[0] == "save":
        shot("hero_hover", ctl)
        ctl.update_tag()
        for me in bpy.data.meshes:
            me.update()
        bpy.ops.wm.save_as_mainfile(
            filepath=os.path.abspath("../out/dolphin_vtol.blend"), compress=True
        )
    else:
        w, h = (int(q) for q in (ARGS[2] if len(ARGS) > 2 else "960x540").split("x"))
        shot(ARGS[1], ctl)
        ctl.update_tag()
        bpy.context.view_layer.update()
        render(ARGS[1], (w, h), int(ARGS[3]) if len(ARGS) > 3 else 24)
