"""Prepare the expanded Riceland's 19.2 km landform branch and ravine lock."""
import ast
from pathlib import Path
import struct
import zlib
import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "exports/World Machine Full Terrain"
source = ast.parse((root / "tools/export_world_machine_full.py").read_text())
for name in ("write_png16", "write_png8_rgb"):
    definition = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[definition], type_ignores=[]), __file__, "exec"))
side = 1025
span = 19_200
offset = -160
height_range = 3600
axis = np.linspace(-span / 2, span / 2, side)
x, y = np.meshgrid(axis, axis[::-1])
radius = np.maximum(abs(x), abs(y))


def smooth(lo, hi, z):
    t = np.clip((z - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, scale, seed):
    rng = np.random.default_rng(seed)
    grid = rng.uniform(-1, 1, (512, 512))
    u, v = x / scale + 256, y / scale + 256
    ix, iy = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = smooth(0, 1, u - ix), smooth(0, 1, v - iy)
    ix, iy = ix % 512, iy % 512
    nx, ny = (ix + 1) % 512, (iy + 1) % 512
    return (grid[iy, ix] * (1 - a) + grid[iy, nx] * a) * (1 - b) + (
        grid[ny, ix] * (1 - a) + grid[ny, nx] * a) * b


def get_region(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    data = np.empty(h * w * 4, np.float32)
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    u, v = np.clip((x + 2400) / 4800 * (w - 1), 0, w - 1), np.clip((y + 2400) / 4800 * (h - 1), 0, h - 1)
    ix, iy = np.minimum(u.astype(int), w - 2), np.minimum(v.astype(int), h - 2)
    a, b = u - ix, v - iy
    grid = data.reshape(h, w, 4)[..., 0]
    return ((grid[iy, ix] * (1 - a) + grid[iy, ix + 1] * a) * (1 - b) + (
        grid[iy + 1, ix] * (1 - a) + grid[iy + 1, ix + 1] * a) * b) * 1103 - 76


existing = get_region(assets / "01_Regional_4800m_height.png")
massifs = [
    # Feet are intentionally broad and overlap into saddles. Centerlines branch within each group.
    ([(-7940, -3290, 2310), (-6510, -3930, 2680), (-5650, -2630, 3065),
      (-6710, -1450, 2200), (-8020, -1950, 2140), (-4980, -1430, 2060)], 3150, 2110, -.58),
    ([(-5200, -7300, 2280), (-3940, -6320, 2870), (-2120, -7000, 3110),
      (-1170, -5850, 2660), (-2900, -5190, 2280), (-460, -6980, 1880)], 2900, 2260, .42),
    ([(3970, -6780, 2430), (5750, -6980, 2960), (6460, -5650, 2760),
      (4590, -5000, 2320), (7220, -4580, 2110), (7590, -6120, 2390)], 3000, 2380, .46),
    ([(5790, 260, 2185), (7060, 1220, 3000), (6180, 2520, 2800),
      (8080, 2690, 2420), (5190, 1580, 2030)], 3400, 2290, -.71),
    ([(3620, 7490, 2570), (1950, 6480, 2790), (690, 7390, 3140),
      (-790, 6760, 2530), (2840, 5080, 2280), (4720, 6410, 2060)], 2960, 2450, -.30),
    ([(-7270, 4600, 2410), (-5520, 5930, 2700), (-5670, 7930, 3030),
      (-3760, 7330, 2630), (-6950, 7210, 2610), (-4300, 5030, 2140)], 3200, 2230, .65),
]

wx = x + 470 * noise(x, y, 1580, 81) + 139 * noise(x, y, 640, 52)
wy = y + 430 * noise(x, y, 1650, 29) + 170 * noise(x, y, 700, 63)
coarse = noise(x, y, 2830, 22)
folds = noise(wx, wy, 610, 51)
debris = noise(wx, wy, 180, 32)
cut = (1 - abs(noise(wx, wy * 1.55, 395, 71))) ** 4

summits = []
for cluster, (peaks, length, width, angle) in enumerate(massifs):
    forms = []
    for i, (px, py, height) in enumerate(peaks):
        azimuth = angle + .22 * (i % 3 - 1)
        a = (wx - px) * np.cos(azimuth) + (wy - py) * np.sin(azimuth)
        b = (wy - py) * np.cos(azimuth) - (wx - px) * np.sin(azimuth)
        r = np.hypot(a / (length * (1 + .09 * (i % 2))),
                     b / (width * np.where(b > 0, 1.15, .88)))
        flank = smooth(1.92, .22, r) ** 1.65
        crown = smooth(1.18, 0, r) ** 2.1
        forms.append(height * (.46 * flank + .53 * crown))
    # A soft union retains the individual summits while avoiding cliffs at overlaps.
    stack = np.stack(forms)
    peak = stack.max(axis=0)
    union = peak + 110 * np.log1p((np.exp((stack - peak) / 145) * (stack > 20)).sum(axis=0) - (peak > 20))
    summits.append(union)
mountain = np.maximum.reduce(summits)
mountain += (194 * folds + 92 * debris - 184 * cut) * smooth(470, 1470, mountain)
ground = 135 + 125 * coarse + 76 * noise(x, y, 1250, 79) + 54 * folds + mountain


def valley(points, width, ground, low, high):
    dist = np.full_like(x, np.inf)
    downstream = np.zeros_like(x)
    total = sum(np.hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(points, points[1:]))
    length_so_far = 0
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        length = np.hypot(dx, dy)
        f = np.clip(((x - ax) * dx + (y - ay) * dy) / length**2, 0, 1)
        d = np.hypot(x - ax - dx * f, y - ay - dy * f)
        downstream = np.where(d < dist, (length_so_far + f * length) / total, downstream)
        dist = np.minimum(d, dist)
        length_so_far += length
    cutoff = low + (high - low) * downstream + 14 * folds
    bank = cutoff + (.00023 * dist ** 2)
    influence = smooth(width, .33 * width, dist)
    return ground - np.maximum(0, ground - bank) * influence


ground = valley([(-130, -650), (380, -1650), (1250, -2680), (520, -3950), (1320, -5220),
                 (2440, -6410), (2190, -7950), (2680, -9800)], 1250, ground, -8, -48)
ground = valley([(-690, 1090), (-1430, 2090), (-2050, 3180), (-3390, 3350), (-4470, 2630),
                 (-5770, 2850), (-7400, 2120), (-9800, 1700)], 1380, ground, 43, -43)
ground = valley([(1060, 1200), (1960, 2250), (2880, 3380), (4130, 3970),
                 (5660, 4560), (7270, 5280), (9800, 6250)], 1460, ground, 61, -40)
ground += 45 * debris * smooth(140, 550, ground)
ground = np.where(ground > 3000, 3000 + 380 * np.tanh((ground - 3000) / 380), ground)
weight = smooth(650, 2060, radius)
combined = existing * (1 - weight) + ground * weight
lock = smooth(640, 1050, radius)
assert np.array_equal(combined[radius <= 620], existing[radius <= 620])
print("Height interval", combined.min(), combined.max(), flush=True)
assert combined.max() < offset + height_range and combined.min() > offset
def height(name, data):
    write_png16(assets / name, (data - offset) / height_range)
height("Riceland 19km massifs source.png", combined)
write_png16(assets / "Riceland 19km ravine lock.png", lock)

gy, gx = np.gradient(combined, span / (side - 1))
shade = np.clip((.7 - gx * .34 + gy * .39) / np.sqrt(1 + gx * gx + gy * gy), .18, 1)
rock = smooth(.33, 1.2, np.hypot(gx, gy))
snow = smooth(1620 + 150 * folds, 2370, combined) * smooth(2.4, .42, np.hypot(gx, gy))
c = np.array([.24, .39, .23]) + np.array([.23, .15, .14]) * rock[..., None]
c = c * (1 - snow[..., None]) + np.array([.91, .95, 1.0]) * snow[..., None]
write_png8_rgb(assets / "Riceland 19km relief study.png", c * (.49 + .67 * shade[..., None]))
print(f"Expanded extent {span/1000:.1f} km, summit {combined.max():.0f} m, central locked cells {(radius <= 620).sum()}", flush=True)
