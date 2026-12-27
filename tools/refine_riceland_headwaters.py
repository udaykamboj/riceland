"""Refine the reference-scale mountains and connect North Lake to the existing ravine."""
import ast
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
scene = bpy.context.scene
terrain = bpy.data.collections["Baked terrain and collision"]
native = root / "assets/terrain/Mountain Region/Rice Land - Mountain Region.blend"
with bpy.data.libraries.load(str(native), link=False) as (source, dest):
    dest.meshes = ["Perimeter terrain"]
original_mesh = dest.meshes[0]
assert original_mesh and len(original_mesh.vertices) == 230 * 1280


def values(mesh, prop, count, collection=None):
    arr = np.empty(count, np.float32)
    (mesh.vertices if collection is None else collection).foreach_get(prop, arr)
    return arr


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# Reuse the same world-coordinate erosion basis as the baked walking terrain.
syntax = ast.parse((root / "tools/bake_terrain_collision.py").read_text())
noise = next(node for node in syntax.body if isinstance(node, ast.FunctionDef) and node.name == "noise")
exec(compile(ast.Module(body=[noise], type_ignores=[]), __file__, "exec"))
lattice_noise = noise


def noise(x, y, length, seed):
    return lattice_noise(x / length, y / length, seed)

rings = values(original_mesh, "co", 230 * 1280 * 3).reshape(230, 1280, 3)
colors = values(original_mesh, "color", 230 * 1280 * 4, original_mesh.color_attributes["Study"].data).reshape(230, 1280, 4)
z_src = rings[..., 2]
direction = rings[1, :, :2] / 576
azimuth = np.concatenate([
    i * 320 + (direction[i * 320:(i + 1) * 320, row] * sign + 1) * 160
    for i, (row, sign) in enumerate(((1, 1), (0, -1), (1, -1), (0, 1)))
])
assert np.all(np.diff(azimuth) > 0)


def original(x, y, data):
    radial = np.maximum(abs(x), abs(y))
    with np.errstate(divide="ignore", invalid="ignore"):
        direction_x, direction_y = x / radial, y / radial
    side = np.where(abs(x) >= abs(y), np.where(x > 0, 0, 2), np.where(y > 0, 1, 3))
    along = np.choose(side, [direction_y, -direction_x, -direction_y, direction_x])
    fraction = np.interp(side * 320 + (along + 1) * 160, np.r_[azimuth, 1280], np.arange(1281))
    a = fraction.astype(np.int32)
    u = fraction - a
    a %= 1280
    b = (a + 1) % 1280
    f = np.clip((radial - 576) / 8 + 1, 1, 229)
    row = np.minimum(f.astype(np.int32), 228)
    t = f - row
    if data.ndim == 3:
        t, u = t[..., None], u[..., None]
    return (data[row, a] * (1 - u) + data[row, b] * u) * (1 - t) + (
        data[row + 1, a] * (1 - u) + data[row + 1, b] * u) * t


radial = np.gradient(rings, axis=0)
along = np.roll(rings, -1, axis=1) - np.roll(rings, 1, axis=1)
normal = np.cross(radial, along)
nz = normal[..., 2] / np.maximum(np.linalg.norm(normal, axis=-1), .001)
coarse = z_src.copy()
for _ in range(3):
    coarse = (.40 * coarse + .15 * (np.roll(coarse, 1, 1) + np.roll(coarse, -1, 1) +
                                    np.vstack((coarse[:1], coarse[:-1])) +
                                    np.vstack((coarse[1:], coarse[-1:]))))


def box_blur(data, radius, axis, periodic):
    padding = [(0, 0), (0, 0)]
    padding[axis] = (radius, radius)
    extended = np.pad(data, padding, mode="wrap" if periodic else "edge")
    cumulative = np.cumsum(extended, axis=axis, dtype=np.float64)
    initial = [(0, 0), (0, 0)]
    initial[axis] = (1, 0)
    cumulative = np.pad(cumulative, initial)
    start = [slice(None), slice(None)]
    stop = start.copy()
    start[axis] = slice(None, -(radius * 2 + 1))
    stop[axis] = slice(radius * 2 + 1, None)
    return (cumulative[tuple(stop)] - cumulative[tuple(start)]) / (2 * radius + 1)


