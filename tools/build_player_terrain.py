"""Create a map-wide camera-relative terrain detail mesh sourced from World Machine heightfields."""
import math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
root=Path(bpy.data.filepath).parents[3]
out=root/"assets/terrain/Player Terrain"
out.mkdir(exist_ok=True)
outer=scene.objects["Mountain chain and lake basins"]
inner=next(o for o in scene.objects if o.type=="MESH" and o.data.shape_keys)
def load_relief(name):
    image=bpy.data.images.load(str(root/"exports"/name),check_existing=True)
    image.colorspace_settings.name="Non-Color"
    image.pack()
    return image
ribs=load_relief("World Machine Ground Ribs 48m.png")
steps=load_relief("World Machine Ground Steps 48m.png")
material=bpy.data.materials["Scanned mountain ground • slope and shore masks"]
# Give the playable scene its own material assignments. Reference scene keeps the original valley.
old_collection=inner.users_collection[0]
editable=inner.copy()
editable.data=inner.data.copy()
playable_valley=bpy.data.collections.new("Valley • scanned ground")
scene.collection.children.link(playable_valley)
playable_valley.objects.link(editable)
scene.collection.children.unlink(old_collection)
inner=editable
for i in range(len(inner.data.materials)):
    inner.data.materials[i]=material
# Use the saved placement masks across the valley and preserve the actual beds and ledges.
for ob in [inner,outer]:
    data=ob.data
    blocked=np.zeros(len(data.vertices),'f')
    for name in ("paddies","bench","corridor","channel","shore_wetness"):
        mask=data.attributes.get(name)
        if mask:
            values=np.empty_like(blocked)
            mask.data.foreach_get("value",values)
            np.maximum(blocked, values, out=blocked)
    data.attributes.new("relief_allowed","FLOAT","POINT").data.foreach_set("value",1-np.clip(blocked*1.2,0,1))

collection=bpy.data.collections.new("Player-scale terrain")
scene.collection.children.link(collection)
camera_data=bpy.data.cameras.new("Player camera")
camera_data.lens=23
camera_data.clip_end=16000
camera_data.clip_start=.045
camera=bpy.data.objects.new("Player camera",camera_data)
collection.objects.link(camera)
patch=bpy.data.objects.new("Terrain detail around player camera",bpy.data.meshes.new("Detail host"))
collection.objects.link(patch)
tree=bpy.data.node_groups.new("World Machine terrain • moving detail mesh","GeometryNodeTree")
for direction in ("INPUT","OUTPUT"):
    tree.interface.new_socket(name="Geometry",in_out=direction,socket_type="NodeSocketGeometry")
patch.modifiers.new("Player-scale World Machine relief","NODES").node_group=tree
group_output=tree.nodes.new("NodeGroupOutput")

def node(kind,label,settings=None):
    n=tree.nodes.new(kind)
    n.label=label
    for k,v in (settings or {}).items():
        if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n
def vector(op,a,b,label):
    n=node("ShaderNodeVectorMath",label)
    n.operation=op
    for i,v in enumerate([a] if op=="LENGTH" else [a,b]):
        k="Scale" if i==1 and op=="SCALE" else i
        if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n.outputs["Value" if op in {"LENGTH","DISTANCE","DOT_PRODUCT"} else "Vector"]
def mathnode(op,a,b,label):
    n=node("ShaderNodeMath",label)
    n.operation=op
    for i,v in enumerate([a] if op=="LENGTH" else [a,b]):
        if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n.outputs[0]
def mapping(a,amin,amax,bmin,bmax,label):
    n=node("ShaderNodeMapRange",label,{"Value":a,"From Min":amin,"From Max":amax,"To Min":bmin,"To Max":bmax})
    n.interpolation_type="SMOOTHERSTEP"
    return n.outputs["Result"]
def info(ob,label):
    return node("GeometryNodeObjectInfo",label,{"Object":ob})
def store(geometry,name,kind,value):
    n=node("GeometryNodeStoreNamedAttribute",name)
    n.data_type=kind
    for k,v in {"Geometry":geometry,"Name":name,"Value":value}.items():
        if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n.outputs["Geometry"]

position=node("GeometryNodeInputPosition","Grid coordinates").outputs[0]
camera_xy=vector("MULTIPLY",info(camera,"Player camera").outputs["Location"],(1,1,0),"Camera horizontal position")
world=vector("ADD",position,camera_xy,"World XY around the player")
distance=vector("LENGTH",position,0.0,"Distance from player")
grid=node("GeometryNodeMeshGrid","48 metres at 12.5 centimetres",{"Size X":48,"Size Y":48,"Vertices X":385,"Vertices Y":385})
ground=node("GeometryNodeJoinGeometry","Both terrain meshes")
for ob in (inner,outer):tree.links.new(info(ob,ob.name).outputs["Geometry"],ground.inputs[0])
attr=node("GeometryNodeInputNamedAttribute","Terrain protection mask")
attr.data_type="FLOAT"
attr.inputs["Name"].default_value="relief_allowed"
origin=vector("ADD",world,(0,0,2400),"Ray origins above the entire region")
project=node("GeometryNodeRaycast","Conform to existing land",{"Target Geometry":ground.outputs[0],
            "Source Position":origin,"Ray Direction":(0,0,-1),"Ray Length":4800})
