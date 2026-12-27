# Rice Land • Highlands

This second terrain pass occupies 1,152 × 1,152 m. The main crossing is at the origin, with +Y upstream. The inner grid interval is 37.5 cm and increases gradually to 2.37 m near the far boundary. The surrounding valleys and their scales are inferred from the supplied images. The original 144 m study is preserved one directory up.

Open Rice Land - Highlands.blend in Blender 5.3. Use the Basin camera for plot layout, Valley for the view upstream, Escarpment for rock faces, and Atlas for the outer ranges. Press Home with the pointer over the 3D viewport to frame the scene. Select Rice valley and use Mesh Data > Shape Keys. To review earlier states, reduce 03, 02 and 01 in that order. Restore in ascending order. Cliff meshes remain independent of the ground keys.

The blue-grey channel is dry ground. Ochre marks future fields. The raised lips and risers are geometry. Tan areas mark level benches. All colors and the study bump are temporary. Point attributes paddies, bench, channel, elevation and slope describe the saved terrain. Sediment, flow and scour use lowercase names and represent normalized erosion results before grading. The masks are snapshots and do not update with shape key edits.

The scene is for authoring. Intersecting rock masses are separate meshes for editing. There is no water surface, vegetation, architecture or game collision in this file. The A.N.T. Landscape extension is needed only to regenerate the source. The saved project opens without external textures.

From the Game directory, the following command replaces this Highlands file and its previews. Save manual edits separately first.

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 --python-exit-code 1 -P tools/highlands.py
