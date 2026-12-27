"""Refine the reference-scale mountains and connect North Lake to the existing ravine."""
import ast
import gc
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from riceland_ravine_details import dress_ravine, Survey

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
# Recover the original terrain before the old lake bowls were carved. This restores
# the same mountain slopes and foothills under the former pond shapes.
landform_script = ast.parse((root / "tools/expand_mountains.py").read_text())
instructions = [n for n in landform_script.body if 34 <= getattr(n, "lineno", 0) < 98]
region_x, region_y, region_z = rings.transpose(2, 0, 1)
namespace = {"np": np, "x": region_x, "y": region_y}
exec(compile(ast.Module(body=instructions, type_ignores=[]), "Mountain relief", "exec"), namespace)
blend_old = smooth(580, 790, np.maximum(abs(region_x), abs(region_y)))
new_land = namespace["land"]
recovered = region_z * (1 - blend_old) + new_land * blend_old
rings[..., 2] = recovered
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


def grade_foothills(x, y, z):
    # A broad crest spans the narrow low strip in the northern ridge. Break
    # the skyline with two shoulders and taper the fill into the headwater cirque.
    ridge_x = 137 + 63 * np.sin((y - 1190) / 370) - 27 * noise(x, y, 290, 71)
    across = abs(x - ridge_x)
    shoulder = (.70 * original(ridge_x - 196, y, foothills)
                + .30 * original(ridge_x + 202, y, foothills))
    crest = shoulder - 13 + 16 * noise(x, y, 121, 167) + 7 * noise(x, y, 48, 99)
    crest -= 82 * smooth(34, 225, across)
    closure = smooth(1240, 1495, y) * smooth(2375, 2190, y) * smooth(259, 78, across)
    z = z + np.maximum(0, crest - z) * closure

    # Lobes and intervening hollows at the foot of the ring. The terraces
    # follow the lobes and break up before meeting the valley floor.
    landforms = (
        (-740, 655, 260, 390, -.57, 117), (-650, -623, 260, 330, .61, 91),
        (-1180, -45, 320, 480, -.11, 138), (-929, -1320, 345, 260, .52, 128),
        (632, 627, 240, 355, .48, 105), (1060, 112, 340, 480, -.60, 127),
        (759, -570, 283, 415, -.67, 110), (667, -1322, 315, 286, .66, 95),
        (-431, 1128, 204, 295, -.81, 64), (589, 1090, 202, 260, .78, 78),
        (-620, -2184, 320, 195, .72, 58), (415, -2150, 310, 260, -.48, 78),
    )
    relief = np.zeros_like(z)
    for cx, cy, length, breadth, angle, height in landforms:
        dx, dy = x - cx, y - cy
        u = (dx * np.cos(angle) + dy * np.sin(angle)) / length
        v = (-dx * np.sin(angle) + dy * np.cos(angle)) / breadth
        v -= .23 * np.sin(u * 2.9)
        radius = np.hypot(u, v) + .14 * noise(x, y, 144, 79)
        body = height * smooth(1.51, .06, radius) ** 1.44
        ledges = 5.6 * (np.floor(body / 19) - body / 19 + .5)
        ledges *= smooth(.97, .61, abs(v)) * smooth(1.16, .87, radius)
        relief += np.maximum(0, body + ledges)
    washes = 9 * (1 - abs(noise(x * 1.6, y, 120, 275))) ** 6
    return z + smooth(590, 815, np.maximum(abs(x), abs(y))) * smooth(318, 164, z) * (
        relief - washes * smooth(5, 46, relief))


lake_source = ast.parse((root / "tools/expand_mountains.py").read_text())
lake_specs = next(ast.literal_eval(n.value) for n in lake_source.body if isinstance(n, ast.Assign)
                  and any(getattr(t, "id", "") == "lakes" for t in n.targets))


LAKE_X, LAKE_Y = 130.0, 1067.0
LAKE_RX, LAKE_RY = 132.0, 119.0


