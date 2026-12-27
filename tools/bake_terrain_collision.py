"""Bake the Rice Land terrain into stationary Blender meshes with matching mesh colliders.

Run in background Blender with the Rock Shelves blend open.
"""
from pathlib import Path

import bpy
import numpy as np

scene = bpy.context.scene
source = Path(bpy.data.filepath)
output = source.parent.parent / "Baked Terrain"
output.mkdir(exist_ok=True)
inner = next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys)
outer = scene.objects["Mountain chain and lake basins"]
patch = scene.objects["Terrain detail around player camera"]
ground_material = bpy.data.materials["Scanned mountain ground • slope and shore masks"]
depsgraph = bpy.context.evaluated_depsgraph_get()


def positions(mesh, shape):
    data = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", data.ravel())
    return data.reshape(*shape, 3)


def attribute(mesh, name, shape, channels=1, default=0):
    layer = mesh.attributes.get(name)
    size = len(mesh.vertices)
    data = np.full((size, channels), default, np.float32)
    if layer:
        layer.data.foreach_get("value" if channels == 1 else "color", data.ravel())
    return data.reshape(shape if channels == 1 else (*shape, channels))


def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, seed):
    """Continuous seeded lattice noise. Each sample is independent of tile boundaries."""
    ix = np.floor(x).astype(np.int32)
    iy = np.floor(y).astype(np.int32)
    u = smooth(0, 1, x - ix)
    v = smooth(0, 1, y - iy)

    def corner(a, b):
        bits = a.astype(np.uint32) * np.uint32(0x5DA2C875)
        bits ^= b.astype(np.uint32) * np.uint32(0x9E3779B1)
        bits ^= np.uint32(seed)
        bits ^= bits >> 16
        bits *= np.uint32(0x7FEB352D)
        bits ^= bits >> 15
        return (bits >> 8).astype(np.float32) * (2 / 16777215) - 1

    low = corner(ix, iy) * (1 - u) + corner(ix + 1, iy) * u
    high = corner(ix, iy + 1) * (1 - u) + corner(ix + 1, iy + 1) * u
    return low * (1 - v) + high * v


