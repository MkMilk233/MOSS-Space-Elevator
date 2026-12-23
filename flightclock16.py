"""Source seconds in the co-rotating service run. Reconstruct carriage velocity
with a local cubic Hermite polynomial instead of differentiating the time-warped
screen sequence. Local Z is positive up the tether. No ambient air resistance.
"""
import numpy as np,json
from pathlib import Path
from functools import lru_cache
D=Path(__file__).resolve().parent
OMEGA=7.292115e-5
@lru_cache(1)
def tables():
 path=D/'motion_sample16.json'
 x=np.asarray(json.loads(path.read_text(encoding='utf8')),dtype='d').T
 x.setflags(write=False)
 return x
def state(seconds):
 frame,ti,h,v=tables()
 u=np.asarray(seconds,dtype='d')
 i=np.clip(np.searchsorted(ti,u,side='right')-1,0,len(ti)-2)
 dt=ti[i+1]-ti[i];t=(u-ti[i])/dt
 a=h[i];b=h[i+1];c=v[i]*dt;d=v[i+1]*dt
 y=3.*(b-a)-2.*c-d
 z=2.*(a-b)+c+d
 return a+t*(c+t*(y+t*z)),(c+t*(2.*y+3.*z*t))/dt
def seconds(n):
 f,t,_,_=tables()
 return np.interp(n,f,t)
def subframe(n):
 return state(seconds(n))
def check():
 f,t,height,vel=tables()
 assert np.max(np.abs(state(t)[0]-height))<.000001
 assert np.max(np.abs(state(t)[1]-vel))<.000001
 assert np.min(state(np.linspace(t[0],t[-1],23000))[1])>=-.004
 for n in [12,43,85,110,123,167,188,194,212,232,274,280]:
  z,v=subframe(n)
  print('SOURCE',n,round(float(seconds(n)),5),'m',round(z,4),'m/s',round(v,3))
if __name__=='__main__':check()
