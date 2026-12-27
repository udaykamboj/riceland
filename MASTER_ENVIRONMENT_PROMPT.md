# MASTER PRODUCTION PROMPT — Reference-accurate Asian rice terrace mountain world

## 1. Role, mission and non-negotiable outcome

Act as a senior environment artist, terrain technical director, level designer, procedural tools engineer and technical artist working on a production-quality 3D environment. Your job is to reconstruct the supplied reference world in Blender as an editable, layered, reusable map, not to develop a game, not to generate a single concept image, and not to produce a generic landscape that merely shares its theme.

The target is the Spring Isles reference environment: dramatic gray rock towers and green ledges, a connected waterfall and ravine system, terraced agricultural fields, winding stone paths, East Asian-inspired timber architecture, dense bamboo and broadleaf vegetation, pink flowering trees, occasional orange foliage, ponds, ruins, bridges and carefully composed vistas. Preserve the reference's spatial design and visual identity while increasing geological, material and botanical credibility. Do not replace its distinctive stylized forms with unrelated photorealistic mountains. Reference fidelity takes precedence over procedural novelty.

Use the existing terrain as a starting point, not as an immutable constraint. The central playable ravine may be rebuilt substantially if needed. The surrounding world should retain its intended footprint and broad composition unless a measured correction is necessary. Work from macro to micro, with actual terrain generators, erosion solvers, modular assets, procedural masks, spline systems, instancing and physically based materials. Do not attempt to manually approximate an entire landscape with randomly placed primitives or an opaque one-shot AI script.

**Current execution scope: terrain only.** This document specifies the entire future production pipeline so the terrain is designed correctly for subsequent layers. Execute the terrain phase first, deliver evidence, and stop for approval before populating vegetation, final water, paths or buildings. Temporary guides and footprint proxies are permitted and required where they constrain terrain.

## 2. Critical corrections to the current terrain

These are explicit user requirements, not optional aesthetic suggestions.

1. **REMOVE THE TOP CUT COMPLETELY.** The narrow artificial slit through the rear/top mountain wall in the existing terrain screenshot must disappear. Reconstruct a continuous natural ridge and mountain mass. The lake inside the mountain basin is the source of the river; no upstream river, channel, canyon or opening through the top mountain boundary is required. Do not create a replacement notch elsewhere along that rear ridge. Here “top” means the far/rear side of the supplied overview, not an assumed compass direction.
2. Repair unnatural mountain cuts elsewhere. A downstream ravine may pass through the mountain range toward the lower map, but its shoulders, sidewalls, tributary gullies, talus, ridge transitions and outlet must be geological landforms, not vertical Boolean slices or straight parallel mesh walls. Preserve genuine steep cliffs where references support them.
3. Reconstruct the lake as a naturally formed headwater basin. Design irregular shoreline contours, varying bank slopes, shallow shelves, deeper areas, rocky headlands and a plausible downstream outlet. Avoid a circular stamped depression or a perfectly flat blue polygon with no terrain relationship.
4. Rebuild the central ravine to match the references as closely as the evidence allows. Resolve the locations and elevations of rice terraces, routes, building platforms, cliff walls, waterfalls, bridges, upper mountain paths, ponds and landmarks together rather than independently.
5. Extend distinctive geological forms across the lower map and the broader surrounding landscape. Remove unexplained cylindrical rock protrusions near the ravine. Replace them with integrated rock masses, weathered buttresses, ridges, valleys, benches, outcrops and naturally connected drainage. Do not leave a broad empty flat green plane.
6. Preserve the scale and navigability of the reference environment. Do not let procedural erosion destroy the terrace layout, flatten landmark cliffs or change the relative locations of features.

## 3. Inputs, access and evidence

- Existing editable Blender project and baseline terrain; locate the actual file rather than assuming a path.
- Existing environment blueprint, if accessible: `/Users/udaykamboj/Documents/ChatGPT/Game/ENVIRONMENT_BLUEPRINT.md`.
- User-supplied baseline overview showing brown enclosing mountains, green basin, central channel, rear lake, artificial rear slit and downstream exit.
- Approximately 73 video-derived frames and approximately 30 beauty renders described by the user. Enumerate the actual available files; do not claim to have inspected missing frames.
- Reference link: https://www.artstation.com/artwork/8bdxNm . Inspect if accessible and determine what it actually documents; do not assume it provides downloadable or licensed assets.
- Existing Blender MCP and A.N.T. Landscape installation, reported by the user-provided prior workflow. Verify the connection, versions, installed operators and erosion functionality in the current session before relying on them.

The images provided in the current brief are sufficient to establish the visual vocabulary, not a surveyed 3D map. Camera focal lengths, absolute dimensions, hidden geometry and some inter-scene relationships remain unknown. Never invent these as measured facts. Treat them as hypotheses to be refined using the complete reference collection.

