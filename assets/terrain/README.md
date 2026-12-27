# Rice Land • terrain study

Open Rice Land.blend in Blender 5.3. The working scale is an inferred 144 m square at 18.75 cm spacing. North is +Y. The main crossing is at the origin. The north pond, distant arch and terrain outside the opening vista are interpretive placements. Frames 005 and 028 guided the main valley.

Select Rice valley in collection 01. In Mesh Data > Shape Keys, lower 03, then 02, then 01 to roll back to the pre-erosion ground. Restore in ascending order. The keys store successive differences. The three cliff collections are separate and do not track the keys. Their modular pieces intersect and are intended for further art direction.

The Study vertex colors mark field surfaces in ochre, reserved benches in tan, exposed slopes in grey and dry channels in blue-grey. These colors and float point attributes describe the saved state and stay fixed when keys change. Use slope (angle divided by 90 degrees), elevation (normalized), paddies, bench and channel for placement. Flow, scour and sediment use lowercase names and are normalized A.N.T. results before grading. They describe the original basin only.

Basin, Valley and Atlas cameras show the crossing, approach and entire tile. Use the camera object's context menu to set the active camera. The saved file needs no external textures. Save edits under another name before rebuilding because the generator replaces the study and renders.

From the project root with A.N.T. Landscape enabled in Blender 5.3, run

    /Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 -P tools/rice_terrain.py

The script includes the noise settings, 26 hydraulic and avalanche iterations, terrace outlines and seeded rock placement. This is an authoring mesh. Collision, retopology, water simulation and runtime export are outside this pass.
