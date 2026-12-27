"""Build a player-scale terrain study from the saved World Machine output."""
import bpy, numpy as np, math, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(bpy.data.filepath).parents[3]
output=root/"assets/terrain/World Machine Region"
scene=bpy.data.scenes.new("32 m ground study")
bpy.context.window.scene=scene
def read(path):
    im=bpy.data.images.load(str(path),check_existing=True)
    im.colorspace_settings.name="Non-Color"
    values=np.empty(im.size[0]*im.size[1]*4,dtype='f')
    im.pixels.foreach_get(values)
    return values.reshape(im.size[1],im.size[0],4)[:,:,0]
data=read(root/"exports/Rice Land Mountain Landforms.png")
source=read(root/"exports/World Machine Full Terrain/05_MicroGround_32m_height.png")
n=513
axis=np.linspace(-16,16,n)
x,y=np.meshgrid(axis,axis)
# Three overlapping scales use different areas of the World Machine landform.
broad=data[166:679,264:777]
medium=data[0:513,512:1025][::-1].T
fine=data[200:713,30:543].T[::-1]
original=28+31*source[::2,::2]
# Keep the broad shape in the study, with a walkable strip between two rock shelves.
base=(original-np.median(original))*.30
channel=x-(.75*np.sin(.56*y)+.25*np.sin(1.8*y))
cut=.63*np.exp(-(channel/.65)**2)
layer=np.arctan(6*np.sin((base+broad*1.21)*14))*.085
hill=1.6*np.exp(-((x+4.7)/2.7)**2-((y-1)/5.7)**2)+1.1*np.exp(-((x-5.3)/2.2)**2-((y-5)/4.9)**2)
z=base+2.1*(broad-np.median(broad))+.50*(medium-np.median(medium))+.13*(fine-np.median(fine))+hill+layer-cut
verts=np.column_stack((x.ravel(),y.ravel(),z.ravel()))
j,i=np.indices((n-1,n-1)); a=(j*n+i).ravel()
faces=np.column_stack((a,a+1,a+n+1,a+n))
mesh=bpy.data.meshes.new("32 m World Machine relief")
mesh.from_pydata(verts.tolist(),[],faces.tolist())
mesh.update()
mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),bool))
mat=bpy.data.materials["Scanned mountain ground • slope and shore masks"]
mesh.materials.append(mat)
wet=np.exp(-(channel/.86)**2)*.85
mesh.attributes.new("shore_wetness","FLOAT","POINT").data.foreach_set("value",wet.astype('f').ravel())
colors=np.ones((n*n,4),dtype='f')
colors[:,:3]=np.array([.51,.62,.42])+(broad.ravel()[:,None]-.5)*.32
mesh.color_attributes.new(name="Study",type="FLOAT_COLOR",domain="POINT").data.foreach_set("color",colors.ravel())
terrain=bpy.data.objects.new("Rutted mountain ground",mesh)
scene.collection.objects.link(terrain)
tree=BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=False)
def floor(px,py):
    return tree.ray_cast((px,py,100),(0,0,-1))[0].z

def scan_from_group(name):
    info=next(node for node in bpy.data.node_groups[name].nodes if node.type=="OBJECT_INFO")
    return info.inputs["Object"].default_value
boulder=scan_from_group("Shore gravel and boulders")
cliff=scan_from_group("Fractured shoreline outcrops")
rng=np.random.default_rng(276)
def stone(template,x,y,size):
    ob=bpy.data.objects.new(template.name,template.data)
    scene.collection.objects.link(ob)
    ob.location=(x,y,floor(x,y)-.16*size)
    ob.scale=(size,size*rng.uniform(.73,1.15),size*rng.uniform(.72,1.15))
    ob.rotation_euler=(rng.uniform(-.3,.3),rng.uniform(-.23,.23),rng.uniform(-math.pi,math.pi))
for xx,yy,scale in [(-3.6,-2,1.1),(-5,1.7,.85),(-3.5,4.3,.82),(3.9,4,.66),(5.4,6.5,.94),(-5.4,6.7,1.08)]:
    stone(cliff,xx,yy,scale)
for i in range(345):
    xx,yy=rng.uniform(-9,9),rng.uniform(-10,13)
    if rng.random()<.82 and abs(xx)>2:
        xx=rng.choice([-1,1])*(.65+rng.weibull(1.4)*1.55)
    size=rng.uniform(.035,.14) if rng.random()<.86 else rng.uniform(.22,.68)
    stone(boulder,xx,yy,size)
scene.world=bpy.data.worlds.new("Ground study sky")
scene.world.use_nodes=True
background=next(n for n in scene.world.node_tree.nodes if n.type=="BACKGROUND")
background.inputs[0].default_value=(.50,.66,.91,1)
background.inputs[1].default_value=.64
light=bpy.data.lights.new("Low sun","SUN")
light.energy=3.3
sun=bpy.data.objects.new("Low sun",light)
scene.collection.objects.link(sun)
sun.rotation_euler=(.79,-.59,-.32)
views=[]
for name,x0,y0,fx,fy,above,lens in [("Player view",.1,-7.4,-.2,1.3,1.68,26),("Three metre ground detail",1.5,-2.9,-.37,-.2,1.68,36)]:
    cam=bpy.data.objects.new(name,bpy.data.cameras.new(name))
    cam.data.lens=lens
    cam.data.clip_start=.035
    scene.collection.objects.link(cam)
    cam.location=(x0,y0,floor(x0,y0)+above)
    cam.rotation_euler=(Vector((fx,fy,floor(fx,fy)+.24))-cam.location).to_track_quat("-Z","Y").to_euler()
    views.append(cam)
scene.camera=views[0]
scene.render.engine="CYCLES"
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=1440
scene.render.resolution_y=810
scene.render.resolution_percentage=100
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output/"Rice Land - Ground Detail Study.blend"),compress=True)
for cam in views:
    scene.camera=cam
    scene.render.filepath=str(output/(cam.name+".png"))
    bpy.ops.render.render(write_still=True)
