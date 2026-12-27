"""Add a continuous outer mountain region to the Outer Ravine scene."""
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

scene = bpy.context.scene
ground = next(obj for obj in scene.objects if obj.type == "MESH" and obj.data.shape_keys)
output = Path(bpy.data.filepath).parent.parent / "Mountain Region"
output.mkdir(exist_ok=True)

# Keep a separate scene for the earlier terrain and its reference cameras.
reference = scene.copy()
reference.name = "Ravine reference views"
reference.use_fake_user = True
reference.camera = next(obj for obj in reference.objects if obj.name == "Valley")
scene.name = "Rice Land Mountain Region"
extension = bpy.data.collections.new("Mountain region • outer terrain")
scene.collection.children.link(extension)

evaluated = ground.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
coordinates = np.empty(len(evaluated.vertices)*3,dtype=np.float32)
evaluated.vertices.foreach_get("co",coordinates)
tile = coordinates.reshape(1281,1281,3)
boundary = np.concatenate([tile[-1,::4][:-1],tile[::-4,-1][:-1],
                           tile[0,::-4][:-1],tile[::4,0][:-1]])
count = len(boundary)
normal = boundary[:,:2]/576
distance = np.r_[-7.,0.,np.arange(8,1825,8)]
xy = normal[None,:,:] * (576+distance[:,None,None])
x,y = xy.transpose(2,0,1)

def smooth(a,b,v):
    t=np.clip((v-a)/(b-a),0,1)
    return t*t*(3-2*t)

rng = np.random.default_rng(49032)
def texture(scale):
    grid = rng.uniform(-1,1,(512,512))
    i,j=(x+2500)/scale,(y+2500)/scale
    u,v=np.floor(i).astype(int)%512,np.floor(j).astype(int)%512
    s,t=i-np.floor(i),j-np.floor(j)
    s=s*s*(3-2*s)
    t=t*t*(3-2*t)
    return (grid[u,v]*(1-s)+grid[(u+1)%512,v]*s)*(1-t)+(grid[u,(v+1)%512]*(1-s)+grid[(u+1)%512,(v+1)%512]*s)*t

coarse, mid, detail, grain = (texture(s) for s in (290,121,59,25))
def bowl(cx,cy,rx,ry,angle):
    a,b=x-cx,y-cy
    return np.hypot((a*np.cos(angle)+b*np.sin(angle))/rx,(-a*np.sin(angle)+b*np.cos(angle))/ry)

def peak(cx,cy,rx,ry,angle,height):
    dx,dy=x-cx,y-cy
    along=(dx*np.cos(angle)+dy*np.sin(angle))/rx
    across=(-dx*np.sin(angle)+dy*np.cos(angle))/ry
    bent=across-.22*np.sin(along*2.7+cx*.01)
    d=np.hypot(np.maximum(abs(along)-.34,0)*1.23,bent*1.13)
    d += .080*mid+.064*detail+.038*grain
    upper=smooth(1.20,.01,d)**1.29
    crown=.82+.12*np.sin(along*4.4+cy*.02)+.11*mid+.07*detail
    shoulders=.22*np.exp(-d*d*1.27)
    return height*(upper*crown+shoulders)

land=83+42*coarse+21*mid+7*detail
uplift=np.zeros_like(land)
mountains=[
 (-1390,-1550,440,560,-.7,440),(-975,-1690,340,430,.55,530),
 (-625,-1810,290,380,.48,699),(-328,-1640,245,325,-.50,535),
 (31,-1770,320,510,.6,750),(421,-1645,285,420,-.48,581),
 (671,-1830,390,460,.43,679),(982,-1494,340,480,-.52,434),
 (1270,-1780,330,480,1.1,517),(1510,-1100,420,610,-.65,420),
 (1740,-656,450,630,.48,555),(1550,-315,310,490,.35,497),
 (-1650,-674,401,570,-.7,475),(-1758,-340,390,630,.25,547),
 (-1500,630,470,550,-.45,460),(-1745,1025,375,620,.3,570),
 (-1100,1360,460,530,.6,460),(-730,1710,396,570,-.5,650),
 (-393,1590,310,520,.33,530),(25,1835,390,490,.64,582),
 (475,1528,320,430,-.55,465),(1030,1479,380,540,.7,585),
 (1500,992,420,540,-.47,620),(1780,560,420,620,.7,550),
 (1910,118,420,620,-.32,470)]
