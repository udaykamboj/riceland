"""Re-import exported World Machine Basic multi-scale builds back into Blender cleanly.

Reads Placement.json and any tile folders present in:
  exports/World Machine Full Terrain/returned/<tile_name>/
Expected files per returned tile:
  - height.png       (required, 16-bit PNG, Linear/Non-Color, north-up)
  - flow.png         (optional, 16-bit PNG)
  - wear.png         (optional, 16-bit PNG)
  - deposition.png   (optional, 16-bit PNG)

Never overwrites Mountain Region or Alignment blends; saves to:
  assets/terrain/World Machine Region/Rice Land - World Machine Returned.blend
"""
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

workspace = Path(__file__).resolve().parents[1]
export_dir = workspace / "exports" / "World Machine Full Terrain"
returned_dir = export_dir / "returned"
out_dir = workspace / "assets" / "terrain" / "World Machine Region"
out_dir.mkdir(parents=True, exist_ok=True)

meta = json.loads((export_dir / "Placement.json").read_text())
scene = bpy.data.scenes.get("Rice Land Mountain Region") or bpy.context.scene
bpy.context.window.scene = scene

def load_gray(path, size=1025):
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    pix = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(pix)
    arr = pix.reshape(h, w, 4)[:, :, 0].copy()
    # Blender loads PNG row 0 = bottom (south); flip to north-up to match export convention.
    arr = arr[::-1, :]
    if (w, h) != (size, size):
        # Simple bilinear resample if user exported a different size.
        ys = np.linspace(0, h - 1, size)
        xs = np.linspace(0, w - 1, size)
        i0 = np.clip(np.floor(xs).astype(int), 0, w - 2)
        j0 = np.clip(np.floor(ys).astype(int), 0, h - 2)
        fx = xs - i0
        fy = ys - j0
        arr = (
            (arr[j0[:, None], i0[None, :]] * (1 - fx[None, :]) + arr[j0[:, None], i0[None, :] + 1] * fx[None, :]) * (1 - fy[:, None])
            + (arr[j0[:, None] + 1, i0[None, :]] * (1 - fx[None, :]) + arr[j0[:, None] + 1, i0[None, :] + 1] * fx[None, :]) * fy[:, None]
        )
    bpy.data.images.remove(img)
    return arr