## 4. Reference reconstruction before generation

### 4.1 Build an evidence database

Create a reference manifest with ID, filename, source, timestamp if known, resolution, view type, visible landmarks, estimated viewing direction, overlap group, confidence and notes. Distinguish video frames, beauty shots, asset catalog images and baseline screenshots. Asset sheets establish shape and material vocabulary, not object placement. Night renders may represent the same geometry as day renders; do not count them as separate locations without evidence.

Extract frames from the original video with FFmpeg if needed. Preserve original images. Use contact sheets for initial clustering but inspect original-resolution images for measurements. Group adjacent video frames by overlap and identify discontinuous camera cuts. Match persistent features: waterfall lip, rock silhouettes, terraces, gates, bridge curvature, paths, stair runs, roofs, ponds and prominent tree positions. Record alternative matches where ambiguous.

### 4.2 Observed visual evidence from the supplied images

| Reference motif | What to reconstruct | What must not be assumed |
|---|---|---|
| Wide aerial valley | Tall irregular rock spires, forested slopes, central water corridor, terraces and scattered pavilions | Exact dimensions or compass direction |
| Terraced field aerials | Curved retaining edges, distinct stepped platforms, narrow circulation routes, structures on neighboring elevated ground | Exact terrace count across unseen areas |
| Waterfall ravine | Gray jointed cliffs, ledges, pools, green caps, hanging vegetation and elevated rock formations | That every waterfall view is the same cascade |
| Shrine and river scenes | Small building platforms beside water, bridge approaches, stone paths and landmark rock towers | Building footprints until camera matching |
| Elevated pavilion scene | Isolated raised ledge, stepped access, water below, neighboring rock masses | Whether the ledge is truly floating or connected out of frame |
| Ruined courtyard | Multi-level stone platforms, circular central feature, wooden connections, enclosing rock slopes | Its precise location in the global map |
| Night pond and circular arch | Enclosed garden-like spaces, flat stone circulation, water basin and architectural openings | Separate geography based on lighting alone |
| Rock asset sheets | Blocky fractured gray rock, variable aspect ratios, grassy caps, tapered and overhanging forms | Randomly placing every asset throughout the world |
| Vegetation and prop sheets | Broadleaf trees, flowering trees, bamboo, grasses, shrubs, vines, timber and stone modules | Permission to redistribute original assets |

### 4.3 Solve spatial relationships

Establish a world coordinate system in meters, with Z up. Name the lake side `UPSTREAM` and lower outlet `DOWNSTREAM`; avoid assigning north until a coordinate convention is documented. Identify the baseline dimensions, origin, transforms and height range. Preserve original coordinates where practical.

Create a landmark graph: nodes represent terrain anchors, edges represent paths, water connections, sightlines, adjacency and elevation constraints. For every node store world XYZ estimate, horizontal extent, elevation interval, source frames, confidence and unresolved questions. Use a consistent ID system: LAKE_01, FALL_01, POOL_01, TERRACE_A_01, PLATFORM_A_01, PATH_A_01, RIDGE_01, etc. The IDs are organizational placeholders, not claims about exact reference counts.

Reconstruct topology before detail: determine which side of the water each terrace and building occupies, which path connects to which stairway, which rock ridge hides which feature, and how elevations change along each route. Use multiple independent frames to verify each important relationship. Build plan, longitudinal river profile and cross sections through terraces and cliff clusters.

Use camera matching rather than eyeballing a single aerial. For each useful view estimate focal length, camera orientation and position using perspective lines, stable landmarks and horizon. Blender cameras, fSpy where compatible, or OpenCV feature matching and bundle adjustment may assist. COLMAP or Meshroom may be tested on overlapping video frames, but stylized imagery, camera cuts, moving vegetation, water and changing lighting can make reconstruction unreliable. Do not treat failed photogrammetry as permission to hallucinate a mesh. Use sparse landmarks and manual camera alignment when needed.

Render clay previews from matched cameras. Compare silhouettes, landmark screen positions, occlusion ordering and relative scale with the originals using side-by-side and semi-transparent overlays. Save the matched camera transforms and reference image assignments. Never distort the camera independently for every object merely to conceal bad geometry.

## 5. Toolchain and capability policy

Use existing compatible tools first. Free or open-source options are preferred. Verify current licensing, platform support, versions, export limits and disk requirements before installation or download. The following is a candidate toolchain, not a claim that all products are installed or currently free.