def height_source(name):
    image = bpy.data.images[name]
    w, h = image.size
    pixels = np.empty(w * h * image.channels, np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(h, w, image.channels)[..., 0].copy()


ribs = height_source("World Machine Ground Ribs 48m.png")
steps = height_source("World Machine Ground Steps 48m.png")


def sample_height(texture, x, y, span, offset_x, offset_y):
    height, width = texture.shape
    u = (1 - abs((x / span + offset_x) % 2 - 1)) * (width - 1)
    v = (1 - abs((y / span + offset_y) % 2 - 1)) * (height - 1)
    i, j = u.astype(np.int32), v.astype(np.int32)
    ni, nj = np.minimum(i + 1, width - 1), np.minimum(j + 1, height - 1)
    fu, fv = u - i, v - j
    return (texture[j, i] * (1 - fu) + texture[j, ni] * fu) * (1 - fv) + (
        texture[nj, i] * (1 - fu) + texture[nj, ni] * fu) * fv


def ground_relief(x, y):
    # Broad folds bend the swales in different directions across the map.
    warp_x = x + 10 * noise(x / 36, y / 36, 17)
    warp_y = y + 10 * noise(x / 44, y / 44, 83)
    suite = noise(x / 43, y / 38, 331)
    drainage = .72 * noise(warp_x / 13, warp_y / 20, 37) + .28 * noise(x / 8, y / 11, 39)
    swales = -.53 * (1 - smooth(.035, .30, abs(drainage - .13))) * smooth(-.66, .16, suite)
    # An irregular rock exposure field gives short ledges with a broad weathered foot.
    bedrock = .76 * noise(warp_x / 11, warp_y / 15, 265) + .24 * noise(x / 6, y / 9, 97)
    fracture = sample_height(steps, x, y, 49, .27, .43)
    bedrock += .15 * (fracture - .58)
    outcrop = smooth(-.015, .25, bedrock) * (.44 + .56 * smooth(-.35, .40, suite))
    foot = smooth(-.35, .36, bedrock)
    ledges = 1.26 * outcrop + .20 * foot
    broad_ground = .23 * noise(x / 24, y / 25, 103) + .16 * noise(x / 8, y / 9, 401)
    weathering = .18 * (sample_height(ribs, x, y, 67, .45, .11) - .59)
    scree_ground = .16 * noise(warp_x / 4.8, warp_y / 6.6, 595) * smooth(-.5, .1, bedrock)
    lip = smooth(-.045, .075, bedrock) * (1 - smooth(.14, .27, bedrock))
    lip *= smooth(-.67, .42, suite) * (.55 + .45 * smooth(-.5, .5, noise(x / 4, y / 5, 12)))
    return ledges + swales + broad_ground + weathering + scree_ground, lip


inner_mesh = inner.evaluated_get(depsgraph).data
inner_shape = (1281, 1281)
inner_base = positions(inner_mesh, inner_shape)
inner_z = inner_base[..., 2].copy()
inner_color = attribute(inner_mesh, "Study", inner_shape, 4)
protected = np.maximum.reduce([
    attribute(inner_mesh, name, inner_shape)
    for name in ("paddies", "bench", "corridor", "channel")
])
inner_allow = 1 - smooth(.08, .46, protected)
outer_shape = (230, 1280)
outer_base = positions(outer.data, outer_shape)
outer_color = attribute(outer.data, "Study", outer_shape, 4)
outer_wetness = attribute(outer.data, "shore_wetness", outer_shape)
outer_allow = attribute(outer.data, "relief_allowed", outer_shape)
del inner_mesh

x, y, z = inner_base.transpose(2, 0, 1)
gx = np.gradient(z, axis=0) / np.gradient(x, axis=0)
gy = np.gradient(z, axis=1) / np.gradient(y, axis=1)
slope = 1 / np.sqrt(1 + gx * gx + gy * gy)
del gx, gy
radius = np.maximum(abs(x), abs(y))
relief, exposure = ground_relief(x, y)
scale = inner_allow * smooth(.52, .88, slope) * (.19 + .90 * smooth(95, 250, radius))
change = relief * scale
inner_exposure = np.clip(exposure * scale, 0, 1)
del relief, exposure, scale
assert np.max(np.abs(change[protected >= .46])) == 0
z += change
assert np.array_equal(z[protected >= .46], inner_z[protected >= .46])
print("Ravine mask preserved", np.count_nonzero(protected >= .46),
      "vertices. Inner relief range", float(change.min()), float(change.max()), flush=True)
del change, slope, protected

# Keep texture projection in shared world coordinates through all tile borders.
def remove_from_scene(obj):
    for collection in list(obj.users_collection):
        if collection in list(scene.collection.children_recursive) or collection == scene.collection:
            collection.objects.unlink(obj)


collection = bpy.data.collections.new("Baked terrain and collision")
scene.collection.children.link(collection)
tiles = []

# Reveal rock only along irregular ledge faces while retaining the existing slope and wetness blend.
shader = ground_material.copy()
shader.name = "Scanned ground with exposed shelf edges"
nodes = shader.node_tree.nodes
links = shader.node_tree.links
geometry = next(n for n in nodes if n.type == "NEW_GEOMETRY")
normal = next(link.to_node for link in geometry.outputs["Normal"].links
              if link.to_node.type == "SEPXYZ")
slope_blend = next(link.to_node for link in normal.outputs["Z"].links
                   if link.to_node.type == "MAP_RANGE")
existing_links = [link.to_socket for link in slope_blend.outputs["Result"].links]
exposure_attr = nodes.new("ShaderNodeAttribute")
exposure_attr.attribute_name = "shelf_rock_exposure"
mix_exposure = nodes.new("ShaderNodeMath")
mix_exposure.operation = "MAXIMUM"
links.new(slope_blend.outputs["Result"], mix_exposure.inputs[0])
links.new(exposure_attr.outputs["Fac"], mix_exposure.inputs[1])
for socket in existing_links:
    links.new(mix_exposure.outputs[0], socket)


def tile_mesh(name, points, color, exposed, wetness=None):
    rows, cols = points.shape[:2]
    mesh = bpy.data.meshes.new(name)
    coords = np.ascontiguousarray(points, dtype=np.float32)
    assert np.isfinite(coords).all()
    faces = (rows - 1) * (cols - 1)
    ids = np.arange(rows * cols, dtype=np.int32).reshape(rows, cols)
    quads = np.stack((ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]), axis=-1)
    mesh.vertices.add(rows * cols)
    mesh.vertices.foreach_set("co", coords.ravel())
    mesh.loops.add(faces * 4)
    mesh.loops.foreach_set("vertex_index", quads.ravel())
    mesh.polygons.add(faces)
    mesh.polygons.foreach_set("loop_start", np.arange(faces, dtype=np.int32) * 4)
    mesh.polygons.foreach_set("use_smooth", np.ones(faces, dtype=bool))
    mesh.update(calc_edges=True)
    assert len(mesh.polygons) == faces and mesh.polygons[0].loop_total == 4
    assert mesh.polygons[0].normal.z > 0
    mesh.color_attributes.new(name="Study", type="BYTE_COLOR", domain="POINT").data.foreach_set(
        "color", np.ascontiguousarray(color, dtype=np.float32).ravel())
    if wetness is not None:
        mesh.attributes.new("shore_wetness", "FLOAT", "POINT").data.foreach_set(
            "value", np.ascontiguousarray(wetness, dtype=np.float32).ravel())
    mesh.attributes.new("shelf_rock_exposure", "FLOAT", "POINT").data.foreach_set(
        "value", np.ascontiguousarray(exposed, dtype=np.float32).ravel())
    mesh.materials.append(shader)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["terrain_collision"] = "static triangle mesh"
    tiles.append(obj)
    return obj


