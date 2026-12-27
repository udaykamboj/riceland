# World Machine Basic 4.0.70 — Multi-Scale Handoff Recipe

Your installed **World Machine Basic 4.0.70** caps each build at **1,025 × 1,025**, runs in the **GUI only** (`.tms` CLI scripts require Pro Edition), and is **non-commercial**.  
Because one 1,025 px map cannot hold both 4.8 km mountains and 3 cm ground relief, this package splits the terrain into **4 aligned scales** that all snap back into Blender via `Placement.json`.

> **Convention across every file:**  
> - Format: **16-bit grayscale PNG, Linear / Non-Color**  
> - Row 0 = **North (`+Y`)**  
> - Mask: **White (1.0) = edit/erode in World Machine**, **Black (0.0) = keep locked**  
> - Save your outputs inside `exports/World Machine Full Terrain/returned/<tile_name>/`

---

## Exact World Machine Settings Per Tile

Create one `.tmd` project per tile below. In **Project Settings → General Setup**:
- Resolution: **1025 × 1025**
- Base Elevation: **0 m**

| Tile Folder Name | World Width × Height (m) | Max Elevation (m) | m / sample | Samples per 3 m | Blender Z Offset on Return (m) |
|---|---:|---:|---:|---:|---:|
| `01_Regional_4800m` | `4800 × 4800` | `1103` | `4.688` | `0.6` | `-76.0` |
| `02_InnerValley_1152m` | `1152 × 1152` | `193` | `1.125` | `2.7` | `-40.0` |
| `03_RavineCore_128m` | `128 × 128` | `112` | `0.125` | `24.0` | `-13.0` |
| `04_GlacialShore_128m` | `128 × 128` | `45` | `0.125` | `24.0` | `+57.0` |
| `05_MicroGround_32m` | `32 × 32` | `31` | `0.031` | **`96.0`** | `+28.0` |

> In **File Input**, load `<tile_name>_height.png`, set **Interpret as** `16-bit PNG`, match **Scale** to the tile extent above, and set **Elevation** to `0 m` → `Max Elevation`.  
> Load `<tile_name>_edit_mask.png` in a second **File Input** (same scale).

---

## Recommended Node Graphs (Matched to Your Reference Photos)

Your *ToonScapes: Spring Isles* references show **vertical fluted limestone karst peaks**, **stepped green ledges**, **curved rice terraces**, **sunken stone amphitheaters**, and **rocky undulating ground** even at walking height.

### 1. `01_Regional_4800m` — Rebuild the Outer World
Replace the old cone peaks and oval rimmed ponds around the locked inner ravine:
1. `File Input` (`01_Regional_4800m_height.png`) → **Base Height**
2. `File Input` (`01_Regional_4800m_edit_mask.png`) → **Edit Mask** (protects the inner ravine)
3. **New Landform Chain** (replaces the fake outer mountains):
   - `Advanced Perlin` (Style: *Ridged*, Persistence: ~0.48, Feature Scale: 900–1400 m)
   - `Voronoi` (F2–F1 or Cellular Cracks, subtle mix) → vertical **karst pillar silhouettes**
   - `Terrace` (soft/layered, 6–10 steps, Terrace Shaping ~0.45) → stepped limestone ledges
   - `Combiner` (Blend using a broad ring mask or **Edit Mask** so it replaces the old outer cones while blending smoothly into the inner ravine at `540..680 m`)
4. `Flow Restructure` (optional, gentle) → forces continuous drainage downhill instead of trapped flat bowls
5. `Erosion` (Channeled Erosion, moderate Rock Hardness ~0.6, Geological Time Enhancement ON)
   - Plug **Edit Mask** into Erosion’s `Mask` input so the ravine stays locked!
6. `Thermal Weathering` (gentle talus fans at cliff bases, Talus Angle ~38°)
7. **Outputs** → `returned/01_Regional_4800m/`:
   - `height.png` (16-bit PNG)
   - `flow.png` (from Erosion **Flow** output, 16-bit PNG)
   - `wear.png` (from Erosion **Wear** output, 16-bit PNG)
   - `deposition.png` (from Erosion **Deposition** output, 16-bit PNG)

