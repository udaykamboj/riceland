"""Create a map-wide camera-relative terrain detail mesh sourced from World Machine heightfields."""
import math
from pathlib import Path
import numpy as np
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
root=Path(bpy.data.filepath).parents[3]
out=root/"assets/terrain/Rock Shelves"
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
            np.maximum(blocked, values * (.68 if name=="shore_wetness" else 1), out=blocked)
    data.attributes.new("relief_allowed","FLOAT","POINT").data.foreach_set("value",1-np.clip(blocked*1.2,0,1))

collection=bpy.data.collections.new("Player-scale terrain")
scene.collection.children.link(collection)
camera_data=bpy.data.cameras.new("Player camera")
camera_data.lens=23
camera_data.clip_end=16000
camera_data.clip_start=.045
camera=bpy.data.objects.new("Player camera",camera_data)
collection.objects.link(camera)
# Hide the coarse render surface under the conforming patch so ruts can cut below it.
# Keep all original geometry available for projection and collision.
base_material=material.copy()
base_material.name="Base ground beneath player relief"
nodes=base_material.node_tree.nodes
links=base_material.node_tree.links
output=next(n for n in nodes if n.type=="OUTPUT_MATERIAL")
shade=output.inputs["Surface"].links[0].from_socket
center=nodes.new("ShaderNodeCombineXYZ")
for index,socket in enumerate(center.inputs[:2]):
    driver=socket.driver_add("default_value").driver
    v=driver.variables.new()
    v.name="coordinate"
    v.type="TRANSFORMS"
    v.targets[0].id=camera
    v.targets[0].transform_type=("LOC_X","LOC_Y")[index]
    v.targets[0].transform_space="WORLD_SPACE"
    driver.expression="coordinate"
position_node=nodes.new("ShaderNodeNewGeometry")
flatten=nodes.new("ShaderNodeVectorMath")
flatten.operation="MULTIPLY"
flatten.inputs[1].default_value=(1,1,0)
links.new(position_node.outputs["Position"],flatten.inputs[0])
radial=nodes.new("ShaderNodeVectorMath")
radial.operation="DISTANCE"
links.new(flatten.outputs[0],radial.inputs[0])
links.new(center.outputs[0],radial.inputs[1])
cutout=nodes.new("ShaderNodeMath")
cutout.operation="LESS_THAN"
cutout.inputs[1].default_value=19.6
links.new(radial.outputs["Value"],cutout.inputs[0])
mix=nodes.new("ShaderNodeMixShader")
links.new(cutout.outputs[0],mix.inputs[0])
links.new(shade,mix.inputs[1])
links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[2])
links.new(mix.outputs[0],output.inputs["Surface"])
for ob in (inner,outer):
    for i in range(len(ob.data.materials)):
        ob.data.materials[i]=base_material

# Remove older sparse runs of loose, open-sided cliff scans from this scene.
for name in ("Fractured shoreline outcrops","Shore gravel and boulders"):
    old_instances=scene.objects.get(name)
    if old_instances:
        for parent in tuple(old_instances.users_collection):
            parent.objects.unlink(old_instances)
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
macro=sample(ribs,1/67,(.45,.11,0),"Wide World Machine banks")
micro=sample(steps,1/49,(.27,.43,0),"Broken edges from World Machine")
# Wind the bedding across the hillside, with erosion channels that interrupt its edge.
def terrain_noise(coordinates, stretch, scale, detail, label):
    coords=vector("MULTIPLY",coordinates,stretch,label)
    noise=node("ShaderNodeTexNoise",label,{"Vector":coords,"Scale":scale,"Detail":detail,"Roughness":.54})
    return noise.outputs["Fac"]

weathering=terrain_noise(world,(.5,.66,0),.24,2.25,"Rounded erosion hollows 5 to 9 m across")
joins=terrain_noise(world,(.45,1.15,0),.38,2.70,"Broken section ends and joints")
meander=mapping(weathering,.12,.86,-1.35,1.35,"Irregular setback along the shelf edge")
along_slope=vector("DOT_PRODUCT",world,(.85,-.46,0),"Distance across tilted bedding")
bed=mathnode("ADD",along_slope,meander,"Weathered shelf edge")
cycles=mathnode("MULTIPLY",bed,1/5.8,"Uneven steps several metres apart")
phase=mathnode("FRACT",cycles,0.,"Distance to the next ledge")
front=mapping(phase,.14,.28,0.,1.,"Broken exposed rock face")
back=mapping(phase,.66,.94,0.,1.,"Weathered back of the shelf")
tread=mathnode("SUBTRACT",front,back,"Broad flat shelf top")
bench_delta=mathnode("MULTIPLY",mathnode("SUBTRACT",tread,.36,"Recessed ground between shelves"),.91,"Broken bedrock shelf relief")
exposure=mapping(joins,.33,.55,.16,1.,"Gaps between bedrock exposures")
ledge=mathnode("MULTIPLY",bench_delta,exposure,"Interrupt the shelf with eroded gullies")
dip=mapping(weathering,.29,.67,-.34,.08,"Shallow lows and rounded toes")
wm_detail=mapping(micro,.51,.79,-.055,.04,"World Machine weathering along shelf edges")
wash=mapping(macro,.54,.78,-.09,.09,"World Machine variation across the beds")
sculpt=mathnode("ADD",mathnode("ADD",ledge,dip,"Terraced bedrock and shallow dips"),
                mathnode("ADD",wm_detail,wash,"World Machine ground breakup"),"Shelf and drainage profile")
