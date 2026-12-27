# Free layered environment pipeline

## Goal and current state

Author a detailed environment in Blender, using reproducible terrain generation, erosion, reusable node systems, and scanned/modular assets. Export optimized map geometry to the eventual game. Exact terrain, architecture, dimensions, and species must be chosen after the actual reference image/video is supplied; the pasted text is a workflow description, not a visual reference.

Installed: Blender 5.3, Blender MCP, A.N.T. Landscape 0.2.0 from Blender Extensions. A.N.T. terrain generation and erosion passed a 32 × 32 vertex compatibility test; its temporary scene was removed. This verifies a basic workflow, not every preset or production scale. The official extension is community maintained with limited support.

Built in: Geometry Nodes, Shader Editor, Asset Browser, curves, Ocean modifier, Cycles/EEVEE, UV tools, baking, Decimate, glTF export. Poly Haven integration is enabled in map_setup.blend. No production terrain or procedural biome/river/path systems have been authored yet.

Machine checked: Apple Silicon, 16 GiB unified memory, approximately 1.9 GiB free on the workspace volume. Before large downloads or caches, free space or choose an external SSD. Practical planning target: at least 30–50 GB free for a modest project, preferably 100 GB or more as a scan/cache library grows. These are project allowances, not vendor minimums. Do not delete personal files automatically.

## Tool decisions

| Tool | Role | Setup decision |
|---|---|---|
| Blender + Blender MCP | Assembly, inspect results, build/edit reusable graphs | Installed and connected |
| A.N.T. Landscape | Base landforms, noise families, erosion | Installed and basic test passed |
| Geometry Nodes | Instanced biome layers, curves, masks, asset repetition | Built in; project graphs still to build |
| Shader Editor + baking | Terrain blending and exportable PBR textures | Built in; project materials still to build |
| Asset Browser | Reusable rocks, vegetation, building modules | Built in; populate selectively |
| Poly Haven | Free scanned models, surfaces, HDRIs | Existing integration enabled; CC0 |
| ambientCG | Free terrain and architecture surfaces | Website downloads as needed; CC0 |
| Quixel Megascans via Fab | Scanned cliff/rock/vegetation assets | Free library announced by Quixel; acquire selected listings and retain their actual license/format details |
| BlenderKit / Blendkit | Additional buildings/props | Optional free subset; add-on optional, asset license recorded per download |
| QGIS | Crop/reproject real elevation data for geographically grounded terrain | Optional free Mac application; only needed if reference calls for real geography |
| Target game's renderer | Runtime water, foliage animation, collision, loading | Choose after game target is confirmed; keep source assets portable |

Do not buy Geo-Scatter, Gaea, World Creator, or Houdini Indie for this free setup. Geo-Scatter is a convenience product over a procedural scatter workflow; native Geometry Nodes can supply our needed rules. Gaea is Windows x64, and its current free Community edition is non-commercial. Houdini Apprentice is non-commercial and has pipeline/Engine restrictions. World Creator now advertises Apple Silicon support, but the new node-based version is paid Early Access. None is a necessary dependency here. Unreal is an optional destination, not a required authoring stage for a game running elsewhere.

## Layer 0: reference and composition

Obtain the reference scene image/video, establish camera angle and field of view, rough world scale, playable area and routes, and foreground/midground/background silhouettes. Record landmark positions. Build a low-resolution blockout before downloading a library. A single image leaves unseen surfaces ambiguous; document those assumptions.

## Layer 1: terrain shape and geology

Use A.N.T. to create the broad terrain, with deliberate ridge/valley structure and boundary falloff. Apply controlled hydraulic erosion (drainage/gullies) and thermal processes (slope collapse/talus). Save the pre-erosion source and parameters; cache derived results separately. Erosion needs repeated visual review: it can wash away the silhouette we are trying to match.

For real-world geography, use a suitable DEM in QGIS, crop and reproject to a metric coordinate system, resample intentionally, record source/attribution and elevation range, and export elevation data. A coarse DEM supplies regional structure, not close-up cliff detail.

A heightfield stores one height per horizontal coordinate. It cannot form caves or overhangs. Build hero cliffs from scanned rock modules or dedicated meshes, positioned along guide curves and composed against the reference. Use larger rock forms for silhouette, medium forms for strata/fractures, and surface normals/displacement for small detail. Do not expect a shader to create large-scale geological shape.

Initial working proposal: a small representative terrain tile at 256–512 samples per side; refine only where needed. Resolution follows area: a 512 m wide tile with 512 samples has roughly 1 m spacing. Use local higher-detail meshes for player-facing features. Tile larger worlds rather than using a single multi-million-vertex source everywhere.

Outputs: source terrain, erosion result, terrain mesh tiles, slope/elevation masks, available erosion/sediment channels, cliff placement guides, simplified collision meshes.

## Layer 2: shared masks and terrain surfaces

Create a stable shared mask contract: rock exposure, soil, grass, sediment, moisture, water exclusion, path exclusion, building exclusion, biome ID. Use float data in 0–1 with a documented coordinate system. Derive only physically meaningful channels: a plausible moisture mask needs drainage/water proximity or authored guidance, not arbitrary noise called moisture.

Blend scanned rock/soil/grass/gravel materials using slope, elevation, deposition, water distance, and authored masks. Use triplanar mapping on cliffs, large-scale color variation and fine detail at different scales. Moisture affects roughness/color; exposed geology controls rock type. Keep asset geology and texel density consistent.