project.data_type="FLOAT"
tree.links.new(attr.outputs["Attribute"],project.inputs["Attribute"])

def sample(image,frequency,offset,label):
    coord=vector("ADD",vector("SCALE",world,frequency,label),offset,"Phase offset")
    xy=node("ShaderNodeSeparateXYZ","Mirror coordinates without tile seams",{0:coord})
    u=mathnode("PINGPONG",xy.outputs["X"],1.,"Mirrored X")
    v=mathnode("PINGPONG",xy.outputs["Y"],1.,"Mirrored Y")
    uv=node("ShaderNodeCombineXYZ","Mirrored texture coordinates",{"X":u,"Y":v}).outputs[0]
    n=node("GeometryNodeImageTexture",label,{"Image":image,"Vector":uv})
    n.extension="EXTEND"
    return n.outputs["Color"]
macro=sample(ribs,1/48,(.45,.11,0),"World Machine • 48 m ground ribs")
micro=sample(steps,1/48,(.27,.43,0),"World Machine • 48 m ground steps")
sculpt=mathnode("ADD",mapping(macro,.345,.43,.025,.62,"Broad ribs"),
                    mapping(micro,.354,.449,.0,.43,"Fine steps and gullies"),"Combined ground height")
slope=vector("DOT_PRODUCT",project.outputs["Hit Normal"],(0,0,1),"Slope")
slope_factor=mapping(slope,.25,.65,.05,1,"Inside steep faces, reduce added relief")
alpha=mapping(distance,17,23,1,0,"Smooth 6 m transition into base terrain")
keep=mathnode("MULTIPLY",alpha,project.outputs["Attribute"],"Protect flats, paths and channel")
raise_z=mathnode("SUBTRACT",mathnode("MULTIPLY",sculpt,mathnode("MULTIPLY",keep,slope_factor,"Safe displacement"),"Allow slope relief"),.045,"Tuck edge into base mesh")
delta=vector("SCALE",(0,0,1),raise_z,"Raise ground in metres")
surface=node("GeometryNodeSetPosition","Apply actual mesh relief",{"Geometry":grid.outputs["Mesh"],"Position":vector("ADD",project.outputs["Hit Position"],delta,"Conformed ground")})
outside=mathnode("GREATER_THAN",distance,23.6,"Remove distant vertices")
not_hit=mathnode("SUBTRACT",1.,project.outputs["Is Hit"],"Outside map")
# Capture visibility before Set Position so fields evaluate on the flat source grid.
palette=node("GeometryNodeInputNamedAttribute","Surface color from base terrain")
palette.data_type="FLOAT_COLOR"
palette.inputs["Name"].default_value="Study"
color_ray=node("GeometryNodeRaycast","Read local terrain color",{"Target Geometry":ground.outputs[0],
            "Source Position":origin,"Ray Direction":(0,0,-1),"Ray Length":4800})
color_ray.data_type="FLOAT_COLOR"
tree.links.new(palette.outputs["Attribute"],color_ray.inputs["Attribute"])
wet_attr=node("GeometryNodeInputNamedAttribute","Shore moisture from base terrain")
wet_attr.data_type="FLOAT"
wet_attr.inputs["Name"].default_value="shore_wetness"
wet_ray=node("GeometryNodeRaycast","Read local moisture",{"Target Geometry":ground.outputs[0],
            "Source Position":origin,"Ray Direction":(0,0,-1),"Ray Length":4800})
wet_ray.data_type="FLOAT"
tree.links.new(wet_attr.outputs["Attribute"],wet_ray.inputs["Attribute"])
flat=store(grid.outputs["Mesh"],"remove_vertex","BOOLEAN",mathnode("MAXIMUM",outside,not_hit,"Failed ray or outside patch"))
capture=store(flat,"local_relief_allowed","FLOAT",keep)
capture=store(capture,"local_color","FLOAT_COLOR",color_ray.outputs["Attribute"])
capture=store(capture,"local_wetness","FLOAT",wet_ray.outputs["Attribute"])
tree.links.new(capture,surface.inputs["Geometry"])
def named(label,kind):
    n=node("GeometryNodeInputNamedAttribute",label)
    n.data_type=kind
    n.inputs["Name"].default_value=label
    return n.outputs["Attribute"]
surface=node("GeometryNodeDeleteGeometry","Trim local ground",{"Geometry":surface.outputs[0],"Selection":named("remove_vertex","BOOLEAN")})
surface.domain="POINT"
detail=store(surface.outputs[0],"Study","FLOAT_COLOR",named("local_color","FLOAT_COLOR"))
detail=store(detail,"shore_wetness","FLOAT",named("local_wetness","FLOAT"))
detail=node("GeometryNodeSetMaterial","Use the packed scanned ground material",{"Geometry":detail,"Material":material}).outputs[0]
detail=node("GeometryNodeSetShadeSmooth","Smooth terrain normals",{"Geometry":detail}).outputs[0]

