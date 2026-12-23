"""World-space secondary fragments and blown insulation. Non-looping, shutter-integrated paths."""
from functools import lru_cache
from pathlib import Path
import cv2,json,numpy as np
@lru_cache(None)
def sources():
 keys=json.loads(Path(__file__).with_name('seeds.json').read_text())
 # Coordinates relative to the line of travel at each accident. Each group then moves independently.
 groups=[(-.285,.039,75,31,25,.21),(-.253,.116,61,65,139,.44),(-.155,-.086,40,51,95,.44),
 (.267,-.08,35,33,51,.16),(-.264,-.121,57,36,40,.2),(.29,.06,68,36,28,.22),
 (-.285,.095,272,86,123,.44),(-.224,.041,439,114,137,.28),(.29,.10,67,68,91,.32),
 (-.255,-.08,103,162,118,.46),(.227,.103,152,285,92,.24),(-.29,-.09,267,750,50,.23)]
 keys+=json.loads(Path(__file__).with_name('seeds14.json').read_text())
 groups+=[(.311,.076,164,58,51,.066),(-.349,-.098,132,42,67,.157),
 (.291,.08,180,46,34,.09),(-.299,.07,155,74,94,.189),
 (.23,-.157,221,42,58,.172),(.298,.072,132,54,73,.076),
 (-.29,-.089,177,41,44,.12),(-.23,.03,218,41,38,.056)]
 assert len(groups)==len(keys)
 records=[]
 for k,((f,eye,basis,lens),(x,y,depth,speed,n,heat)) in enumerate(zip(keys,groups)):
  rng=np.random.default_rng(271+15*k)
  mat=np.asarray(basis);l=36./lens
  path=np.array([1.,-.37,.48])*[(-1. if x>0 else 1.),1.,1.]
  if k<3:path=np.array([.22,.36,.92])
  r=rng.normal(0,1,(n,3))
  dp=depth*np.exp(np.clip(.408*r[:,2],-.98,.78))
  points=np.column_stack([(x+.12*r[:,0])*l*dp,(y+.068*r[:,1])*l*dp,-dp])
  vel=(path+rng.normal(0,[.17,.19,.12],(n,3)))*speed
  radius=rng.uniform(.21,1.16,n)**2.35
  col=rng.random(n)
  spi=rng.uniform(-2.6,2.6,n)
  age=rng.uniform(.44,1.36,n)
  records.append(((f-1)/24.,np.asarray(eye)+points@mat.T,vel@mat.T,dp,heat,radius,col,spi,age))
 return records
def dust(m,z,w,h,tm,cam,fov):
 def project(pts,b):
  ray=(pts-np.array(b['eye']))@np.asarray(b['basis'])
  d=-ray[:,2]
  return np.array([width*.5,height*.5])+ray[:,:2]*np.array([width,-width])/np.maximum(3.,d[:,None])*(b['lens']/36.),d
 width=w//2;height=h//2
 out=np.zeros((height,width,4),'f')
 near=np.zeros_like(out)
 for st,points,v,base,heat,r,col,sp,age in sources():
  t=tm-st
  if abs(t)>1.35:continue
  pts=points+t*v
  xy,d=project(pts,m)
  life=np.minimum(1.,np.maximum(0.,1.-abs(t)/age)*2.4)
  s=base/np.maximum(3.,d)
  alpha=life*life*(3.-2.*life)*np.clip((d-3.)*.065,0.,1.)*np.minimum(1.,s**1.6)
  good=(alpha>.02)&(xy[:,0]>=1.)&(xy[:,0]<width-1.)&(xy[:,1]>=1.)&(xy[:,1]<height-1.)
  if not good.any():continue
  step=m.get('rate',1.)/24.
  prev,d0=project(pts-v*step,m.get('beforeCam',m));post,d1=project(pts+v*step,m.get('afterCam',m))
  half=(post-prev)*m['shutter']*.25
  for j in np.flatnonzero(good):
   x,y=xy[j]
   if z[int(y*2),int(x*2)]+.07<d[j]:continue
   dist=np.linalg.norm(half[j]);half[j]*=min(1.,49./max(dist,.0001))
   span=min(9.,max(.48,(.43+2.24*r[j])*s[j]))*(w/3840.)
   gain=alpha[j]*min(1.,(1.15+span*1.41)/(.83+min(49,dist)))*.71
   hot=col[j]<heat
   if hot:
    intensity=gain*(.54+3.01*r[j])*(.7+.30*np.cos(9.7*t+sp[j]))
    c=(intensity,intensity*(.29+.081*sp[j]),intensity*.081,gain*.91)
   else:
    bright=.017+(.08+.24*r[j])*max(0.,np.cos(t*sp[j]*2.7+j))**7.
    c=(bright*gain*.78,bright*gain*.88,bright*gain,gain*.83)
   target=near if span>2.7 else out
   cv2.line(target,tuple(np.rint((xy[j]-half[j])*16).astype('i4')),tuple(np.rint((xy[j]+half[j])*16).astype('i4')),c,max(1,round(span*.7)),cv2.LINE_8,4)
 return (cv2.GaussianBlur(near,(0,0),1.6)+cv2.GaussianBlur(out,(0,0),.51)).astype('f2')