for settings in mountains:
    ridge=peak(*settings)
    uplift=(uplift**4+ridge**4)**.25
# Lower divides give the outer valleys exits through the high country.
east_pass=np.exp(-((y-(-30+.32*(x-1000)))/100)**2)*smooth(1100,1610,x)
south_pass=np.exp(-((x-(825+.36*(y+1450)))/91)**2)*smooth(-1230,-1790,y)
west_pass=np.exp(-((y-(180-.21*(x+1650)))/123)**2)*smooth(-1150,-1670,x)
uplift*=1-.68*np.maximum.reduce([east_pass,south_pass,west_pass])
land += uplift
land += (22*mid+22*detail+13*grain) * smooth(70,360,uplift)

# Carve a lower outlet where the existing ravine opens onto the lake country.
outlet=-66+83*np.sin((y+609)/253)
width=43+45*smooth(-580,-990,y)
channel= smooth(width*1.75,width*.48,np.abs(x-outlet))*smooth(-555,-694,y)*smooth(-1485,-1250,y)
land=land*(1-channel)+(-45-.037*(-y-576)+6*detail)*channel

# Each lake has a shallow littoral shelf, deeper headwall and an irregular shore.
lakes=[
 ("West glacial lake",-1040,-1035,254,391,-.61,62,83),
 ("Moraine pond",-665,-885,96,139,.45,81,26),
 ("South tarn",-515,-1285,104,153,-.55,113,37),
 ("East high lake",1243,-798,182,266,.55,148,62),
 ("East tarn",921,-1028,90,127,.52,111,30),
 ("East kettle pond",841,-722,64,75,-.34,94,17),
 ("North lake",124,1330,264,325,.23,91,65),
 ("North tarn",438,1113,99,132,-.30,108,29),
 ("West kettle pond",-903,823,102,144,.31,103,25),
]
shore=np.zeros_like(land)
for name,cx,cy,rx,ry,angle,level,depth in lakes:
    radial=bowl(cx,cy,rx,ry,angle)
    direction=np.arctan2((y-cy)/ry,(x-cx)/rx)
    radius=radial + (.088*mid+.036*detail+.055*np.cos(3*direction+angle)+.043*np.sin(5*direction+cx))*smooth(.35,.83,radial)
    bed=level-depth*np.maximum(0,1-radius**2)**.83
    rim= level+np.maximum(0,radius-1)*(67+23*mid)
    basin=np.where(radius<1,bed,rim)
    if name in ("West glacial lake","North lake","East high lake"):
        island=np.exp(-((x-cx+.16*rx)/(.115*rx))**2-((y-cy-.21*ry)/(.18*ry))**2)
        basin+=depth*1.08*island
    fade=smooth(1.56,1.25,radius)
    land=land*(1-fade)+basin*fade
    shore=np.maximum(shore,smooth(.19,.015,abs(radius-1)))

# Match the saved terrain along its full perimeter and taper the new relief in.
weight=smooth(0,221,distance)[:,None]
height=(1-weight)*boundary[:,2]+weight*land
height[0]-=2.4
high_rock=smooth(119,379,uplift)
ice=smooth(560+130*mid,775+64*detail,land)
base=np.array([.17,.275,.10])+((20*mid+13*detail+8*grain)/255)[:,:,None]
stone=np.array([.38,.365,.315])+(.056*detail+.03*grain)[:,:,None]
color=base*(1-high_rock[:,:,None])+stone*high_rock[:,:,None]
color=color*(1-ice[:,:,None])+np.array([.76,.84,.89])*ice[:,:,None]
color=color*(1-.55*shore[:,:,None])+np.array([.49,.42,.27])*.55*shore[:,:,None]
rgba=np.ones((*height.shape,4),dtype=np.float32)
rgba[:,:,:3]=np.clip(color,0,1)
source_colors=np.empty(len(ground.data.vertices)*4,dtype=np.float32)
ground.data.color_attributes["Study"].data.foreach_get("color",source_colors)
c=source_colors.reshape(1281,1281,4)
seam_color=np.concatenate([c[-1,::4][:-1],c[::-4,-1][:-1],c[0,::-4][:-1],c[::4,0][:-1]])
rgba=rgba*weight[:,:,None]+seam_color*(1-weight[:,:,None])

