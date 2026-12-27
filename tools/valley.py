"""Run in a fresh background Blender process. Units in metres."""
import bpy as b, numpy as np, random, math, sys
from pathlib import Path
from mathutils import Vector
from bl_ext.user_default.antlandscape.eroder import Grid
assert b.app.background
out=Path(__file__).resolve().parents[1]/'assets'/'terrain'/'Valley'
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
# Continuous uplands. Cut a gorge through the upper table, opening to a wide cultivated bowl.
def course(y):
 return np.interp(y,[-192,-58,-22,-6,0,6,11,16,22,28,35,43,55,70,192],[0,-5,1,0,0,.8,.45,-1.15,-2.6,-2.3,4.8,10,5,0,0])+smooth(50,112,A(y))*(15*S(.063*y)+8*S(.112*y))
def grade(t):
 return -.78+.015*t-3.4*smooth(-4,-6,t)+3.1*smooth(23.3,24.3,t)+3.4*smooth(27.1,28.1,t)+3.2*smooth(31,32.4,t)+3*smooth(38,40,t)+9*smooth(60,84,t)+7*smooth(100,143,t)-4*smooth(-84,-94,t)-3*smooth(-130,-145,t)
outer=smooth(47,85,M(A(x),A(y)))
bank=A(u-course(y))
side=smooth(-19,23,u)
rim=23.5+6.3*side+12*smooth(14,31,u)*smooth(0,25,w)+2.2*S(.036*u+.014*w)+1.1*C(.053*w)
rim+=smooth(80,158,bank)*(7+4.5*S(.058*u)*C(.045*w)+.53*S(.24*u)*C(.2*w))+.32*n*(1-outer*.85)
floor=grade(y)+2.23+.27*n+1.3*S(.1*w+.15*u)
width0=39-10*side+5*S(w*.084)+7*smooth(-18,-52,w)
# Three separate scarps lead onto sustained shoulders.
offset=bank-width0
bench=4.6+3.5*smooth(0,19,w)+2.9*side+.15*n
low=mix(floor,bench,smooth(-13,-4,offset))
low=mix(low,.47*rim+.12*n,smooth(-3,2,offset))
low=mix(low,rim,smooth(4,11,offset))
north=30+3.1*S(u*.098)+1.4*C(.15*u)+.23*n+10*smooth(10,28,u)
north=mix(north,rim,smooth(31,83,w))
# Recessed source ravine, garden and upper shelf
gorge=3.4+7*smooth(45,65,w)+5*smooth(54,74,w)+1.3*S(.073*w)**2
high=mix(grade(y)+1.75+.27*n,north,smooth(gorge,gorge+5,bank))
high=mix(high,rim,smooth(43,63,bank))
base=mix(low,high,smooth(24,34,w+.09*u))
base=mix(base,rim,smooth(49,65,bank))
base+=hill(-3,43,8,8,3)+smooth(80,139,A(w))*(.8*S(.085*u)+.58*n)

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
sites=[(-27,21,10.5,10,7),(-35,0,2.5,7,6),(-58,21,24,12,10),(-75,-20,22,14,12),(51,22,40,12,10),(63,-24,29,12,10),(22,47,34,10,7),(-23,48,27,10,8),(31,1,9,6,5),(-103,67,30,15,10),(94,58,39,14,11)]
for a,d,h,r,s0 in sites:
 q=((A(x-a)/r)**4+(A(y-d)/s0)**4)**.25
 shelf((q-1)*min(r,s0),h,4)
 pads=M(pads,smooth(1,.78,q))

# Local closed cubic contours, with a compacted crown and sloped riser.
support=np.zeros_like(x);weight=np.zeros_like(x);parcels=[]
def parcel(h,points,fade=.49,berm=.16):
 global fields
 P=np.array(points,float)
 xa,ya=P.min(axis=0)-fade-9;xb,yb=P.max(axis=0)+fade+9
 sl=np.s_[np.searchsorted(x[:,0],xa):np.searchsorted(x[:,0],xb),np.searchsorted(y[0],ya):np.searchsorted(y[0],yb)]
 X=x[sl]+.092*S(.77*y[sl]+.33*x[sl])+.042*n[sl]
 Y=y[sl]+.092*C(.69*x[sl]-.28*y[sl])+.038*n[sl]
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
# Contours traced in 930 x 523.125 image coordinates, back-projected to successive levels.
def inverse(px,py,h):
 c=C(np.deg2rad(54));sn=S(np.deg2rad(54));v=(py/1.5-174.375)/460
 depth=(43.53415081-h*.85)/(sn+v*c)
 return (-12.87128713+depth*(px/1.5-310)/460,-18.79038594+depth*(c-v*sn))