### 2. `02_InnerValley_1152m` — Strata, Cliff Faces & Gullies
1. `File Input` (`02_InnerValley_1152m_height.png`) + `File Input` (`02_InnerValley_1152m_edit_mask.png`)
2. `Select Slope` (steep slopes only, 40°–90°) × `Edit Mask` → drives rock face sculpting
3. `Terrace` (subtle stratification, small step height) blended onto steep rock faces only
4. `Erosion` (Channeled, medium-low strength, **Mask** = `Edit Mask`) so the **11 building pads, 9 paths, rice terraces, and river** stay locked
5. `Thermal Weathering` (scree aprons under steep cliffs, **Mask** = `Edit Mask`)
6. Export `height.png`, `flow.png`, `wear.png`, `deposition.png` → `returned/02_InnerValley_1152m/`

### 3. `03_RavineCore_128m` & `04_GlacialShore_128m` — 12.5 cm/sample Close-Up Detail
1. Load height + edit mask at `128 × 128 m`
2. Add subtle multi-octave `Advanced Perlin` (Feature Scale: 2–12 m, low amplitude 0.4–1.8 m) **multiplied by `Edit Mask`** so previously flat shorelines/banks gain real dips, ridges, and rocky shelves
3. `Erosion` (high local resolution, short rain duration, gentle sediment) for crisp runnels and wet chutes
4. `Thermal Weathering` for scree and talus pebbles along slopes
5. Export `height.png`, `flow.png`, `wear.png`, `deposition.png` → `returned/03_RavineCore_128m/` and `returned/04_GlacialShore_128m/`

### 4. `05_MicroGround_32m` — Human-Scale 3 m Relief (3.1 cm/sample!)
With **96 × 96 samples inside every 3 meters**, every bump, dip, mini-cliff, root mound, and gravel rut becomes real geometry:
1. Load `05_MicroGround_32m_height.png` + `05_MicroGround_32m_edit_mask.png` (`32 × 32 m`, max elev `31 m`)
2. Layer small-scale generators (**multiplied by `Edit Mask`**):
   - `Advanced Perlin` (Feature Scale: 1.5–4.0 m, amplitude ~0.4–1.2 m) for real walking undulations & dips
   - `Voronoi` (Feature Scale: 0.6–2.0 m, low amplitude ~0.15–0.45 m) for embedded rock slabs & mini-steps
   - `Terrace` (tiny step height ~0.25–0.6 m, slope-masked) for miniature soil/stone ledges
3. Light `Erosion` (fine rivulets & gravel washing) + `Thermal Weathering` (0.1–0.3 m grit mounds)
4. Export `height.png`, `flow.png`, `wear.png`, `deposition.png` → `returned/05_MicroGround_32m/`

> **Tip:** You can also build a **tileable** `05_MicroGround_32m` variant (zero border mask, just noise + rocks + erosion) to use as a reusable micro-displacement stamp across the whole playable valley!

---

## Bring Everything Back Into Blender

Once any subset of tiles is exported into `exports/World Machine Full Terrain/returned/<tile_name>/`, run:

```bash
"/Applications/Blender.app/Contents/MacOS/Blender" --background \
  "/Users/udaykamboj/Documents/ChatGPT/Game/assets/terrain/Mountain Region/Rice Land - Mountain Region.blend" \
  --python "/Users/udaykamboj/Documents/ChatGPT/Game/tools/import_world_machine_stack.py"
```

This creates a **new** Blender file (`assets/terrain/World Machine Region/Rice Land - World Machine Returned.blend`) without touching your original `Mountain Region` or `Alignment` files:
- Replaces the old faceted polar-ring outer mesh with a **clean regular square quad mesh** (fixing the sawtooth shoreline and trapezoid island)
- Blends your returned `02`–`05` high-res patches seamlessly inside their exact `Placement.json` bounds
- Applies your **Poly Haven PBR textures** (`aerial_grass_rock`, `forest_ground_04`, `rock_face`, `rock_ground_02`) driven by World Machine `flow`, `wear`, and `deposition` masks
- Scatters `boulder_01` and `rock_face_01` scans on cliffs, chutes, and banks