| Task | Preferred implementation | Alternatives / constraints |
|---|---|---|
| Terrain authoring | Blender + A.N.T. Landscape | Existing baseline, editable heightfields, Blender modifiers |
| Erosion and weathering | Tested A.N.T. erosion operators or a documented external heightfield solver | World Machine, Gaea, Houdini heightfields, World Creator, TerraSculptor: check platform and license; do not require paid tools |
| Raster terrain processing | Python NumPy/SciPy, GDAL or QGIS where available | GRASS GIS hydrology; GIS data optional and not a substitute for reference reconstruction |
| Camera matching | Blender cameras, OpenCV | fSpy, COLMAP, Meshroom subject to compatibility |
| Cliff geometry | Modular rock meshes, Geometry Nodes, sculpted/decimated hero forms | Scanned rocks from licensed sources; heightfields alone cannot create overhangs |
| Masks and splines | Blender Geometry Nodes, curves, vertex attributes, raster masks | Python-generated signed distance fields and slope/flow maps |
| Material authoring | Blender Shader Editor, PBR textures | Material Maker, ambientCG, Poly Haven |
| Vegetation | Geometry Nodes instancing and biome rules | Sapling or other compatible tree tools, licensed plant assets |
| Water | Curve-driven meshes, custom materials, localized waterfall geometry | Engine-specific water effects rebuilt after export if necessary |
| Modular architecture | Blender Asset Browser, linked collections | Licensed free assets, custom modular kits |
| Export | glTF/GLB, FBX or USD according to downstream requirements | Baked PBR maps, heightmaps, instance manifests and collision proxies |

Useful starting URLs: https://extensions.blender.org/add-ons/antlandscape/ ; https://docs.blender.org/manual/ ; https://www.world-machine.com/ ; https://quadspinner.com/ ; https://www.sidefx.com/ ; https://qgis.org/ ; https://gdal.org/ ; https://polyhaven.com/ ; https://ambientcg.com/ ; https://www.materialmaker.org/ . These links are starting points, not verified current license or compatibility statements.

Never claim that an operator ran if it did not. Save tool settings, seed, input/output hashes where practical, and screenshots of actual results. If a preferred tool fails, explain why and use a compatible alternative. Avoid large downloads until disk space is checked; the earlier workflow reported only about 1.9 GB free, which may no longer be current.

## 6. Editable scene architecture

Keep the original `.blend` untouched. Create versioned working copies. Use linked or instanced assets and non-destructive modifiers where possible. Organize collections as follows:

```text
00_REFERENCE_CAMERAS
01_ORIGINAL_BASELINE_LOCKED
02_LAYOUT_GUIDES
03_TERRAIN_MACRO
04_TERRAIN_CORE
05_TERRAIN_OUTER
06_TERRAIN_CLIFF_MODULES
07_TERRAIN_DETAIL
08_MASKS_AND_ATTRIBUTES
09_WATER_GUIDES
10_PATH_GUIDES
11_BUILDING_FOOTPRINT_GUIDES
20_WATER_FINAL
30_GROUND_MATERIALS
40_VEGETATION
50_PATHS_AND_BRIDGES
60_ARCHITECTURE
70_PROPS_AND_DECALS
80_LIGHTING_AND_CAMERAS
90_EXPORT_DERIVED
```

Store editable sources separately from baked export meshes. A procedural result is not editable merely because it is inside Blender; expose meaningful parameters, preserve source curves and masks, and keep destructive operations on derived copies. Record units, origin, coordinate transforms, tile extents, height encoding and dependency relationships. Keep random seeds stable. Make each major layer independently hideable and regenerable.

## 7. Terrain phase — detailed execution

### 7.1 Audit and baseline preservation

Inspect existing geometry, bounds, topology, resolution, object transforms, materials, modifiers, terrain generator parameters and water placeholders. Save an untouched backup. Capture orthographic top, front, side, oblique and central ravine views. Identify the top slit, lake shape, lower outlet, artificial cuts, flat regions, isolated cylinders and missing core elevation changes. Establish a defect register with screenshots and object IDs. Determine whether the baseline is a true heightfield, a triangulated mesh, multiple tiles or a mixed scene. Do not remesh blindly.

### 7.2 Build a constrained macro terrain

Create a low-resolution design heightfield from the baseline or reconstruct it if topology prevents useful edits. Use guide curves for ridgelines, drainage, ravine centerline, lake perimeter, terrace boundaries and protected platforms. Use broad distance fields and smooth falloffs to blend intentional landforms. Use multiscale noise only to enrich designed shapes; do not let noise define the layout. Preserve the surrounding mountain mass while creating asymmetrical ridges, shoulders, saddles and valleys. Choose amplitude and wavelength relative to measured world size rather than arbitrary universal values.

### 7.3 Close the rear mountain slit

Inspect the two existing mountain shoulders and reconstruct the missing volume between them. Blend ridge crest elevations and flank gradients into adjacent mountains. Restore continuous ridge topology and avoid a straight seam or unnaturally uniform mound. Add geological variation consistent with the adjacent rock masses. Ensure the rear lake remains inside the basin and that no channel crosses the rear ridge. Check from above, from the lake and from outside the ridge. Hydrology must not accidentally reopen this cut during erosion. Protect the restored divide using a mask and verify its elevation remains above the lake surface.

