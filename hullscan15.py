import os,bpy as b,numpy as np,sys,math
from pathlib import Path
from mathutils import Vector,Matrix
from collections import defaultdict
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
C=Path(os.environ['SEV13_CACHE'])
s=next(x for x in b.data.scenes if x.name.startswith('01'));b.context.window.scene=s
s.frame_set(72+378);w=defaultdict(list);north=set()
def points(g,m):
 for o in g:
  if o.hide_render or o.animation_data and o.name.startswith('失压'):continue
  r=m@o.matrix_world
  if o.instance_collection:
   yield from points(o.instance_collection.objects,r@Matrix.Translation(-o.instance_collection.instance_offset))
  elif o.type=='MESH':yield o,r
def verts(o,r):
 me=o.data;arr=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',arr);rot=np.asarray(r,dtype='f')
 return arr.reshape(-1,3)@rot[:3,:3].T+rot[:3,3]
tri=[]
for g in s.collection.children:
 if '天港' not in g.name and not g.name.startswith(('16 ','18 ','19 ')):continue
 for o,r in points(g.all_objects,Matrix.Identity(4)):
  me=o.data;v=verts(o,r)
  k=o.name.rstrip('0123456789').rstrip('. ')
  if len(w[k])==0:
   w[k].append((v.min(0),v.max(0)))
  if '接泊座' in k and v[:,1].max()>564:
   print(o.name,'bounds',np.round(v.min(0),1),np.round(v.max(0),1))
  f=np.empty(len(me.loop_triangles)*3,'i')
  me.loop_triangles.foreach_get('vertices',f)
  t=v[f.reshape(-1,3)]
  if len(t):
   # Thin lamp faces and small bolts do not create a wall of solid voxels.
   u=t[:,1]-t[:,0];c=t[:,2]-t[:,0];area=np.linalg.norm(np.cross(u,c),axis=1)
   tri.append(t[area>3.1])
for g in b.data.collections:
 if g.name.startswith(('天港 / 轮舱','锚站 / 输送桁架')):
  z=np.concatenate([verts(o,r)for o,r in points(g.objects,Matrix.Identity(4))])
  print(g.name,'range',np.round(z.min(0),1),np.round(z.max(0),1))
arr=np.concatenate(tri)
print('STATION SURFACES',arr.shape,'BOUNDS',arr.min((0,1)),arr.max((0,1)))
np.save(C/'survey'/'shell.npy',arr)
print('EXPORTED',flush=True)
