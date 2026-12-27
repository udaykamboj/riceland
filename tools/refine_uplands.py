"""Run with the Alignment blend open in background Blender."""
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

scene = bpy.context.scene
ground = next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys)
source = Path(bpy.data.filepath)
output = source.parent.parent / "Uplands"
output.mkdir(exist_ok=True)

evaluated = ground.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
coords = np.empty(len(evaluated.vertices) * 3, dtype=np.float32)
evaluated.vertices.foreach_get("co", coords)
points = coords.reshape(-1, 3)
x, y, z = points.T

def ease(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)

def mound(cx, cy, width, length):
    return np.exp(-2.1 * (((x - cx) / width)**2 + ((y - cy) / length)**2))

# Shape the hills south of the valley into interleaved ridges with their own drainage.
west = 11 * mound(-298, -356, 121, 160) + 7 * mound(-209, -454, 90, 127)
east = 12 * mound(284, -360, 134, 161) + 8 * mound(385, -472, 116, 86)
swales = np.zeros_like(z)
for center, direction, amplitude in [(-235, 1, 4.6), (-355, -1, 3.3),
                                     (221, -1, 4.9), (340, 1, 3.5)]:
    line = center + direction * (33 * np.sin((y + 350) / 85) + .21 * (y + 370))
    width = 8 + 7 * ease(-260, -485, y)
    swales += amplitude * np.exp(-((x-line)/width)**2 - ((y+360)/163)**2)
zone = (ease(-163, -225, y) * ease(-553, -488, y)
        * ease(69, 158, np.abs(x)) * ease(551, 470, np.abs(x)))
delta = zone * (west + east - swales)

def mask(name):
    values = np.empty(len(z), dtype=np.float32)
    ground.data.attributes[name].data.foreach_get("value", values)
    return ease(.02, .2, values)

for name in ("bench", "corridor", "paddies", "channel"):
    delta *= 1 - mask(name)

# Keep the new relief behind each accepted camera, with a margin for mesh faces.
for name in ("Valley", "Basin"):
    transform = bpy.data.objects[name].matrix_world.inverted()
    forward = -np.einsum("ij,j->i", points, np.array(transform[2])[:3]) - transform[2][3]
    proposed = forward - delta * transform[2][2]
    delta *= ease(-12, -30, np.maximum(forward, proposed))

previous = ground.data.shape_keys.key_blocks[-1]
key = ground.shape_key_add(name="05 • Southern ridges and dry swales", from_mix=False)
key.relative_key = previous
rest = np.empty_like(coords)
previous.data.foreach_get("co", rest)
rest.reshape(-1, 3)[:, 2] += delta
key.data.foreach_set("co", rest)
key.value = 1
ground["Upland edit"] = "Added terrain relief south of the two reference cameras."
print(f"Changed vertices: {np.count_nonzero(np.abs(delta) > .01)}; elevation change {delta.min():.2f} to {delta.max():.2f} m", flush=True)

collection = bpy.data.collections.new("Terrain review cameras")
scene.collection.children.link(collection)
def camera(name, position, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_end = 4000
    obj = bpy.data.objects.new(name, data)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return obj

cameras = [
    camera("Southern uplands", (14,-639,240), (12,-325,31), 32),
    camera("Western shelf", (-146,43,56), (-37,34,12), 25),
    camera("Upper ravine", (27,159,149), (-1,88,37), 33),
    camera("Across the terraces", (38,-28,32), (-18,20,8), 28),
]
scene.camera = bpy.data.objects["Valley"]
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output / "Rice Land - Uplands.blend"), compress=True)

scene.render.resolution_x = 1152
scene.render.resolution_y = 648
scene.render.resolution_percentage = 100
for obj in cameras:
    scene.camera = obj
    scene.render.filepath = str(output / (obj.name + ".png"))
    bpy.ops.render.render(write_still=True)

scene.render.resolution_percentage = 50
for name in ("Basin", "Valley"):
    scene.camera = bpy.data.objects[name]
    for label, strength in (("Before",0),("After",1)):
        key.value = strength
        scene.render.filepath = f"/tmp/rl-preserve-{name}-{label}.png"
        bpy.ops.render.render(write_still=True)