xy_components=node("ShaderNodeSeparateXYZ","Distance outside the central ravine",{0:world})
distance_x=mathnode("ABSOLUTE",xy_components.outputs["X"],0.,"Distance east or west")
distance_y=mathnode("ABSOLUTE",xy_components.outputs["Y"],0.,"Distance north or south")
exterior=mapping(mathnode("MAXIMUM",distance_x,distance_y,"Distance across valley"),70,240,.21,1.22,"Subtle central relief and deeper outer banks")
sculpt=mathnode("MULTIPLY",sculpt,exterior,"Keep the main ravine profile")
slope=vector("DOT_PRODUCT",project.outputs["Hit Normal"],(0,0,1),"Slope")
slope_factor=mapping(slope,.20,.70,.06,1,"Conserve steep pre-existing structures")
alpha=mapping(distance,16.5,19.4,1,0,"Fade before the surface overlap")
keep=mathnode("MULTIPLY",alpha,project.outputs["Attribute"],"Protect flats, paths and channel")
raise_z=mathnode("SUBTRACT",mathnode("MULTIPLY",sculpt,mathnode("MULTIPLY",keep,slope_factor,"Ground mask and slope"),"Displacement"),mapping(distance,19.7,21.3,0,.09,"Seat the edge below the base"),"Signed relief and edge overlap")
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

# Build closed stones from the scan silhouette. The original cliff scan had exposed back faces.
scan_group=bpy.data.node_groups["Shore gravel and boulders"]
scan=next(n for n in scan_group.nodes if n.type=="OBJECT_INFO").inputs["Object"].default_value
rng=np.random.default_rng(7381)
source_points=np.array([v.co[:] for v in scan.data.vertices])
source_points-=np.median(source_points,axis=0)
variants=[]
for index in range(3):
    bm=bmesh.new()
    selected=source_points[rng.choice(len(source_points),380,replace=False)]
    selected*=np.array([1.0+.15*index,.92-.08*index,1.0-.09*index])
    for v in selected:bm.verts.new(v)
    hull=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    bmesh.ops.delete(bm,geom=list(set(hull["geom_unused"]+hull["geom_interior"])),context="VERTS")
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),"Rock variant has an open hull"
    mesh=bpy.data.meshes.new("Closed scan silhouette")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    color=mesh.color_attributes.new(name="Study",type="FLOAT_COLOR",domain="POINT")
    color.data.foreach_set("color",np.tile(np.array([.64,.59,.48,1],dtype="f"),len(mesh.vertices)))
    ob=bpy.data.objects.new("Closed stone variant "+str(index+1),mesh)
    ob.location.z=-2000
    collection.objects.link(ob)
    variants.append(ob)
join=node("GeometryNodeJoinGeometry","Ground and sealed stones")
tree.links.new(detail,join.inputs[0])
for index,stone in enumerate(variants):
    name="Gravel variant "+str(index+1)
    density=(.51,.29,.07)[index]
    lo,hi=[(.024,.085),(.044,.155),(.10,.22)][index]
    face_normal=node("GeometryNodeInputNormal","Ground normal for stones").outputs[0]
    top_of_ground=mathnode("GREATER_THAN",vector("DOT_PRODUCT",face_normal,(0,0,1),"Cliff steepness"),.68,"Keep loose stones on resting surfaces")
    points=node("GeometryNodeDistributePointsOnFaces",name,{"Mesh":detail,"Selection":top_of_ground,"Density":mathnode("MULTIPLY",named("local_relief_allowed","FLOAT"),density,"Sparse stones"),"Seed":57+index*107})
    src=info(stone,name)
    src.inputs["As Instance"].default_value=False
    size=node("FunctionNodeRandomValue","Stone size")
    size.data_type="FLOAT"
    for key,value in (("Min",lo),("Max",hi)):
        next(s for s in size.inputs if s.name==key and s.enabled).default_value=value
    size_out=next(s for s in size.outputs if s.name=="Value" and s.enabled)
    rotate=node("FunctionNodeRandomValue","Stone orientation")
    rotate.data_type="FLOAT_VECTOR"
    for key,value in (("Min",(-.32,-.32,-math.pi)),("Max",(.32,.32,math.pi))):
        next(s for s in rotate.inputs if s.name==key and s.enabled).default_value=value
    instances=node("GeometryNodeInstanceOnPoints",name,{"Points":points.outputs["Points"],"Instance":src.outputs["Geometry"],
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
    direction=d+Vector((0,0,-.20))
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
scene.frame_set(41)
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
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Rice Land - Rock Shelves.blend"),compress=True)
for index in (1, 5, 0, 2, 3, 4):
    name=stations[index][0]
    scene.frame_set(1+index*40)
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)

scene.frame_set(41)
original_direction=camera.rotation_euler.to_matrix()@Vector((0,0,-1))
camera.animation_data_clear()
original_direction.z=-.48
camera.rotation_euler=original_direction.to_track_quat("-Z","Y").to_euler()
camera.data.lens=30
scene.render.filepath=str(out/"Rock shelves close-up.png")
bpy.ops.render.render(write_still=True)