plots=[
(1.5,[(238,466),(252,392),(300,372),(353,350),(387,374),(391,453),(337,479),(283,552),(236,540)]),
(1.12,[(368,338),(431,350),(476,359),(507,402),(442,436),(415,542),(311,554),(336,490),(403,458),(397,375)]),
(1.26,[(434,475),(453,440),(485,440),(502,540),(432,549)]),
(1.86,[(194,309),(251,285),(308,321),(340,354),(310,369),(285,326),(234,313)]),
(1.66,[(270,284),(338,293),(371,316),(360,341),(307,315)]),
(2.03,[(285,263),(325,243),(374,246),(383,278),(347,274)]),
(1.38,[(388,271),(434,243),(473,260),(493,275),(470,302),(421,304)]),
(2.37,[(293,238),(321,220),(384,215),(449,195),(512,184),(524,231),(507,260),(470,246),(414,232),(377,245),(330,230)]),
(1.56,[(516,274),(530,226),(559,257),(548,277)]),
(1.99,[(542,226),(566,178),(588,229),(570,252)]),
(3.57,[(345,216),(393,183),(453,161),(484,153),(465,184),(402,205)]),
(1.19,[(550,309),(574,315),(573,342),(550,348)]),
(1.31,[(797,450),(823,419),(875,438),(886,475),(850,495),(811,487)]),
(1.6,[(815,335),(859,344),(927,358),(948,404),(898,438),(826,413)]),
(2.32,[(805,281),(840,274),(915,301),(941,356),(880,350),(839,332)]),
(3.3,[(760,211),(824,194),(857,217),(857,248),(926,286),(931,311),(860,279),(814,257),(780,248)]),
(4.4,[(844,184),(919,177),(1002,240),(965,276),(879,254)]),
(4.56,[(702,129),(748,153),(803,160),(831,179),(758,193),(724,167)]),
(5.9,[(717,112),(747,103),(800,125),(808,154),(757,149)]),
(6.4,[(791,101),(830,110),(843,140),(813,133)]),
(5.35,[(826,148),(870,146),(920,167),(873,178)]),
(3.6,[(944,303),(1029,283),(1114,321),(1067,366),(964,370)]),
(2.55,[(957,389),(1032,389),(1065,432),(975,480),(927,455)]),
(2,[(836,508),(936,475),(996,545),(903,592),(813,562)])]
for h,p in plots:parcel(h,[inverse(a,d,h) for a,d in p],.36,.124)
for a,d,side0,height in [(14,-56,1,-1.7),(-18,-74,-1,-2.1),(20,82,1,23.8),(-34,106,-1,25)]:
 for i in range(4):
  k=i*5.3
  points=[(a+side0*(k+p+.8*S(i+q*.22)),d+q+i*1.4) for p,q in [(1,-10+i),(5,-12+i),(7,-4),(5,3),(7,10),(4,13-i*.6),(1,9),(0,2),(2,-4)]]
  parcel(height+i*1.42,points,1.35,.23)

# Ease the hillside into each shelf before stamping the final crown
buffer=smooth(4.5,.4,-np.log(weight+1e-10)/2.4)
z=mix(z,support/M(weight,1e-10)-.23+.036*n,buffer*(1-pads))
for sl,q,h,fade,berm in parcels:
 f=smooth(fade,0,q)
 z[sl]=mix(z[sl],h+.012*n[sl]+berm*np.exp(-((q+.22)/.18)**2),f)
 fields[sl]=mix(fields[sl],smooth(-.11,-.36,q),f)
