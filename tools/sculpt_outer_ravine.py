"""Sculpt the southern outer terrain with the Uplands blend open in Blender."""
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

scene = bpy.context.scene
ground = next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys)
output = Path(bpy.data.filepath).parent.parent / "Outer Ravine"
output.mkdir(exist_ok=True)
evaluated = ground.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
coordinates = np.empty(len(evaluated.vertices) * 3, dtype=np.float32)
evaluated.vertices.foreach_get("co", coordinates)
points = coordinates.reshape(-1, 3)
x, y, existing = points.T

def ease(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)

def read_mask(name):
    values = np.empty(len(x), dtype=np.float32)
    ground.data.attributes[name].data.foreach_get("value", values)
    return values

# The opening on the east gives the bowl a low entrance and an outlet.
center_x, center_y = -307, -380
xx, yy = x - center_x, y - center_y
theta = np.arctan2(yy / 110, xx / 106)
radius = np.hypot(xx / 106, yy / 110)
radius += .033 * np.sin(theta * 9) + .019 * np.cos(theta * 17)
open_side = ease(.79, 1.72, np.abs(theta))
# Curved ledges climb from the dry basin to a broad rim and weathered backslope.
inner_wall = (18 * ease(.55,.64,radius) + 22 * ease(.73,.80,radius)
              + 16 * ease(.90,.95,radius))
ring = inner_wall * ease(1.15,1.58,radius) * open_side
ring *= 1 + .11*np.sin(4*theta) + .08*np.cos(7*theta)
joint = np.sin(21*theta + 7*radius) + .46*np.cos(36*theta - 5*radius)
ring += 2.8 * joint * ease(.54,.8,radius) * ease(1.14,1.34,radius) * open_side
floor_level = 41 + .012 * xx + .006 * yy
wash = .95 * np.exp(-((yy - 9*np.sin(xx/39))/5.8)**2)
for side in (-1,1):
    branch = yy - side*(13 + .36*np.maximum(-xx, 0)) - 3*np.sin(xx/13)
    wash += .84*np.exp(-(branch/4)**2)*np.exp(-((xx+28)/48)**2)
bowl = floor_level + ring - wash
for cx,cy,h,w,l in [(-350,-399,9,12,14),(-336,-408,5,9,12),(-355,-380,4,10,10),
                      (-291,-351,7,10,17),(-304,-353,4,12,12)]:
    bowl += h*np.exp(-(((x-cx)/w)**4+((y-cy)/l)**4))
bowl_weight = ease(1.5,1.18,radius)
bowl_weight *= 1 - .8 * ease(.67,.95,np.cos(theta)) * ease(.6,1.46,radius)
target = existing + (bowl - existing) * bowl_weight

# Across the ravine, diagonal hogbacks separate three dry gullies.
east_weight = (ease(106,167,x)*ease(542,448,x)
               * ease(-516,-465,y)*ease(-197,-260,y))
ridges = np.zeros_like(x)
for cx, cy, skew, height, width, reach in [
    (231,-385,.44,34,18,103), (303,-352,.59,46,20,100),
    (386,-316,.68,38,23,95), (459,-291,.73,20,22,74)
]:
    run = y - cy
    offset = x - cx - skew*run - 8*np.sin(run/34)
    ridge = height * np.exp(-((run/reach)**4 + (offset/width)**2))
    # Shingle-shaped ribs soften the regular outlines of the ridges.
    ridge *= 1 + .13*np.cos(run/13 + cx) + .08*np.sin(.25*offset+.11*run)
    flutes = .83 + .17 * np.sin(.38*offset + .28*run + .5*np.sin(run/13))
    ridge *= 1 - .18 * flutes * ease(15,35,abs(offset))
    ridges += ridge
target += east_weight * ridges

# Break up the downstream rock scarp without obstructing the central channel.
channel = read_mask("channel")
south = ease(-157,-223,y)*ease(-556,-490,y)
protection = south.copy()
for name in ("channel","bench","corridor","paddies"):
    protection *= 1 - ease(.015,.16,read_mask(name))
