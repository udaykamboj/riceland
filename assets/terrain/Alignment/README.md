# Rice Land · Terrain alignment

The crossing is the origin. +Y is upstream. One Blender unit is one metre. The 1,152 m square terrain uses a denser grid around the main fields. The silhouettes, building sizes and heights are estimates from the images. The landscape beyond the camera views is inferred.

## Compare with the source

Open Compare.html locally to drag the split or overlay frames 005 and 028. In Blender use the Valley (005) or Basin (028) camera. Both have a packed reference under Camera Data > Background Images. Both camera references are enabled at 50% opacity. Toggle Background Images in Camera Data to hide them. The PNG renders contain only the terrain. Render at 16:9. The cameras share one terrain. The field outlines were traced from 028 and projected onto levels of estimated height. The other view checks the crossing, rear shelf and rim. The cliff line, banks and foreground are approximate. No geometry was generated from the image colors.

## How close are the selected contours?

The table reports mean absolute offsets in a 930 × 523.125 reference coordinate system. Multiply by 3840 / 930 to estimate distances on the UHD renders. The same two fixed cameras were used before and after.

| Feature | Samples | Previous | Revised | Largest revised offset |
|---|---:|---:|---:|---:|
| 005 · central and right skyline | 14 | 21.15 px | 1.12 px | 3.79 px |
| 028 · two banks | 28 | 27.41 px | 0.30 px | 0.96 px |
| 028 · field edges | 118 | 4.64 px | 1.09 px | 7.01 px |

These are alignment checks against manually chosen control points used in fitting. They do not measure the whole picture or estimate accuracy from another camera. For the skyline the test casts scene rays and compares vertical positions. For the banks it compares the projected channel mask at 14 rows, using a ±2.5 px band. For the fields it compares each in-frame traced point with the nearest projected paddy mask edge. Some of these edges are hidden by rocks. The largest terrace offset is on the lower right near the east approach, where keeping a walkable strip limits the plot width.

The far-left overhang is inferred from the partial view in 005. Hide collection 05 to inspect the underlying plateau without that interpretation. In this revision the northwest reserve was lowered and the northeast approach was lengthened to fit the valley profile. No structures, plants, paths, sky artwork or water surfaces are modelled.

## Terrain

Select Rice valley in collection 01. Lower the shape keys from 04 to 01 to peel back the channel, corridor grades, plots and erosion. Restore in ascending order. Rock meshes stay independent. Point attributes corridor, bench, paddies, slope, elevation and channel are snapshots. The blue-grey channel is dry. Ochre indicates growing areas and tan indicates reserved sites. The plateau cuts are continuous ground. Surface detail uses temporary Blender shading.

## Level sites

Centres in metres. An 18 × 12 m axis-aligned footprint was sampled at 0.75 m intervals on each site. These are terrain allowances, with no placed structures.

| Site | X | Y | Z |
|---|---:|---:|---:|
| West village | -81 | 63 | 26.77 |
| Lower west | -105 | 0 | 6.38 |
| West shoulder | -174 | 63 | 61.20 |
| Southwest | -225 | -60 | 56.10 |
| Upper east | 153 | 66 | 102.00 |
| Southeast | 189 | -72 | 73.95 |
| Northeast | 66 | 141 | 86.70 |
| Northwest | -69 | 144 | 61.71 |
| Lower east | 93 | 3 | 22.95 |
| Far west | -309 | 201 | 76.50 |
| Far east | 282 | 174 | 99.45 |

## Access

The two banks end separately at the future bridge approaches. The far west and far east sites are expansion reserves. Each row is a graded strip of terrain. Coordinates and control points are in tools/alignment.py. Tests sample the centre and offsets of 1.8 m left and right at approximately 0.6 m spacing. These surface checks leave the game navigation bake for later.

| Section | Horizontal length in m |
|---|---:|
| West landing to lower west | 115.1 |
| Lower west to village | 126.7 |
| Village to west shoulder | 222.0 |
| West shoulder to southwest | 142.9 |
| East landing to lower east | 106.4 |
| Lower east to southeast | 320.5 |
| Southeast to upper east | 155.8 |
| Upper east to northeast | 266.4 |
| West shoulder to northwest | 326.6 |

## Rebuilding

From the project root, Blender 5.3 with A.N.T. Landscape enabled can run tools/alignment.py in background mode. Regeneration replaces the Valley file and renders. Save manual work under another name first. The saved file itself opens without A.N.T. Landscape or external textures.
