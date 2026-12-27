"""Run in a fresh background Blender process. Units in metres."""
import bpy as b, numpy as np, random, math, sys
from pathlib import Path
from mathutils import Vector
from bl_ext.user_default.antlandscape.eroder import Grid
assert b.app.background
out=Path(__file__).resolve().parents[1]/'assets'/'terrain'/'Highlands'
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
XY=3; Z=2.55
N=1281; L=160; dx=L/(N-1)
random.seed(173);np.random.seed(173)
b.ops.mesh.landscape_add(refresh=True,subdivision_x=N,subdivision_y=N,mesh_size_x=L,mesh_size_y=L,noise_type='ridged_multi_fractal',noise_size=10,noise_depth=6,edge_falloff='0',random_seed=17,height=2,minimum=-10,maximum=10)
ant=b.context.object
v=np.empty(3*N*N,np.float32);ant.data.vertices.foreach_get('co',v)
x,y,n=v.reshape(N,N,3).transpose(2,0,1)
def spread(t):
 return t+np.sign(t)*112*(np.maximum(0,np.abs(t)-38)/42)**2
x=spread(x);y=spread(y)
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
# North catchment, outlying ranges, south floodplain
def course(y):
 return smooth(2,10,A(y))*(2.35*S(y*.19)+1.3*S(y*.085))+3.8*S(.29*y)*smooth(25,48,y)+smooth(55,109,A(y))*(19*S(y*.063)+9*S(.112*y))
def grade(t):
 return -.78+.015*t-3.4*smooth(-4,-6,t)+3.1*smooth(18,19,t)+4.1*smooth(23,24,t)+4.3*smooth(28,29,t)+4*smooth(52,65,t)+6*smooth(95,114,t)-4*smooth(-84,-94,t)-3*smooth(-130,-145,t)
outer=smooth(47,85,M(A(x),A(y)))
bank=A(u-course(y))
mountains=0
for a,d,r,s,h in [(-94,80,42,47,32),(86,73,39,33,35),(120,128,62,44,50),(-100,-70,61,43,39),(86,-55,37,50,31),(120,-118,52,52,35),(-62,-135,39,33,24),(-60,163,51,40,36),(-158,4,39,74,48),(168,12,44,70,47),(-169,-146,48,47,37),(45,170,41,54,29)]:
 mountains+=hill(a,d,r,s,h)
# Resample the A.N.T. detail in world space to keep outer ridges isotropic.
ii=np.abs(1280-(((x+80+3*S(.14*y))*5.8).astype(int)%2560))
jj=np.abs(1280-(((y+80+3*C(.13*x))*5.8).astype(int)%2560))
rolling=np.tanh(n[ii,jj]*.69)
for i in range(7):
 rolling=(4*rolling+np.roll(rolling,1,0)+np.roll(rolling,-1,0)+np.roll(rolling,1,1)+np.roll(rolling,-1,1))/8
outerbase=mix(grade(y),5+.085*y,smooth(9,37,bank))+2.3+smooth(7,48,bank)*(6+3*S(.087*u+.047*w)+2*C(.088*w)+mountains*(.80+.078*rolling)+2*rolling)+.39*rolling
base=mix(base,outerbase,outer)
g=Grid(N);g.rainmap=None;g.center=((base+30)/dx).astype(np.float32)
for i in range(18):
 g.rivergeneration(.075,.55,False,1.2,.32,.33,1,.14,0,0,0,0,False)
 g.flow(1,.3,.65,1,False)
 g.avalanche(.68,5,.8,False)
eroded=mix(base,g.center*dx-30,smooth(187,162,M(A(x),A(y))))
print('Erosion RMS',np.std(eroded-base),flush=True)
# Grade the shelves independently of the fall line.
z=eroded.copy();fields=0; pads=0
def shelf(dist,height,fade,rim=0):
 global z
 z=mix(z,height+.025*n+rim*np.exp(-((dist+.27)/.21)**2),smooth(fade,-.08,dist))