pads*=1-fields
# Graded travel corridors, preserved as ground only.
pre=z.copy()
routes=[
[(-8,0,1.1),(-11,4,1.3),(-16,6,1.65),(-24,9,2),(-32,8,2.23),(-35,4,2.5),(-35,0,2.5)],
[(-35,0,2.5),(-43,9,4.55),(-46,15,5.8),(-41,22,7.45),(-34,24,9.1),(-27,21,10.5)],
[(-27,21,10.5),(-27,29,10.8),(-38,34,13.1),(-46,42,15.3),(-56,43,17.4),(-65,36,19.6),(-68,27,21.5),(-58,21,24)],
[(-58,21,24),(-58,10,23.6),(-73,-4,23),(-75,-20,22)],
[(8,0,1.1),(13,-1.4,1.34),(18,-5,3),(24,-10,4.6),(29,-9,6),(31,-5,7.4),(31,1,9)],
[(31,1,9),(39,4,11),(43,-3,12),(43,-15,13.5),(40,-26,16),(44,-36,17.9),(56,-43,20.6),(68,-44,23),(75,-35,25.3),(72,-26,27),(63,-24,29)],
[(63,-24,29),(59,-15,31),(58,-5,33),(62,5,35.5),(60,14,38),(51,22,40)],
[(51,22,40),(43,31,39),(39,41,37),(30,48,35),(22,47,34)],
[(-58,21,24),(-80,19,24.5),(-77,49,25.6),(-53,57,26.4),(-23,48,27)]]
route=np.zeros_like(x)
# Grade each run by arc length, with a flat apron on arrival.
allD=np.full_like(x,1000);allH=np.zeros_like(x)
weightSum=np.zeros_like(x);heightSum=np.zeros_like(x)
W=np.zeros_like(x);T=np.zeros_like(x)
for line in routes:
 length=sum(np.hypot(e-a,f-d) for (a,d,h),(e,f,k) in zip(line,line[1:]))
 start=5.2 if line[0][:2] in [(a,d) for a,d,h,r,w0 in sites] else 0
 finish=5.2
 run=0
 for (a,d,h),(a1,d1,h1) in zip(line,line[1:]):
  seg=np.hypot(a1-a,d1-d)
  t0=np.clip(((x-a)*(a1-a)+(y-d)*(d1-d))/(seg**2),0,1)
  dist=np.hypot(x-a-t0*(a1-a),y-d-t0*(d1-d))
  H=mix(line[0][2],line[-1][2],np.clip((run+t0*seg-start)/(length-start-finish),0,1))
  influence=1/((2.4+dist**2)**2)
  weightSum+=influence
  heightSum+=influence*H
  # Gaussian fit in metres near bends and approaches
  for t1 in np.arange(.25,seg,.5):
   xx=a+(a1-a)*t1/seg;yy=d+(d1-d)*t1/seg
   box=np.s_[np.searchsorted(x[:,0],xx-6):np.searchsorted(x[:,0],xx+6),np.searchsorted(y[0],yy-6):np.searchsorted(y[0],yy+6)]
   local=np.exp(-((x[box]-xx)**2+(y[box]-yy)**2)/2.85)
   W[box]+=local
   T[box]+=local*mix(line[0][2],line[-1][2],np.clip((run+t1-start)/(length-start-finish),0,1))
  allH=np.where(dist<allD,H,allH);allD=D(allD,dist)
  run+=seg
def blur(a,r):
 for axis in (0,1):
  pad=[(0,0),(0,0)];pad[axis]=(r+1,r)
  cum=np.cumsum(np.pad(a,pad,mode='edge'),axis=axis,dtype=float)
  a=(np.take(cum,np.arange(N)+2*r+1,axis=axis)-np.take(cum,np.arange(N),axis=axis))/(2*r+1)
 return a
allH=mix(T/M(W,1e-10),heightSum/weightSum,smooth(1.3,3.8,allD))
route=smooth(1.07,.78,allD)
# Keep steeper cuts confined to the uphill side of a bench.
blend=smooth(3.1+D(blur(A(allH-z),12)*1.05,10),1.09,allD)
z=mix(z,allH,blend*(1-fields*smooth(1.10,1.65,allD)))
fields*=smooth(.56,.74,allD)
for a,d,h,r,s0 in sites:
 q=M(A(x-a)/3.25,A(y-d)/2.22)
 z=mix(z,h,smooth(1.45,1,q))
