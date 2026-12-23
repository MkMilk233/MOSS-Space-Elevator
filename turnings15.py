"""Near-field metal turnings for the separate macro photographs.
Emit at the moving clamps, integrate during an exposure, and test depth along each streak.
The primary movie uses the wider shot pass. Its camera settings and samples are unchanged.
"""
from brake import pressure,corners,shoe_z,power,height,speed
import math,cv2,numpy as np
def add(target,m,z,w,h):
 rng=np.random.default_rng(95725+m['frame'])
 n=m['frame'];j=m['inspection_detail']
 x,y=corners[j]
 a=math.atan2(11.53*y,16.11*x)
 r=np.array([math.cos(a),math.sin(a),0.])
 v=np.array([-r[1],r[0],0.])
 p=np.array([-127+16.11*x,-110+11.53*y,height(n)+shoe_z(n)-.79])
 up=np.array([.0,.0,1.])
 eye=np.array(m['eye']);axis=np.array(m['basis']);f=m['lens']/36*w
 # Clocked strands shed grains in pairs and clusters along the sliding seam.
 grains=[]
 k=float(pressure(n,j))
 for i in range(86):
  t0=.169*(rng.random()**1.49)
  side=1 if rng.random()<.5 else -1
  direction=rng.uniform(-1.7,1.7)
  s0=rng.uniform(1.1,19.)
  if i%13==4:s0*=1.7
  seed=rng.uniform(.13,.48)
  for part in range(rng.integers(3,9)):
   t=max(0,t0+rng.normal(0,.003))
   ts=n-24*t
   heat=pressure(ts,j)
   life=rng.uniform(.023,.173)
   if t>life:continue
   intensity=heat*(.077+rng.random()**3.2*14.)*(1.-t/life)**1.25
   if intensity<.035:continue
   birth=p+side*(seed+rng.normal(0,.06))*v+rng.normal(.0,.051)*r
   birth[2]=height(ts)+shoe_z(ts)-rng.uniform(.79,.996)
   s=s0*min(1.83,max(.19,rng.normal(1.,.25)))
   phi=direction+rng.normal(0.,.17)
   vec=s*(math.sin(phi)*r+side*math.cos(phi)*v)
   vec[2]=speed(ts)*rng.uniform(-.27,.37)-rng.uniform(1.7,13.4)
   center=birth+t*vec-t*t*up*4.
   rel=vec-(speed(n)+8.*t)*up
   grains.append((center,rel,intensity,rng.uniform(.004,.018)))
 # Glowing surface between pad and cable. Keep the hot line narrow and broken.
 for side in (-1,1):
  for k1 in range(78):
   at=rng.random()
   q=p+(side*.287+rng.normal(0.,.019))*v+rng.normal(0.,.019)*r-up*at*.52
   grains.append((q,-up*6.4,k*(.35+7.85*rng.random())*(1.-at)**.92,.013))
 if not grains:return target
 mask=np.zeros_like(target)
 dt=m['shutter']/48.
 pts=np.array([row[0]for row in grains])
 dv=np.array([row[1]for row in grains])
 t=np.linspace(-1.,1.,17,dtype='f')[None,:,None]
 paths=pts[:,None,:]+dv[:,None,:]*dt*t-eye
 d=np.linalg.norm(paths,axis=2)
 view=paths@axis
 xp=(w*.5+view[:,:,0]*f/np.maximum(1.,-view[:,:,2]))
 yp=(h*.5-view[:,:,1]*f/np.maximum(1.,-view[:,:,2]))
 ix=np.clip(np.rint(xp).astype('i'),0,w-1);iy=np.clip(np.rint(yp).astype('i'),0,h-1)
 vis=(xp>0)&(xp<w-1)&(yp>0)&(yp<h-1)&(view[:,:,2]<-2.)&(d<z[iy,ix]+.091)
 xy=np.int32(np.round(np.stack([xp,yp],axis=2)*16.))
 # A finite exposure should yield a taper. Split any streak at real occlusion edges.
 for i in np.argsort([row[2]for row in grains]):
  if not vis[i].any():continue
  _,_,intensity,radius=grains[i]
  wd=max(1,round(radius*f/d[i,8]))
  lum=float(intensity)*min(1.64,(f/d[i,8])**.35*.29)*1.83
  for lower,upper,s in [(0,5,.42),(5,13,1.),(13,17,.65)]:
   where=np.flatnonzero(vis[i,lower:upper])
   if not len(where):continue
   for part in np.split(where,np.flatnonzero(np.diff(where)>1)+1):
    a=lower+part[0];b=min(16,lower+part[-1]+1)
    cv2.line(mask,xy[i,a],xy[i,b],lum*s,wd,cv2.LINE_8,4)
 np.maximum(mask,target,out=target)
 return target