### 7.4 Headwater lake and drainage

Design the lake bed and shore separately from the eventual water surface. Define a water level, irregular closed shoreline except for the downstream outlet, shallow littoral shelves, variable bank gradients and deeper basin. Use contour analysis to confirm that the proposed water plane intersects the terrain naturally. Make the outlet a plausible low point leading toward the waterfall/ravine. The lake is the visual source of the river; rainfall, springs or an implied catchment may sustain it without a visible upstream canyon. Do not add a new river through the rear mountain.

Create a downstream centerline and sample its longitudinal profile. Establish cascade lips, pools, flatter reaches and downstream outlet. Ensure the profile is consistent with gravity, with localized drops and flat pool surfaces rather than uphill flow. Define water width and depth guides that vary with terrain. Use drainage accumulation to shape surrounding gullies, but protect the intended main channel from migration. Water surfaces in this phase are optional neutral proxies only.

### 7.5 Central ravine reconstruction

Treat the central reference area as the highest-priority region. Build a detailed blockout using the landmark graph, matched cameras and elevation constraints. Model the upper mountain behind/above the waterfall as a coherent elevated landform with routes, terraces or platforms where supported by the reference. Establish rock walls, shelves, bridge gaps, pond basins and stair transitions. Use cross sections to design changing ravine widths and asymmetric sidewalls. Make cliff feet and surrounding slopes meet through realistic ledges, rubble or talus rather than abrupt mesh cuts.

Resolve the reference's major view compositions before adding microdetail. The core must read correctly in aerial and ground-level cameras. If the baseline cannot support the required relationships, replace the core terrain on a separate editable layer and blend its boundary into the outer terrain. Do not merely place a detailed scene on top of an unrelated flat mesh.

### 7.6 Rice terraces and circulation reservation

Trace visible terrace boundaries from aligned reference images. Reconstruct them as discrete elevation benches with organic curved edges, coherent retaining faces and controlled surface gradients. Match the relationship between terraces, water, footpaths and adjacent buildings. Provide enough width for reference circulation and agricultural areas. Reserve irrigation channels and plausible drainage points without inventing conspicuous features in known views. Use protected masks to prevent erosion from rounding away engineered terrace edges. The actual stone retaining wall modules, crops and final paths are later layers; terrain must already contain the correct benches and support surfaces.

Reserve paths as spline corridors with width, grade, landing and stair metadata. Place building footprint guides with platform elevations and entry directions. Reserve bridge abutments at corresponding elevations. Use these guides to grade the terrain, not as final decorative objects. Check that no planned building floats or intersects a cliff and no route ends at an unintended drop.

### 7.7 Outer and lower landscape

Extend the same geological language outside the central reference region. Build interconnected valleys, ridges, hill masses, weathered rock shelves, secondary gullies, terraces only where justified, and layered distant silhouettes. Create transition zones between the detailed core and background. Do not repeat the same tower mesh at regular intervals. Remove the unexplained cylindrical protrusions near the ravine; if a pillar is needed, design it as a fractured, tapered, asymmetrical rock formation grounded in the local geology. Preserve visual hierarchy: outer features enrich the map without overwhelming the central waterfall and rice lands.

Where no reference covers an area, mark it as inferred design. Extend observed geological motifs rather than pretending to reconstruct unseen geography exactly. Use lower detail in distant zones but maintain coherent macro landforms and drainage.

### 7.8 Erosion and weathering simulation

Run controlled erosion on a duplicate or derived heightfield, never the only source. Establish a reproducible small test patch first. Evaluate hydraulic erosion, sediment transport/deposition, thermal erosion or talus relaxation, and flow accumulation where the solver supports them. Record actual parameters and solver units. Use separate masks for protected landmarks, terraces, paths, building platforms, lake divide and flexible natural slopes. Use low-strength blending in reference-critical zones and stronger simulation in outer natural slopes.

Run multiple passes at appropriate scales: broad drainage and slope evolution first; secondary gullies and deposition second; small weathering detail last. Compare pre/post elevation differences. Reject passes that move the waterfall lip, erase terrace benches, open the rear ridge, create unintended sinks or introduce excessive noise. Erosion is not a universal detail filter: use it to produce plausible geological processes, not to destroy intentional design. Export flow, deposition and erosion masks if the solver supports them; otherwise derive clearly labeled approximations.

### 7.9 Rock formations and non-heightfield geometry

A heightfield cannot represent caves, undercuts, true overhangs or floating structures. Build these using separate editable meshes. Derive a modular kit of fractured rock faces, broad cliff sections, tapered spires, ledges, boulders, buttresses and talus. Match the reference's chunky gray stone, vertical jointing, uneven silhouettes and green-cap support surfaces. Use mesh assets or procedural modifiers for primary shapes, not a field of cylinders. Hero cliffs should be custom assembled or sculpted to match camera silhouettes. Vary rotation, scale and exposed faces without stretching texture or geological structure unnaturally.