for a,d,r,s,h in [(-21,21,8,6,8),(-30,12,7,6,6.3),(-28,-1,6,6,4.1),(-16,43,10,8,13),(18,44,8,8,13.6)]:
 q=oval(a,d,r,s,3.2)
 shelf((q-1)*s,h,3.7);pads=M(pads,smooth(1,.74,q))
# Local closed cubic contours, with a compacted crown and sloped riser.
support=np.zeros_like(x);weight=np.zeros_like(x);parcels=[]
def parcel(h,points,fade=.49,berm=.16):
 global fields
 P=np.array(points,float)
 xa,ya=P.min(axis=0)-fade-9;xb,yb=P.max(axis=0)+fade+9
 sl=np.s_[np.searchsorted(x[:,0],xa):np.searchsorted(x[:,0],xb),np.searchsorted(y[0],ya):np.searchsorted(y[0],yb)]
 X=x[sl]+.24*S(.77*y[sl]+.33*x[sl])+.042*n[sl]
 Y=y[sl]+.24*C(.69*x[sl]-.28*y[sl])+.038*n[sl]
 line=[]
 for i,p in enumerate(P):
  a=P[i-1];q=P[(i+1)%len(P)];d=P[(i+2)%len(P)]
  for t0 in np.arange(8)/8:
   line.append(p+.5*t0*(q-a+t0*(2*a-5*p+4*q-d+t0*(3*p-a-3*q+d))))
 inside=np.zeros(X.shape,bool);dist=np.full_like(X,1e5)
 for i,(a,b0) in enumerate(line):
  c,d=line[i-1];ex=c-a;ey=d-b0
  t0=np.clip(((X-a)*ex+(Y-b0)*ey)/(ex*ex+ey*ey),0,1)
  dist=D(dist,(X-a-t0*ex)**2+(Y-b0-t0*ey)**2)
  if abs(ey)>1e-9:inside^=((Y>b0)!=(Y>d))&(X<a+ex*(Y-b0)/ey)
 q=np.where(inside,-1,1)*np.sqrt(dist)
 d0=M(q,0)
 wt=np.exp(-d0*2.4)
 support[sl]+=wt*h;weight[sl]+=wt
 parcels.append((sl,q,h,fade,berm))
fields=np.zeros_like(x)
# West bank, separate leaf-shaped plots and breaks for paths
west=[
(1.12,[(-9,-11),(-14,-13),(-19,-10),(-18,-5),(-14,-3),(-9,-4)]),
(1.55,[(-19,-9),(-24,-7),(-25,-3),(-21,1),(-16,1),(-14,-2),(-19,-5)]),
(1.06,[(-8,-3),(-13,-2),(-15,1),(-20,2),(-18,5),(-13,4),(-9,5),(-7,2)]),
(2.42,[(-24,2),(-21,3),(-17,6),(-13,5),(-12,8),(-16,10),(-21,8)]),
(1.34,[(-7,5),(-11,6),(-10,10),(-5,11),(-3,8)]),
(2.05,[(-11,9),(-14,11),(-12,14),(-8,14),(-5,15),(-4,12),(-8,11)]),
(3.18,[(-19,10),(-16,11),(-14,15),(-10,16),(-11,19),(-16,17),(-21,14)]),
(2.54,[(-8,16),(-4,16),(-4,20),(-7,22),(-10,20)])]
east=[
(1.22,[(9,-10),(14,-13),(18,-10),(16,-6),(12,-5),(8,-6)]),
(1.36,[(7,-4),(12,-4),(16,-5),(14,0),(11,2),(8,1)]),
(1.04,[(9,3),(14,2),(16,6),(12,10),(10,8)]),
(1.28,[(8,10),(12,11),(9,15),(5,18),(5,14)]),
(2.34,[(18,-10),(22,-8),(22,-3),(19,1),(17,4),(15,2),(17,-3)]),
(2.16,[(18,4),(19,9),(14,12),(11,16),(6,20),(8,17),(13,11)]),
(3.38,[(23,-6),(26,-3),(25,4),(21,10),(17,13),(14,17),(9,20),(9,18),(15,13),(20,8),(20,2)]),
(4.52,[(26,0),(29,3),(28,9),(24,12),(18,16),(15,20),(11,21),(15,17),(18,13),(24,7)]),
(5.68,[(29,8),(31,13),(27,16),(21,19),(17,23),(15,22),(19,16),(25,13)]),
(6.89,[(30,15),(29,20),(24,23),(19,24),(22,20)])]
for h,p in west+east:parcel(h,p)
# Additional fan-shaped hillside terraces in three outlying valleys
for a,d,side,height in [(-8,50,-1,13.7),(13,-56,1,-1.7),(-17,-74,-1,-2.1),(19,82,1,18.8),(-32,106,-1,22)]:
 for i in range(5):
  k=i*5.3
  points=[(a+side*(k+p+.8*S(i+q*.22)),d+q+i*1.4) for p,q in [(1,-10+i),(5,-12+i),(7,-4),(5,3),(7,10),(4,13-i*.6),(1,9),(0,2),(2,-4)]]
  parcel(height+i*1.42,points,1.35,.23)
