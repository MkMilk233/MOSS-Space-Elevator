"""SEV-07 release. Co-rotating, locally synchronous equatorial frame.
X downrange, Y north, Z out from Earth. Local z=3290 at the anchor.
Solve the linearised relative equations and free rotation of the assembly about
an estimated loaded centre of mass. No Earth-surface gravity at the terminal.
"""
from pathlib import Path
import sys,os,math,json
import numpy as np
from functools import lru_cache
from timing import source
from flightclock16 import OMEGA as n
D=Path(__file__).resolve().parent
file=D/'fall16.npz'
nozzles=np.array([[15.15,-11.9,2.25],[-5.75,5.4,6.25]])
def qmul(q,p):
 w,x,y,z=q;a,b,c,d=p
 return np.array([w*a-x*b-y*c-z*d,w*b+x*a+y*d-z*c,w*c+y*a+z*b-x*d,w*d+z*a+x*c-y*b])
def mat(q):
 w,x,y,z=q/np.linalg.norm(q)
 return np.array([[1-2*y*y-2*z*z,2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*x*x-2*z*z,2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*x*x-2*y*y]])
def table():
 # Approximate relative masses, centres and solid-box moment lengths. Do not
 # infer mass from vertex counts (very dense fixtures versus the pressure hull).
 pieces=[(.61,(0,0,0),(25.,21.,10.)),(.085,(0,0,-5.6),(21.,19.,1.5)),(.035,(0,0,5.2),(19.,16.,2.2))]
 for a in [-1,1]:
  for b in [-1,1]:
   lost=a>0 and b<0
   pieces.append((.026 if lost else .073,(a*(15 if lost else 18.4),b*(10.7 if lost else 13.1),-1.1),(5.2 if lost else 9.25,6.1,10.2)))
 mass=sum(k for k,_,_ in pieces)
 cm=sum(k*np.array(p)for k,p,u in pieces)/mass
 I=np.zeros((3,3))
 for m,p,u in pieces:
  q=p-cm
  dims=np.array(u)**2
  I+=m/mass*(np.diag(dims.sum()-dims)/12.+np.dot(q,q)*np.eye(3)-np.outer(q,q))
 return cm,I
def solve(destination):
 record=[43, 2.4583333333333335, [-182.00799560546875, -110.00357818603516, 51.46549987792969], [0.9984198808670044, 0.04224523529410362, -0.03696753457188606, 0.002566126873716712]]
 assert record[0]==43
 cross=record[1];q0=np.array(record[3]);q0/=np.linalg.norm(q0)
 cm,I=table()
 inv=np.linalg.inv(I)
 print('centroid',cm,'inertia',np.round(np.linalg.eigvalsh(I),4),flush=True)
 # Low-rate spin at the collision, anchored to the exposed corner seen in the film.
 w0=np.array([.152,-.271,-.088])
 H=mat(q0)@I@w0;ke=.5*w0@I@w0
 com=np.array(record[2])+mat(q0)@cm
 # The lane was moving toward Earth at release. The film cuts in after separation.
 # Preserve the previous speed at the height crossover (not the earlier 1 g fall).
 v0=np.array([.006,.013,-50.1])
 def derivative(a):
  x,y,z,vx,vy,vz=a[:6]
  q=a[6:]
  w=inv@mat(q).T@H
  return np.r_[vx,vy,vz,-2.*n*vz,-n*n*y,3.*n*n*(z-3290.)+2.*n*vx,.5*qmul(q,[0.,*w])]
 def advance(state,dt):
  k0=derivative(state);k1=derivative(state+.5*dt*k0);k2=derivative(state+.5*dt*k1);k3=derivative(state+dt*k2)
  u=state+(dt/6.)*(k0+2*k1+2*k2+k3)
  u[6:]/=np.linalg.norm(u[6:])
  return u
 # Sample the shutter at 1/4 frame in the final time base.
 f=np.arange(-72,481.01,.25)
 time=np.array([(source('A',i)-1)/24. for i in f])
 x=np.zeros((len(time),10))
 k=int(np.argmin(abs(time-cross)))
 x[k]=np.r_[com,v0,q0]
 for s in [1,-1]:
  for i in range(k+s,len(time)if s==1 else -1,s):
   dt=time[i]-time[i-s]
   x[i]=advance(x[i-s],dt)
 Q=[];origin=[];vents=[];errors=[]
 for t,a in zip(time,x):
  # Express inertial spin in the rotating local basis.
  q=qmul([math.cos(.5*n*(t-cross)),0,-math.sin(.5*n*(t-cross)),0],a[6:]);R=mat(q)
  Q.append(q)
  origin.append(a[:3]-R@cm);vents.append((nozzles-cm)@R.T+a[:3])
  w=inv@mat(a[6:]).T@H
  errors.append(abs(.5*w@I@w-ke)/ke)
 Q=np.array(Q);origin=np.array(origin);vents=np.array(vents)
 print('rotation error',max(errors),'minimum alignment',np.min(np.sum(Q[:-1]*Q[1:],axis=1)))
 assert max(errors)<1e-8 and np.min(np.sum(Q[:-1]*Q[1:],axis=1))>.998
 assert np.abs(origin[k]-record[2]).max()<1.e-7
 print('origin extremes',origin.min(axis=0),origin.max(axis=0))
 print('COM motion min max',x[:,3:6].min(0),x[:,3:6].max(0))
 print('reference',origin[k],q0,'vents',vents[k])
 print('speed at reference',np.gradient(origin,time,axis=0)[k],np.gradient(vents,time,axis=0)[k])
 np.savez(destination,f=f,t=time,p=origin,Q=Q,vents=vents,vel=np.gradient(vents,time,axis=0),com=x[:,:3],v=x[:,3:6],tensor=I,cm=cm,energy=ke,err=max(errors))