for i in range(0, 1280, 160):
    for j in range(0, 1280, 160):
        region = (slice(i, i + 161), slice(j, j + 161))
        tile_mesh(f"Ravine {i // 160 + 1:02d}-{j // 160 + 1:02d}", inner_base[region], inner_color[region], inner_exposure[region])
print("64 inner tiles complete", flush=True)

def perimeter(values):
    return np.concatenate([values[-1, :-1], values[:0:-1, -1],
                           values[0, :0:-1], values[:-1, 0]])

seam = perimeter(inner_base)
seam_color = perimeter(inner_color)
angles = len(seam)
ring_count = 1216  # 1.5 m radial spacing. The shared circumferential grid opens toward the map edge.
uniform = np.column_stack((
    np.r_[np.ones(1280), np.linspace(1, -1, 1280, endpoint=False),
          -np.ones(1280), np.linspace(-1, 1, 1280, endpoint=False)],
    np.r_[np.linspace(-1, 1, 1280, endpoint=False), np.ones(1280),
          np.linspace(1, -1, 1280, endpoint=False), -np.ones(1280)]))
# The source outer ring spans the same four sides, with nonuniform angular spacing.
outer_xy = outer_base[1, :, :2] / 576
angular_axis = np.concatenate([
    side * 320 + (outer_xy[side * 320:(side + 1) * 320, axis] * sign + 1) * 160
    for side, (axis, sign) in enumerate(((1, 1), (0, -1), (1, -1), (0, 1)))
])
assert np.all(np.diff(angular_axis) > 0)