def lake_radius(x, y):
    u = (x - LAKE_X - .22 * (y - LAKE_Y) - 13 * np.sin((y - LAKE_Y) / 57)) / LAKE_RX
    v = (y - LAKE_Y) / LAKE_RY
    r = np.hypot(u, v)
    theta = np.arctan2(v, u)
    shore = (.13 * np.sin(2 * theta + .57) + .075 * np.cos(3 * theta + .9)
             + .068 * np.sin(5 * theta - .4) + .055 * noise(x, y, 52, 904)
             + .027 * noise(x, y, 24, 638))
    return r + shore * smooth(.37, .85, r)


def grade_source_lake(x, y, z):
    r = lake_radius(x, y)
    shore_distance = (r - 1) * min(LAKE_RX, LAKE_RY)
    # A shallow moraine lake in the low basin. Shore work fades out before the
    # mountains and cannot remove their toes or expose a uniform cut wall.
    length_to_bank = np.maximum(0, -shore_distance)
    shallows = 1.55 * smooth(0, 25 + 12 * smooth(125, 220, x), length_to_bank)
    deep_basin = 13.2 * smooth(11, 105, length_to_bank)
    deep_basin *= .74 + .26 * smooth(1130, 1010, y)
    bottom = lake_stage - .04 - shallows - deep_basin
    backshore = lake_stage - .04 + np.maximum(0, shore_distance) * (
        .096 + .055 * noise(x, y, 53, 201))
    target = np.where(r <= 1, bottom, np.maximum(z, backshore))
    weight = smooth(1.48, .99, r) * smooth(lake_stage + 59, lake_stage + 18, z)
    blended = z + (target - z) * weight
    rim = smooth(.98, 1.12, r) * smooth(1.66, 1.26, r)
    return blended + (np.maximum(blended, backshore) - blended) * rim


# Use the actual center and lower bed of the existing ravine's north opening.
reference = bpy.data.scenes["Ravine reference views"]
source_ground = next(o for o in reference.objects if o.type == "MESH" and o.data.shape_keys)
ref_mesh = source_ground.data
keys = ref_mesh.shape_keys.key_blocks
grid = values(ref_mesh, "co", 1281 * 1281 * 3, keys[0].data)
for key in keys[1:]:
    if key.value and not key.mute:
        coordinates = values(ref_mesh, "co", grid.size, key.data)
        previous = values(ref_mesh, "co", grid.size, key.relative_key.data)
        grid += (coordinates - previous) * key.value
grid = grid.reshape(1281, 1281, 3)
del coordinates, previous
channel = values(ref_mesh, "value", 1281 * 1281, ref_mesh.attributes["channel"].data).reshape(1281, 1281)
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
ys = np.arange(576., 1116.1, 6.)
xs = np.arange(-132., 181., 3.)
xx_route, yy_route = np.meshgrid(xs, ys)
desired = stage_at_seam + (lake_stage - .035 - stage_at_seam) * smooth(576, 1012, ys)
rows = original(xx_route, yy_route, z_src)
bed = desired - 1.10
cost = np.abs(rows - bed[:, None]) + .055 * (xs[None] - 26) ** 2 / 36
cost[-1] += 3 * abs(xs - LAKE_X)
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
half_width = 8.7 + noise(path_x, ys, 87, 7) * 3 + 9 * smooth(990, 1080, ys)
half_width[:8] += (river_sections[-1, 2] - half_width[0]) * np.linspace(1, 0, 8)
curve_y = np.arange(576, 1116.01, 1.5)
curve_x = np.interp(curve_y, ys, path_x)
# Approach the basin from its downstream end. The lake extends farther west
# upstream, so following that shore would leave a thin berm beside the outlet.
approach = np.interp(curve_y, (895., 1006., 1116.), (float(np.interp(895., ys, path_x)), 101., 130.))
outlet_weight = smooth(860, 946, curve_y)
curve_x += (approach - curve_x) * outlet_weight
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
    bay = lake_radius(x, y)
    coverage *= smooth(576, 600, y) * smooth(.74, .99, bay)
    lower = core_z - 1.8
    sediment = .35 * noise(x, y, 17, 227) + .18 * noise(x, y, 6, 514)
    margin_z = lower + 3.9 * smooth(.53 * channel_width, 1.24 * channel_width, dist + sediment * 2)
    margin_z += .034 * np.maximum(0, dist - channel_width) + sediment
    return terrain_z * (1 - coverage) + margin_z * coverage


