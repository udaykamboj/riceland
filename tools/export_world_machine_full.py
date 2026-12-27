"""Export the complete Rice Land terrain into a multi-scale World Machine Basic handoff package.

Produces 1025x1025 16-bit PNG heightmaps, edit/protection masks, hillshade previews,
and Placement.json for:
  - 01_Regional_4800m      (4.69 m/sample)   - full outer mountain region
  - 02_InnerValley_1152m   (1.125 m/sample)  - entire inner Rice Land valley
  - 03_RavineCore_128m     (0.125 m/sample)  - terraced ravine & river drops
  - 04_GlacialShore_128m   (0.125 m/sample)  - west glacial lake shoreline
  - 05_MicroGround_32m     (0.03125 m/sample)- human-scale patch (96x96 samples per 3m!)
"""
import json
import struct
import time
import zlib
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

t0 = time.time()
scene = bpy.data.scenes["Rice Land Mountain Region"]
bpy.context.window.scene = scene

out = Path(bpy.data.filepath).parents[3] / "exports" / "World Machine Full Terrain"
out.mkdir(parents=True, exist_ok=True)

dg = bpy.context.evaluated_depsgraph_get()
inner = next(o for o in scene.objects if o.type == "MESH" and o.data.shape_keys)
outer = scene.objects["Mountain chain and lake basins"]
lake_objs = [
    o for o in scene.objects
    if o.type == "MESH" and any(k in o.name.lower() for k in ("lake", "pond", "tarn")) and o != outer
]

inner_eval = inner.evaluated_get(dg).data
side = round(np.sqrt(len(inner_eval.vertices)))
inner_coords = np.empty(side * side * 3, dtype=np.float32)
inner_eval.vertices.foreach_get("co", inner_coords)
ix_grid, iy_grid, iz_grid = inner_coords.reshape(side, side, 3).transpose(2, 0, 1)
ix_axis = ix_grid[:, 0].astype(np.float64)
iy_axis = iy_grid[0, :].astype(np.float64)

# Read feature masks from the inner valley mesh attributes.
def read_attr(name):
    if name not in inner_eval.attributes:
        return np.zeros((side, side), dtype=np.float32)
    vals = np.empty(side * side, dtype=np.float32)
    inner_eval.attributes[name].data.foreach_get("value", vals)
    return vals.reshape(side, side)

inner_protected = np.zeros((side, side), dtype=np.float32)
for attr_name in ("paddies", "bench", "corridor", "channel"):
    inner_protected = np.maximum(inner_protected, np.clip(read_attr(attr_name) * 2.0, 0.0, 1.0))

def sample_inner_grid(grid, xs, ys):
    """Bilinear sample on the regular inner valley grid (shape: len(ys) x len(xs))."""
    mask_in = (xs[None, :] >= ix_axis[0]) & (xs[None, :] <= ix_axis[-1]) & (ys[:, None] >= iy_axis[0]) & (ys[:, None] <= iy_axis[-1])
    xc = np.clip(xs, ix_axis[0], ix_axis[-1] - 1e-6)
    yc = np.clip(ys, iy_axis[0], iy_axis[-1] - 1e-6)
    i0 = np.clip(np.searchsorted(ix_axis, xc) - 1, 0, side - 2)
    j0 = np.clip(np.searchsorted(iy_axis, yc) - 1, 0, side - 2)
    fx = (xc - ix_axis[i0]) / (ix_axis[i0 + 1] - ix_axis[i0])
    fy = (yc - iy_axis[j0]) / (iy_axis[j0 + 1] - iy_axis[j0])
    v00 = grid[j0[:, None] * 0 + i0[None, :], j0[:, None] + i0[None, :] * 0]
    v10 = grid[i0[None, :] + 1, j0[:, None]]
    v01 = grid[i0[None, :], j0[:, None] + 1]
    v11 = grid[i0[None, :] + 1, j0[:, None] + 1]
    val = (v00 * (1 - fx[None, :]) + v10 * fx[None, :]) * (1 - fy[:, None]) + (v01 * (1 - fx[None, :]) + v11 * fx[None, :]) * fy[:, None]
    return val, mask_in

# Build BVH for outer mesh only (inner mesh is exact regular grid, 100x faster!).
outer_tree = BVHTree.FromObject(outer, dg, epsilon=1e-5)
down = Vector((0.0, 0.0, -1.0))


def box_blur(arr, radius):
    if radius <= 0:
        return arr
    r = int(radius)
    out = arr.astype(np.float64, copy=False)
    for axis in (1, 0):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r + 1, r)
        padded = np.pad(out, pad, mode="edge")
        csum = np.cumsum(padded, axis=axis)
        if axis == 1:
            out = (csum[:, 2 * r + 1:] - csum[:, :-2 * r - 1]) / (2 * r + 1)
        else:
            out = (csum[2 * r + 1:, :] - csum[:-2 * r - 1, :]) / (2 * r + 1)
    return out

def smooth_blur(arr, sigma):
    if sigma <= 0.0:
        return arr
    r = max(1, int(round(sigma * 0.9)))
    out = arr
    for _ in range(3):
        out = box_blur(out, r)
    return out

def smoothstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def write_png16(path, data):
    rows = np.round(np.clip(data, 0.0, 1.0) * 65535.0).astype(">u2")
    def chunk(tag, payload):
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))
    h, w = rows.shape
    raw = b"".join(b"\0" + r.tobytes() for r in rows)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, level=6))
        + chunk(b"IEND", b"")
    )

def write_png8_rgb(path, rgb):
    rows = np.round(np.clip(rgb, 0.0, 1.0) * 255.0).astype(np.uint8)
    def chunk(tag, payload):
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))
    h, w, _ = rows.shape
    raw = b"".join(b"\0" + r.tobytes() for r in rows)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, level=6))
        + chunk(b"IEND", b"")
    )

def make_preview(height, m_per_sample, edit_mask=None):
    gy, gx = np.gradient(height, m_per_sample)
    # Row 0 is north (+Y), so flip gy for light coming from NW.
    nx = -gx
    ny = gy
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    sun = np.array([-0.55, 0.45, 0.70])
    sun /= np.linalg.norm(sun)
    shade = np.clip(nx * sun[0] + ny * sun[1] + nz * sun[2], 0.08, 1.0)
    slope = 1.0 - nz
    h_norm = (height - height.min()) / max(height.max() - height.min(), 1e-3)
    # Hypsometric + slope tinting so gullies, shelves, cliffs & seams read clearly.
    low_col = np.array([0.22, 0.38, 0.20])
    mid_col = np.array([0.48, 0.50, 0.36])
    high_col = np.array([0.74, 0.72, 0.67])
    rock_col = np.array([0.34, 0.33, 0.32])
    rgb = np.where(
        h_norm[..., None] < 0.5,
        low_col * (1.0 - 2.0 * h_norm[..., None]) + mid_col * (2.0 * h_norm[..., None]),
        mid_col * (2.0 - 2.0 * h_norm[..., None]) + high_col * (2.0 * h_norm[..., None] - 1.0),
    )
    rock_w = np.clip((slope - 0.14) / 0.28, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - rock_w) + rock_col * rock_w
    rgb *= (0.32 + 0.78 * shade[..., None])
    if edit_mask is not None:
        # Subtle cyan tint on protected (black) zones so user can see what stays locked.
        lock = (1.0 - edit_mask)[..., None] * 0.28
        rgb = rgb * (1.0 - lock) + np.array([0.15, 0.85, 0.90]) * lock
    return rgb

def build_tile(size, x0, x1, y0, y1, mode):
    xs = np.linspace(x0, x1, size)
    ys = np.linspace(y1, y0, size)  # row 0 = north
    mps = (x1 - x0) / (size - 1)

    height, mask_in = sample_inner_grid(iz_grid, xs, ys)
    prot, _ = sample_inner_grid(inner_protected, xs, ys)

    # Sample outer mesh where outside the inner 1152x1152 tile.
    outside_rows, outside_cols = np.where(~mask_in)
    if len(outside_rows) > 0:
        ray = outer_tree.ray_cast
        for r, c in zip(outside_rows.tolist(), outside_cols.tolist()):
            loc = ray(Vector((float(xs[c]), float(ys[r]), 3000.0)), down)[0]
            height[r, c] = loc.z if loc is not None else np.nan
        # Fill any rare edge grazing miss via nearest valid neighbor.
        bad = ~np.isfinite(height)
        if bad.any():
            from collections import deque
            valid_coords = np.argwhere(~bad)
            # Simple iterative neighbor fill (only ever a few border pixels).
            for _ in range(8):
                if not bad.any():
                    break
                br, bc = np.where(bad)
                for r, c in zip(br.tolist(), bc.tolist()):
                    nbrs = []
                    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                        rr, cc = r + dr, c + dc
                        if 0 <= rr < size and 0 <= cc < size and not bad[rr, cc]:
                            nbrs.append(height[rr, cc])
                    if nbrs:
                        height[r, c] = sum(nbrs) / len(nbrs)
                        bad[r, c] = False
        assert np.isfinite(height).all(), f"NaNs left: {np.count_nonzero(~np.isfinite(height))}"

    # Build edit mask: 1.0 = editable in World Machine, 0.0 = locked/protected.
    edge_px = np.minimum(np.arange(size), np.arange(size)[::-1]) * mps
    edge_fade = smoothstep(0.0, max(4.0, (x1 - x0) * 0.05), np.minimum.outer(edge_px, edge_px))

    # When zooming inside a coarser source mesh, smooth away source triangle facets & BVH edge cracks
    # so World Machine adds real natural micro-relief instead of amplifying mesh grid lines.
    if len(outside_rows) > 0 and mps < 1.0:
        height = smooth_blur(height, sigma=24.0).astype(np.float32)
    elif mode == "micro":
        # Inner mesh spacing is 0.90 m; sigma ≈ 0.48 m / mps removes 0.9 m bilinear stairsteps.
        height = smooth_blur(height, sigma=min(24.0, 0.48 / mps)).astype(np.float32)
    elif mode == "hero":
        height = smooth_blur(height, sigma=min(10.0, 0.40 / mps)).astype(np.float32)

    if mode == "regional":
        # Protect the entire inner Rice Land ravine square with a generous feathered blend zone.
        xx, yy = np.meshgrid(xs, ys)
        dist_from_inner = np.maximum(np.abs(xx), np.abs(yy))
        edit_mask = smoothstep(540.0, 680.0, dist_from_inner)
    else:
        edit_mask = (1.0 - np.clip(prot, 0.0, 1.0)) * edge_fade

    return height, edit_mask, xs, ys