If the references establish floating landforms, reproduce their silhouette and composition deliberately; do not remove them merely because they are fantastical. Give them believable fractured undersides and consistent rock material. Distinguish intentional floating landforms from accidental floating mesh fragments.

### 7.10 Microdetail and resolution

Use terrain mesh geometry for silhouette-affecting details and traversal-relevant surfaces. Use instanced rock fragments for medium detail, and normal/displacement textures for fine surface relief in later material stages. Do not model every grain of soil. Allocate resolution by region: high-resolution core and hero cliffs, moderate surrounding terrain, lower-resolution distant mountains. Choose actual grid spacing after measuring the smallest important terrace/path feature and available memory. A 2048 or 4096 heightfield may be a useful test size, not an unconditional target. Tile where needed and preserve shared border samples. Inspect for cracks, normals, overlapping faces and visible LOD seams.

## 8. Shared terrain data contract

Create reusable masks and attributes in a documented coordinate space. Store float or high-bit-depth height data where possible, and use non-color data settings for masks. Keep the editable generation sources. All subsequent layers must read these same masks rather than independently guessing placement.

| Attribute | Purpose |
|---|---|
| elevation | Height-dependent materials and biomes |
| slope | Rock exposure, vegetation suitability, traversal |
| aspect | Sun exposure and biome variation |
| curvature | Ridge, concavity and weathering cues |
| flow_accumulation | Drainage and wetness |
| erosion / deposition | Material blending and rubble placement |
| lake / river / waterfall | Water exclusion and bank transitions |
| wetness | Riparian vegetation and ground materials |
| terrace_id | Agricultural zones and retaining edges |
| path_distance | Clear corridors and edge vegetation |
| building_footprint | Foundation reservation and exclusion |
| cliff / overhang | Rock materials and specialized vegetation |
| protected_landmark | Prevent procedural changes to measured features |
| biome_id / density | Future vegetation distribution |
| reference_confidence | Distinguish measured and inferred geography |

Document mask polarity, units, range, resolution, coordinate mapping and regeneration dependencies. Test a few known world points against every important mask. Never use visually attractive but spatially inconsistent masks.

## 9. Future phase — ground materials

After terrain approval, build a shared physically based terrain material with layered rock, soil, grass, gravel, moss and wet surfaces. Use slope, curvature, height, wetness, erosion and biome masks. Blend at natural scales, with irregular transitions and triplanar projection where appropriate for steep rock. Preserve the reference's vivid green ledges and gray cliffs without making every horizontal face uniformly green. Use licensed PBR textures, calibrated scale, correct color spaces, roughness and normal strength. Avoid excessive procedural noise, obvious tiling and overly glossy stone. Separate near-camera detail from distant shading. Bake exportable base color, normal, roughness, metallic and other required maps; Blender-specific node graphs will not automatically transfer to every engine.

## 10. Future phase — vegetation system

The desired forest effect is not just a shader. It requires a procedural ecosystem/scattering system plus plant materials. Build a Geometry Nodes biome framework with reusable plant collections, density masks, clustering, spacing, slope rules, scale variation, seed controls, exclusions and instancing. Use actual foliage meshes or alpha-card assets with appropriate materials, not green spheres or a few scattered trees.

Create distinct biomes: dense bamboo groves; mixed green broadleaf forest; pink flowering tree clusters; localized orange/red foliage; riparian shrubs and reeds; grass and groundcover; agricultural rice terraces; cliff ledges with sparse hardy plants and vines; high exposed rock with reduced vegetation. Match reference locations before filling gaps. Avoid a uniform random distribution. Use canopy, understory, shrub, herb, grass, litter and vine layers with different densities and scales. Use clustered distribution and variable spacing, not a grid. Preserve visibility of landmark architecture and key vistas. Exclude water, paths, foundations, stairs and bridge decks using shared masks.

Build or acquire several species variants with consistent art direction. Rice should read as dense agricultural stands with field-specific growth and row/cluster structure where visible, not generic grass. Bamboo should form coherent groves with stems and leaf clusters. Flowering trees need recognizable branch silhouettes and varied canopy shapes. Use leaf translucency, appropriate roughness, color variation and optional wind attributes. Make dense foreground vegetation believable at ground level while controlling memory with instances, LODs, billboards or engine-native foliage equivalents.

Export plant meshes and materials separately from instance transforms and biome masks where possible. Provide an optional realized mesh export for small zones, not a mandatory giant combined forest mesh. A shader alone cannot create portable geometry across all engines. Preserve editable procedural sources and document how to rebuild scattering in a target engine.