def profile(points, stages, widths, spacing=2.5):
    points = np.asarray(points, dtype=float)
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    t = np.linspace(0, distance[-1], int(distance[-1] / spacing) + 1)
    x = np.interp(t, distance, points[:, 0])
    y = np.interp(t, distance, points[:, 1])
    z = np.interp(t, distance, stages)
    w = np.interp(t, distance, widths)
    return np.column_stack((x, y, z, w))


# Follow the southern ravine floor first, then thread the ridge between the
# opposing massifs. Stations are downstream distances from the original seam.
stations = np.array([
    [0, river_sections[0, 1]], [55, -55], [153, -94], [282, -160],
    [422, -170], [530, -136], [630, -162], [744, -169],
    [874, -206], [1010, -194], [1135, -227], [1270, -211],
    [1415, -234], [1540, -258], [1680, -216], [1824, -201],
])
distance = np.arange(0., 1824.1, 1.5)
seam_tangent = (river_sections[0, 1] - river_sections[1, 1]) / 1.5
tangents = np.gradient(stations[:, 1], stations[:, 0])
tangents[0] = np.clip(seam_tangent, -.7, .7)
segment = np.clip(np.searchsorted(stations[:, 0], distance) - 1, 0, len(stations) - 2)
span = stations[segment + 1, 0] - stations[segment, 0]
t = (distance - stations[segment, 0]) / span
center = ((2 * t**3 - 3 * t**2 + 1) * stations[segment, 1]
          + (t**3 - 2 * t**2 + t) * span * tangents[segment]
          + (-2 * t**3 + 3 * t**2) * stations[segment + 1, 1]
          + (t**3 - t**2) * span * tangents[segment + 1])
south_y = -576 - distance
south_stage = valley_stage[0] - .013 * distance
for start, stop, drop in ((75, 112, 5.1), (367, 393, 7.5), (659, 691, 5.8),
                          (991, 1007, 5.0), (1379, 1411, 3.8)):
    south_stage -= drop * smooth(start, stop, distance)
south_width = (17 + 4.0 * noise(center, south_y, 132, 245)
               - 5.5 * smooth(650, 850, distance) * smooth(1480, 1260, distance))
south_width += (river_sections[0, 2] - south_width[0]) * (1 - smooth(0, 80, distance))
south = np.column_stack((center, south_y, south_stage, south_width))
assert np.all(np.diff(south_stage) < 0)
print("Southern ravine exit", south[-1, :3], flush=True)


def grade_southern_ravine(x, y, z):
    stage = np.interp(y, south_y[::-1], south_stage[::-1])
    width = np.interp(y, south_y[::-1], south_width[::-1])
    offset = x - np.interp(y, south_y[::-1], center[::-1])
    # Terraces widen below the cascades. Asymmetrical talus skirts and short,
    # staggered rock ledges give the gorge a wider base and a broken silhouette.
    outer = np.maximum(0, abs(offset) - width)
    bend = noise(x, y, 76, 348)
    fracture = noise(x + 12 * bend, y, 40, 503)
    fine = noise(x, y, 12, 73)
    ridgeline = smooth(-1290, -1660, y) * smooth(-2350, -2010, y)
    buttress = smooth(-.7, .7, noise(np.where(offset < 0, -260, 250), y, 242, 682))
    wall_run = 240 + ridgeline * (235 + 95 * buttress)
    slope = (outer / wall_run) ** 1.43
    apron = stage + 1.2 + .075 * outer + (306 + 74 * buttress) * slope
    apron += (12 * fracture + 4.8 * fine) * smooth(8, 72, outer)
    ledges = 11 * smooth(-.12, .40, noise(x * 1.43, y, 112, 535))
    apron += ledges * smooth(18, 110, outer)
    apron += ridgeline * 64 * buttress * smooth(34, 187, outer) * smooth(550, 265, outer)
    bank = stage - 1.75 + 3.0 * smooth(.43 * width, 1.01 * width,
                                         abs(offset) + 1.4 * fine)
    bank += .44 * bend + .25 * fine
    # Raise relic depressions across the low shelf and blend cuts into the ridge.
    shelf = z + (apron - z) * (1 - smooth(width + 24, width + 85, abs(offset)))
    wall = np.minimum(shelf, apron)
    relief = z + (wall - z) * smooth(wall_run + 255 + 41 * fracture,
                                    wall_run * .61 + 29 * bend, outer)
    profile = relief + (bank - relief) * (1 - smooth(width, width + 15, abs(offset)))
    influence = smooth(0, 34, -y - 576)
    # Carry the wet bed over the outer side of the tile join.
    channel_limit = np.where(abs(offset) < .68 * width, stage - .55, np.inf)
    profile = np.minimum(z + (profile - z) * influence,
                         channel_limit + 180 * smooth(12, 0, -y - 576))
    return np.where(y < -576, profile, z)

