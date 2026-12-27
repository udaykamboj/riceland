# Rice Land ground detail

Open Rice Land - Player Terrain.blend in Blender. Use the timeline markers to jump between six standing-height viewpoints. The project opens at the ravine. Move the Player camera to inspect another location. Changing the timeline selects the saved camera position for that marker.

| Frame | Ground view |
| ---: | --- |
| 1 | Ravine trail |
| 41 | Southern ridge |
| 81 | Western lake |
| 121 | East tarns |
| 161 | North lake |
| 201 | Outer mountain pass |

The Geometry Nodes modifier projects a 48 m grid onto either of the existing terrain meshes. The central grid uses 12.5 cm geometry spacing. Two packed 16-bit World Machine builds supply the height variations. The 48 m source builds were generated at 1,025 × 1,025 with feature scales of 12 m and 3.2 m. Mirrored sampling keeps the source height continuous across repeats. Small scans supplement the heightfield, and the packed scan material supplies finer texture detail.

Detail tapers from 17 m to 23 m from the camera. Existing channel, shore, path, bench and paddy masks reduce displacement and debris coverage. The underlying terrain serves as the collision and editing surface. The modifier adds a local render surface and instanced detail. The camera-dependent layer is available throughout the map, and uses two reusable local builds. It is intended for Blender preview. A full runtime tileset and static collision for the small rocks would require a separate bake.

The Ravine reference views scene still contains the original two cameras and their references. The main scene adds ground materials and rock detail. Water surfaces remain part of the landscape. Scanned textures and model sources are from Poly Haven.
