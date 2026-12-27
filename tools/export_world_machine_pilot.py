"""Export a 128 m ravine pilot from the current Blender terrain."""
import json
import struct
import zlib
from pathlib import Path

import bpy
import numpy as np

scene = bpy.data.scenes["Ravine reference views"]
bpy.context.window.scene = scene
terrain = next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys)
mesh = terrain.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
side = round(np.sqrt(len(mesh.vertices)))
coordinates = np.empty(side*side*3, dtype=np.float32)
mesh.vertices.foreach_get("co", coordinates)
x,y,z=coordinates.reshape(side,side,3).transpose(2,0,1)

size = 1025
west,south = -85,-34
extent = 128
sample_x = np.linspace(west,west+extent,size)
sample_y = np.linspace(south+extent,south,size)
ix=np.searchsorted(x[:,0],sample_x)-1
iy=np.searchsorted(y[0,:],sample_y)-1
fx=(sample_x-x[ix,0])/(x[ix+1,0]-x[ix,0])
fy=(sample_y-y[0,iy])/(y[0,iy+1]-y[0,iy])

def sample(values):
    left = values[np.ix_(ix,iy)]*(1-fx[:,None])+values[np.ix_(ix+1,iy)]*fx[:,None]
    right = values[np.ix_(ix,iy+1)]*(1-fx[:,None])+values[np.ix_(ix+1,iy+1)]*fx[:,None]
    return (left*(1-fy)+right*fy).T

def png(path,data):
    def chunk(name,payload):
        return struct.pack(">I",len(payload))+name+payload+struct.pack(">I",zlib.crc32(name+payload))
    rows=np.round(np.clip(data,0,1)*65535).astype(">u2")
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,16,0,0,0,0))
                     +chunk(b"IDAT",zlib.compress(b"".join(b"\0"+r.tobytes() for r in rows)))
                     +chunk(b"IEND",b""))

out=Path(bpy.data.filepath).parents[3]/"exports"/"World Machine Pilot"
out.mkdir(parents=True, exist_ok=True)
heights=sample(z)
floor=np.floor(heights.min())-1
ceiling=np.ceil(heights.max())+1
png(out/"Ravine-height.png",(heights-floor)/(ceiling-floor))
protected=np.zeros_like(heights)
for name in ("bench","paddies","corridor","channel"):
    data=np.empty(side*side, dtype=np.float32)
    mesh.attributes[name].data.foreach_get("value",data)
    sampled=sample(data.reshape(side,side))
    protected=np.maximum(protected,np.clip(sampled*2,0,1))
edge=np.minimum(np.arange(size),np.arange(size)[::-1])*.125
fade=np.clip(np.minimum.outer(edge,edge)/8,0,1)
fade=fade**2*(3-2*fade)
png(out/"Ravine-erosion-mask.png",(1-protected)*fade)
(out/"Placement.json").write_text(json.dumps({
 "dimensions_m":[extent,extent],"resolution":[size,size],
 "blender_xy_bounds_m":[west,south,west+extent,south+extent],
 "blender_z_bounds_m":[float(floor),float(ceiling)],
 "world_machine_elevation_span_m":[0,float(ceiling-floor)],
 "blender_z_offset_on_return_m":float(floor),
 "row_order":"north to south","height_unit":"one Blender unit per metre",
 "erosion_mask":"white permits erosion; black protects existing features and tile edges"
},indent=2)+"\n")
print(out,heights.min(),heights.max(),floor,ceiling)