def create_grid_mesh(name, x0, x1, y0, y1, z_grid, masks, collection, step=1):
    z = z_grid[::step, ::step]
    rows, cols = z.shape
    xs = np.linspace(x0, x1, cols, dtype=np.float32)
    ys = np.linspace(y1, y0, rows, dtype=np.float32)  # row 0 = north (+Y)
    xx, yy = np.meshgrid(xs, ys)
    verts = np.stack([xx, yy, z.astype(np.float32)], axis=-1).reshape(-1, 3)

    r_idx = np.arange(rows - 1)[:, None]
    c_idx = np.arange(cols - 1)[None, :]
    v00 = (r_idx * cols + c_idx).ravel()
    v10 = v00 + 1
    v11 = v00 + cols + 1
    v01 = v00 + cols
    faces = np.stack([v00, v01, v11, v10], axis=-1)

    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(len(faces) * 4)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * 4)
    mesh.polygons.foreach_set("loop_total", np.full(len(faces), 4, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    mesh.update(calc_edges=True)

    for m_name, m_arr in masks.items():
        if m_arr is None:
            continue
        attr = mesh.attributes.new(m_name, "FLOAT", "POINT")
        attr.data.foreach_set("value", m_arr[::step, ::step].astype(np.float32).ravel())

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj

def build_pbr_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_dir = workspace / "assets" / "materials" / "polyhaven"
    def load_tex(folder, fname, colorspace="sRGB", scale=0.18):
        p = tex_dir / folder / fname
        if not p.exists():
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = colorspace
        t.image = img
        t.projection = "BOX"
        t.projection_blend = 0.25
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], t.inputs["Vector"])
        return t

    grass = load_tex("aerial_grass_rock", "Diffuse.jpg", "sRGB", 0.14)
    rock = load_tex("rock_face", "Diffuse.jpg", "sRGB", 0.08)
    soil = load_tex("forest_ground_04", "Diffuse.jpg", "sRGB", 0.22)
    gravel = load_tex("rock_ground_02", "Diffuse.jpg", "sRGB", 0.28)
    rock_n = load_tex("rock_face", "nor_gl.jpg", "Non-Color", 0.08)
    rock_r = load_tex("rock_face", "Rough.jpg", "Non-Color", 0.08)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    slope_map = nt.nodes.new("ShaderNodeMapRange")
    slope_map.inputs["From Min"].default_value = 0.58
    slope_map.inputs["From Max"].default_value = 0.85
    nt.links.new(sep.outputs["Z"], slope_map.inputs["Value"])

    # Blend rock on steep slopes, grass/soil on flatter areas, gravel/wetness on flow & deposition.
    mix_gr = nt.nodes.new("ShaderNodeMix")
    mix_gr.data_type = "RGBA"
    nt.links.new(slope_map.outputs["Result"], mix_gr.inputs["Factor"])
    if rock and grass:
        nt.links.new(rock.outputs["Color"], mix_gr.inputs["A"])
        nt.links.new(grass.outputs["Color"], mix_gr.inputs["B"])

    dep_attr = nt.nodes.new("ShaderNodeAttribute")
    dep_attr.attribute_name = "wm_deposition"
    mix_dep = nt.nodes.new("ShaderNodeMix")
    mix_dep.data_type = "RGBA"
    nt.links.new(dep_attr.outputs["Fac"], mix_dep.inputs["Factor"])
    nt.links.new(mix_gr.outputs["Result"], mix_dep.inputs["A"])
    if gravel:
        nt.links.new(gravel.outputs["Color"], mix_dep.inputs["B"])
    elif soil:
        nt.links.new(soil.outputs["Color"], mix_dep.inputs["B"])

    flow_attr = nt.nodes.new("ShaderNodeAttribute")
    flow_attr.attribute_name = "wm_flow"
    darken = nt.nodes.new("ShaderNodeHueSaturation")
    darken.inputs["Value"].default_value = 0.55
    nt.links.new(mix_dep.outputs["Result"], darken.inputs["Color"])
    mix_wet = nt.nodes.new("ShaderNodeMix")
    mix_wet.data_type = "RGBA"
    nt.links.new(flow_attr.outputs["Fac"], mix_wet.inputs["Factor"])
    nt.links.new(mix_dep.outputs["Result"], mix_wet.inputs["A"])
    nt.links.new(darken.outputs["Color"], mix_wet.inputs["B"])
    nt.links.new(mix_wet.outputs["Result"], bsdf.inputs["Base Color"])

    if rock_r:
        nt.links.new(rock_r.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.82
    if rock_n:
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = 0.85
        nt.links.new(rock_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def load_returned_tile(tile_name):
    tile_dir = returned_dir / tile_name
    h_file = tile_dir / "height.png"
    if not h_file.exists():
        return None
    info = meta["tiles"][tile_name]
    wf = info["world_machine_file_input"]
    h_norm = load_gray(h_file, 1025)
    z = wf["blender_z_offset_on_reimport_m"] + h_norm * wf["elevation_span_m"]
    masks = {}
    for m_key in ("flow", "wear", "deposition"):
        mp = tile_dir / f"{m_key}.png"
        masks[f"wm_{m_key}"] = load_gray(mp, 1025) if mp.exists() else None
    return info, z, masks

wm_col = bpy.data.collections.new("World Machine Returned")
scene.collection.children.link(wm_col)
mat = build_pbr_material("World Machine Triplanar Terrain")
found = 0

for tile_name in meta["tiles"]:
    loaded = load_returned_tile(tile_name)
    if loaded is None:
        print(f"[SKIP] {tile_name}: no returned height.png yet")
        continue
    info, z, masks = loaded
    x0, y0, _ = info["blender_xyz_min"]
    x1, y1, _ = info["blender_xyz_max"]

    # Hide old polar-ring outer mesh when regional tile is returned (keep it recoverable!).
    if tile_name == "01_Regional_4800m" and "Mountain chain and lake basins" in scene.objects:
        old_outer = scene.objects["Mountain chain and lake basins"]
        old_outer.hide_viewport = True
        old_outer.hide_render = True

    obj = create_grid_mesh(f"WM_{tile_name}", x0, x1, y0, y1, z, masks, wm_col, step=1)
    obj.data.materials.append(mat)
    found += 1
    print(f"[IMPORTED] {tile_name}: {len(obj.data.vertices)} verts, Z=[{z.min():.1f}, {z.max():.1f}]m")

if found == 0:
    print(f"No returned height.png files found in {returned_dir}. Follow WORLD_MACHINE_RECIPE.md first.")
else:
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    out_blend = out_dir / "Rice Land - World Machine Returned.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"Saved {out_blend} with {found} returned World Machine tile(s).")