# Ease the hillside into each shelf before stamping the final crown
buffer=smooth(6.3,.4,-np.log(weight+1e-10)/2.4)
z=mix(z,support/M(weight,1e-10)-.23+.036*n,buffer*(1-pads))
for sl,q,h,fade,berm in parcels:
 f=smooth(fade,0,q)
 z[sl]=mix(z[sl],h+.012*n[sl]+berm*np.exp(-((q+.22)/.18)**2),f)
 fields[sl]=mix(fields[sl],smooth(-.18,-.58,q),f)
pads*=1-fields
graded=z.copy()
t=y+.43*S(x*1.4)+.13*n
width=np.interp(y,[-72,-38,-18,-9,0,9,16,21,26,32,48,72],[4,6,9,6,7,6,4,3,2.2,2.8,2,3])
width+=smooth(54,96,A(y))*(4+2*C(.13*y))
dist=A(x-course(y))+.36*S(w*1.04+u*.5)+.15*n-width
dist=D(dist,(oval(1,42,8,7)-1)*7)
bed=grade(t)+.085*n+.24*S(.83*u)*C(.79*w)+.63*smooth(-2.5,.3,dist)
cut=smooth(1.62+outer*3,-.25,dist)
z=mix(z,bed,cut)
isle=((A((x+.22*S(y*1.7)+.05*n)/2.8)**2.7+A((y-.3+.2*C(x*2))/3.35)**2.7)**(1/2.7)-1)*2.7
z=mix(z,1.05+.045*n,smooth(1.35,-.45,isle))
river=cut*smooth(-.25,1.3,isle)
fields*=1-cut
pads=M(pads,smooth(-.25,-1,isle))
assert np.isfinite(z).all()
def coords(h):return np.stack([x*XY,y*XY,h*Z],axis=-1).astype('f').ravel()
mesh.vertices.foreach_set('co',coords(base));mesh.update()
prev=None
for name,h in [('Source • ANT ridges + valley',base),('01 • Hydraulic + talus',eroded),('02 • Paddies + benches',graded),('03 • Channel + crossing',z)]:
 k=o.shape_key_add(name=name,from_mix=False);k.data.foreach_set('co',coords(h))
 if prev:k.relative_key=prev;k.value=1
 prev=k
slope=np.arctan(np.hypot(*np.gradient(z*Z,x[:,0]*XY,y[0,:]*XY)))*2/np.pi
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
col=np.full((*z.shape,3),[.18,.31,.145])
for a,c in [(pads,[.52,.43,.31]),(fields,[.73,.455,.10]),(river,[.18,.32,.34]),(smooth(.32,.68,slope),[.42,.40,.36])]:
 col=mix(col,c,a[...,None])