# Broad relief controls the profile. The original peaks remain in place, but their bases
# connect to long slopes instead of rising as the walls of isolated towers.
wide = box_blur(box_blur(z_src, 24, 0, False), 14, 1, True)
wide = box_blur(box_blur(wide, 11, 0, False), 7, 1, True)
foothills = box_blur(box_blur(z_src, 15, 0, False), 8, 1, True)


def refine_peaks(x, y, baseline):
    grade = original(x, y, nz)
    shoulder = original(x, y, foothills)
    mass = original(x, y, wide)
    high_ground = smooth(220, 540, np.maximum(baseline, shoulder))
    cliff = smooth(.86, .42, grade)
    softened = baseline + (mass - baseline) * high_ground * (.31 + .36 * cliff)
    skirt = np.maximum(0, shoulder - baseline) * .53 * smooth(45, 225, shoulder)
    skirt *= smooth(335, 105, baseline)
    softened += skirt
    # Compress upper elevations gradually. No flat height limit is imposed.
    excess = np.maximum(0, softened - 320)
    softened -= excess - 365 * np.tanh(excess / 520)
    mountain = smooth(130, 418, softened)
    face = smooth(.94, .50, grade) * mountain
    nx, ny, _ = original(x, y, normal).transpose(2, 0, 1)
    horizontal = np.maximum(np.hypot(nx, ny), .001)
    stretch = 28 * noise(x, y, 192, 49)
    wx, wy = x + nx / horizontal * stretch, y + ny / horizontal * stretch
    gullies = -(1 - abs(noise(wx, wy, 88, 43))) ** 4 * smooth(-.53, .31, noise(x, y, 148, 73))
    breaks = .6 * noise(wx, wy, 38, 103) + .24 * noise(x, y, 17, 133)
    talus = 7 * noise(x, y, 43, 307) * smooth(100, 300, softened) * smooth(.46, .82, grade)
    return softened - baseline + face * (26 * gullies + 17 * breaks) + talus


lake_source = ast.parse((root / "tools/expand_mountains.py").read_text())
lake_specs = next(ast.literal_eval(n.value) for n in lake_source.body if isinstance(n, ast.Assign)
                  and any(getattr(t, "id", "") == "lakes" for t in n.targets))


def grade_lakes(x, y, terrain_z):
    context = np.zeros_like(terrain_z)
    target_sum = np.zeros_like(terrain_z)
    weight_sum = np.zeros_like(terrain_z)
    for seed, (name, cx, cy, rx, ry, angle, level, depth) in enumerate(lake_specs):
        dx, dy = x - cx, y - cy
        u = (dx * np.cos(angle) + dy * np.sin(angle)) / rx
        v = (dy * np.cos(angle) - dx * np.sin(angle)) / ry
        radius = np.hypot(u, v)
        theta = np.arctan2(v, u)
        shore_form = (
            .078 * np.sin(theta * 3 + seed * .83)
            + .049 * np.cos(theta * 5 - seed * .74)
            + .050 * noise(x, y, max(36, min(rx, ry) * .30), 904 + seed)
        )
        radius += shore_form * smooth(.45, .89, radius)
        # One sloping bed meets an irregular shore. The gentle littoral shelf is wider
        # where the new bays meet flatter low ground.
        basin = level - .35 - depth * np.maximum(0, 1 - radius**2) ** 1.8
        apron = np.maximum(0, radius - 1) * min(rx, ry)
        bank = level - .35 + (.13 + .065 * np.sin(theta + seed)) * apron + .0013 * apron**2
        bed_and_shore = np.where(radius <= 1, basin, np.minimum(terrain_z + 2, bank))
        if name in {"North lake", "East high lake", "West glacial lake"}:
            # The three substantial lakes retain their characteristic small island.
            island = np.exp(-((x - cx + .16 * rx) / (.115 * rx))**2
                            - ((y - cy - .21 * ry) / (.18 * ry))**2)
            bed_and_shore += depth * 1.08 * island
        blend = smooth(1.56, .99, radius) * smooth(585, 710, np.maximum(abs(x), abs(y)))
        # Blend overlapping bank aprons continuously, with the nearer basin dominant.
        influence = blend ** 5
        target_sum += influence * bed_and_shore
        weight_sum += influence
        context = np.maximum(context, blend)
    mean = np.divide(target_sum, weight_sum, out=terrain_z.copy(), where=weight_sum > 0)
    return terrain_z + (mean - terrain_z) * context