## 11. Future phase — water system

Use the terrain-phase drainage graph as the authoritative source. Build lake and pool surfaces at coherent elevations, river meshes following the centerline and variable width, and waterfall sheets/volumes at actual terrain drops. Use flow direction attributes, UVs aligned with flow, bank foam, depth color, roughness, normal variation and localized spray. Keep water inside its channel; avoid intersections and floating sheets. Add shoreline rocks, wet materials and vegetation through shared masks. The lake remains the upstream source; no rear mountain cut. Match waterfall placement and pool silhouettes to reference cameras. Export geometry and baked textures plus flow maps; document engine-specific effects that require recreation.

## 12. Future phase — paths, stairs, bridges and retaining walls

Use editable splines with sampled terrain height, width, grade, surface type and edge treatments. Generate stone paths from modular paving meshes or textured strips with controlled irregularity. Use stairs where elevation changes exceed the intended route grade; maintain consistent step proportions relative to the established scale. Build retaining walls along terrace edges with curved modular segments, corners and caps. Use bridge modules with believable abutments, deck curvature, supports and railings matching the reference. Prevent vegetation from intersecting routes. Verify connections from field paths to building entrances, elevated routes, ponds and shrine spaces. Do not add paths merely because an area looks empty; match the reference graph first.

## 13. Future phase — architecture and props

Build a modular architectural kit around the reference's timber pavilions, tiled roofs, lattice panels, decks, gates, stone lanterns, walls and stairs. Use licensed free models where they match; otherwise create custom modules with editable dimensions and material slots. Match footprint, roof pitch and curvature, eave depth, support columns, entry orientation, platform height and silhouette. Avoid generic pagodas or unrelated cultural motifs. Place buildings only after terrain and path reservations are validated. Use linked instances for repeated modules and custom hero assets for distinctive structures. Add props such as carts, barrels, lanterns and garden objects only where supported by the references or necessary for coherent inferred areas.

Maintain an asset manifest with creator, source URL, license, download date, allowed use/redistribution, modifications and file location. Free to download does not necessarily mean free to redistribute in a game map. Do not extract proprietary assets from screenshots or redistribute the original reference pack without permission.

## 14. Future phase — lighting and composition

Recreate reference day and night compositions as separate lighting setups without changing geography. Use sun/sky, atmospheric perspective, controlled fog, local lantern lighting and appropriate color management. Preserve visual readability of the central waterfall, terraces and rock silhouettes. Compare matched camera renders against the references under comparable lighting. Do not use fog, foliage or dramatic lighting to hide terrain errors. Maintain neutral clay and material-only review modes.

## 15. Export and portability

The final product is a map asset, not a Unity or Unreal project. Keep the editable Blender master and produce derived engine-neutral exports after approval. Determine target engine requirements before choosing final format. glTF/GLB is useful for PBR meshes; FBX or USD may be appropriate depending on the pipeline. Export terrain tiles, hero cliffs, architecture, water geometry, vegetation assets, instance transforms, material textures, masks, collision proxies and a coordinate manifest. Use stable names and pivots. Preserve world scale and document axis conversion. Test export by reimporting into a clean scene and comparing bounds, material assignments, normals and landmark transforms. Do not promise universal portability of procedural graphs, simulation caches, wind or water shaders.

## 16. Quality gates and delivery

### Gate A — reference and layout

Deliver the reference manifest, overlap groups, landmark graph, plan view, elevation profile, cross sections, camera matches and uncertainty register. Confirm the central ravine relationships before committing to high-resolution detail.

### Gate B — macro terrain

Deliver editable macro terrain, before/after views and a clear top-ridge repair demonstration. Confirm the lake is the headwater source and the rear ridge is continuous. Confirm downstream drainage and lower terrain are coherent. No artificial vertical slice walls or unexplained cylinders.

### Gate C — core geometry

Deliver camera-matched clay renders of the waterfall area, terraces, upper mountain routes, building platforms and relevant ravine views. Show the footprint and path guides. Compare reference silhouettes and landmark positions. Resolve major layout discrepancies before erosion.

### Gate D — erosion and cliff detail

Deliver pre/post erosion comparisons, solver settings, masks, rock module organization and detailed clay views. Confirm protected features survived and no unwanted rear cut appeared. Inspect tile seams, cliff intersections and terrain continuity.

### Gate E — terrain handoff (STOP HERE FOR CURRENT REQUEST)

Deliver the editable `.blend` working file, untouched backup location, terrain heightfield or mesh sources, shared masks, guide curves, matched cameras, render comparisons, settings and a short change log. Provide actual file paths, not guessed paths. Report unresolved reference ambiguities and limitations. Ask for approval before final vegetation, water, paths, architecture or lighting production.

### Later gates

