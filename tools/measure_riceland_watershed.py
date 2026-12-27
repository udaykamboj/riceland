"""Trace the surface catchment that drains to Riceland's southern outlet."""
import ast
import heapq
from pathlib import Path
import struct
import zlib

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
source = ast.parse((root / "tools/export_world_machine_full.py").read_text())
writer = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "write_png8_rgb")
exec(compile(ast.Module(body=[writer], type_ignores=[]), __file__, "exec"))

scene = bpy.context.scene
side = 513
spacing = 4800 / (side - 1)
input_path = root / "exports/World Machine Full Terrain/Riceland southern ravine 4800m.png"
image = bpy.data.images.load(str(input_path), check_existing=False)
image.colorspace_settings.name = "Non-Color"
w, h = image.size
rgba = np.empty(w * h * 4, np.float32)
image.pixels.foreach_get(rgba)
height = rgba.reshape(h, w, 4)[::2, ::2, 0].astype(float) * 3600 - 160
assert height.shape == (side, side)

# Priority flooding gives closed hollows a spill route before flow accumulation.
filled = height.copy()
receiver = np.full(height.shape, -2, np.int32)
queue = []
for j in range(side):
    for i in (range(side) if j in (0, side - 1) else (0, side - 1)):
        receiver[j, i] = -1
        heapq.heappush(queue, (filled[j, i], j, i))
neighbors = ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1))
order = []
while queue:
    level, j, i = heapq.heappop(queue)
    order.append(j * side + i)
    for dj, di in neighbors:
        y, x = j + dj, i + di
        if not (0 <= y < side and 0 <= x < side and receiver[y, x] == -2):
            continue
        filled[y, x] = max(height[y, x], level + .0001)
        receiver[y, x] = j * side + i
        heapq.heappush(queue, (filled[y, x], y, x))

# Use the steepest available downslope receiver within the filled surface.
y, x = np.indices(height.shape)
max_gradient = np.full(height.shape, -1.0)
for dj, di in neighbors:
    yy, xx = np.clip(y + dj, 0, side - 1), np.clip(x + di, 0, side - 1)
    slope = (filled - filled[yy, xx]) / np.hypot(di, dj)
    better = (slope > max_gradient) & (slope > 0) & (receiver >= 0)
    receiver[better] = yy[better] * side + xx[better]
    max_gradient[better] = slope[better]

down = receiver.ravel()
count = np.ones(side * side, dtype=np.int32)
outlets = np.arange(side * side, dtype=np.int32)
for cell in reversed(order):
    if down[cell] >= 0:
        count[down[cell]] += count[cell]
for cell in order:
    if down[cell] >= 0:
        outlets[cell] = outlets[down[cell]]
pour_x = round((scene["downstream_exit_m"][0] + 2400) / spacing)
near = np.arange(max(0, pour_x - 6), min(side, pour_x + 7))
mouth = near[np.argmax(count[near])]
catchment = outlets.reshape(height.shape) == mouth
km2 = count[mouth] * spacing ** 2 / 1e6
assert km2 > .25
lake_cell = (round((1067 + 2400) / spacing), round((130 + 2400) / spacing))
print(f"Estimated drained area at southern ravine mouth: {km2:.2f} square kilometers", flush=True)
print("Lake drains to selected mouth on grid:", bool(catchment[lake_cell]), flush=True)
assert catchment[lake_cell], "North Lake does not reach the modeled southern watershed outlet"

# North-up relief map. Tint the modeled catchment and mark continuous water geometry.
gy, gx = np.gradient(height, spacing)
shade = np.clip((.78 - gx * .33 + gy * .42) / np.sqrt(1 + gx * gx + gy * gy), .31, 1.)
green = np.array([.31, .43, .32])
unassigned = np.array([.43, .43, .40])
rock = np.clip(height / 695, 0, 1)
rgb = np.where(catchment[..., None], green, unassigned)
rgb = rgb * (1 - rock[..., None] * .47) + rock[..., None] * .47 * np.array([.59, .56, .53])
rgb *= (.55 + .61 * shade[..., None])
rgb = np.repeat(np.repeat(rgb, 2, axis=0), 2, axis=1)[:h, :w]
navy = np.array([.20, .42, .54])
cyan = np.array([.32, .78, .89])

# Draw the channel centerlines and basin on the relief so the outlet can be followed.
for name in ("North Lake to the southern ravine mouth", "Springs and slope runoff to North Lake"):
    mesh = scene.objects[name].data
    xyz = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", xyz)
    points = xyz.reshape(-1, 9, 3)[:, 4]
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1))]
    sample = np.arange(0, along[-1] + 1, spacing / 5)
    xy = np.column_stack([np.interp(sample, along, axis) for axis in points[:, :2].T])
    pixel = np.rint((xy + 2400) / (spacing / 2)).astype(int)
    for px, py in pixel:
        rgb[max(0, py - 1):py + 2, max(0, px - 1):px + 2] = cyan
axis = np.linspace(-2400, 2400, len(rgb))
mx, my = np.meshgrid(axis, axis)
near_lake = ((mx - 130 - .28 * (my - 1067)) / 154) ** 2 + ((my - 1067) / 142) ** 2 < 1
lakepix = near_lake & (rgba.reshape(h, w, 4)[:len(rgb), :len(rgb), 0] * 3600 - 160
                       < scene["north_lake_stage_m"])
rgb[lakepix] = navy
dest = Path(bpy.data.filepath).parent / "Riceland southern watershed.png"
write_png8_rgb(dest, rgb[::-1])