# Use the actual center and lower bed of the existing ravine's north opening.
reference = bpy.data.scenes["Ravine reference views"]
bpy.context.window.scene = reference
source_ground = next(o for o in reference.objects if o.type == "MESH" and o.data.shape_keys)
ref_mesh = source_ground.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
grid = values(ref_mesh, "co", 1281 * 1281 * 3).reshape(1281, 1281, 3)
channel = values(ref_mesh, "value", 1281 * 1281, ref_mesh.attributes["channel"].data).reshape(1281, 1281)
bpy.context.window.scene = scene
iy = grid[0, :, 1]
river_sections = []
water_rows = np.arange(-576, 576.1, 1.5)
xx = grid[:, 0, 0]

for y in water_rows:
    idx = min(np.searchsorted(iy, y), len(iy) - 1)
    banks = np.flatnonzero((channel[:, idx] > .62) & (abs(xx) < 110))
    assert len(banks) > 1, (y, len(banks))
    # Survey a low part of the designated channel. The island splits the water naturally.
    left, right = float(xx[banks[0]]), float(xx[banks[-1]])
    floor_row = grid[banks, idx, 2]
    bed = float(np.quantile(floor_row, .18))
    river_sections.append((y, (left + right) * .5, (right - left) * .5, bed))
river_sections = np.array(river_sections)
valley_stage = river_sections[:, 3] + .96
# Fit a downstream-falling stage without changing a vertex of the preserved ravine.
valley_stage = np.maximum.accumulate(valley_stage)
valley_stage = np.convolve(np.pad(valley_stage, (2, 2), mode="edge"), np.array([1, 2, 3, 2, 1]) / 9, mode="valid")
# The sample row nearest each cataract can be several tenths of a meter away.
# Fit the actual transect, so the falling sheet remains visible over the rock lip.
q = np.linspace(-.8475, .8475, 7)
wet_ceiling = []
for y, cx, width, _ in river_sections:
    upper = np.clip(np.searchsorted(iy, y), 1, len(iy) - 1)
    lower = upper - 1
    frac = (y - iy[lower]) / (iy[upper] - iy[lower])
    xs = cx + width * q
    trace = np.interp(xs, xx, grid[:, lower, 2]) * (1 - frac)
    trace += np.interp(xs, xx, grid[:, upper, 2]) * frac
    wet_ceiling.append(np.min(trace) + .44)
valley_stage = np.maximum.accumulate(np.maximum(valley_stage, wet_ceiling))
stage_at_seam = float(valley_stage[-1])
seam_x = float(river_sections[-1, 1])
lake = scene.objects["North lake"]
lake_stage = float(lake.data.vertices[0].co.z)
assert 75 < stage_at_seam < lake_stage

# Route the lake outlet through the lowest suitable nearby saddle. Costs favor modest cut
# and fill and keep the meander continuous. Control points are sampled in Blender meters.
ys = np.arange(576., 1176.1, 6.)
xs = np.arange(-132., 181., 3.)
xx_route, yy_route = np.meshgrid(xs, ys)
desired = stage_at_seam + (lake_stage - .035 - stage_at_seam) * smooth(576, 1070, ys)
rows = original(xx_route, yy_route, z_src)
bed = desired - 1.10
cost = np.abs(rows - bed[:, None]) + .055 * (xs[None] - 26) ** 2 / 36
cost[-1] += 2 * abs(xs - 110)
scores = np.full(len(xs), np.inf)
scores[np.argmin(abs(xs - seam_x))] = 0
parents = []
for row in cost[1:]:
    routing = np.full((len(xs), len(xs)), np.inf)
    for shift in range(-3, 4):
        usable = np.arange(max(0, shift), min(len(xs), len(xs) + shift))
        routing[usable, usable - shift] = scores[usable - shift] + abs(shift) * 2.7
    parents.append(np.argmin(routing, axis=1))
    scores = row + np.min(routing, axis=1)