# Springs and slope runoff enter from the northwestern slopes. A gravel apron
# dissipates the feeder where it enters the shallow end of the lake.
inlet = profile(
    [(80, 1283), (88, 1260), (80, 1231), (94, 1209), (108, 1178), (123, 1152), (133, 1128)],
    [118., 110., 105., 99., 94., lake_stage + .038, lake_stage - .05],
    [.06, 3.7, 4.2, 3.9, 4.5, 5.8, 6.5],
)


def carve_feeder(x, y, z, path):
    lo = np.array([x.min(), y.min()])
    hi = np.array([x.max(), y.max()])
    margin = 49
    ids = np.r_[np.arange(0, len(path) - 1, 5), len(path) - 1]
    starts, ends = ids[:-1], ids[1:]
    low = np.minimum(path[starts, :2], path[ends, :2])
    high = np.maximum(path[starts, :2], path[ends, :2])
    nearby = np.all((low <= hi + margin) & (high >= lo - margin), axis=1)
    if not nearby.any():
        return z
    nearest = np.full_like(x, np.inf)
    stage = np.zeros_like(x)
    width = np.zeros_like(x)
    for i, j in zip(starts[nearby], ends[nearby]):
        xa, ya, za, wa = path[i]
        xb, yb, zb, wb = path[j]
        dx, dy = xb - xa, yb - ya
        fraction = np.clip(((x - xa) * dx + (y - ya) * dy) / (dx * dx + dy * dy), 0, 1)
        dist = np.hypot(x - xa - fraction * dx, y - ya - fraction * dy)
        closer = dist < nearest
        nearest = np.minimum(nearest, dist)
        stage = np.where(closer, za + fraction * (zb - za), stage)
        width = np.where(closer, wa + fraction * (wb - wa), width)
    bank = stage - .78 + 2.75 * smooth(np.maximum(.2, width * .40), width * .94 + .23, nearest)
    bank += .185 * np.maximum(0, nearest - width)
    influence = (1 - smooth(width * .74, 48, nearest))
    # Stop shaping once the feeder is within open water.
    influence *= smooth(.71, .99, lake_radius(x, y))
    return z + (bank - z) * influence


outer_shader = next(o.data.materials[0] for o in terrain.objects if o.name.startswith("Outer ground")).copy()
outer_shader.name = "Reference limestone, meadows and high snow"
nodes = outer_shader.node_tree.nodes
links = outer_shader.node_tree.links
principled = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
surface_input = principled.inputs["Base Color"]
original_albedo = surface_input.links[0].from_socket
for node in nodes:
    if node.type == "ATTRIBUTE" and node.attribute_name == "alpine_snow":
        # The source mask was baked before the southern gorge was cut.
        node.attribute_name = "removed_alpine_mask"