vertices=np.dstack((x,y,height)).reshape(-1,3)
a=np.arange((len(distance)-1)*count)
b=a-a%count+(a+1)%count
faces=np.column_stack((a,a+count,b+count,b))
mesh=bpy.data.meshes.new("Perimeter terrain")
mesh.from_pydata(vertices.tolist(),[],faces.tolist())
mesh.update()
mesh.materials.append(ground.data.materials[0])
mesh.color_attributes.new(name="Study",type="FLOAT_COLOR",domain="POINT").data.foreach_set("color",rgba.astype(np.float32).ravel())
mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
extension.objects.link(bpy.data.objects.new("Mountain chain and lake basins",mesh))

water=bpy.data.materials.new("Mountain water")
water.use_nodes=True
nodes=water.node_tree.nodes
shader=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value=(.018,.145,.16,1)
shader.inputs["Roughness"].default_value=.24
shader.inputs["IOR"].default_value=1.333
shader.inputs["Metallic"].default_value=.15
shader.inputs["Coat Weight"].default_value=.33
shader.inputs["Emission Color"].default_value=(.015,.136,.145,1)
shader.inputs["Emission Strength"].default_value=.15
ripple=nodes.new("ShaderNodeTexNoise")
ripple.inputs["Scale"].default_value=.61
ripple.inputs["Detail"].default_value=3
coord=nodes.new("ShaderNodeTexCoord")
bump=nodes.new("ShaderNodeBump")
bump.inputs["Distance"].default_value=.09
bump.inputs["Strength"].default_value=.34
links=water.node_tree.links
links.new(coord.outputs["Object"],ripple.inputs["Vector"])
links.new(ripple.outputs["Fac"],bump.inputs["Height"])
links.new(bump.outputs["Normal"],shader.inputs["Normal"])

for name,cx,cy,rx,ry,angle,level,depth in lakes:
    # The terrain trims the surface around the shelf to form the shoreline.
    ring=np.linspace(0,2*np.pi,128,endpoint=False)
    dx=1.23*rx*np.cos(ring)
    dy=1.23*ry*np.sin(ring)
    perimeter=np.column_stack((cx+dx*np.cos(angle)-dy*np.sin(angle),cy+dx*np.sin(angle)+dy*np.cos(angle),np.full(128,level-.35)))
    surf=bpy.data.meshes.new(name)
    surf.from_pydata(perimeter.tolist(),[],[tuple(range(128))])
    surf.materials.append(water)
    extension.objects.link(bpy.data.objects.new(name,surf))

def camera(name,position,target,lens):
    data=bpy.data.cameras.new(name)
    data.lens=lens
    data.clip_end=16000
    obj=bpy.data.objects.new(name,data)
    obj.location=position
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    extension.objects.link(obj)
    return obj

cameras=[
 camera("Mountain region",(2510,-4100,3390),(0,-70,210),29),
 camera("Glacial lake",(-461,-461,505),(-1140,-1300,268),26),
 camera("East tarns",(664,-387,515),(1241,-952,230),28),
]
scene.camera=cameras[0]
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.clip_end=20000
            area.spaces.active.region_3d.view_perspective="CAMERA"
scene.render.resolution_x=1680
scene.render.resolution_y=945
scene.render.resolution_percentage=100
scene.cycles.samples=8
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output/"Rice Land - Mountain Region.blend"),compress=True)
for obj in cameras:
    scene.camera=obj
    scene.render.filepath=str(output/(obj.name+".png"))
    bpy.ops.render.render(write_still=True)
