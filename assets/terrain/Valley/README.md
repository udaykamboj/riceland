# Rice Land · Valley

The crossing is the origin. +Y is upstream. One Blender unit is one metre. The 1,152 m square terrain uses a denser grid around the main fields. The silhouettes, building sizes and heights are estimates from the images. The landscape beyond the camera views is inferred.

## Compare with the source

Open Compare.html locally to drag the split or overlay frames 005 and 028. In Blender use the Valley (005) or Basin (028) camera. Both have a packed reference under Camera Data > Background Images. Enable that checkbox in solid camera view with overlays on. Render at 16:9. The cameras share one terrain. The field outlines were traced from 028 and projected onto levels of estimated height. The other view checks the crossing, rear shelf and rim. The cliff line, banks and foreground are approximate. No geometry was generated from the image colors.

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
| Northwest | -69 | 144 | 68.85 |
| Lower east | 93 | 3 | 22.95 |
| Far west | -309 | 201 | 76.50 |
| Far east | 282 | 174 | 99.45 |

## Access

The two banks end separately at the future bridge approaches. The far west and far east sites are expansion reserves. Each row is a graded strip of terrain. Coordinates and control points are in tools/valley.py. Tests sample the centre and offsets of 1.8 m left and right at approximately 0.6 m spacing. These are surface checks, not a game navigation bake.

| Section | Horizontal length in m |
|---|---:|
| West landing to lower west | 108.0 |
| Lower west to village | 126.7 |
| Village to west shoulder | 222.0 |
| West shoulder to southwest | 142.9 |
| East landing to lower east | 104.2 |
| Lower east to southeast | 320.5 |
| Southeast to upper east | 155.8 |
| Upper east to northeast | 126.8 |
| West shoulder to northwest | 326.6 |

## Rebuilding

From the project root, Blender 5.3 with A.N.T. Landscape enabled can run tools/valley.py in background mode. Regeneration replaces the Valley file and renders. Save manual work under another name first. The saved file itself opens without A.N.T. Landscape or external textures.

## Verification

The saved scene was reopened and ray-tested in Blender 5.3 using tools/check_valley.py. Across the nine strips, the steepest sampled grade is 26.7% (about 15 degrees), so some sections may suit steps. No independent rocks intercepted the sampled strips. The site centres and corridor endpoints are ground coordinates, and the islands and ridge outlines are estimates.

The camera calibration uses the future bridge centre as a fixed anchor. At a comparison width of 930 pixels the crossing projects to (552, 379) in frame 005 and (660, 411) in frame 028. The west building site projects to (326, 259) and (275, 102). Frame 028 still shows a displacement around the lower cascade and the dry channel is wider in places. The comparison is for visual judgement rather than evidence of a pixel-perfect reconstruction.

The standalone comparison was built with tools/compare_valley.py using the original two JPEG frames and the rendered previews.