for attribute, color in (("compact_meadow", (.096,.23,.09,1)), ("compact_snow", (.64,.73,.76,1))):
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
    candidate = grade_foothills(x, y, candidate)
    # The existing lake water levels and sockets are retained.
    composed = z * (1 - weight) + candidate * weight
    soil = grade_source_lake(x, y, composed)
    soil = carve_feeder(x, y, soil, inlet)
    sculpted = grade_southern_ravine(x, y, sculpt_outlet(x, y, soil))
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
    # Recolor the slopes using the actual gorge grade after carving.
    tangent = np.gradient(coords, axis=1)
    outward = np.gradient(coords, axis=0)
    surface_normal = np.cross(outward, tangent)
    up = surface_normal[..., 2] / np.maximum(np.linalg.norm(surface_normal, axis=-1), .001)
    moss_variation = .045 * noise(x, y, 61, 95) + .024 * noise(x, y, 18, 79)
    green = np.array([.095, .238, .105]) + moss_variation[..., None]
    stone = np.array([.275, .289, .263]) + moss_variation[..., None]
    local_color = stone + (green - stone) * smooth(.40, .83, up)[..., None]
    corridor = weight * smooth(940, 280, abs(x)) * smooth(435, 165, z) * .84
    tint[..., :3] += (local_color - tint[..., :3]) * corridor[..., None]
    wet_mask = mesh.attributes.get("shore_wetness")
    if wet_mask:
        downstream_stage = np.interp(y, south_y[::-1], south_stage[::-1])
        downstream_offset = abs(x - np.interp(y, south_y[::-1], center[::-1]))
        bank = (smooth(46, 18, downstream_offset) * smooth(-2.8, -.1, z - downstream_stage)
                * smooth(3.7, .2, z - downstream_stage) * smooth(-576, -610, y))
        wet_mask.data.foreach_set("value", np.asarray(bank, np.float32).ravel())
    mesh.color_attributes["Study"].data.foreach_set("color", np.ascontiguousarray(tint, dtype=np.float32).ravel())
    snowline = 544 + 39 * noise(x, y, 290, 18) + 19 * noise(x, y, 74, 132)
    snow = smooth(snowline, snowline + 145, z) * smooth(.17, .62, damp) * weight
    meadow = .48 * smooth(480, 115, z) * smooth(.65, .97, damp) * weight
    for name, data in (("compact_snow", snow), ("compact_meadow", meadow)):
        mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(data, dtype=np.float32).ravel())
    mesh.materials[0] = outer_shader

# Blend the central tiles and outer ring with a common rock and vegetation
# palette in world coordinates. Preserve the scanned material texture underneath.
def add_slope_palette(material):
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    surface = shader.inputs["Base Color"]
    scan = surface.links[0].from_socket
    weight = nodes.new("ShaderNodeAttribute")
    weight.attribute_name = "ravine_palette_weight"
    color = nodes.new("ShaderNodeAttribute")
    color.attribute_name = "ravine_palette"
    blend = nodes.new("ShaderNodeMixRGB")
    links.new(weight.outputs["Fac"], blend.inputs[0])
    links.new(scan, blend.inputs[1])
    links.new(color.outputs["Color"], blend.inputs[2])
    links.new(blend.outputs["Color"], surface)


for material in {obj.data.materials[0] for obj in terrain.objects}:
    add_slope_palette(material)

for obj in terrain.objects:
    mesh = obj.data
    coordinates = values(mesh, "co", len(mesh.vertices) * 3)
    x, y, z = coordinates.reshape(-1, 3).T
    normals = values(mesh, "normal", len(mesh.vertices) * 3).reshape(-1, 3)
    radial = np.maximum(abs(x), abs(y))
    seam = smooth(390, 566, radial) * smooth(805, 587, radial)
    valley = .58 * smooth(1100, 245, abs(x)) * smooth(420, 110, z)
    cultivated = smooth(127, 70, abs(x)) * smooth(160, 76, abs(y))
    weight = np.maximum(.94 * seam, valley * (1 - .86 * cultivated))
    mottling = .045 * noise(x, y, 24, 148) + .025 * noise(x, y, 5, 38)
    green = np.array((.073, .202, .073)) + mottling[:, None]
    limestone = np.array((.245, .267, .237)) + mottling[:, None]
    cover = smooth(.31, .89, normals[:, 2] + .19 * noise(x, y, 39, 708))
    color = limestone + (green - limestone) * cover[:, None]
    palette = np.column_stack((np.clip(color, 0, 1), np.ones(len(x))))
    mesh.attributes.new("ravine_palette_weight", "FLOAT", "POINT").data.foreach_set(
        "value", np.asarray(weight, np.float32))
    mesh.color_attributes.new(name="ravine_palette", type="BYTE_COLOR", domain="POINT").data.foreach_set(
        "color", np.asarray(palette, np.float32).ravel())