Approve materials, water, vegetation, circulation, architecture and export separately. Every phase must be independently reviewable and reversible. A beautiful final render is not sufficient if the map geometry or editable source is wrong.

## 17. Quantitative comparison protocol

Use image overlays as a diagnostic, not a guarantee of exact recovery from uncalibrated images. For each matched camera, record landmark reprojection errors in pixels and as a fraction of image diagonal, silhouette overlap for important rock masses, visible terrace edge alignment, and occlusion ordering. Compare water and path centerlines in screen space where visible. Start with a provisional target of roughly 1–3% of image diagonal for well-constrained major landmarks, tighten where reliable evidence supports it, and report actual measurements. Do not claim pixel-perfect alignment without measured evidence. Use held-out frames to detect overfitting. A scene that matches one view but fails another is not accepted.

Also validate terrain numerically: no unintended sinks along the main river; rear divide above lake level; no negative or implausible route grades without intended stairs; continuous tile borders; protected terrace elevations within agreed tolerances; valid mesh normals and no unintended holes. Set tolerances after scale and reference confidence are established. Keep screenshots of failures as well as successes.

## 18. Working behavior and reporting

Work in small reproducible stages. Inspect the current scene before modifying it. Prefer actual installed production tools and documented algorithms over arbitrary geometry generation. Do not install paid software, consume excessive storage, overwrite originals or download large asset libraries without checking constraints. Do not pretend a reference image, project file or tool was accessible if it was not. If access is missing, report the precise blocker and continue only with safe preparatory work.

At each checkpoint report: what changed, why, tools actually used, parameters, files saved, visual evidence, validation results, remaining discrepancies and next proposed step. Distinguish observed reference facts from inferred geography. Make decisions independently where reversible and low-risk; ask when a choice would materially change scale, topology, cost or reference interpretation. Do not ask for confirmation after every minor operation.

## 19. Immediate instruction to the executing agent

Start now by locating the existing Blender scene and the full reference directory. Verify the terrain generation and erosion tools. Back up the scene. Build the reference index and inspect the current baseline. Prioritize closing the rear mountain slit, preserving the lake as the river source, and reconstructing the central ravine's actual layout and elevations. Then improve the lake basin, downstream ravine transitions and outer/lower landforms. Apply controlled erosion and modular geological detail only after the macro and core geometry are validated. Keep all future layer guides editable. Do not populate the final scene yet. Deliver terrain-only evidence and stop at Gate E.



BACGKOUND REFERANCE:

