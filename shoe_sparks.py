"""Time-continuous brake turnings. The pad moves with the car. Once sheared
a chip no longer follows the car. Depth and shutter poses come from the master."""
from brake import corners,speed,height,shoe_z,heat,pressure,power,START,END
from functools import lru_cache
from flightclock16 import subframe,seconds,OMEGA
import numpy as np, cv2, math
@lru_cache(maxsize=1)
def chips():
 rows=[]
 for j,(x,y) in enumerate(corners):
  rng=np.random.default_rng(197734+j*37)
  a=math.atan2(11.53*y,16.11*x)
  # Only the edges of the four shoes discharge. Lead pair loads earlier.
  for frame in range(195,END):
   p=pressure(frame,j)
   for _ in range(rng.poisson(5.94*p)):
    f=frame+rng.random()
    _,speed0=subframe(f);k=heat(f,j)
    if k<.07:continue
    base=height(f)+shoe_z(f)-.74
    hemi=1 if rng.random()<.56 else -1
    ang=a+hemi*rng.uniform(.45,1.61)
    if rng.random()<.21:ang+=math.pi*.78
    swing=rng.uniform(7.,38.)*(.62+.38*min(1.,speed0/90.))
    for _ in range(rng.integers(4,15)):
     clock=f+rng.uniform(-.061,.069)
     st=seconds(clock)-seconds(f)
     r=rng.uniform(.29,.68)
     ease=.32+.68*rng.random()**.47
     alpha=ang+rng.normal(0,.245)
     b=swing*ease
     ux,uy=math.cos(alpha),math.sin(alpha)
     px=-127+16.11*x+r*ux
     py=-110+11.53*y+r*uy
     vx,vy=b*ux,b*uy
     vz=speed0*(1.-rng.uniform(.52,1.18))-rng.uniform(.7,11.)
     if rng.random()<.055:vz=-speed0*rng.uniform(.28,.73)
     burn=rng.uniform(.056,.226)
     energy=rng.random()**3.1
     burn+=energy*rng.uniform(.043,.17)
     burn*=1.375
     light=(.25+24.8*energy**1.08)*(.4+.67*k**.47)*rng.uniform(.68,1.12)
     rows.append((seconds(clock),px,py,base+speed0*st,vx,vy,vz,burn,light,rng.uniform(0.,6.28)))
 return np.array(rows)
