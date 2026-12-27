"""Blend World Machine landforms into Rice Land and detail the new surface."""
from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector

workspace=Path(bpy.data.filepath).parents[3]
scene=bpy.context.scene
output=workspace/"assets/terrain/World Machine Region"
output.mkdir(exist_ok=True)
terrain=scene.objects["Mountain chain and lake basins"]
mesh=terrain.data
coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
mesh.vertices.foreach_get("co",coords)
xyz=coords.reshape(-1,3)
x,y,z=xyz.T
original=z.copy()
image=bpy.data.images.load(str(workspace/"exports/Rice Land Mountain Landforms.png"))
image.colorspace_settings.name="Non-Color"
pixels=np.empty(1025*1025*4,dtype=np.float32)
image.pixels.foreach_get(pixels)
height=pixels.reshape(1025,1025,4)[:,:,0]
assert height.ptp()>.05 if hasattr(height,'ptp') else np.ptp(height)>.05
image.pack()
def smooth(a,b,t):
    f=np.clip((t-a)/(b-a),0,1)
    return f*f*(3-2*f)

def sample(u,v):
    u=np.clip(u,0,1023.99)
    v=np.clip(v,0,1023.99)
    a,b=u.astype(int),v.astype(int)
    fu,fv=u-a,v-b
    return (1-fv)*(height[b,a]*(1-fu)+height[b,a+1]*fu)+fv*(height[b+1,a]*(1-fu)+height[b+1,a+1]*fu)

macro=sample((x+2400)/4800*1024,(y+2400)/4800*1024)
# Reflected coordinates sample the same real landform at an intermediate scale.
def repeat(u):
    return 1023-np.abs(np.mod(u,2046)-1023)
detail=sample(repeat(512+1.12*x+.36*y),repeat(512+1.12*y-.36*x))
regional=(macro-np.median(height))*365
local=(detail-np.median(height))*37
boundary=smooth(586,943,np.maximum(abs(x),abs(y)))
lakes=[(-1040,-1035,254,391,-.61),(-665,-885,96,139,.45),(-515,-1285,104,153,-.55),
       (1243,-798,182,266,.55),(921,-1028,90,127,.52),(841,-722,64,75,-.34),
       (124,1330,264,325,.23),(438,1113,99,132,-.30),(-903,823,102,144,.31)]
distance=np.full_like(z,99)
for cx,cy,rx,ry,angle in lakes:
    dx,dy=x-cx,y-cy
    radius=np.hypot((dx*np.cos(angle)+dy*np.sin(angle))/rx,(-dx*np.sin(angle)+dy*np.cos(angle))/ry)
    distance=np.minimum(distance,radius)
protection=smooth(1.23,1.75,distance)
outflow=smooth(36,140,abs(x-(-66+83*np.sin((y+609)/253))))
protection*=1-smooth(-665,-800,y)*smooth(-1650,-1280,y)*(1-outflow)
# Broad landforms control foothills, while the existing high ridges and basin lips hold their silhouettes.
relief=boundary*protection*(1-.60*smooth(190,580,original))
z[:]=original+relief*np.clip(regional+local,-83,133)
assert np.isfinite(z).all()
mesh.vertices.foreach_set("co",coords)
mesh.update()
for name,values in [("wm_landform",macro),("shore_wetness",smooth(1.24,1.01,distance))]:
    mesh.attributes.new(name,'FLOAT','POINT').data.foreach_set("value",values.astype('f'))