paint(mesh,col*(1+.086*n+.09*S(u*.45+w*.21))[...,None])
R=random.uniform
from mathutils.noise import noise
# Relief shading is for inspection. All major fissures and ledges are mesh features.
def link(a,i,b0,j):mat.node_tree.links.new(a.outputs[i],b0.inputs[j])
tc=nodes.new('ShaderNodeTexCoord');tc.location=(-1100,-160)
tex=nodes.new('ShaderNodeTexNoise');tex.location=(-860,-160)
link(tc,'Object',tex,'Vector')
tex.inputs['Scale'].default_value=1.12;tex.inputs['Detail'].default_value=5.5
bump=nodes.new('ShaderNodeBump');bump.location=(-300,-180)
bump.inputs['Distance'].default_value=.32;bump.inputs['Strength'].default_value=.48
link(tex,'Fac',bump,'Height');link(bump,'Normal',bs,'Normal')
stone=mat.copy();stone.name='Limestone • fracture study'
sn=stone.node_tree.nodes
def node(kind,x0,y0):
 nd=sn.new('ShaderNode'+kind);nd.location=(x0,y0);return nd
def wire(a,i,b0,j):stone.node_tree.links.new(a.outputs[i],b0.inputs[j])
def mathop(op,x0,y0,src,val):
 m=node('Math',x0,y0);m.operation=op;wire(src,0,m,0);m.inputs[1].default_value=val;return m
