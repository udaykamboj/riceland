"""Run in a fresh background Blender process. Units in metres."""
import bpy as b, numpy as np, random, math, sys
from pathlib import Path
from mathutils import Vector
from bl_ext.user_default.antlandscape.eroder import Grid
assert b.app.background
out=Path(__file__).resolve().parents[1]/'assets'/'terrain'
out.mkdir(exist_ok=True,parents=True)
b.ops.object.select_all(action='SELECT')
b.ops.object.delete()
scene=b.context.scene
scene.unit_settings.system='METRIC'
def group(name):
 c=b.data.collections.new(name);scene.collection.children.link(c);return c
ground=group('01   Basin   /   editable relief')
walls=group('02   Limestone   /   valley shoulders')
peaks=group('03   Karst   /   skyline')
ledges=group('04   Outcrops   /   spillways')
views=group('Study views')
N=769; L=144; dx=L/(N-1)
random.seed(173);np.random.seed(173)
b.ops.mesh.landscape_add(refresh=True,subdivision_x=N,subdivision_y=N,mesh_size_x=L,mesh_size_y=L,noise_type='ridged_multi_fractal',noise_size=10,noise_depth=6,edge_falloff='0',random_seed=17,height=2,minimum=-10,maximum=10)
ant=b.context.object
v=np.empty(3*N*N,np.float32);ant.data.vertices.foreach_get('co',v)
x,y,n=v.reshape(N,N,3).transpose(2,0,1)
print('ANT',x[0,:3],y[0,:3],n.std(),flush=True)
n=(n-n.mean())/n.std()
mesh=ant.data.copy();b.data.objects.remove(ant,do_unlink=True)
o=b.data.objects.new('Rice valley  |  select for shape keys',mesh);ground.objects.link(o)
S=np.sin;C=np.cos;A=np.abs;M=np.maximum;D=np.minimum
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,f):return a+(b-a)*f
u=x+1.35*S(.29*y+.13*x)+.68*C(.52*x-.36*y)+.19*n
w=y+1.25*C(.24*x+.1*y)+.54*S(.46*y+.32*x)+.15*n
def oval(a,d,r,s,p=2):return (A((u-a)/r)**p+A((w-d)/s)**p)**(1/p)
def hill(a,d,r,s,h):return h*smooth(1.35,.35,oval(a,d,r,s))
ridge=hill(43,24,21,31,17)+hill(-49,20,23,29,13)+hill(31,-32,18,25,10)+hill(-37,-38,19,24,15)+hill(37,60,22,21,15)+hill(-36,57,19,21,11)
upper=smooth(18,34,w+.11*u)
base=1.1+ridge+upper*10.6+smooth(25,48,A(u))*4+smooth(51,68,w)*4-4*smooth(-10,-30,w)+hill(-23,21,16,14,7)+hill(17,12,14,17,3.8)
base+=n*(.31+.045*ridge+.15*upper)+.42*S(.33*u+.22*w)
g=Grid(N);g.rainmap=None;g.center=((base+12)/dx).astype(np.float32)
for i in range(26):
 g.rivergeneration(.075,.55,False,1.2,.32,.33,1,.14,0,0,0,0,False)
 g.flow(1,.3,.65,1,False)
 g.avalanche(.68,5,.8,False)
eroded=mix(base,g.center*dx-12,smooth(70,66,M(A(x),A(y))))
print('Erosion RMS',np.std(eroded-base),flush=True)
# Grade the shelves independently of the fall line.
z=eroded.copy();fields=0; pads=0
def shelf(dist,height,fade,rim=0):
 global z
 z=mix(z,height+.025*n+rim*np.exp(-((dist+.27)/.21)**2),smooth(fade,-.08,dist))
for a,d,r,s,h in [(-21,21,8,6,8),(-30,12,7,6,6.3),(-28,-1,6,6,4.1),(-16,43,10,8,13),(18,44,8,8,13.6)]:
 q=oval(a,d,r,s,3.2)
 shelf((q-1)*s,h,3.7);pads=M(pads,smooth(1,.74,q))