indices = [int(scores.argmin())]
for p in reversed(parents):
    indices.append(int(p[indices[-1]]))
path_x = xs[indices[::-1]]
path_x = np.convolve(np.pad(path_x, (4, 4), mode="edge"), np.array([1,2,3,4,5,4,3,2,1]) / 25, mode="valid")
path_x[:6] = seam_x + (path_x[:6] - seam_x) * np.linspace(0, 1, 6)
half_width = 8.7 + noise(path_x, ys, 87, 7) * 3 + 9 * smooth(1020, 1120, ys)
half_width[:8] += (river_sections[-1, 2] - half_width[0]) * np.linspace(1, 0, 8)
curve_y = np.arange(576, 1176.01, 1.5)
curve_x = np.interp(curve_y, ys, path_x)
curve_w = np.interp(curve_y, ys, half_width)
curve_z = np.interp(curve_y, ys, desired)
print("North Lake stage", lake_stage, "original ravine junction", seam_x, stage_at_seam, flush=True)
assert np.all(np.diff(curve_z) >= -1e-10)


def sculpt_outlet(x, y, terrain_z):
    core_z = np.interp(y, curve_y, curve_z)
    center = np.interp(y, curve_y, curve_x)
    channel_width = np.interp(y, curve_y, curve_w)
    dist = abs(x - center)
    # Broad blended shoulders keep the notched saddle from looking like a trench wall.
    coverage = (1 - smooth(channel_width * .88, channel_width * 4.1 + 27, dist))
    coverage *= smooth(576, 601, y) * smooth(1176, 1100, y)
    lower = core_z - 1.8
    margin_z = lower + 3.6 * smooth(.62 * channel_width, 1.45 * channel_width, dist)
    margin_z += .035 * np.maximum(0, dist - channel_width)
    return terrain_z * (1 - coverage) + margin_z * coverage


outer_shader = next(o.data.materials[0] for o in terrain.objects if o.name.startswith("Outer ground")).copy()
outer_shader.name = "Reference limestone, meadows and high snow"
nodes = outer_shader.node_tree.nodes
links = outer_shader.node_tree.links
principled = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
surface_input = principled.inputs["Base Color"]
original_albedo = surface_input.links[0].from_socket
for attribute, color in (("compact_meadow", (.147,.236,.106,1)), ("compact_snow", (.70,.79,.84,1))):
    mask_node = nodes.new("ShaderNodeAttribute")
    mask_node.attribute_name = attribute
    blend_node = nodes.new("ShaderNodeMixRGB")
    links.new(mask_node.outputs["Fac"], blend_node.inputs[0])
    links.new(original_albedo, blend_node.inputs[1])
    blend_node.inputs[2].default_value = color
    original_albedo = blend_node.outputs[0]
links.new(original_albedo, surface_input)

for obj in terrain.objects:
    if not obj.name.startswith("Outer ground"):
        continue
    mesh = obj.data
    coords = values(mesh, "co", len(mesh.vertices) * 3).reshape(153, 257, 3)
    x, y, z = coords.transpose(2, 0, 1)
    r = np.maximum(abs(x), abs(y))
    weight = smooth(576, 690, r)
    baseline = original(x, y, z_src)
    fine = .18 * noise(x, y, 11, 731) + .19 * noise(x, y, 22, 507)
    candidate = baseline + refine_peaks(x, y, baseline) + fine * smooth(65, 147, baseline)
    # The existing lake water levels and sockets are retained.
    composed = z * (1 - weight) + candidate * weight
    sculpted = sculpt_outlet(x, y, grade_lakes(x, y, composed))
    assert np.array_equal(sculpted[r <= 576].astype(np.float32), z[r <= 576])
    z[:] = sculpted
    mesh.vertices.foreach_set("co", coords.ravel())
    mesh.update()
    tint = original(x, y, colors)
    previous = values(mesh, "color", len(mesh.vertices) * 4, mesh.color_attributes["Study"].data).reshape(153, 257, 4)
    tint = previous * (1 - weight[..., None]) + tint * weight[..., None]
    # Preserve the original alpine color on rock shoulders, breaking up monolithic white faces.
    damp = original(x, y, nz)
    crag = smooth(.79, .38, damp) * smooth(235, 515, z) * .62
    tint[..., :3] = tint[..., :3] * (1 - crag[..., None]) + np.array([.33,.34,.34]) * crag[..., None]
    mesh.color_attributes["Study"].data.foreach_set("color", np.ascontiguousarray(tint, dtype=np.float32).ravel())
    snowline = 451 + 64 * noise(x, y, 290, 18) + 36 * noise(x, y, 74, 132)
    snow = smooth(snowline, snowline + 145, z) * smooth(.17, .62, damp) * weight
    meadow = .48 * smooth(480, 115, z) * smooth(.65, .97, damp) * weight
    for name, data in (("compact_snow", snow), ("compact_meadow", meadow)):
        mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(data, dtype=np.float32).ravel())
    mesh.materials[0] = outer_shader