graded=z.copy()
t=y+.43*S(x*1.4)+.13*n
width=np.interp(y,[-72,-38,-18,-9,0,9,16,21,26,32,48,72],[4,6,9,6,6.6,5.7,4.6,3.25,2.3,2.8,2,3])
width+=smooth(54,96,A(y))*(4+2*C(.13*y))
dist=A(x-course(y))+.36*S(w*1.04+u*.5)+.15*n-width
dist=D(dist,(oval(8,46,5,6)-1)*7)
bed=grade(t)+.085*n+.24*S(.83*u)*C(.79*w)+.63*smooth(-2.5,.3,dist)
cut=smooth(1.23+outer*3,-.25,dist)*smooth(.93,1.66,allD)
z=mix(z,bed,cut)
isle=((A((x+.22*S(y*1.7)+.05*n)/2.8)**2.7+A((y-.3+.2*C(x*2))/3.35)**2.7)**(1/2.7)-1)*2.7
z=mix(z,1.05+.045*n*smooth(-.9,-.4,isle),smooth(1.35,-.45,isle))
river=cut*smooth(-.25,1.3,isle)
fields*=1-cut
pads=M(pads,smooth(-.25,-1,isle))
assert np.isfinite(z).all()
def coords(h):return np.stack([x*XY,y*XY,h*Z],axis=-1).astype('f').ravel()
mesh.vertices.foreach_set('co',coords(base));mesh.update()
prev=None
for name,h in [('Source • ANT ridges + valley',base),('01 • Hydraulic + talus',eroded),('02 • Paddies + benches',pre),('03 • Walking grades',graded),('04 • Channel + crossing',z)]:
 k=o.shape_key_add(name=name,from_mix=False);k.data.foreach_set('co',coords(h))
 if prev:k.relative_key=prev;k.value=1
 prev=k
slope=np.arctan(np.hypot(*np.gradient(z*Z,x[:,0]*XY,y[0,:]*XY)))*2/np.pi
def norm(a):return (a-a.min())/(a.max()-a.min()+1e-7)
for name,a in dict(slope=slope,elevation=norm(z),paddies=fields,corridor=route,bench=pads,channel=river,sediment=norm(g.sediment),scour=norm(M(g.scour,0)),flow=norm(g.flowrate)).items():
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
paint(mesh,col*(1+.047*n+.09*S(u*.45+w*.21))[...,None])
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
bias=mathop('MULTIPLY_ADD',-540,540,joint,.31);bias.inputs[2].default_value=.65
grain=mathop('MULTIPLY_ADD',-1040,-300,tex0,1.40);grain.inputs[2].default_value=.24
product=mathop('MULTIPLY',-280,545,bias,1);wire(grain,0,product,1)
mult=node('MixRGB',-55,540);mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1
wire(color0,0,mult,1);wire(product,0,mult,2);wire(mult,0,b0,'Base Color')
micro=node('Bump',-40,-125);micro.inputs['Distance'].default_value=.14;micro.inputs['Strength'].default_value=.65
wire(joint,0,micro,'Height');wire(bn,0,micro,'Normal');wire(micro,0,b0,'Normal')
b0.location=(210,400)
next(nd for nd in sn if nd.type=='OUTPUT_MATERIAL').location=(530,410)
mesh.materials.append(stone)
faces=np.empty(len(mesh.polygons)*4,np.int32)
mesh.polygons.foreach_get('vertices',faces)
faceSlope=slope.ravel()[faces.reshape(-1,4)].mean(axis=1)
mesh.polygons.foreach_set('material_index',(faceSlope>.53).astype(np.int32))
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
# Edge outcrops, kept below or just above the continuous rim.
for a,d,r,s0,h in [(-17,32,5,4,23),(-11,32,4,4,27),(8,32,5,4,30),(16,32,5,4,32),(26,31,6,4,39),(33,27,5,6,44),(39,14,4,6,35),(-46,-13,4,6,21)]:
 mass(walls,'Rim',a,d,4,h,r,s0,6)
for i in range(32):
 a=R(-34,-17);d=15.5+.75*S(a*.65)
 rock(walls,'Village ledge',a,d,.1,R(9.35,10.55),R(.65,1.66),R(.61,1.1))