b0=next(nd for nd in sn if nd.type=='BSDF_PRINCIPLED')
color0=next(nd for nd in sn if nd.type=='VERTEX_COLOR')
bn=next(nd for nd in sn if nd.type=='BUMP')
tex0=next(nd for nd in sn if nd.type=='TEX_NOISE')
coord=next(nd for nd in sn if nd.type=='TEX_COORD')
coord.location=(-2000,-220);tex0.location=(-1700,-420)
tex0.inputs['Scale'].default_value=.76
stretch=node('VectorMath',-1650,490);stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(.34,.34,.15)
wire(coord,'Object',stretch,0)
jitter=node('VectorMath',-1400,50);jitter.operation='SCALE';jitter.inputs['Scale'].default_value=.44
wire(tex0,'Color',jitter,0)
warp=node('VectorMath',-1190,470);warp.operation='ADD'
wire(stretch,0,warp,0);wire(jitter,0,warp,1)
vor=node('TexVoronoi',-980,485);vor.feature='DISTANCE_TO_EDGE';vor.inputs['Scale'].default_value=1
wire(warp,0,vor,'Vector')
joint=mathop('MULTIPLY',-740,470,vor,12);joint.use_clamp=True
bias=mathop('MULTIPLY_ADD',-540,540,joint,.44);bias.inputs[2].default_value=.52
grain=mathop('MULTIPLY_ADD',-1040,-300,tex0,1.78);grain.inputs[2].default_value=.06
product=mathop('MULTIPLY',-280,545,bias,1);wire(grain,0,product,1)
mult=node('MixRGB',-55,540);mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1
wire(color0,0,mult,1);wire(product,0,mult,2);wire(mult,0,b0,'Base Color')
micro=node('Bump',-40,-125);micro.inputs['Distance'].default_value=.14;micro.inputs['Strength'].default_value=.65
wire(joint,0,micro,'Height');wire(bn,0,micro,'Normal');wire(micro,0,b0,'Normal')
b0.location=(210,400)
next(nd for nd in sn if nd.type=='OUTPUT_MATERIAL').location=(530,410)
def rock(c,name,X,Y,bottom,top,r,s,tilt=0):
 h=top-bottom
 large=max(r,s)>4.5
 m,l=(64,51) if large else ((40,31) if max(r,s)>1.75 else (20,14))
 theta=np.arange(m)[None,:]*math.tau/m
 f=np.linspace(0,1,l)[:,None]
 phase=R(0,6.28)
 # Adjacent planar joints bound an irregular section, skewed with elevation.
 P=C(theta);Q=S(theta);radius=5
 sides=random.randint(6,10)
 for i in range(sides):
  a=phase+i*math.tau/sides+R(-.23,.23)
  radius=D(radius,(R(.71,1.11)+R(-.29,.24)*f)/M(.08,C(theta-a)))
 rise=R(.45,.77);end=R(.68,.92)
 k=radius*(1.35-R(.23,.42)*smooth(0,rise,f)-(1-end)*smooth(rise,1.05,f))
 k*=1+.055*S(theta*5+phase+f*2)+.04*C(theta*11+phase+f)
 # Deep near-vertical slots, and partial bedding planes with different dip.
 shadow=np.ones_like(k)
 for i in range(4):
  a=R(0,6.28)+f*R(-.4,.4)
  crack=np.exp((C(theta-a)-1)*R(115,320))*smooth(-.1,.3,f)
  k-=R(.07,.19)*crack;shadow-=.32*crack
 for i in range(random.randint(2,4)):
  v0=f+R(-.11,.11)*P+.025*S(3*theta+phase)-R(.23,.92)
  weight=.5+.5*C(theta+R(0,6))
  k+=weight*(R(-.19,.06)*smooth(-.03,.04,v0)-.075*np.exp(-(v0/.022)**2))
  shadow-=.24*weight*np.exp(-(v0/.03)**2)
 k*=1-.26*smooth(.925,1.02,f)
 xx=r*(k*P+(tilt+R(-.27,.27))*f);yy=s*(k*Q+R(-.32,.32)*f)
 zz=h*f+min(r,h*.42)*(.16*C(theta+phase)+.073*S(3*theta+phase)+.032*C(theta*6+f*3))
 rough=np.array([noise((.46*a,.46*b0,.19*d))+.38*noise((1.32*a,1.32*b0,.82*d))+.16*noise((3*a,3*b0,2*d)) for a,b0,d in zip((X+xx).flat,(Y+yy).flat,(bottom+zz).flat)]).reshape(k.shape)
 amp=min(.96,r*.15)
 xx+=amp*P*rough;yy+=amp*Q*rough;zz+=amp*rough*.25
 V=np.stack([xx*XY,yy*XY,zz*Z],axis=2).reshape(-1,3)
 V=np.vstack((V,V[-m:].mean(axis=0)+[0,0,.35*amp*Z]))
 I=np.arange(m*(l-1));J=I+1-(I%m==m-1)*m
 F=np.stack([I,J,J+m,I+m],axis=1).tolist()
 F.append(list(reversed(range(m))))
 F.extend([[(l-1)*m+i,(l-1)*m+(i+1)%m,l*m] for i in range(m)])
 me=b.data.meshes.new(name);me.from_pydata(V.tolist(),[],F);me.update()
 shadow*=R(.8,1.1)*(.87+.29*rough+.085*S(zz*2+.3*xx)+.13*f)
 col=shadow[:,:,None]*mix(np.array([.46,.425,.366]),np.array([.235,.335,.155]),smooth(.92,1,f)[:,:,None])
 paint(me,np.vstack([col.reshape(-1,3),col[-1].mean(axis=0)]))
 me.materials[0]=stone;me.set_sharp_from_angle(angle=math.radians(32))
 obj=b.data.objects.new(name,me);c.objects.link(obj);obj.location=(X*XY,Y*XY,bottom*Z)
def mass(c,name,X,Y,low,high,r,s,count):
 rock(c,name,X,Y,low,high,r,s)
 phase=R(0,6)
 for i in range(count):
  a=i*math.tau/count+R(-.18,.18);k=R(.68,1.12)
  xx=X+r*k*math.cos(a);yy=Y+s*k*math.sin(a)
  top=low+(high-low)*(.59+.18*C(a+phase)+R(-.18,.19))
  rock(c,name+' • shoulder',xx,yy,low,top,r*R(.25,.56),s*R(.28,.59))
  if i%2==0:
   rock(c,name+' • scree',xx+r*.25*C(a),yy+s*.23*S(a),low,low+(top-low)*R(.28,.64),r*R(.19,.48),s*R(.19,.46))