For game delivery, bake suitable channels or recreate the blend shader in the destination renderer. Blender procedural shaders do not transfer as working graphs through GLB.

## Layer 3: ecology and natural dressing

Build reusable Geometry Nodes groups, using Distribute Points on Faces and Instance on Points with collection inputs. Expose seed, density, minimum spacing, species weights, scale range, elevation/slope limits and exclusion masks. Keep trees upright with modest lean; rocks and groundcover can follow surface normals.

Separate tree canopy, saplings, shrubs/ferns, grass, boulders, stones, and debris. Use clusters and competing exclusion rules; suppress vegetation under structures, in water, on paths, and on unsuitable steep faces. Match species, climate, and growth patterns to the reference. Do not equate uniform random scattering with an ecosystem.

Keep instances rather than duplicating unique meshes. Provide low viewport density and higher render density. Store random seeds and source asset IDs; terrain changes can still alter placement, so preserve important hero objects separately. Add LOD versions and distance culling in the game. A Blender scatter is not automatically a portable runtime scatter system.

## Layer 4: water and banks

Rivers: guide curve → graded riverbed/terrain modification → surface mesh → bank blend → shore rocks/vegetation. Plan the river route before final terrain erosion/material/scatter passes, even though water presentation is a separate layer. A river surface must follow a plausible downhill profile; raycasting an arbitrary curve to terrain alone is insufficient.

Use surface normals, roughness, transmission/absorption, flow direction and foam/wetness masks for rendering. Ocean modifier is available for appropriate ocean surfaces and can generate foam data. Lakes need bounded shorelines; waterfalls need dedicated meshes and effects. Add fluid simulation only for a specific necessary shot, with a deliberate cache budget.

Export water boundary/surface geometry and flow data. Rebuild animated water and shoreline effects in the target game renderer; GLB will not preserve the complete Blender water shader or simulation behavior.

## Layer 5: paths and architecture

Paths: editable route curve, width/profile, terrain grading, terrain-conforming mesh, edge blend and vegetation exclusion. Generate path and structure exclusion masks before vegetation. Preserve a build order that avoids terrain/path feedback loops.

Buildings: select free existing assets or modular kits after identifying the reference's architectural language. Check usable mesh formats (GLB/glTF, FBX, OBJ or blend), textures, dimensions, UVs, interiors if needed, and license. An Unreal-only package is not a portable Blender asset. Use linked modules, Array/Curve modifiers or Geometry Nodes for repeatable walls, fences, stairs and props. Hero placement and silhouette remain art-directed.

Maintain an asset manifest containing source URL, creator, license, attribution requirements, downloaded version, texture size, mesh complexity and local path. Free download does not mean unrestricted redistribution. Prefer CC0 assets where equivalent quality exists.

## Layer 6: lighting and delivery

Match sun direction, sky, exposure, atmospheric depth and composition before final microdetail. Use EEVEE for iteration and Cycles for reference renders as appropriate. Start with 1K–2K textures and increase selectively for close assets, given memory limits.

Keep editable source and optimized export copies separate. For the game: split terrain into useful chunks, simplify collision, bake PBR materials, create LODs, preserve instancing when supported or export placement data, and implement culling/loading. Validate one representative tile in the actual game before expanding the environment.

GLB carries supported meshes, transforms, textures and materials; Geometry Nodes recipes, terrain generators, complete procedural shaders, and Unreal PCG/Nanite/Lumen/Water behavior do not become portable simply by exporting a map. Bake or implement the necessary behavior in the game renderer.

## Regeneration and practical build order

Reference/camera → guide curves/structure footprints → terrain shaping and grading → erosion/cache → hero cliffs → shared masks/materials → buildings and paths/water meshes → biome instances → lighting → game export validation.

Keep inputs, generated outputs and art-directed overrides separate. When upstream terrain changes, regenerate masks, reproject dependent elements, rebake materials as required and inspect landmark placement. Layer separation reduces rework; it does not eliminate dependency updates.

Next setup steps: provide reference, select storage location, confirm game renderer, gather a tiny matching asset kit, build/test one representative terrain-and-biome tile, then expand. No large optional software or full asset libraries have been downloaded.

## Official sources

- A.N.T. extension: https://extensions.blender.org/add-ons/antlandscape/
- A.N.T. feature documentation: https://docs.blender.org/manual/en/4.1/addons/add_mesh/ant_landscape.html
- Geometry Nodes distribution: https://docs.blender.org/manual/en/5.1/modeling/geometry_nodes/point/distribute_points_on_faces.html
- Ocean modifier: https://docs.blender.org/manual/en/5.2/modeling/modifiers/physics/ocean.html
- Poly Haven license: https://polyhaven.com/en/license
- ambientCG license: https://docs.ambientcg.com/license/
- Quixel free library announcement: https://quixel.com/news/update-megascans-are-going-free-again
- Fab license and format rights: https://www.fab.com/eula
- BlenderKit/Blendkit free plan: https://www.blendkit.com/plans/pricing/
- BlenderKit/Blendkit licenses: https://www.blendkit.com/docs/licenses/
- QGIS: https://qgis.org/download/
- Gaea platform and edition limitations: https://www.quadspinner.com/faq
- Houdini Apprentice restrictions: https://www.sidefx.com/get/try-houdini/
- World Creator current product status: https://www.bitethebytes.com/products/world-creator

Research checked December 25, 2026; confirm listing-specific asset availability and licenses when acquiring assets.