for d,h in [(23.3,3),(27.1,6),(31,9),(-5,.1)]:
 for sign in [-1,1]:
  for i in range(5):
   rock(ledges,'Cascade lip',course(d)+sign*((5 if d<0 else 2.6)+R(0,2)),d+R(-2,2),h-5,h+R(-.6,1.1),R(.55,1.2),R(.7,1.45))

for i in range(46):
 a=R(10,35);d=25.6+1.4*S(.47*a)
 rock(walls,'East break',a,d,4,27+12*smooth(13,30,a)+R(-3,1),R(1.65,3.4),R(1.45,3.1))
for i in range(20):
 a=R(-21,-13)
 rock(walls,'Back wall',a,R(29,33),5,R(19,26),R(1.5,3),R(1.1,2))
# Additional broken ledges on the valley wall
for i in range(19):
 a=R(-16,-5);d=R(30.8,33.2)
 rock(walls,'Rear ledge',a,d,8,R(19,27),R(1.25,2.5),R(1.05,2))
for i in range(13):
 a=i*math.tau/13;rock(ledges,'Crossing',2.6*C(a),.3+3.4*S(a),-2.6,R(.33,1.08),R(.48,.97),R(.5,1))
for i in range(65):
 a=R(-18,31);side=random.choice([-1,1]);xx=course(a)+side*(np.interp(a,[-18,-9,0,9,16,21,26,32],[9,6,7,6,4,3,2.2,2.8])+R(-1.1,.6))
 if abs(a)<3:continue
 hh=grade(a)
 rock(ledges,'Bedrock',xx,a,hh-1.45,hh+R(.46,1.58),R(.32,1.35),R(.37,1.4))
# Only the distant formations break the tableland.
for a,d,h in [(-106,103,35),(-131,-87,47),(124,-95,51),(98,143,49),(-76,128,32)]:
 mass(peaks,'Far escarpment',a,d,14,h,12,9,7)

def camera(name,pos,target,lens):
 cd=b.data.cameras.new(name);cam=b.data.objects.new(name,cd);views.objects.link(cam)
 cd.clip_end=5000;cam.location=Vector(pos)*XY;cam.rotation_euler=(Vector(target)*XY-cam.location).to_track_quat('-Z','Y').to_euler();cd.lens=lens
 return cam
def match(name,f,pitch,scale,anchor,frame):
 c=C(np.deg2rad(pitch));sn=S(np.deg2rad(pitch))
 a,d=anchor; X=-(a-310)/scale;Y=-(f*c-(d-174.375)*sn)/scale;H=.89+(f*sn+(d-174.375)*c)/scale
 cam=camera(name,(X,Y,H),(X,Y+c,H-sn),36*f/620)
 path=Path.home()/'Downloads'/'Rice Land'/'Frames'/('frame_%03d.jpg'%frame)
 if path.exists():
  img=b.data.images.load(str(path));img.pack()
  bg=cam.data.background_images.new();bg.image=img;bg.display_depth='FRONT';bg.alpha=.44
  cam.data.show_background_images=False
 return cam
hero=match('Valley',324,10,7,(368,253),5)
aerial=match('Basin',460,54,10.1,(440,274),28)
overview=camera('Atlas',(244,-358,490),(0,0,10),29)
detail=camera("Shoulders",(-72,-109,99),(0,13,9),34)

sun=b.data.lights.new('Afternoon','SUN');sun.energy=4.25;sun.angle=.15
light=b.data.objects.new('Afternoon',sun);views.objects.link(light);light.rotation_euler=(.59,-.72,-.22)
scene.world=b.data.worlds.new('Sky');scene.world.use_nodes=True
next(i for i in scene.world.node_tree.nodes if i.type=='BACKGROUND').inputs[0].default_value=(.39,.55,.74,1)
scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.max_bounces=2;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.camera=aerial
o.select_set(True);b.context.view_layer.objects.active=o
views.hide_select=True
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='VERTEX';sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH'
  rv=sp.region_3d;sp.clip_end=5000;rv.view_location=(0,31,28);rv.view_distance=346;rv.view_rotation=detail.rotation_euler.to_quaternion()
b.data.texts.load(__file__,internal=True).use_fake_user=True
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out/'Rice Land - Valley.blend'),compress=True)
for cam in [aerial,hero,detail,overview]:
 scene.camera=cam;scene.render.filepath=str(out/(cam.name+'.png'));b.ops.render.render(write_still=True)
