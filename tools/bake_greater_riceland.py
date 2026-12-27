"""Bring the eroded Greater Riceland extent onto the baked terrain and mesh colliders."""
import ast
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

project = Path(__file__).resolve().parents[1]
exports = project / "exports/World Machine Full Terrain"
scene = bpy.context.scene
collection = bpy.data.collections["Baked terrain and collision"]
out_dir = Path(bpy.data.filepath).parent


def smooth(lo, hi, z):
    t = np.clip((z - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def read(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    values = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(values)
    bpy.data.images.remove(image)
    return values.reshape(h, w, 4)[..., 0] * 3600 - 160


height = read(exports / "returned/Greater Riceland height.png")
unweathered = read(exports / "Riceland 19km massifs source.png")
coordinates = np.linspace(-9600, 9600, 1025)
core = np.maximum(abs(coordinates[:, None]), abs(coordinates)) <= 576
assert np.max(abs(height[core] - unweathered[core])) <= .056


def sample(x, y):
    u = np.clip((x + 9600) / 19200 * 1024, 0, 1024)
    v = np.clip((y + 9600) / 19200 * 1024, 0, 1024)
    i, j = np.minimum(u.astype(int), 1023), np.minimum(v.astype(int), 1023)
    a, b = u - i, v - j
    return (height[j, i] * (1 - a) + height[j, i + 1] * a) * (1 - b) + (
        height[j + 1, i] * (1 - a) + height[j + 1, i + 1] * a) * b


old_def = ast.parse((project / "tools/expand_mountains.py").read_text())
lakes = next(ast.literal_eval(n.value) for n in old_def.body if isinstance(n, ast.Assign)
             and any(getattr(t, "id", "") == "lakes" for t in n.targets))


def keep_lake_beds(x, y, old, new):
    for _, px, py, rx, ry, angle, level, depth in lakes:
        dx, dy = x - px, y - py
        distance = np.hypot((dx * np.cos(angle) + dy * np.sin(angle)) / rx,
                            (dy * np.cos(angle) - dx * np.sin(angle)) / ry)
        # A long beach and bank grade joins the basin to the revised foothills.
        bank = np.maximum(0, distance - .98) * min(rx, ry)
        limit = level + 5 + .32 * bank + .002 * bank**2
        blend = smooth(2.10, 1.10, distance)
        graded = new * (1 - blend) + np.minimum(limit, new) * blend
        original = smooth(1.21, 1.03, distance)
        new = graded * (1 - original) + old * original
        # Inner tarns are limited to their own basin mask.
    return new


outer = [o for o in collection.objects if o.name.startswith("Outer ground ")]
assert len(outer) == 160
material = outer[0].data.materials[0].copy()
material.name = "Greater Riceland · stone, meadow and alpine snow"
shader = material.node_tree
principled = next(n for n in shader.nodes if n.type == "BSDF_PRINCIPLED")
surface = principled.inputs["Base Color"]
src = surface.links[0].from_socket
for attr_name, color in [("mountain_meadow", (.12, .19, .083, 1)),
                         ("mountain_snow", (.77, .84, .91, 1))]:
    attr = shader.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = attr_name
    mix = shader.nodes.new("ShaderNodeMixRGB")
    mix.inputs[2].default_value = color
    shader.links.new(attr.outputs["Fac"], mix.inputs[0])
    shader.links.new(src, mix.inputs[1])
    src = mix.outputs[0]
shader.links.new(src, surface)


def paint(mesh, points):
    rows, cols = points.shape[:2]
    x, y, z = points.transpose(2, 0, 1)
    drow, dcol = np.gradient(points, axis=0), np.gradient(points, axis=1)
    vertical = np.cross(drow, dcol)
    up = np.maximum(0, vertical[..., 2] / np.maximum(np.linalg.norm(vertical, axis=2), .001))
    elevation = 1480 + 220 * np.sin(x / 1410 + np.sin(y / 830)) + 95 * np.sin(y / 680)
    minerality = smooth(.82, .48, up)
    alpine = smooth(elevation, elevation + 430, z) * smooth(.26, .78, up)
    low = .61 * smooth(1490, 780, z) * smooth(.45, .93, up)
    green, gray, snow = np.array([.22, .36, .15]), np.array([.29, .30, .285]), np.array([.81, .88, .92])
    color = green * (1 - minerality[..., None]) + gray * minerality[..., None]
    color = color * (1 - alpine[..., None]) + snow * alpine[..., None]
    rgb = np.ones((rows, cols, 4), np.float32)
    rgb[..., :3] = color
    study = mesh.color_attributes.get("Study") or mesh.color_attributes.new(name="Study", type="BYTE_COLOR", domain="POINT")
    study.data.foreach_set("color", rgb.ravel())
    for name, data in (("mountain_meadow", low), ("mountain_snow", alpine)):
        mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(data, dtype=np.float32).ravel())
    mesh.materials[0] = material


boundaries = {}
for obj in outer:
    mesh = obj.data
    pts = np.empty((153, 257, 3), np.float32)
    mesh.vertices.foreach_get("co", pts.ravel())
    x, y, z = pts.transpose(2, 0, 1)
    r = np.maximum(abs(x), abs(y))
    blend = smooth(585, 1190, r)
    target = keep_lake_beds(x, y, z, sample(x, y))
    z[:] = z * (1 - blend) + target * blend
    mesh.vertices.foreach_set("co", pts.ravel())
    mesh.update()
    paint(mesh, pts)
    ring, side = (int(n) for n in obj.name.split()[-1].split("-"))
    if ring == 8:
        boundaries[side] = pts[-1].copy()

edge = np.vstack([boundaries[i][:-1] for i in range(1, 21)])
assert edge.shape == (5120, 3)


def tile(name, positions):
    rows, cols = positions.shape[:2]
    idx = np.arange(rows * cols, dtype=np.int32).reshape(rows, cols)
    loops = np.stack((idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]), axis=-1)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(rows * cols)
    mesh.vertices.foreach_set("co", positions.ravel())
    mesh.loops.add(loops.size)
    mesh.loops.foreach_set("vertex_index", loops.ravel())
    count = loops.size // 4
    mesh.polygons.add(count)
    mesh.polygons.foreach_set("loop_start", np.arange(count, dtype=np.int32) * 4)
    mesh.polygons.foreach_set("use_smooth", np.ones(count, dtype=bool))
    mesh.update(calc_edges=True)
    assert mesh.polygons[0].normal.z > 0
    mesh.materials.append(material)
    paint(mesh, positions)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["terrain_collision"] = "static triangle mesh"
    return obj


new_tiles = []
previous_strip = {}
for i in range(0, 384, 96):
    offsets = np.arange(i, i + 97) * 18.75
    for first in range(0, 5120, 256):
        idx = np.arange(first, first + 257) % 5120
        directions = edge[idx, :2].astype(np.float64) / 2400
        xy = (2400 + offsets[:, None, None]) * directions
        x, y = xy.transpose(2, 0, 1)
        positions = np.dstack((x, y, sample(x, y))).astype(np.float32)
        if i == 0:
            positions[0] = edge[idx]
        else:
            assert np.array_equal(previous_strip[first], positions[0])
        previous_strip[first] = positions[-1].copy()
        if first:
            assert np.array_equal(previous_border, positions[:, 0])
        else:
            closed_border = positions[:, 0].copy()
        previous_border = positions[:, -1].copy()
        new_tiles.append(tile(f"Greater range {i // 96 + 1:02d}-{first // 256 + 1:02d}", positions))
    assert np.array_equal(previous_border, closed_border)

# Remove distant floating placeholder rock props from this walk export only.
for obj in tuple(scene.objects):
    if obj.type != "MESH" or obj in collection.objects.values():
        continue
    if max(abs(obj.location.x), abs(obj.location.y)) > 580 and obj.name.startswith(
            ("Span", "West spur", "Ledge talus", "River chips", "Rim", "Village ledge")):
        obj.hide_render = True
        obj.hide_set(True)

for obj in bpy.context.selected_objects:
    obj.select_set(False)
for obj in new_tiles:
    obj.select_set(True)
bpy.context.view_layer.objects.active = new_tiles[0]
bpy.ops.rigidbody.objects_add(type="PASSIVE")
for obj in new_tiles:
    body = obj.rigid_body
    body.collision_shape = "MESH"
    body.mesh_source = "BASE"
    body.use_margin = True
    body.collision_margin = 0
    obj.select_set(False)
assert len(collection.objects) == 304
assert all(o.rigid_body and o.rigid_body.collision_shape == "MESH" for o in collection.objects)
scene["terrain_tiles"] = 304
scene["terrain_description"] = "19.2 km landscape, 2,400 m local radius with exact original ravine detail, 18.75 m regional build"
bpy.context.preferences.filepaths.save_version = 0
# The permanent terrain tiles keep their existing collider mesh data, so a single terrain
# surface is used by Blender physics and by the walk tool.
output = out_dir / "Rice Land - Greater Riceland.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
scene.rigidbody_world.enabled = False
scene.render.resolution_x, scene.render.resolution_y = 1500, 900
scene.cycles.samples = 14
camera = bpy.data.objects.new("Greater Riceland overview", bpy.data.cameras.new("Regional overview"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.clip_end = 65_000
camera.data.lens = 38
camera.location = (17600, -21800, 15800)
camera.rotation_euler = (Vector((0, 0, 650)) - camera.location).to_track_quat("-Z","Y").to_euler()
scene.render.filepath = str(out_dir / "Greater Riceland mountains.png")
bpy.ops.render.render(write_still=True)