You to go ahead and create me a massive, like massive, massive MD file prompt that is insanely detailed and follows exactly like what I want to do. So essentially, I want to go ahead and build a hyper realistic map for a Asian, like kind of like rice lands type area. And I have like almost a hundred reference images of exactly one to one what I want. This comes down to the one to one land form along with the one to one buildings along to the one to one everything, right? So I have all of these images. And kind of like how I want to do it is the way that the map is built. I want to build that similar to how real game dev people do it. So I have a baseline terrain that I've created. There's changes I need to make to this terrain just in general, right? Just to map it up with like the overall baseline shape of it, right? And then once we go to the center of the terrain, the ravine area with like the whole waterfall and everything, that's the core of where our map is going to take place. And that's where all of that area needs to have, needs to be, you could redo it. You can make whatever modifications you want. But it needs to one to one to one to one to one to one match kind of like the map terrain, everything of the images, right? I have, so there's a one minute video of this entire world. And essentially once you turn it into frames, it's about 73 images of frames. And then I have a bunch of beauty shots which were rendered across like almost like 30 or so other scenes, right? These all are reference frames. And that's, so probably one step to that would be, okay, first make the baseline changes I want to make to the terrain. There's a lot of changes I want to make to the terrain that make it like kind of iffy. Do one to one to one to one terrain mapping. There's, okay, a lot of the problems I saw with when I was originally generating like a baseline for this terrain was that the sizing of the terrain was accurate enough. And then a lot of the like locations and everything weren't one-to-one mapping up. Like let's say where all the rice fields are and how there's a path going through the rice field. That area wasn't defined. How it goes to these building locations, the building location, all of that wasn't defined enough. The elevation, it's kind of like these mountains behind the waterfall. And that mountain you go up that mountain for like a lot of portions of the buildings. A lot of that, a lot of that tiny detail is not there. None of that is there, right? All of that is a cohesive part of the map. And so you can link together the pictures for also another hierarchy on that, right? All of that needs to be defined super well detailed. So that's one thing you need to do, right? And then outside, once you go ahead and add that level of detail to the inner area, the outer area, obviously the whole map itself, I had those refinements, the problem that I had originally. I need to make those changes. But beyond that, I need to add high level like landforms and structures beyond that general area on the overall flat level of the map, right? To give it a lot of that detail beyond just it being a flat map. And one corner around like the ravine area on that tiny corner, there's these random out sticking rock almost like kind of like cylinders, right? I probably want to remove those. And I want you to make real interesting landforms that really look realistic and map that to a majority of this map. Once we create a hyper realistic representation of the map that you can even like, for example, if you overlay the screenshots, all of that terrain matches up perfectly down to that level of stuff. And you can even actually do that. I think that's good. Map as many of the, and then also psychologically look through the images and see which ones relate so you can get an understanding for, let's say this is the waterfall. Above that waterfall is this sort of like mountain cliff area and that it stretches this far and there's this and there's that. Come up, like understand all of that detail, right? When you create it. And then when we get down to once we create this map, if you can, I want to get like minuscule detail level down to this, down to like tiny rocks and all that. So if you could run erosions and if you can run all of those fancy different, like, so in like actual game dev people, they use actual software. Some of these software include stuff like World Machine, right? And it has a lot of like simulation, a buttload of it, right? I just gave example of erosion. There's like weathering this, that. That's a lot of like different things I need to go ahead and fix that you can run to add that teeny level of detail to it. You can go ahead and individually add in those amazing landforms I want, like with rock structures, this, that, a lot of those things that erosion landscape can't add. And the individual like cliffs and hills and like some cool stuff like that. But keep it very realistic. Or if it's like realistic as in like keep it like it looks like it's there. Even if it's like insanely cool like land floating structure, whatever that was in the reference video. Make sure it's like actually so it looks right. All of that detail needs to be added in. And then once you get eventually the terrain of the map, we need to go through and work out shaders. Almost like you know how games run like vegetation shaders? Like they could like shader in a whole forest and everything with like immense level of details, big plants, tiny plants, shrubs, grasses, all that insane detail, very packed stuff instead of just a couple trees here and there, a couple trees here and there. How GPT would generate vegetation in the map. I want you to go ahead and use insane. Okay, so if you look, part of our reference images, we will include the kind of trees and the kind of stuff that we have. And so I want you to kind of almost run vegetation shaders created upon our own. Or if that doesn't work out, find like a themed vegetation shader for free based upon what we have, right? That kind of accomplishes what we want. I linked one vegetation shader from ArtStation slash blah blah blah. I'm pretty sure it's not free, but that gives you the general idea for kind of the level of detail and the kind of stuff that I want. Creates almost realistic forests, right? Make sure all of that's one to one utilized. Stuff like this is created. So understand that I want shaders. I want this, okay, so we're not creating a game. This is not a Unity game or everything. This is going to be outputted as a map, right? But you know how these shaders generate these massive and insanely level detailed forests? I want to like carry that over to any game that I want. And I want to have that there, right? So that's kind of like one thing I want to do. And then once you generate the actual blah blah blah, there's also path generation using actual industrial tools, kind of like that game dev people use. Utilize those. And then eventually we'll add in the buildings. Try to find free buildings online, free models that use it. And in the end, if you need to create those models and add those in. But in the end, the cohesiveness of those insanely powerful vegetation shaders that almost make it look like a real forest in relation, like obviously rice land theme and everything from the screenshots need to be one to one similar to that, one to one like that. But add those things in and then the buildings and everything, paths, all of that. Everything should be all very well done. And then anything else left over can make it look like one to one to one this world. And then carry that over across the mountains and the rest of the landscape as well. And then think about how the vegetation shader would be on the mountains and how that would be different. And then how maybe there won't be vegetation or like stuff like that. Make sure everything's accounted for

ORIGNAL MAP CHANGES
1. Fix the unnatural mountain cuts. Why do the mountains look like they have been abruptly sliced off wherever a ravine or valley is carved through them? When creating a ravine that extends through the mountain range and down toward the bottom of the map, the surrounding mountain terrain must transition naturally into the ravine. The exposed slopes, rock faces, ridgelines, and elevation changes should look like real geological formations rather than artificial cuts through a terrain mesh.
2. Make the lake significantly more realistic. The lake should look like a naturally formed body of water, with realistic shorelines, irregular contours, surrounding terrain transitions, and believable geological features. Avoid unnatural, overly smooth, artificial, or abruptly cut boundaries.
3. Recreate the reference world's terrain with pixel-perfect detail. Closely match the landforms, mountain shapes, elevation transitions, ravines, and overall geological character visible in the reference images. The goal is to reproduce the actual terrain as accurately as possible, not to create a generic mountainous landscape.
4. Add interesting and realistic landforms across the lower map. I specifically want the distinctive terrain features and cool geological formations that exist around the rest of the world to extend into the areas below the mountain range as well. Do not leave the lower regions looking flat, empty, or unfinished. Introduce naturally connected valleys, ridges, erosion patterns, varied elevations, and other visually interesting landforms that fit the overall geography.

NO CUT ON THE TOP AREA WHERE THE TOP CUT IS RN THE WATER IS SORUCED FROM THE LAKE 