def outer_tile(rows, columns):
    idx = columns % angles
    distance = rows[:, None] * 1.5
    blend = smooth(0, 42, distance)[..., None]
    direction = (1 - blend) * (seam[idx, :2] / 576) + blend * uniform[idx]
    xy = (576 + distance[..., None]) * direction
    original_angle = np.empty(direction.shape[:2], np.float64)
    for side, (axis, sign) in enumerate(((1, 1), (0, -1), (1, -1), (0, 1))):
        on_side = (idx // 1280) == side
        original_angle[:, on_side] = side * 320 + (direction[:, on_side, axis] * sign + 1) * 160
    fractional = np.interp(original_angle, np.r_[angular_axis, 1280], np.arange(1281))
    a = np.floor(fractional).astype(np.int32)
    u = fractional - a
    a %= 1280
    b = (a + 1) % 1280
    f = distance / 8 + 1
    r = np.minimum(f.astype(np.int32), 228)
    t = f - r

    def interpolate(data):
        is_color = data.ndim == 3
        vertical = t[..., None] if is_color else t
        horizontal = u[..., None] if is_color else u
        low = data[r, a] * (1 - horizontal) + data[r, b] * horizontal
        high = data[r + 1, a] * (1 - horizontal) + data[r + 1, b] * horizontal
        return low * (1 - vertical) + high * vertical

    h = interpolate(outer_base[..., 2])
    color = interpolate(outer_color)
    wet = interpolate(outer_wetness)
    allowed = interpolate(outer_allow)
    # Use a continuous slope field so the masks stay identical at seams.
    weight = smooth(0, 16, distance)
    relief, exposed = ground_relief(xy[..., 0], xy[..., 1])
    scale = weight * 1.09 * allowed * (1 - smooth(.55, 1.35, interpolate(outer_grade)))
    h += relief * scale
    h = h * weight + seam[idx, 2] * (1 - weight)
    color = color * weight[..., None] + seam_color[idx] * (1 - weight[..., None])
    coords = np.dstack((xy, h)).astype(np.float32)
    if rows[0] == 0:
        coords[0] = seam[idx]
    return coords, color, np.clip(exposed * scale, 0, 1), wet * weight

radial_diff = np.gradient(outer_base, axis=0)
side_diff = np.roll(outer_base, -1, axis=1) - np.roll(outer_base, 1, axis=1)
outer_grade = np.maximum(
    np.abs(radial_diff[..., 2]) / np.linalg.norm(radial_diff[..., :2], axis=-1),
    np.abs(side_diff[..., 2]) / np.linalg.norm(side_diff[..., :2], axis=-1))
prior_strip = {}
for i in range(0, ring_count, 152):
    rows = np.arange(i, i + 153)
    previous_border = None
    first_border = None
    for j in range(0, angles, 256):
        columns = np.arange(j, j + 257)
        coords, color, exposed, wet = outer_tile(rows, columns)
        if i == 0:
            assert np.array_equal(coords[0], seam[columns % angles])
        else:
            assert np.array_equal(coords[0], prior_strip[j])
        if previous_border is not None:
            assert np.array_equal(previous_border, coords[:, 0])
        else:
            first_border = coords[:, 0].copy()
        previous_border = coords[:, -1].copy()
        prior_strip[j] = coords[-1].copy()
        tile_mesh(f"Outer ground {i // 152 + 1:02d}-{j // 256 + 1:02d}", coords, color, exposed, wet)
    assert np.array_equal(previous_border, first_border)
    print("Finished outer ring strip", i // 152 + 1, "of 8", flush=True)

# Existing terrain and loose source objects are replaced only in the playable scene.
for obj in (inner, outer, patch, *[o for o in scene.objects if o.name.startswith("Closed stone variant")]):
    remove_from_scene(obj)
for obj in bpy.context.selected_objects:
    obj.select_set(False)
for obj in tiles:
    obj.select_set(True)
bpy.context.view_layer.objects.active = tiles[0]
bpy.ops.rigidbody.objects_add(type="PASSIVE")
for obj in tiles:
    body = obj.rigid_body
    body.collision_shape = "MESH"
    body.mesh_source = "BASE"
    body.use_margin = True
    body.collision_margin = 0
    obj.select_set(False)
assert len(scene.rigidbody_world.collection.objects) >= len(tiles)
assert all(obj.rigid_body and obj.rigid_body.type == "PASSIVE"
           and obj.rigid_body.collision_shape == "MESH" for obj in tiles)
scene["terrain_description"] = "4800 m × 4800 m baked terrain. Passive collision uses the same tile mesh."
scene["terrain_tiles"] = len(tiles)
scene["terrain_vertices"] = sum(len(obj.data.vertices) for obj in tiles)
print("Verified", scene["terrain_tiles"], "static colliders over", scene["terrain_vertices"], "vertices", flush=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output / "Rice Land - Baked Terrain.blend"), compress=True)

scene.render.resolution_x = 1200
scene.render.resolution_y = 675
scene.cycles.samples = 10
if scene.rigidbody_world:
    # Preview cameras move across fixed terrain. Disable physics in the render session only.
    scene.rigidbody_world.enabled = False
for frame, name in (
        (41, "Southern ridge"), (201, "Outer mountain pass"), (1, "Ravine trail")):
    scene.frame_set(frame)
    scene.render.filepath = str(output / (name + ".png"))
    bpy.ops.render.render(write_still=True)
