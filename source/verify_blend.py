"""Open the delivered .blend and report what is in it."""

import sys

import bpy

bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
kinds = {}
for o in bpy.data.objects:
    kinds[o.type] = kinds.get(o.type, 0) + 1
print("objects", kinds, "cameras", [c.name for c in bpy.data.cameras])
print(
    "empty meshes",
    [o.name for o in bpy.data.objects if o.type == "MESH" and not o.data.polygons],
)
print(
    "no material",
    [o.name for o in bpy.data.objects if o.type == "MESH" and not o.data.materials][:5],
)
print("empties", [o.name for o in bpy.data.objects if o.type == "EMPTY"])
print(
    "missing files",
    [i.filepath for i in bpy.data.images if i.source == "FILE" and not i.packed_file],
)
print("scene camera", bpy.context.scene.camera, "actions", len(bpy.data.actions))