# Interlocking contour lobes. Each tuple gives centre and radii.
def paddy(h,*lobes):
 global fields
 q=np.minimum.reduce([(oval(a,d,r,s,2.35)-1)*min(r,s) for a,d,r,s in lobes])
 shelf(q,h,.83,.14);fields=mix(fields,smooth(0,-.6,q),smooth(.86,0,q))
paddy(1.3,(-15,3,10,9),(-11,13,8,7),(-15,-6,8,6))
paddy(2.55,(-18,4,6,6),(-13,13,8,5),(-10,18,5,4))
paddy(3.8,(-18,10,5,4),(-12,17,5,4))
paddy(2.35,(-17,-6,5,5),(-21,-3,3,4))
paddy(1.85,(-10,6,4,3))
paddy(1.2,(16,4,10,12),(12,16,8,6),(13,-7,7,6))
paddy(2.45,(18,6,8,10),(14,17,8,6),(16,-6,5,5))
paddy(3.65,(21,8,7,9),(15,19,7,6))
paddy(4.95,(23,11,6,8),(17,21,7,5))
paddy(6.1,(25,14,5,7),(21,23,6,5))
paddy(2,(10,-4,4,4))
paddy(13.1,(-22,56,11,7),(-12,57,7,6))
paddy(14.4,(-24,59,8,6),(-15,60,6,4))
paddy(15.8,(-25,62,6,5))
# Earthen dividing bunds between adjacent plots
div=np.minimum.reduce([A(y-7-.22*(x-13)-1.35*S(x*.64)),A(y+1.8-.86*C(x*.68)),A(y-15+1.16*S(x*.72)),A(x+14+1.24*S(y*.74))])
z+=.19*np.exp(-(div/.29)**2)*fields
fields*=smooth(.14,.48,div)
graded=z.copy()
def course(y):return smooth(2,10,A(y))*(2.35*S(y*.19)+1.3*S(y*.085))+3.8*S(.29*y)*smooth(25,48,y)
def grade(t):return -.78+.015*t-3.4*smooth(-4,-6,t)+3.1*smooth(18,19,t)+4.1*smooth(23,24,t)+4.3*smooth(28,29,t)+4*smooth(52,65,t)
t=y+.43*S(x*1.4)+.13*n
width=np.interp(y,[-72,-38,-18,-9,0,9,16,21,26,32,48,72],[4,6,9,6,7,6,4,3,2.2,2.8,2,3])
dist=A(x-course(y))+.36*S(w*1.04+u*.5)+.15*n-width
dist=D(dist,(oval(1,42,8,7)-1)*7)
bed=grade(t)+.085*n+.24*S(.83*u)*C(.79*w)+.63*smooth(-2.5,.3,dist)
cut=smooth(2.35,-.45,dist)
z=mix(z,bed,cut)
isle=((A((x+.22*S(y*1.7)+.05*n)/2.8)**2.7+A((y-.3+.2*C(x*2))/3.35)**2.7)**(1/2.7)-1)*2.7
z=mix(z,1.05+.045*n,smooth(1.35,-.45,isle))
river=cut*smooth(-.25,1.3,isle)
fields*=1-cut
pads=M(pads,smooth(-.25,-1,isle))
assert np.isfinite(z).all()
def coords(h):return np.stack([x,y,h],axis=-1).astype('f').ravel()
mesh.vertices.foreach_set('co',coords(base));mesh.update()
prev=None
for name,h in [('Source • ANT ridges + valley',base),('01 • Hydraulic + talus',eroded),('02 • Paddies + benches',graded),('03 • Channel + crossing',z)]:
 k=o.shape_key_add(name=name,from_mix=False);k.data.foreach_set('co',coords(h))
 if prev:k.relative_key=prev;k.value=1
 prev=k
