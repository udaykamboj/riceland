"""Export the complete playable heightfield into one World Machine extent."""
import bpy, numpy as np, json, struct, zlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
scene=bpy.context.scene
out=Path(bpy.data.filepath).parents[3]/"exports"/"World Machine Full Terrain"
out.mkdir(parents=True,exist_ok=True)
dg=bpy.context.evaluated_depsgraph_get()
inner=next(o for o in scene.objects if o.type=="MESH" and o.data.shape_keys)
outer=scene.objects["Mountain chain and lake basins"]
trees=[BVHTree.FromObject(ob,dg,epsilon=1e-5) for ob in (inner,outer)]
down=Vector((0,0,-1))
def build(size,x0,x1,y0,y1):
    result=np.empty((size,size),dtype='f')
    for j,y in enumerate(np.linspace(y1,y0,size)):
        for i,x in enumerate(np.linspace(x0,x1,size)):
            preferred=int(max(abs(x),abs(y))>575.999)
            p=Vector((x,y,3000))
            loc=trees[preferred].ray_cast(p,down)[0]
            if loc is None:loc=trees[1-preferred].ray_cast(p,down)[0]
            result[j,i]=loc.z if loc else np.nan
    assert np.isfinite(result).all(), np.count_nonzero(~np.isfinite(result))
    return result
def png(name,data,lo,hi):
    rows=np.round(65535*np.clip((data-lo)/(hi-lo),0,1)).astype(">u2")
    def chunk(tag,payload):
        return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload))
    h,w=rows.shape
    (out/(name+".png")).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,16,0,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(b"\0"+r.tobytes() for r in rows)))+chunk(b"IEND",b""))
tiles=[("Rice Land Full Terrain",1025,-2400,2400,-2400,2400),("Glacial Shore 128m",1025,-758,-630,-1060,-932)]
meta={}
for name,size,x0,x1,y0,y1 in tiles:
    result=build(size,x0,x1,y0,y1)
    lo,hi=float(np.floor(result.min())-1),float(np.ceil(result.max())+1)
    png(name,result,lo,hi)
    meta[name]={"meters_per_sample":(x1-x0)/(size-1),"blender_xyz_min":[x0,y0,lo],"blender_xyz_max":[x1,y1,hi],"world_machine_elevation_span":[0,hi-lo],"row_zero":"north"}
    print(name,meta[name],flush=True)
(out/"Placement.json").write_text(json.dumps(meta,indent=2)+"\n")