@lru_cache(1)
def data():
 with np.load(file)as a:return {k:a[k].copy()for k in a}
def apply(m):
 if m.get('scene')!='A':return m
 d=data()
 f=m['frame']-(72 if m.get('prelude')else 0)
 # Some old negative writers use a 'pre' tag only. Source time is unambiguous.
 t=(float(m['source'])-1.)/24.
 j=int(np.argmin(abs(d['t']-t)))
 assert abs(d['t'][j]-t)<.0001,(f,t,d['t'][j])
 m.update(wreck=d['p'][j].tolist(),vents=d['vents'][j].tolist(),wreckFrame=float(d['f'][j]),XVI_SEPARATION=True)
 return m
def anchor(t,k=0):
 d=data()
 i=np.clip(np.searchsorted(d['t'],t,side='right')-1,0,len(d['t'])-2)
 u=((t-d['t'][i])/(d['t'][i+1]-d['t'][i]))[...,None]
 def sample(a):return a[i,k]+(a[i+1,k]-a[i,k])*u
 return sample(d['vents']),sample(d['vel'])
def debris(t,age,eject,k=0):
 base,v0=anchor(t-age,k)
 v=v0+eject
 p=base+v*age[:,None]
 # Short intervals in the same rotating frame as the carriage.
 p[:,0]-=n*v[:,2]*age*age;p[:,2]+=n*v[:,0]*age*age
 u=v.copy();u[:,0]-=2*n*v[:,2]*age;u[:,2]+=2*n*v[:,0]*age
 return p,u
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--output',type=Path,default=D/'work/recomputed-07.npz')
 dest=a.parse_args().output
 dest.parent.mkdir(parents=True,exist_ok=True)
 solve(dest)
 if file.resolve()!=dest.resolve():
  with np.load(file,allow_pickle=False)as original,np.load(dest,allow_pickle=False)as fresh:
   for key in original.files:np.testing.assert_allclose(fresh[key],original[key],rtol=1.e-9,atol=2.e-8)
  print('Agrees with the published track at 2213 positions.')



def vent_frame(tm):
 # Terminal gas streamline, previous source pose and rotation, derivatives
 # evaluated from the same motion samples as the cracked housing.
 d=data()
 def attitude(t):
  q=d['Q'];a=d['t']
  i=np.clip(np.searchsorted(a,t,side='right')-1,0,len(a)-2)
  w=np.clip((t-a[i])/(a[i+1]-a[i]),0.,1.)
  return mat(q[i]*(1-w)+q[i+1]*w)
 ref=attitude(59./24.).T
 turn=attitude(tm)@ref
 bends=[]
 for k,(u,diam) in enumerate([((-.267,.313,1.),1.107),((-.364,.299,1.),.93)]):
  axis=np.asarray(u)/np.linalg.norm(u)
  flight=53.*diam/58.
  a,v=anchor(tm-flight,k)
  p=a+(v+58.*attitude(tm-flight)@ref@axis)*flight
  main=turn@axis
  diff=(p-anchor(tm,k)[0])/diam-53.*main
  bends.append(diff-main*(main@diff))
 return turn,bends