tiles = [
    ("01_Regional_4800m", 1025, -2400.0, 2400.0, -2400.0, 2400.0, "regional",
     "Rebuild ALL outer mountain chains, ridges, valleys, drainage, talus, and natural lakes around the locked inner ravine."),
    ("02_InnerValley_1152m", 1025, -576.0, 576.0, -576.0, 576.0, "local",
     "Add rock strata, gullies, weathering, and hillside micro-topography while keeping rice terraces, 11 building pads, paths, and riverbed locked."),
    ("03_RavineCore_128m", 1025, -85.0, 43.0, -34.0, 94.0, "hero",
     "High-res hero ravine build (12.5 cm/sample): carve cliff chutes, stepped limestone ledges, wet flow streaks, and bank detail."),
    ("04_GlacialShore_128m", 1025, -758.0, -630.0, -1060.0, -932.0, "hero",
     "Close-range glacial lake shore (12.5 cm/sample): replace flat shore with rocky outcrops, beach ridges, gullies, and wet scree (source facets smoothed)."),
    ("05_MicroGround_32m", 1025, -162.0, -130.0, -96.0, -64.0, "micro",
     "Human-scale 32 m micro-relief patch on an open walkable hillside west of the terraces (3.1 cm/sample = 96x96 samples per 3 m!): add pebbles, root mounds, mini-ledges, ruts, and rock steps."),
]

meta = {
    "source_blend": str(bpy.data.filepath),
    "world_machine_edition_note": "World Machine Basic 4.0.70 caps each build at 1025x1025, GUI-only (no .tms CLI execution), non-commercial license.",
    "row_zero": "north (+Y)",
    "height_unit": "1 Blender unit = 1 meter",
    "mask_convention": "white (1.0) = edit/erode in World Machine, black (0.0) = keep locked",
    "tiles": {},
}

# Precompute approximate lake water mask on the regional extent for reference.
lake_info = []
for lo_obj in lake_objs:
    bb = [lo_obj.matrix_world @ Vector(corner) for corner in lo_obj.bound_box]
    xs_b = [v.x for v in bb]
    ys_b = [v.y for v in bb]
    zs_b = [v.z for v in bb]
    lake_info.append({
        "name": lo_obj.name,
        "water_z_m": round(float(np.mean(zs_b)), 2),
        "center_xy": [round(0.5 * (min(xs_b) + max(xs_b)), 1), round(0.5 * (min(ys_b) + max(ys_b)), 1)],
        "span_xy": [round(max(xs_b) - min(xs_b), 1), round(max(ys_b) - min(ys_b), 1)],
    })
meta["lakes_in_scene"] = lake_info

for name, size, x0, x1, y0, y1, mode, purpose in tiles:
    ts = time.time()
    height, edit_mask, xs, ys = build_tile(size, x0, x1, y0, y1, mode)
    lo = float(np.floor(height.min()) - 1.0)
    hi = float(np.ceil(height.max()) + 1.0)
    norm = (height - lo) / (hi - lo)
    mps = (x1 - x0) / (size - 1)

    h_path = out / f"{name}_height.png"
    m_path = out / f"{name}_edit_mask.png"
    p_path = out / f"{name}_preview.png"

    write_png16(h_path, norm)
    write_png16(m_path, edit_mask)
    write_png8_rgb(p_path, make_preview(height, mps, edit_mask))

    meta["tiles"][name] = {
        "purpose": purpose,
        "resolution": [size, size],
        "extent_m": [x1 - x0, y1 - y0],
        "meters_per_sample": round(mps, 5),
        "samples_per_3m": round(3.0 / mps, 1),
        "blender_xyz_min": [x0, y0, lo],
        "blender_xyz_max": [x1, y1, hi],
        "actual_z_range_m": [round(float(height.min()), 2), round(float(height.max()), 2)],
        "world_machine_file_input": {
            "file": h_path.name,
            "interpret_as": "16-bit PNG, Linear / Non-Color",
            "scale_x_m": x1 - x0,
            "scale_y_m": y1 - y0,
            "base_elevation_m": 0.0,
            "elevation_span_m": hi - lo,
            "blender_z_offset_on_reimport_m": lo,
        },
        "edit_mask_file": m_path.name,
        "preview_file": p_path.name,
    }
    print(f"[OK] {name}: {size}x{size}, {mps:.4f} m/px ({3.0/mps:.1f} px per 3m), Z=[{height.min():.1f}, {height.max():.1f}] ({time.time()-ts:.1f}s)", flush=True)

(out / "Placement.json").write_text(json.dumps(meta, indent=2) + "\n")
print(f"All exports written to {out} in {time.time()-t0:.1f}s", flush=True)