# Regional and ravine water use the same material, and share one cross-section at y=576.
river = bpy.data.collections.new("North Lake headwaters and ravine river")
scene.collection.children.link(river)
material = bpy.data.materials["Mountain water"].copy()
material.name = "Riceland flowing water"
nodes = material.node_tree.nodes
shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value = (.022, .159, .144, 1)
shader.inputs["Emission Color"].default_value = (.012, .044, .046, 1)
shader.inputs["Emission Strength"].default_value = .12
shader.inputs["Roughness"].default_value = .24
material.diffuse_color = (.035, .35, .34, 1)
links = material.node_tree.links
aeration = nodes.new("ShaderNodeAttribute")
aeration.attribute_name = "aeration"
foam_noise = next(node for node in nodes if node.type == "TEX_NOISE")
foam_noise.inputs["Scale"].default_value = 1.9
foam = nodes.new("ShaderNodeMath")
foam.operation = "MULTIPLY"
links.new(foam_noise.outputs["Fac"], foam.inputs[0])
links.new(aeration.outputs["Fac"], foam.inputs[1])
color_mix = nodes.new("ShaderNodeMixRGB")
color_mix.inputs[1].default_value = shader.inputs["Base Color"].default_value
color_mix.inputs[2].default_value = (.56, .77, .72, 1)
links.new(foam.outputs[0], color_mix.inputs[0])
links.new(color_mix.outputs[0], shader.inputs["Base Color"])
for name, *_ in lake_specs:
    candidate = scene.objects[name]
    if name == "North lake":
        continue
    for owner in list(candidate.users_collection):
        if owner in scene.collection.children_recursive:
            owner.objects.unlink(candidate)
# The new lake mesh extends onto dry land so the ground defines the shoreline.
theta = np.linspace(0, 2 * np.pi, 180, endpoint=False)
y_lake = LAKE_Y + LAKE_RY * 1.22 * np.sin(theta)
x_lake = LAKE_X + LAKE_RX * 1.22 * np.cos(theta) + .28 * (y_lake - LAKE_Y)
lake_mesh = bpy.data.meshes.new("North Lake natural basin water")
lake_mesh.from_pydata(np.column_stack((x_lake, y_lake, np.full_like(theta, lake_stage))).tolist(),
                      [], [tuple(range(len(theta)))])
lake_mesh.materials.append(material)
lake.data = lake_mesh


def stream_sheet(name, path):
    px, py, pz, half_width = path.T
    dx, dy = np.gradient(px), np.gradient(py)
    dist = np.maximum(np.hypot(dx, dy), .001)
    ox, oy = -dy / dist, dx / dist
    across = np.linspace(-1, 1, 9)
    xx = px[:, None] + across * half_width[:, None] * ox[:, None]
    yy = py[:, None] + across * half_width[:, None] * oy[:, None]
    zz = np.broadcast_to(pz[:, None], xx.shape)
    ids = np.arange(xx.size).reshape(xx.shape)
    faces = np.stack((ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]), axis=-1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.stack((xx, yy, zz), axis=-1).reshape(-1, 3).tolist(), [],
                     faces.reshape(-1, 4).tolist())
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    river.objects.link(obj)
    return obj


stream_sheet("Springs and slope runoff to North Lake", inlet)