for i,(a,d,h) in enumerate([(-94,80,68),(86,73,71),(120,128,94),(-100,-70,61),(86,-55,53),(120,-118,67),(-62,-135,36),(-60,163,82),(-158,4,74),(168,12,78),(-169,-146,63),(45,170,72)]):
 mass(peaks,'Range %02d'%i,a,d,grade(d)+3,h,R(10,20),R(10,20),7)
for args in [('East crown',37,24,2,41,8,9,12),('East face',24,32,5,30,8,6,10),('Saddle',11,34,5,18,4,5,6),('West shoulder',-10,31,3,19,5,5,8),('West ridge',-26,34,4,23,8,6,11),('Orchard edge',-39,11,0,19,7,10,9),('East spur',36,-5,-2,19,7,10,10),('Gorge east',24,-28,-6,13,7,10,8),('Gorge west',-26,-31,-6,15,8,11,9)]:
 mass(walls,*args)
for args in [('Needle',-6,61,9,39,7,8,8),('Split summit',10,60,10,35,7,8,9),('High rim',32,56,8,39,10,9,9),('Northwest',-45,54,6,32,9,10,9),('Outer rim',55,8,1,29,9,13,9),('South divide',-36,-56,-5,25,10,9,9),('Southern bluff',34,-57,-6,21,12,8,10)]:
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
for i in range(17):
 a=-32+i*1.47
 d=float(np.interp(a,[-32,-26,-23,-18,-13,-8],[6,6,10,15,20,24]))+.48*C(a*.97)
 rock(walls,'West scarp',a,d,-1,6.3+1.28*C(a*.42)+R(-.55,.56),R(1.22,2.4),R(.95,2.35))
for i in range(21):
 a=math.pi*i/20
 X=-48+15*C(a);Y=32+5*C(a);H=12+24*S(a)
 rock(peaks,'Wind arch',X,Y,H-6 if i not in (0,1,19,20) else 3,H+R(1,3),R(2,3.6),R(3,4.5))
def camera(name,pos,target,lens):
 cd=b.data.cameras.new(name);cam=b.data.objects.new(name,cd);views.objects.link(cam)
 cd.clip_end=5000;cam.location=Vector(pos)*XY;cam.rotation_euler=(Vector(target)*XY-cam.location).to_track_quat('-Z','Y').to_euler();cd.lens=lens
 return cam
hero=camera('Valley',(-3,-43,13),(-5,13,9),27)
aerial=camera('Basin',(-9,-41,61),(0,8,2),34)
overview=camera('Atlas',(244,-358,490),(0,0,10),33)
detail=camera("Escarpment",(-4,-1,8),(21,31,13),34)
sun=b.data.lights.new('Afternoon','SUN');sun.energy=4.25;sun.angle=.15
light=b.data.objects.new('Afternoon',sun);views.objects.link(light);light.rotation_euler=(.59,-.72,-.22)
scene.world=b.data.worlds.new('Sky');scene.world.use_nodes=True
next(i for i in scene.world.node_tree.nodes if i.type=='BACKGROUND').inputs[0].default_value=(.31,.43,.62,1)
scene.render.engine='CYCLES';scene.cycles.samples=7;scene.cycles.max_bounces=2;scene.cycles.use_denoising=True
scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.camera=aerial
o.select_set(True);b.context.view_layer.objects.active=o
views.hide_select=True
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='VERTEX';sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH'
  rv=sp.region_3d;sp.clip_end=5000;rv.view_location=(0,31,12);rv.view_distance=247;rv.view_rotation=aerial.rotation_euler.to_quaternion()
b.data.texts.load(__file__,internal=True).use_fake_user=True
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out/'Rice Land - Highlands.blend'),compress=True)
for cam in [aerial,hero,overview,detail]:
 scene.camera=cam;scene.render.filepath=str(out/(cam.name+'.png'));b.ops.render.render(write_still=True)
