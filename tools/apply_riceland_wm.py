"""Apply the verified World Machine regional elevation delta to the baked Blender terrain."""
import ast
from pathlib import Path
import shutil
import bpy
import numpy as np

project = Path(__file__).resolve().parents[1]
world = bpy.context.scene
source = project / "exports/World Machine Full Terrain/returned"
baseline_path = source / "Riceland original baseline.png"
if not baseline_path.exists():
    shutil.copyfile("/tmp/Riceland World Machine baseline.png", baseline_path)


def read_height(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    cols, rows = image.size
    data = np.empty(rows * cols * 4, np.float32)
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    return data.reshape(rows, cols, 4)[:, :, 0]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


original = read_height(baseline_path)
revised = read_height(source / "Riceland regional height.png")
assert original.shape == revised.shape == (1025, 1025)
raster_xy = np.linspace(-2400, 2400, 1025)
protected = np.maximum(abs(raster_xy[:, None]), abs(raster_xy)) <= 576
assert np.array_equal(original[protected], revised[protected])
regional_delta = (revised - original) * 1103
mountains = ast.parse((project / "tools/expand_mountains.py").read_text())
lakes = next(ast.literal_eval(node.value) for node in mountains.body if isinstance(node, ast.Assign)
             and any(getattr(t, "id", "") == "lakes" for t in node.targets))


def sample(data, x, y):
    u = np.clip((x + 2400) / 4800 * 1024, 0, 1024)
    v = np.clip((y + 2400) / 4800 * 1024, 0, 1024)
    i, j = np.minimum(u.astype(int), 1023), np.minimum(v.astype(int), 1023)
    a, b = u - i, v - j
    return (data[j, i] * (1 - a) + data[j, i + 1] * a) * (1 - b) + (
        data[j + 1, i] * (1 - a) + data[j + 1, i + 1] * a) * b


def merge_lake_shores(x, y, old, revised):
    """Fit the glacial basins into nearby slopes and retain their wetted beds."""
    for _, cx, cy, rx, ry, angle, level, _ in lakes:
        dx, dy = x - cx, y - cy
        distance = np.hypot((dx * np.cos(angle) + dy * np.sin(angle)) / rx,
                            (dy * np.cos(angle) - dx * np.sin(angle)) / ry)
        cut = np.maximum(distance - 1.00, 0) * min(rx, ry)
        shore_limit = level + 10 + .52 * cut + .003 * cut * cut
        shoulder = np.minimum(revised, shore_limit)
        merge = smooth(1.78, 1.20, distance) * smooth(585, 700, np.maximum(abs(x), abs(y)))
        result = revised * (1 - merge) + shoulder * merge
        basin = smooth(1.25, 1.02, distance) * smooth(585, 650, np.maximum(abs(x), abs(y)))
        revised = result * (1 - basin) + old * basin
    return revised


outer = [obj for obj in bpy.data.collections["Baked terrain and collision"].objects
         if obj.name.startswith("Outer ground ")]
assert len(outer) == 160
for obj in outer:
    mesh = obj.data
    coords = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", coords.ravel())
    x, y, z = coords.T
    d = sample(regional_delta, x, y)
    developed = merge_lake_shores(x, y, z, z + d)
    locked = np.maximum(abs(x), abs(y)) <= 576
    assert np.array_equal(developed[locked].astype(np.float32), z[locked])
    z[:] = developed
    mesh.vertices.foreach_set("co", coords.ravel())
    mesh.update()
    weather = mesh.color_attributes["Study"]
    colors = np.empty((len(coords), 4), np.float32)
    weather.data.foreach_get("color", colors.ravel())
    relief = coords.reshape(153, 257, 3)
    tangent = np.gradient(relief, axis=1)
    outward = np.gradient(relief, axis=0)
    n = np.cross(outward, tangent).reshape(-1, 3)
    up = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), .001)
    rock = smooth(.90, .57, up) * smooth(60, 285, z)
    snowline = 344 + 41 * np.sin(x / 295) + 21 * np.sin(y / 223)
    exposure = smooth(snowline, snowline + 100, z) * smooth(.24, .59, up)
    alpine = np.array([.28, .285, .27])
    snow = np.array([.75, .82, .87])
    colors[:, :3] = colors[:, :3] * (1 - rock[:, None]) + rock[:, None] * alpine
    colors[:, :3] = colors[:, :3] * (1 - exposure[:, None]) + exposure[:, None] * snow
    weather.data.foreach_set("color", colors.ravel())
    snow_attr = mesh.attributes.new("alpine_snow", "FLOAT", "POINT")
    snow_attr.data.foreach_set("value", np.asarray(exposure, np.float32))
    assert obj.rigid_body.collision_shape == "MESH" and obj.rigid_body.mesh_source == "BASE"

# Use the terrain's existing packed scans for rock and soil. Higher shelves take snow
# from the elevation/slope mask in both material render and solid walk preview.
shader = outer[0].data.materials[0].node_tree
principled = next(n for n in shader.nodes if n.type == "BSDF_PRINCIPLED")
color_input = principled.inputs["Base Color"]
original_color = color_input.links[0].from_socket
mask = shader.nodes.new("ShaderNodeAttribute")
mask.attribute_name = "alpine_snow"
weather = shader.nodes.new("ShaderNodeMixRGB")
weather.inputs[2].default_value = (.67, .75, .80, 1)
shader.links.new(mask.outputs["Fac"], weather.inputs[0])
shader.links.new(original_color, weather.inputs[1])
shader.links.new(weather.outputs[0], color_input)

# Update extant passive colliders by saving the same tiles with their changed geometry.
world["terrain_description"] = "Original central ravine and baked relief, with World Machine developed outer ranges."
world["terrain_world_machine_source"] = "exports/Rice Land Full Terrain.tmd"
bpy.context.preferences.filepaths.save_version = 0
dest = Path(bpy.data.filepath).parent / "Rice Land - Walk Test.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
world.rigidbody_world.enabled = False
world.render.resolution_x, world.render.resolution_y = 1440, 810
world.cycles.samples = 14
if world.objects.get("Mountain region"):
    world.camera = world.objects["Mountain region"]
    world.render.filepath = str(dest.parent / "Riceland alpine overview.png")
    bpy.ops.render.render(write_still=True)