def sparks(m,z,w,h):
 frame=m['frame']
 assert not m.get('feed')
 out=np.zeros((h,w),dtype='f')
 if not 194<=frame<=281:return out.astype('f2')
 eye=np.array(m['eye'])
 t=chips()
 epoch=seconds(frame)
 earlier=seconds(frame-1)-epoch
 later=seconds(frame+1)-epoch
 age=epoch-t[:,0]
 keep=(age>-.014)&(age<t[:,7])
 a=t[keep];age=age[keep]
 if len(a)==0:return out.astype('f2')
 age=np.maximum(age,0.)
 def project(q,m):
  r=q-np.array(m['eye']);p=r@np.array(m['basis']);s=(w*m['lens']/36.)/np.maximum(-p[:,2],1.)
  return np.column_stack([w*.5+s*p[:,0],h*.5-s*p[:,1]]),-p[:,2]
 def paths(dt=0.):
  # The brake is on the co-rotating near-station service section. No
  # ground-scale gravitational fall here. First-order transverse drift
  # in the direction of rotation is tiny, even at the longest chip life.
  at=age+dt;pos=a[:,1:4]+at[:,None]*a[:,4:7]
  pos[:,0]-=OMEGA*a[:,6]*at*at
  return pos
 q=paths()
 xy,d=project(q,m)
 if m.get('beforeCam') and m.get('afterCam'):
  prev,dprev=project(paths(earlier),m['beforeCam'])
  after,dafter=project(paths(later),m['afterCam'])
 else:
  # Fallback for isolated frames. The sequential master uses measured poses.
  delta=np.array([0.,0.,speed(frame)/24.])
  prev,dprev=project(paths(earlier)+delta,m)
  after,dafter=project(paths(later)-delta,m)
 shutter=m.get('shutter',.48)
 trail=(after-prev)*(.25*shutter)
 tail_z=(dafter-dprev)*(.25*shutter)
 fraction=np.clip(age*4./((later-earlier)*shutter),0.,1.)
 l=np.linalg.norm(trail,axis=1)
 glow=a[:,8]*np.clip(1.-age/a[:,7],0.,1.)**1.53
 glow*=.83+.104*np.sin(a[:,9]+86.*age)+.085*np.cos(a[:,9]-54.*age)
 glow*=np.minimum(1.5,107./np.maximum(15.,d))**1.14*(1.+l*.048*1920./w)**(-.74)
 glow*=np.clip(w/1990.,.305,1.38)
 keep=(glow>.039)&(d>7)&(d<500)&(xy[:,0]<w+64)&(xy[:,0]>-64)&(xy[:,1]<h+64)&(xy[:,1]>-64)
 ids=np.flatnonzero(keep)
 if len(ids)==0 and 'inspection_detail' not in m:return out.astype('f2')
 steps=np.linspace(0.,1.,7)[None,:]
 blend=steps-(1.-steps)*fraction[:,None]
 pos=xy[:,None,:]+trail[:,None,:]*blend[:,:,None]
 ix=np.clip(np.rint(pos[:,:,0]).astype('i4'),0,w-1);iy=np.clip(np.rint(pos[:,:,1]).astype('i4'),0,h-1)
 visible=z[iy,ix]+.082>d[:,None]+tail_z[:,None]*blend
 coords=np.rint(pos*16.).astype('i4')
 for i in ids[np.argsort(glow[ids])]:
  mask=visible[i]
  if not mask.any():continue
  power0=float(glow[i])
  width=2 if w>2750 and power0>11.1 else 1
  ids0=np.flatnonzero(mask)
  for segment in np.split(ids0,np.flatnonzero(np.diff(ids0)>1)+1):
   cv2.line(out,coords[i,segment[0]],coords[i,segment[-1]],power0,width,cv2.LINE_8,4)
 # Glow at the hot lip and short memory on the nearly stationary cable.
 for j,(x,y) in enumerate(corners):
  if not 195<=frame<=276:continue
  a=math.atan2(11.53*y,16.11*x)
  for sign in (-1.,1.):
   sm=.31*sign
   p=np.array([-127+16.11*x-sm*math.sin(a),-110+11.53*y+sm*math.cos(a),height(frame)+shoe_z(frame)-.785])
   t=np.linspace(.0,2.8,17)
   drop=np.tile(p,(len(t),1))
   drop[:,2]+=np.array([height(frame-x)+shoe_z(frame-x) for x in t])-(height(frame)+shoe_z(frame))
   pts,dpt=project(drop,m)
   for i,((cx,cy),r) in enumerate(zip(pts,dpt)):
    x0,y0=int(round(cx)),int(round(cy))
    if x0<1 or y0<1 or x0>=w-1 or y0>=h-1 or z[y0,x0]+.45<r:continue
    val=power(frame-t[i],j)*.047*math.exp(-1.4*t[i])*min(1.,w/2200.)
    if val<.05:continue
    if 'inspection_detail'in m:continue
    if i==0:
     cv2.circle(out,(x0,y0),max(1,round(w*.155/r*m['lens']/36.)),val,-1)
    else:out[y0,x0]=max(val*.22,out[y0,x0])
 if 'inspection_detail'in m:
  from turnings15 import add
  add(out,m,z,w,h)
 if out.max()>.002:
  out=cv2.GaussianBlur(out,(0,0),max(.425,w/4260.))
  out+=.18*cv2.GaussianBlur(out,(0,0),max(1.,w/1180.))
 return out.astype('f2')
