"""Prepare an alpine landform input for the existing Riceland World Machine graph."""
import ast
from pathlib import Path
import struct
import zlib
import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "exports/World Machine Full Terrain"
original = assets / "01_Regional_4800m_height.png"
writer_code = ast.parse((root / "tools/export_world_machine_full.py").read_text())
writer = next(node for node in writer_code.body if isinstance(node, ast.FunctionDef) and node.name == "write_png16")
exec(compile(ast.Module(body=[writer], type_ignores=[]), str(original), "exec"))
image = bpy.data.images.load(str(original), check_existing=False)
image.colorspace_settings.name = "Non-Color"
side = 1025
pixels = np.empty(side * side * 4, dtype=np.float32)
image.pixels.foreach_get(pixels)
base = pixels.reshape(side, side, 4)[::-1, :, 0] * 1103 - 76
x, y = np.meshgrid(np.linspace(-2400, 2400, side), np.linspace(2400, -2400, side))
radius = np.maximum(abs(x), abs(y))


def smooth(a, b, h):
    t = np.clip((h - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, length, seed):
    rng = np.random.default_rng(seed)
    data = rng.uniform(-1, 1, (512, 512))
    u, v = x / length + 256, y / length + 256
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    s, t = smooth(0, 1, u - i), smooth(0, 1, v - j)
    i, j = i % 512, j % 512
    k, l = (i + 1) % 512, (j + 1) % 512
    return (data[j, i] * (1 - s) + data[j, k] * s) * (1 - t) + (data[l, i] * (1 - s) + data[l, k] * s) * t


def ridge_chain(points, breadth, height, seed):
    """Linked asymmetric buttresses with craggy saddles and down-slope gullies."""
    warp_x = x + 40 * noise(x, y, 166, seed)
    warp_y = y + 34 * noise(x, y, 146, seed + 11)
    ridge = np.zeros_like(x)
    for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        dx, dy = bx - ax, by - ay
        length = np.hypot(dx, dy)
        along = (dx * (warp_x - ax) + dy * (warp_y - ay)) / length
        across = (dx * (warp_y - ay) - dy * (warp_x - ax)) / length
        t = np.clip(along / length, 0, 1)
        nose = np.maximum(-along, along - length)
        width = np.where(across > 0, breadth * 1.13, breadth * .73)
        d = np.hypot(across / width, np.maximum(0, nose) / (breadth * .71))
        crest = .56 + .51 * np.sin(np.pi * t) ** .76
        grooves = (1 - abs(noise(x + .13 * across, y + .34 * across, 34, seed + i))) ** 3
        face = np.exp(-d * 2.4) * smooth(1.65, .72, d)
        spur = np.exp(-d * 1.25) * smooth(1.55, .75, d)
        ridge = np.maximum(ridge, height * (.78 * crest * face + .25 * spur)
                           - 77 * grooves * smooth(.04, .44, d) * smooth(1.3, .54, d))
    return ridge


chains = [
    ([(-2140, -1660), (-1720, -1960), (-1230, -1720), (-860, -2075), (-345, -1830),
      (85, -1980), (525, -1740), (930, -2030), (1440, -1800)], 485, 680, 28),
    ([(-2180, 1020), (-1800, 1490), (-1325, 1390), (-1010, 1780), (-640, 1930),
      (-210, 1770), (220, 2000), (680, 1830)], 414, 607, 71),
    ([(700, 1770), (1075, 1460), (1420, 1630), (1890, 1210), (2000, 870), (2190, 460)], 405, 620, 101),
    ([(2070, 420), (1810, 90), (2120, -360), (1950, -750), (2205, -1180)], 320, 480, 183),
    ([(-2070, 1220), (-1850, 670), (-2170, 160), (-1800, -340), (-2050, -800)], 355, 490, 151),
]
alpine = np.maximum.reduce([ridge_chain(*c) for c in chains])
coarse = noise(x, y, 540, 17)
medium = noise(x, y, 166, 61)
ridge_noise = 1 - abs(noise(x, y, 96, 37))
fine = noise(x, y, 38, 83)
grain = noise(x, y, 14, 107)
carving = smooth(145, 540, alpine) * (47 * (ridge_noise ** 3 - .6) + 30 * fine + 13 * grain)
foothill = 56 * medium + 41 * (ridge_noise - .50) + 15 * fine
highland = 108 + 31 * coarse + foothill + alpine + carving
strength = smooth(610, 1080, radius)
developed = base * (1 - strength) + highland * strength

# Keep the existing water bodies and their elevations while developing the slopes around them.
source = ast.parse((root / "tools/expand_mountains.py").read_text())
lakes = next(ast.literal_eval(node.value) for node in source.body if isinstance(node, ast.Assign)
             and any(getattr(target, "id", "") == "lakes" for target in node.targets))
shore = np.zeros_like(base)
for _, cx, cy, rx, ry, angle, _, _ in lakes:
    dx, dy = x - cx, y - cy
    d = np.hypot((dx * np.cos(angle) + dy * np.sin(angle)) / rx,
                 (dy * np.cos(angle) - dx * np.sin(angle)) / ry)
    shore = np.maximum(shore, smooth(1.67, 1.16, d))
developed = developed * (1 - shore) + base * shore

# Retain the existing ravine outlet. Flanking foothills can change beyond this corridor.
stream_x = -66 + 83 * np.sin((y + 609) / 253)
outlet = smooth(155, 48, abs(x - stream_x)) * smooth(-555, -650, y) * smooth(-1560, -1270, y)
developed = developed * (1 - outlet) + base * outlet
protected = radius <= 606
developed[protected] = base[protected]
assert np.array_equal(developed[protected], base[protected])
assert developed.max() <= 1027 and developed.min() >= -76
write_png16(assets / "Outer alpine ridges input.png", (developed + 76) / 1103)
write_png16(assets / "Protected transition mask.png", smooth(590, 840, radius))
print("Original elevations kept over", np.count_nonzero(protected), "central cells", flush=True)
print("Outer elevation changes (m)", np.percentile(abs(developed[radius > 850] - base[radius > 850]), [50, 90, 99]))