# Blend scanned, box-projected diffuse, roughness and height maps by slope and shore moisture.
def material(name,ground_layer=True):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    tex=nodes.new("ShaderNodeTexCoord")
    normals=nodes.new("ShaderNodeSeparateXYZ")
    geometry=nodes.new("ShaderNodeNewGeometry")
    links.new(geometry.outputs["Normal"],normals.inputs[0])
    def remap(value,a,b,c,d):
        node=nodes.new("ShaderNodeMapRange")
        node.inputs["From Min"].default_value=a
        node.inputs["From Max"].default_value=b
        node.inputs["To Min"].default_value=c
        node.inputs["To Max"].default_value=d
        links.new(value,node.inputs[0])
        return node.outputs[0]
    slope=remap(normals.outputs["Z"],.53,.91,1,0)
    wet=nodes.new("ShaderNodeAttribute")
    wet.attribute_name="shore_wetness"
    color=nodes.new("ShaderNodeVertexColor")
    color.layer_name="Study"
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=.41
    links.new(tex.outputs["Object"],noise.inputs["Vector"])
    patch=remap(noise.outputs["Fac"],.28,.79,.12,.88)
    def maps(asset,scale):
        vec=nodes.new("ShaderNodeVectorMath")
        vec.operation="SCALE"
        vec.inputs["Scale"].default_value=scale
        links.new(tex.outputs["Object"],vec.inputs[0])
        outputs=[]
        for name in ["Diffuse","Rough","Displacement"]:
            t=nodes.new("ShaderNodeTexImage")
            t.image=bpy.data.images.load(str(workspace/"assets/materials/polyhaven"/asset/(name+".jpg")),check_existing=True)
            t.image.colorspace_settings.name="sRGB" if name=="Diffuse" else "Non-Color"
            t.projection="BOX"
            t.projection_blend=.25
            links.new(vec.outputs[0],t.inputs["Vector"])
            outputs.append(t.outputs["Color"])
        return outputs
    def mix(f,a,b,mode="MIX"):
        n=nodes.new("ShaderNodeMixRGB")
        n.blend_type=mode
        for source,key in ((f,0),(a,1),(b,2)):
            if isinstance(source,tuple):n.inputs[key].default_value=source
            elif isinstance(source,float):n.inputs[key].default_value=source
            else:links.new(source,n.inputs[key])
        return n.outputs[0]
    rock=maps("rock_face",.23)
    grass=maps("aerial_grass_rock",.20)
    soil=maps("forest_ground_04",.43)
    gravel=maps("rock_ground_02",.67)
    surface=[mix(slope,mix(wet.outputs["Fac"],mix(patch,a,b),c),d)
             for a,b,c,d in zip(grass,soil,gravel,rock)]
    tint=mix(.47,(.88,.88,.88,1),color.outputs["Color"])
    albedo=mix(.63,surface[0],tint,"MULTIPLY")
    damp=mix(wet.outputs["Fac"],albedo,mix(1.,albedo,(.53,.64,.68,1),"MULTIPLY"))
    links.new(damp,bs.inputs["Base Color"])
    links.new(mix(wet.outputs["Fac"],surface[1],(.48,.48,.48,1)),bs.inputs["Roughness"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.105
    bump.inputs["Strength"].default_value=.75
    links.new(surface[2],bump.inputs["Height"])
    links.new(bump.outputs["Normal"],bs.inputs["Normal"])
    return mat
scanned=material("Scanned mountain ground • slope and shore masks")
mesh.materials[0]=scanned

# Place linked rock scans through Geometry Nodes. Source meshes stay outside the render camera.
collection=bpy.data.collections.new("Scanned shoreline rock and scree")
scene.collection.children.link(collection)
assets=[]
for name in ["boulder_01","rock_face_01"]:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(workspace/"assets/models/polyhaven"/name/(name+".gltf")))
    ob=next(o for o in set(bpy.data.objects)-before if o.type=="MESH")
    bpy.context.view_layer.update()
    # Bake scan orientation and center the local origin for reusable instances.
    ob.data.transform(ob.matrix_world)
    ob.parent=None
    ob.matrix_world.identity()
    ob.location=(0,0,-2000)
    for c in list(ob.users_collection):c.objects.unlink(ob)
    collection.objects.link(ob)
    assets.append(ob)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def hit(x,y):
    ok,loc,normal,_,ob,_=scene.ray_cast(dg,(x,y,2500),(0,0,-1))
    return (loc,normal,ob) if ok else (None,None,None)

rng=np.random.default_rng(351)
# Find a playable-height shelf on the near shore of each of three lakes.
views=[]
for name,cx,cy,level in [("Glacial shore",-1040,-1035,62),("East lake shelf",1243,-798,148),("Moraine pond",-665,-885,81)]:
    chosen=None
    for angle in np.linspace(.15,2.85,18):
        for dist in range(65,580,8):
            xx=cx+math.cos(angle)*dist
            yy=cy+math.sin(angle)*dist
            loc,n,ob=hit(xx,yy)
            if ob==terrain and level+1<loc.z<level+12 and n.z>.86:
                chosen=(xx,yy,loc.z)
                break
        if chosen:break
    if chosen:views.append((name,chosen,(cx,cy,level+4)))
assert len(views)>=2,views

def scatter(name,scan,placements):
    points=bpy.data.meshes.new(name)
    points.from_pydata([tuple(p[0]) for p in placements],[],[])
    points.attributes.new("size","FLOAT","POINT").data.foreach_set("value",np.array([p[1] for p in placements],dtype='f'))
    ob=bpy.data.objects.new(name,points)
    collection.objects.link(ob)
    tree=bpy.data.node_groups.new(name,"GeometryNodeTree")
    for side in ("INPUT","OUTPUT"):
        tree.interface.new_socket(name="Geometry",in_out=side,socket_type="NodeSocketGeometry")
    source=tree.nodes.new("NodeGroupInput")
    end=tree.nodes.new("NodeGroupOutput")
    info=tree.nodes.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value=scan
    info.inputs["As Instance"].default_value=True
    instance=tree.nodes.new("GeometryNodeInstanceOnPoints")
    scale=tree.nodes.new("GeometryNodeInputNamedAttribute")
    scale.data_type="FLOAT"
    scale.inputs[0].default_value="size"
    rot=tree.nodes.new("FunctionNodeRandomValue")
    rot.data_type="FLOAT_VECTOR"
    rot.inputs["Min"].default_value=(-.22,-.22,-math.pi)
    rot.inputs["Max"].default_value=(.22,.22,math.pi)
    for a,b in [(source.outputs["Geometry"],instance.inputs["Points"]),(info.outputs["Geometry"],instance.inputs["Instance"]),
                (scale.outputs["Attribute"],instance.inputs["Scale"]),(rot.outputs["Value"],instance.inputs["Rotation"]),
                (instance.outputs["Instances"],end.inputs["Geometry"])]:
        tree.links.new(a,b)
    ob.modifiers.new(name,"NODES").node_group=tree

pebbles=[]
outcrops=[]
for name,(xx,yy,zz),target in views:
    d=Vector(target)-Vector((xx,yy,zz))
    d.z=0
    d.normalize()
    right=Vector((d.y,-d.x,0))
    for _ in range(430):
        ahead=rng.uniform(-3,34)
        side=rng.uniform(-20,20)
        p=Vector((xx,yy,0))+d*ahead+right*side
        loc,n,ob=hit(p.x,p.y)
        if ob!=terrain or n.z<.55 or (ahead<1.4 and abs(side)<1.5):continue
        scale=float(rng.uniform(.055,.32) if rng.random()<.93 else rng.uniform(.4,1.6))
        loc.z-=scale*.10
        pebbles.append((loc,scale))
    for a,side in [(15,-12),(28,13),(-3,8),(35,-18),(48,18)]:
        p=Vector((xx,yy,0))+d*a+right*side
        loc,n,ob=hit(p.x,p.y)
        if ob==terrain:
            loc.z-=1.7
            outcrops.append((loc,float(rng.uniform(.8,1.7))))
scatter("Shore gravel and boulders",assets[0],pebbles)
scatter("Fractured shoreline outcrops",assets[1],outcrops)
print("Camera positions:",views,"Scatter totals:",len(pebbles),len(outcrops),flush=True)

def make_camera(name,pos,target,focal):
    c=bpy.data.cameras.new(name)
    c.lens=focal
    c.clip_start=.03
    c.clip_end=16000
    ob=bpy.data.objects.new(name,c)
    collection.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    return ob
cameras=[scene.objects["Mountain region"]]
for name,(xx,yy,zz),target in views:
    cameras.append(make_camera(name,(xx,yy,zz+1.68),target,28))
scene.camera=cameras[0]
scene.render.resolution_x=1440
scene.render.resolution_y=810
scene.render.resolution_percentage=100
scene.cycles.samples=12
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output/"Rice Land - World Machine Region.blend"),compress=True)
for cam in cameras:
    scene.camera=cam
    scene.render.filepath=str(output/(cam.name+".png"))
    bpy.ops.render.render(write_still=True)
