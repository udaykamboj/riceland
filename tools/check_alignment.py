import bpy as b,numpy as np,ast
from pathlib import Path
s=b.context.scene;dg=b.context.evaluated_depsgraph_get()
code=ast.parse(Path('tools/alignment.py').read_text())
for node in code.body:
 if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None) in ['sites','routes']:exec(ast.unparse(node))
o=next(i for i in s.objects if i.type=='MESH' and i.data.shape_keys)
def sample(a,d):
 hit,v,n,i,obj,t=s.ray_cast(dg,(a,d,400),(0,0,-1))
 assert hit
 return v.z,obj.name if obj!=o else ''
fails=set()
for a,d,h,r,w in sites:
 zz=[];blocks=set()
 for i in np.arange(-9,9.1,.75):
  for j in np.arange(-6,6.1,.75):
   t,obj=sample(a*3+i,d*3+j);zz.append(t)
   if obj:blocks.add(obj)
 print('PAD',a,d,round(np.ptp(zz),3),blocks);fails.update(blocks)
total=0
for j,line in enumerate(routes):
 blocks=set();grades=[];length=0;err=[]
 for p,q in zip(line,line[1:]):
  pv=np.array(p)*[3,3,2.55];dv=np.array(q)*[3,3,2.55]-pv;l=np.linalg.norm(dv[:2]);length+=l
  for step in [-1.8,0,1.8]:
   vals=[]
   for k in np.linspace(0,1,int(l/.6)+1):
    a,d,h=pv+k*dv
    t,obj=sample(a+step*dv[1]/l,d-step*dv[0]/l);vals.append(t);err.append(abs(h-t))
    if obj:blocks.add(obj)
   if max(abs(np.diff(vals)))*(len(vals)-1)/l>.3: print("steep",p,q,step,np.argmax(abs(np.diff(vals)))/(len(vals)-1))
   grades.extend(np.abs(np.diff(vals))*(len(vals)-1)/l)
 total+=length
 print('Corridor',j+1,round(length,1),'m, steepest sampled grade',round(max(grades)*100,1),'%, rocks',len(blocks));fails.update(blocks)
print('Total corridor length',round(total,1),'m, interfering rocks',sorted(fails))
print('PACKED',[(cam.name,cam.background_images[0].image.packed_file.size) for cam in b.data.cameras if cam.background_images])
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
for cam in ['Valley','Basin']:
 for label,pt in [('crossing',(0,0,2.68)),('west house',(-81,63,26.775)),('bottom of falls',(-7,78.45,-.8)),('east crest',(90,108,110))]:
  u,v,_=world_to_camera_view(s,b.data.objects[cam],Vector(pt));print(cam,label,round(u*930),round((1-v)*523))