# Keep stone geometry instanced and taper its density near the edge and protected zones.
join=node("GeometryNodeJoinGeometry","Ground and instanced rock")
tree.links.new(detail,join.inputs[0])
for old_name,name,density,min_size,max_size in [
 ("Shore gravel and boulders","Gravel and loose stones",2.5,.018,.12),
 ("Fractured shoreline outcrops","Rock ledges",.0045,.14,.30)]:
    group=bpy.data.node_groups[old_name]
    scan=next(n for n in group.nodes if n.type=="OBJECT_INFO").inputs["Object"].default_value
    points=node("GeometryNodeDistributePointsOnFaces",name,{"Mesh":detail,"Density":mathnode("MULTIPLY",named("local_relief_allowed","FLOAT"),density,"Rock density"),"Seed":19 if density>1 else 262})
    src=info(scan,name+" scan")
    src.inputs["As Instance"].default_value=False
    lowered=node("GeometryNodeTransform","Seat the scan in the ground",{
        "Geometry":src.outputs["Geometry"],"Translation":(0,0,-.8 if density<1 else -.11)})
    size=node("FunctionNodeRandomValue","Stone size")
    size.data_type="FLOAT"
    # Blender exposes duplicate Min/Max sockets for the random node, so use enabled sockets.
    for key,value in (("Min",min_size),("Max",max_size)):
        next(s for s in size.inputs if s.name==key and s.enabled).default_value=value
    size_out=next(s for s in size.outputs if s.name=="Value" and s.enabled)
    rotate=node("FunctionNodeRandomValue","Random stone orientation")
    rotate.data_type="FLOAT_VECTOR"
    for key,value in (("Min",(-.15,-.15,-math.pi)),("Max",(.15,.15,math.pi))):
        next(s for s in rotate.inputs if s.name==key and s.enabled).default_value=value
    instances=node("GeometryNodeInstanceOnPoints",name,{"Points":points.outputs["Points"],"Instance":lowered.outputs["Geometry"],
                   "Rotation":next(s for s in rotate.outputs if s.name=="Value" and s.enabled),"Scale":size_out})
    tree.links.new(instances.outputs["Instances"],join.inputs[0])
tree.links.new(join.outputs[0],group_output.inputs[0])
for i,n in enumerate(tree.nodes):
    n.location=((i//7)*245,-(i%7)*205)
group_output.location=(2700,0)

# Pick actual standing points on the existing terrain, with viewpoints across the region.
dg=bpy.context.evaluated_depsgraph_get()
bvh=[BVHTree.FromObject(ob,dg) for ob in (inner,outer)]
def hit(x,y):
    tree=bvh[int(max(abs(x),abs(y))>576)]
    return tree.ray_cast((x,y,2400),(0,0,-1))
stations=[
 ("Ravine trail",(-32,-4),(1,26),None),
 ("Southern ridge",(-335,-322),(-306,-410),None),
 ("Western lake",(-797,-810),(-1040,-1035),62),
 ("East tarns",(1430,-765),(1243,-798),148),
 ("North lake",(126,1000),(124,1330),91),
 ("Outer mountain pass",(1606,256),(1721,431),None),
]
for index,(name,start,target,water) in enumerate(stations):
    potential=[]
    for dx in range(-84,85,7):
        for dy in range(-84,85,7):
            x,y=start[0]+dx,start[1]+dy
            p,n,_,_=hit(x,y)
            if p is None or n.z<.68 or (water is not None and p.z<water+1.2):continue
            d=Vector((target[0]-x,target[1]-y,0)).normalized()
            elevation=[]
            for forward in (2.5,6,12):
                q,*_=hit(x+forward*d.x,y+forward*d.y)
                elevation.append(q.z-p.z if q else 10)
            rise=max(elevation)
            score=math.hypot(dx,dy)+max(0,rise-1)*40+(abs(p.z-water-4)*2 if water else 0)
            potential.append((score,p,d))
    assert potential,name
    _,p,d=min(potential,key=lambda a:a[0])
    camera.location=p+Vector((0,0,1.86))
    direction=d+Vector((0,0,-.13))
    camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    frame=1+index*40
    camera.keyframe_insert(data_path="location",frame=frame)
    camera.keyframe_insert(data_path="rotation_euler",frame=frame)
    scene.timeline_markers.new(name,frame=frame)
    print(name,frame,tuple(round(v,2) for v in camera.location),flush=True)
for layer in camera.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for f in bag.fcurves:
                for point in f.keyframe_points:point.interpolation="CONSTANT"
scene.frame_end=201
scene.camera=camera
scene.frame_set(1)
scene.render.resolution_x=1440
scene.render.resolution_y=810
scene.render.resolution_percentage=100
scene.cycles.samples=12
scene.cycles.use_denoising=True
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Rice Land - Player Terrain.blend"),compress=True)
for index,(name,*_) in enumerate(stations):
    scene.frame_set(1+index*40)
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