# Regional and ravine water use the same material, and share one cross-section at y=576.
river = bpy.data.collections.new("North Lake headwaters and ravine river")
scene.collection.children.link(river)
material = bpy.data.materials["Mountain water"].copy()
material.name = "Riceland flowing water"
nodes = material.node_tree.nodes
shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value = (.019, .093, .100, 1)
shader.inputs["Emission Color"].default_value = (.012, .044, .046, 1)
shader.inputs["Emission Strength"].default_value = .12
shader.inputs["Roughness"].default_value = .27
for name, *_ in lake_specs:
    scene.objects[name].data.materials[0] = material

points = np.vstack((river_sections[:, :3], np.column_stack((curve_y, curve_x, curve_w))[1:]))
stage = np.r_[valley_stage, curve_z[1:]]
# Let the existing ground hide the extended outer columns behind the banks.
cross = np.linspace(-1, 1, 9)
vertices = np.stack((points[:, 1, None] + points[:, 2, None] * 1.13 * cross,
                     np.broadcast_to(points[:, 0, None], (len(points), len(cross))),
                     np.broadcast_to(stage[:, None], (len(points), len(cross)))), axis=-1)
indices = np.arange(len(points) * len(cross)).reshape(len(points), len(cross))
faces = np.stack((indices[:-1, :-1], indices[:-1, 1:], indices[1:, 1:], indices[1:, :-1]), axis=-1)
mesh = bpy.data.meshes.new("Connected lake outlet and river surface")
mesh.from_pydata(vertices.reshape(-1, 3).tolist(), [], faces.reshape(-1, 4).tolist())
mesh.materials.append(material)
river_obj = bpy.data.objects.new("North Lake → original ravine river", mesh)
river.objects.link(river_obj)
river_obj["source_lake"] = "North lake"
river_obj["lake_level_m"] = lake_stage
river_obj["ravine_junction_level_m"] = stage_at_seam
scene["terrain_description"] = "Original 4.8 km Mountain Region landform, refined faces and North Lake headwaters."
scene["terrain_tiles"] = len(terrain.objects)
assert len(terrain.objects) == 224
assert all(o.rigid_body and o.rigid_body.collision_shape == "MESH" for o in terrain.objects)
bpy.context.preferences.filepaths.save_version = 0
output = Path(bpy.data.filepath).parent / "Rice Land - Refined Headwaters.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
scene.rigidbody_world.enabled = False
scene.render.resolution_x, scene.render.resolution_y = 1580, 888
scene.cycles.samples = 16
scene.camera = scene.objects["Mountain region"]
scene.render.filepath = str(output.parent / "Riceland refined mountains.png")
bpy.ops.render.render(write_still=True)
camera = bpy.data.objects.new("Headwaters survey", bpy.data.cameras.new("Headwaters survey"))
scene.collection.objects.link(camera)
camera.location = (570, 1660, 535)
camera.rotation_euler = (Vector((70, 760, 48)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 43
camera.data.clip_end = 12000
scene.camera = camera
scene.render.filepath = str(output.parent / "Riceland North Lake to ravine.png")
bpy.ops.render.render(write_still=True)
