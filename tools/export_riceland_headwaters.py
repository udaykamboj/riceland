"""Export the compact refined terrain as 16-bit input for the existing WM project."""
import ast
from pathlib import Path
import struct
import zlib

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

root = Path(__file__).resolve().parents[1]
source = ast.parse((root / "tools/export_world_machine_full.py").read_text())
writer = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "write_png16")
exec(compile(ast.Module(body=[writer], type_ignores=[]), __file__, "exec"))

scene = bpy.context.scene
scene.rigidbody_world.enabled = False
graph = bpy.context.evaluated_depsgraph_get()
axis = np.linspace(-2399.96, 2399.96, 1025)
height = np.full((1025, 1025), -np.inf, np.float32)
for tile in bpy.data.collections["Baked terrain and collision"].objects:
    bounds = np.array(tile.bound_box)
    left, bottom = np.searchsorted(axis, bounds.min(axis=0)[:2] - .001)
    right, top = np.searchsorted(axis, bounds.max(axis=0)[:2] + .001)
    tree = BVHTree.FromObject(tile, graph)
    for j in range(bottom, top):
        for i in range(left, right):
            point, _, _, _ = tree.ray_cast((axis[i], axis[j], 1800), (0, 0, -1), 3600)
            if point is not None:
                height[j, i] = max(height[j, i], point.z)
assert np.isfinite(height).all(), np.count_nonzero(~np.isfinite(height))
assert height.min() >= -160 and height.max() < 3440
name = {
    "Rice Land - Southern Ravine": "Riceland southern ravine 4800m.png",
    "Rice Land - Watershed": "Riceland watershed 4800m.png",
}.get(Path(bpy.data.filepath).stem, "Riceland refined headwaters 4800m.png")
output = root / "exports/World Machine Full Terrain" / name
write_png16(output, (height[::-1] + 160) / 3600)
print(output, "1025 × 1025, 4.8 km", float(height.min()), float(height.max()), flush=True)
