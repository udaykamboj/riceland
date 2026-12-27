import bpy as b,numpy as np,ast
from mathutils import Vector
from pathlib import Path
s=b.context.scene;dg=b.context.evaluated_depsgraph_get()
o=next(i for i in s.objects if i.type=='MESH' and i.data.shape_keys)
m=o.evaluated_get(dg).data
a=np.empty(1281*1281*3,'f');m.vertices.foreach_get('co',a)
X,Y,Z=a.reshape(1281,1281,3).transpose(2,0,1)
def attr(name):
 a=np.empty(X.size,'f');m.attributes[name].data.foreach_get('value',a);return a.reshape(X.shape)
def camera(name):
 global p,dx,dy,v
 cam=b.data.objects[name];p=cam.location
 f=cam.data.lens*930/36
 dx,dy,v=[cam.matrix_world.to_quaternion()@Vector(q) for q in [(1/f,0,0),(0,-1/f,0),(0,0,-1)]]
def hit(u,j):
 ok,loc,_,i,obj,_=s.ray_cast(dg,p,v+dx*(u-465)+dy*(j-261.5625))
 return obj,loc
camera('Valley')
def log(label,vals):
 print(label, 'mean absolute offset',round(np.mean(np.abs(vals)),2),'px  n',len(vals),'  max',round(np.max(np.abs(vals)),2))
ridge=[(370,170),(417,153),(458,149),(497,146),(538,149),(568,148),(599,118),(627,75),(657,59),(696,63),(722,71),(757,79),(780,90),(803,115)]
errs=[]
for u,j in ridge:
 lo=0;hi=260
 for _ in range(9):
  mid=(lo+hi)*.5
  if hit(u,mid)[0]:hi=mid
  else:lo=mid
 print('rim',u,j,round(hi),round(hi-j),hit(u,hi+1)[0].name,tuple(round(c/3,1) for c in hit(u,hi+1)[1]))
 errs.append(hi-j)
log('Skyline',errs)
camera('Basin')
# Project the 50 percent contours using interpolated mesh coordinates
from bpy_extras.object_utils import world_to_camera_view
def contour(key):
 vals=attr(key);pts=[]
 for dim in (0,1):
  for i,j in zip(*np.where(np.diff((vals>.5).astype(int),axis=dim)!=0)):
   if abs(X[i,j])>125 or abs(Y[i,j])>110:continue
   k,l=i+(dim==0),j+(dim==1)
   t=(.5-vals[i,j])/(vals[k,l]-vals[i,j])
   pos=Vector([q[i,j]*(1-t)+q[k,l]*t for q in (X,Y,Z)])
   u,w,_=world_to_camera_view(s,b.data.objects['Basin'],pos)
   pts.append((930*u,523.125*(1-w)))
 return np.array(pts)
river=contour('channel')
# Hand-picked bank samples, at 930 pixels wide
errs=[]
for row,left,right in [(139,557,610),(159,565,631),(185,579,655),(205,588,697),(230,601,746),(254,595,768),(279,586,788),(310,613,781),(335,585,781),(359,553,789),(389,549,778),(416,559,758),(452,555,752),(485,567,725)]:
 pts=river[abs(river[:,1]-row)<2.5,0]
 if len(pts):
  vals=[min(pts)-left,max(pts)-right];errs+=vals
  print('bank',row,round(min(pts)),round(max(pts)),[round(q) for q in vals])
log('Banks',errs)
fields=contour('paddies');errs=[]
for node in ast.parse(Path('tools/valley.py').read_text()).body:
 if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None)=='plots':plots=ast.literal_eval(node.value)
for h,poly in plots:
 offsets=[]
 for u,j in poly:
  if u<930 and j<523:
   d=np.hypot(fields[:,0]-u,fields[:,1]-j);offsets.append(min(d))
   if min(d)>3:print("residual",u,j,h,fields[np.argmin(d)])
 if offsets:print('field',poly[0],round(np.mean(offsets),1),round(max(offsets),1))
 errs+=offsets
log('Plot edges',errs)