for name in ("Valley","Basin"):
    transform = bpy.data.objects[name].matrix_world.inverted()
    depth = -(points @ np.array(transform[2])[:3]) - transform[2][3]
    proposed_depth = depth - (target-existing)*transform[2][2]
    protection *= ease(-13,-32,np.maximum(depth,proposed_depth))
delta = (target-existing)*protection
new_z = existing + delta
assert np.isfinite(new_z).all()

last = ground.data.shape_keys.key_blocks[-1]
key = ground.shape_key_add(name="06 • Rock bowl and eastern hogbacks", from_mix=False)
key.relative_key = last
key_positions = np.empty_like(coordinates)
last.data.foreach_get("co", key_positions)
key_positions.reshape(-1, 3)[:,2] += delta
key.data.foreach_set("co", key_positions)
key.value = 1
print(f"Edited {np.count_nonzero(abs(delta)>.05):,} vertices; relief change {delta.min():.1f} to {delta.max():.1f} m", flush=True)

# Color the exposed slopes and the dry floor using the terrain's existing shader.
size = int(round(np.sqrt(len(x))))
grid = (size,size)
gradient = np.gradient(new_z.reshape(grid),x.reshape(grid)[:,0],y.reshape(grid)[0,:])
slope = np.hypot(*gradient).ravel()
erosion_color = .015*np.sin(.071*x+.12*y)*np.cos(.134*y-.075*x)
old_colors = np.empty(len(x)*4,dtype=np.float32)
attribute = ground.data.color_attributes["Study"]
attribute.data.foreach_get("color",old_colors)
colors = old_colors.reshape(-1,4)
color_weight = protection * np.maximum(bowl_weight, east_weight)
rock_weight = ease(.47,1.35,slope)
floor_weight = ease(.57,.32,radius)
soil_color = np.array([.235,.315,.155]) + floor_weight[:,None]*np.array([.19,.082,.033])
stone_color = np.array([.44,.36,.27]) + (.035*np.sin(new_z*.63))[:,None]
new_colors = soil_color*(1-rock_weight[:,None])+stone_color*rock_weight[:,None]+erosion_color[:,None]
colors[:,:3] = colors[:,:3]*(1-color_weight[:,None])+new_colors*color_weight[:,None]
attribute.data.foreach_set("color",old_colors)
# Shade newly exposed rock with the scene's limestone material.
face_count = len(ground.data.polygons)
indices = np.empty(face_count, dtype=np.int32)
corners = np.empty(face_count * 4, dtype=np.int32)
ground.data.polygons.foreach_get("material_index", indices)
ground.data.polygons.foreach_get("vertices", corners)
corners = corners.reshape(-1,4)
inside = np.min(color_weight[corners],axis=1) > .47
indices[inside] = (np.mean(slope[corners[inside]],axis=1) > .86).astype(np.int32)
ground.data.polygons.foreach_set("material_index",indices)

collection = bpy.data.collections.new("Outer ravine cameras")
scene.collection.children.link(collection)
def camera(name, position, focus, lens):
    data = bpy.data.cameras.new(name)
    data.clip_end = 4000
    data.lens = lens
    obj = bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(focus) - obj.location).to_track_quat("-Z","Y").to_euler()
    return obj

views = [
    camera("Outer ravine", (-2,-853,518), (0,-362,45), 28),
    camera("Rock bowl", (-85,-447,232), (-319,-375,61), 26),
    camera("East ridges", (99,-540,225), (315,-345,67), 28),
]
scene.camera = views[0]
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.region_3d.view_camera_zoom = 8
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output/"Rice Land - Outer Ravine.blend"), compress=True)
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
for view in views:
    scene.camera = view
    scene.render.filepath = str(output/(view.name+".png"))
    bpy.ops.render.render(write_still=True)
scene.render.resolution_x = 576
scene.render.resolution_y = 324
for name in ("Valley","Basin"):
    scene.camera = bpy.data.objects[name]
    scene.render.filepath = f"/tmp/rl-outer-{name}.png"
    bpy.ops.render.render(write_still=True)