# A single mesh spans the full run, including both terrain seams.
points = np.vstack((south[:0:-1, [1, 0, 3]], river_sections[:, :3],
                    np.column_stack((curve_y, curve_x, curve_w))[1:]))
stage = np.r_[south_stage[:0:-1], valley_stage, curve_z[1:]]
assert np.all(np.diff(points[:, 0]) > 0)
assert np.all(np.diff(stage) >= -1e-8)
cross = np.linspace(-1, 1, 9)
vertices = np.stack((points[:, 1, None] + points[:, 2, None] * 1.13 * cross,
                     np.broadcast_to(points[:, 0, None], (len(points), len(cross))),
                     np.broadcast_to(stage[:, None], (len(points), len(cross)))), axis=-1)
indices = np.arange(len(points) * len(cross)).reshape(len(points), len(cross))
faces = np.stack((indices[:-1, :-1], indices[:-1, 1:], indices[1:, 1:], indices[1:, :-1]), axis=-1)
mesh = bpy.data.meshes.new("Connected lake outlet and river surface")
mesh.from_pydata(vertices.reshape(-1, 3).tolist(), [], faces.reshape(-1, 4).tolist())
mesh.materials.append(material)
river_obj = bpy.data.objects.new("North Lake to the southern ravine mouth", mesh)
river.objects.link(river_obj)
mesh.update()
cascade = smooth(.055, .32, np.gradient(stage, points[:, 0]))[:, None]
aeration_mask = cascade * (1 - .41 * abs(cross)) * (
    .72 + .28 * noise(vertices[..., 0], vertices[..., 1], 4, 227))
mesh.attributes.new("aeration", "FLOAT", "POINT").data.foreach_set(
    "value", np.asarray(aeration_mask, np.float32).ravel())
river_obj["source_lake"] = "North lake"
river_obj["lake_level_m"] = lake_stage
river_obj["ravine_junction_level_m"] = stage_at_seam
scene["terrain_description"] = "One shallow headwater lake draining south through the full ravine and its lower gorge."
scene["downstream_exit_m"] = [float(v) for v in south[-1, :3]]
scene["north_lake_stage_m"] = lake_stage
scene["terrain_tiles"] = len(terrain.objects)
assert len(terrain.objects) == 224
assert all(o.rigid_body and o.rigid_body.collision_shape == "MESH" for o in terrain.objects)
survey = Survey(terrain.objects)
depth = np.array([[z - survey.height(x, y) for x, y, z in row] for row in vertices])
assert np.all(depth.max(axis=1) > .04)
center_rows = vertices[:, 4]
inside = lake_radius(center_rows[:, 0], center_rows[:, 1]) < .86
assert np.any(inside & (depth[:, 4] > .35))
print("Surface water verified at", len(vertices), "river cross sections", flush=True)
dress_ravine(scene, survey, points, stage, (LAKE_X, LAKE_Y, lake_stage))
del survey, grid, channel, depth
gc.collect()

# Use the saved cameras for repeatable terrain reviews.
def survey_camera(name, location, target, focal_length):
    camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(camera)
    camera.location = location
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = focal_length
    camera.data.clip_end = 12000
    return camera


overview = survey_camera("Full ravine from the south", (390, -3470, 2020), (-20, -470, 35), 31)
gorge = survey_camera("Lower gorge upstream", (-169, -1445, 54), (-139, -912, 56), 27)
headwaters = survey_camera("North Lake outlet", (-265, 968, 359), (120, 1050, 102), 33)
scene.camera = overview
bpy.context.preferences.filepaths.save_version = 0
output = Path(bpy.data.filepath).parent / "Rice Land - Southern Ravine.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)
scene.rigidbody_world.enabled = False
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.resolution_percentage = 100
scene.cycles.samples = 16
for camera, filename in (
        (overview, "Riceland full ravine.png"),
        (gorge, "Riceland lower gorge.png"),
        (headwaters, "Riceland North Lake outlet.png")):
    scene.camera = camera
    scene.render.filepath = str(output.parent / filename)
    bpy.ops.render.render(write_still=True)