slope=np.arctan(np.hypot(*np.gradient(z,dx)))*2/np.pi
def norm(a):return (a-a.min())/(a.max()-a.min()+1e-7)
for name,a in dict(slope=slope,elevation=norm(z),paddies=fields,bench=pads,channel=river,sediment=norm(g.sediment),scour=norm(M(g.scour,0)),flow=norm(g.flowrate)).items():
 mesh.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',a.astype('f').ravel())
mat=b.data.materials.new('Study clay • land use');mat.use_nodes=True
nodes=mat.node_tree.nodes;bs=next(i for i in nodes if i.type=='BSDF_PRINCIPLED')
at=nodes.new('ShaderNodeVertexColor');at.layer_name='Study';at.location=(-520,270)
mat.node_tree.links.new(at.outputs[0],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.92
def paint(me,col):
 me.materials.append(mat)
 rgb=np.ones((len(me.vertices),4),'f');rgb[:,:3]=col.reshape(-1,3)
 me.color_attributes.new('Study','FLOAT_COLOR','POINT').data.foreach_set('color',rgb.ravel())
 me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
col=np.full((*z.shape,3),[.29,.39,.24])
for a,c in [(pads,[.52,.43,.31]),(fields,[.72,.51,.18]),(river,[.19,.31,.34]),(smooth(.32,.68,slope),[.42,.40,.36])]:
 col=mix(col,c,a[...,None])
paint(mesh,col*(1+.045*n[...,None]))
R=random.uniform
from mathutils.noise import noise
def rock(c,name,X,Y,bottom,top,r,s,tilt=0):
 V=[];F=[];colors=[];m=32;h=top-bottom
 phase=R(0,6);rot=R(-.6,.6);lean=R(-.26,.26);tilt+=R(-.48,.48)
 cracks=[R(.2,.85) for _ in range(2)]
 levels=sorted([0,.065,.94,.98,1]+[i/19 for i in range(2,18)]+[a+i for a in cracks for i in (-.012,0,.009)])
 shade=R(.86,1.1)
 for j,f in enumerate(levels):
  radius=np.interp(f,[0,.26,.64,.94,.98,1],[1.18,1,.92,.82,.76,.64])
  seam=min(abs(f-a) for a in cracks)<.001
  for i in range(m):
   a=math.tau*i/m
   def box(t):return math.copysign(abs(t)**.62,t)
   k=radius*(1+.075*math.sin(a*3+phase+f*2)+.05*math.cos(a*5+phase)+.034*math.sin(9*a+phase)+R(-.018,.018)-.084*seam)
   p=k*box(math.cos(a));q=k*box(math.sin(a))
   xx=r*(p*math.cos(rot)-q*math.sin(rot)+tilt*f)
   yy=s*(p*math.sin(rot)+q*math.cos(rot)+lean*f)
   zz=h*f+min(r,h*.32)*(.16*p+.09*q+.085*math.sin(a*3+phase+f*6)+R(-.025,.025))
   fracture=noise((X+.56*xx,Y+.56*yy,.31*zz))*.16+noise((X+xx*1.7,Y+yy*1.7,zz))*.065
   V.append((xx+min(3,r)*p*fracture,yy+min(3,s)*q*fracture,zz+min(r,3)*fracture*.45))
   light=shade*(1+.13*noise((X+xx,Y+yy,zz))-.15*seam)
   colors.append(np.array([.44,.425,.39] if f<.98 else [.35,.39,.27])*light)
   if j:
    l=(j-1)*m+i;t=(j-1)*m+(i+1)%m;F.append((l,t,t+m,l+m))
 F.extend([tuple(reversed(range(m))),tuple(range(len(V)-m,len(V)))])
 me=b.data.meshes.new(name);me.from_pydata(V,[],F);me.update();paint(me,np.array(colors))
 obj=b.data.objects.new(name,me);c.objects.link(obj);obj.location=(X,Y,bottom)
def mass(c,name,X,Y,low,high,r,s,count):
 rock(c,name,X,Y,low,high,r,s)
 for i in range(count):
  a=i*math.tau/count+R(-.17,.17);k=R(.77,1.14)
  rock(c,name+' • buttress',X+r*k*math.cos(a),Y+s*k*math.sin(a),low,low+(high-low)*R(.46,.96),r*R(.26,.55),s*R(.29,.56))
for args in [('East crown',37,24,2,34,8,9,12),('East face',24,32,5,25,8,6,10),('Saddle',11,34,5,18,4,5,6),('West shoulder',-10,31,3,19,5,5,8),('West ridge',-26,34,4,23,8,6,11),('Orchard edge',-39,11,0,19,7,10,9),('East spur',36,-5,-2,19,7,10,10),('Gorge east',24,-28,-6,13,7,10,8),('Gorge west',-26,-31,-6,15,8,11,9)]:
 mass(walls,*args)
for args in [('Needle',-6,61,9,49,6,7,8),('Split summit',10,60,10,43,6,8,9),('High rim',32,56,8,39,10,9,9),('Northwest',-45,54,6,32,9,10,9),('Outer rim',55,8,1,29,9,13,9),('South divide',-36,-56,-5,25,10,9,9),('Southern bluff',34,-57,-6,21,12,8,10)]:
 mass(peaks,*args)
for d,h in [(18,3),(23,7),(28,11),(-5,.1)]:
 for sign in [-1,1]:
  for i in range(6):
   rock(ledges,'Cascade lip',course(d)+sign*((5 if d<0 else 2.6)+R(0,3)),d+R(-2,2),h-6,h+R(-.6,2.4),R(.55,1.65),R(.7,1.8))
for i in range(13):
 a=i*math.tau/13;rock(ledges,'Crossing',2.6*C(a),.3+3.4*S(a),-2.6,R(.33,1.08),R(.48,.97),R(.5,1))
for i in range(65):
 a=R(-18,31);side=random.choice([-1,1]);xx=course(a)+side*(np.interp(a,[-18,-9,0,9,16,21,26,32],[9,6,7,6,4,3,2.2,2.8])+R(-1.1,.6))
 if abs(a)<3:continue
 hh=grade(a)
 rock(ledges,'Bedrock',xx,a,hh-1.45,hh+R(.46,1.58),R(.32,1.35),R(.37,1.4))
for i in range(21):
 a=math.pi*i/20
 X=-48+15*C(a);Y=32+5*C(a);H=12+24*S(a)
 rock(peaks,'Wind arch',X,Y,H-6 if i not in (0,1,19,20) else 3,H+R(1,3),R(2,3.6),R(3,4.5))
def camera(name,pos,target,lens):
 cd=b.data.cameras.new(name);cam=b.data.objects.new(name,cd);views.objects.link(cam)
 cam.location=pos;cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cd.lens=lens
 return cam
hero=camera('Valley',(-2,-42,12),(-3,13,13),25)
aerial=camera('Basin',(-9,-41,61),(0,8,2),34)
overview=camera('Atlas',(94,-155,176),(0,8,8),35)
sun=b.data.lights.new('Afternoon','SUN');sun.energy=3.1;sun.angle=.15
light=b.data.objects.new('Afternoon',sun);views.objects.link(light);light.rotation_euler=(.49,-.64,-.1)
scene.world=b.data.worlds.new('Sky');scene.world.use_nodes=True
next(i for i in scene.world.node_tree.nodes if i.type=='BACKGROUND').inputs[0].default_value=(.57,.72,.94,1)
scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.max_bounces=2;scene.cycles.use_denoising=True
scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.camera=aerial
o.select_set(True);b.context.view_layer.objects.active=o
views.hide_select=True
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='VERTEX';sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH'
  rv=sp.region_3d;rv.view_location=(0,11,4);rv.view_distance=73;rv.view_rotation=aerial.rotation_euler.to_quaternion()
b.data.texts.load(__file__,internal=True).use_fake_user=True
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out/'Rice Land.blend'),compress=True)
for cam in [aerial,hero,overview]:
 scene.camera=cam;scene.render.filepath=str(out/(cam.name+'.png'));b.ops.render.render(write_still=True)
