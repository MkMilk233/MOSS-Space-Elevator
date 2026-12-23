"""Procedural EXR + Z to film. Usage: python finish.py film | hi | A | B | film_B001 [...]"""
from persist14 import read_pixels,write_pixels
from zfix15 import evaluate as lens_depth
import sys,time,json,struct,zlib,os
from pathlib import Path
D=Path(__file__).resolve().parent
import numpy as np
import cv2,OpenEXR,moderngl as gl
cv2.setNumThreads(3)
cache=Path(os.environ.get('SEV13_CACHE',D))
earth16=json.loads((D/'planet16.json').read_text('utf-8-sig'))
studio=Path(os.environ.get('XVI_STUDIO',cache))
mode=os.getenv('XVI_MODE','')
out=Path(os.environ.get('XVI_OUTPUT',cache))/'frames'
out.mkdir(exist_ok=True,parents=True)
import instrument16 as taps
ctx=gl.create_standalone_context(require=430)
vs="""#version 430 core
out vec2 uv;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); uv=p;gl_Position=vec4(2.*p-1.,0,1);}"""
HAS_JET=(D/'cloud.frag').read_text(encoding='utf-8-sig').find('// JET FIELD V10')>=0
def read(shader):
 src=(D/shader).read_text(encoding='utf-8-sig')
 import re
 src=re.sub(r'#include "([a-zA-Z_0-9]+\.glsl)"',lambda m:(D/m.group(1)).read_text(encoding='utf-8-sig'),src)
 if shader=='cloud.frag':src=taps.instrument(src)
 p=ctx.program(vertex_shader=vs,fragment_shader=src)
 return p,ctx.vertex_array(p,[])
cloud,volume=read('cloud.frag')
grade,printFilm=read('grade.frag')
wet,optics=read('wet15.frag')
rng=np.random.default_rng(741)
lut=ctx.texture3d((64,64,64),3,rng.integers(0,256,(64,64,64,3),dtype=np.uint8).tobytes(),dtype='f1')
lut.filter=(gl.LINEAR,gl.LINEAR)
lut.repeat_x=lut.repeat_y=lut.repeat_z=True
for slot,name in enumerate(('raw','depthMap','noiseTable','sparkMap')):cloud[name].value=slot
grade['light'].value=4
from atmos15 import earth
orbitalAtlas=earth(cache,ctx,cloud,gl)
def noiseTail(meta,z,w,h,tm,cam,fov):
 a=np.zeros((h,w),np.float32)
 if meta['scene']=='B':
  rng=np.random.default_rng(22355)
  jet=np.repeat(np.array(meta['jets']),926,axis=0)
  start,speed,spin,push,noise,energy,xoff,yoff=rng.random((8,len(jet)))
  period=1.77
  life=(start*period+tm)%period
  height=life*(40.+56*speed)+life**2*9.
  ang=spin*6.283+.38*life
  radius=(.3+1.2*xoff)+(2+21*push**2.32)*life
  jet[:,0]+=radius*np.cos(ang);jet[:,1]+=radius*np.sin(ang)
  jet[:,2]=meta['origin'][2]-5.65-height
  eye=np.array(meta['eye'])
  def screen(v):
   v=(v-eye)@cam
   return w*.5-v[:,0]/v[:,2]*w/fov,h*.5+v[:,1]/v[:,2]*w/fov
  x,y=screen(jet)
  dist=np.linalg.norm(jet-eye,axis=1)
  jet[:,2]-=(40.+56*speed+18*life)*(.006+.022*noise)
  jet[:,0]+=(xoff-.5)*.67
  jet[:,1]+=(yoff-.5)*.67
  u,v=screen(jet)
  power=(energy**7*3.1+.024)*np.minimum(1.,life*11)*np.maximum(0,1.-life/period)**1.7
  sel=(x>=1)&(x<w-1)&(y>=1)&(y<h-1)&(power>.022)
  for i in np.flatnonzero(sel):
   if z[int(y[i]),int(x[i])]<dist[i]:continue
   cv2.line(a,(round(16*x[i]),round(16*y[i])),(round(16*u[i]),round(16*v[i])),float(power[i]),max(1,round(w/2800)),cv2.LINE_8,4)
  a=cv2.GaussianBlur(a,(0,0),max(.48,w/3130))
 if meta['scene']=='A' and 'vents' in meta and 1.53<tm<4.23:
  eye=np.array(meta['eye'])
  rng=np.random.default_rng(4157)
  # Local dispersal and a brief extra burst of hot fragments. Project the shutter path at the relative velocity.
  for k,vent in enumerate(meta['vents']):
   count=987 if k==0 else 563
   a0,a1,a2,a3,a4,a5,a6,a7=rng.random((8,count))
   burst=(a7<.33)&(k==0)
   age=np.where(burst,tm-2.535-.093*a1,(a0+tm)%1.33)
   v=np.array([(a2-.51)*37.+(3.3 if k==0 else -4.),(a3-.52)*26.+(-8. if k==0 else 4.),a4*53.+1.]).T
   v[burst]*=1.6
   from tumble16 import debris
   q,v=debris(tm,age,v,k)
   q+=(np.stack([a6,a0,a7],axis=1)-.5)*2.65
   lc=(q-eye)@cam
   depth=-lc[:,2]
   with np.errstate(divide='ignore'):
    x=w*.5+lc[:,0]/depth*w/fov
    y=h*.5-lc[:,1]/depth*w/fov
   life=.2+.91*a5
   light=(.31+24.*a6**6)*np.clip(1.-age/life,0,1)**1.74*np.where(burst,2.31,1.)
   light*=np.clip((tm-1.53)/.39,.0,1.)**2*np.clip((4.23-tm)/.54,.0,1.)**2
   sel=(age>0)&(depth>9)&(x>=1)&(x<w-1)&(y>=1)&(y<h-1)&(light>.23)
   def ends(side):
    m=meta.get('beforeCam' if side<0 else 'afterCam',meta)
    span=.5*meta.get('shutter',.335)/meta.get('rate',1.)
    # Evaluate object translation and camera rotation during the open shutter.
    # Torqueless spin of the emitting fitting has already been baked into v.
    dc=q+side*v*(meta.get('rate',1.)/24.)
    other=(dc-np.asarray(m['eye']))@np.asarray(m['basis'])
    cc=lc+span*(other-lc)
    lens=meta['lens']+span*(m['lens']-meta['lens'])
    return cc[:,:2]*(w*lens/36.)/np.maximum(1.,-cc[:,2:])
   before,after=ends(-1.),ends(1.)
   dx,dy=((after-before)*np.array([.5,-.5])).T
   for j in np.flatnonzero(sel):
    if z[int(y[j]),int(x[j])]+.08<depth[j]:continue
    l=(round(16*(x[j]-dx[j])),round(16*(y[j]-dy[j])))
    r=(round(16*(x[j]+dx[j])),round(16*(y[j]+dy[j])))
    cv2.line(a,l,r,float(light[j]),max(1,round(w/2360)),cv2.LINE_8,4)
  a=cv2.GaussianBlur(a,(0,0),max(.56,w/3000))

 if meta['scene']=='A' and meta.get('streams') and tm<6.2:
  # Faint, short-lived incandescent fragments drifting off the broken ring, batteries and tanks.
  dmap=np.zeros_like(a)
  eye=np.array(meta['eye'])
  for k in range(1,4):
   anchor=meta['streams'].get(str(k))
   if anchor is None:continue
   rng=np.random.default_rng(4217+k)
   t0=(.48,1.63,3.16)[k-1]
   age=tm-t0
   az,radius,size,life,heat,seed,tilt=rng.random((7,173))
   d=(tm+2.8*life)%2.8
   frac=(radius-.5)*2.
   phase=az*6.283
   vel=np.stack([frac*45.-22.,np.sin(phase)*35.,12.+tilt*97.],1)
   head=np.stack([frac*82.,np.cos(phase)*8.,-frac*31.],1)
   q=np.array(anchor)+head+vel*d[:,None]
   brightness=(.053+3.3*heat**7.)*np.sin(d/2.8*np.pi)**1.28
   if 0.<age<1.65:
    b=age-seed[:53]*.13
    v=vel[:53]*1.6+np.stack([25.+frac[:53]*46.,22.*np.cos(phase[:53]),-83.+24.*np.sin(phase[:53])],1)
    q[:53]=np.array(anchor)+v*b[:,None]
    brightness[:53]=np.where(b>0,(.05+5.3*heat[:53]**2)*np.exp(-2.31*b),0.)
   lc=(q-eye)@cam
   depth=-lc[:,2]
   x=w*.5+lc[:,0]/depth*w/fov
   y=h*.5-lc[:,1]/depth*w/fov
   sel=(depth>35)&(x>=1)&(x<w-1)&(y>=1)&(y<h-1)&(brightness>.085)
   for j in np.flatnonzero(sel):
    if z[int(y[j]),int(x[j])]+1.1<depth[j]:continue
    cv2.circle(dmap,(round(16*x[j]),round(16*y[j])),max(5,round((.42+.58*size[j])*16*w/1920)),float(brightness[j]),-1,cv2.LINE_8,4)
  a+=cv2.GaussianBlur(dmap,(0,0),max(.56,w/2480))

 if meta['scene']=='A' and tm>6.48:
  # Streamers of hot insulation. Eight different cones also feed the density field.
  eye=np.asarray(meta['eye'])
  rng=np.random.default_rng(792067)
  sites=np.asarray([[410,359,3250,50],[167,596,3270,40],[-735,121,3260,55],[-87,-615,3250,37],[-471,-169,3065,34],[-153,398,3061,32],[21,61,2965,28],[197,87,3545,58]])
  ax=np.asarray([[.64,.3,-.93],[.18,.75,-.4],[-.72,.08,-.92],[.24,-.9,-.76],[-.78,-.34,-.62],[.33,.41,-.91],[.48,-.13,-.91],[.91,.22,.53]])
  n=7384
  idx=np.arange(n)%8
  s0=sites[idx]
  spin,phase,fire,life,speed,hot,scale,kind=rng.random((8,n))
  flash=(kind<.272)&((idx==5)|(idx==0))
  age=np.where(flash,tm-10.48-.47*spin-.088*(idx==5),(tm+phase*4.95)%4.95)
  v=(ax[idx]*1.18+rng.normal(0,.58,(n,3)))*((27.+103*speed**2)*np.where(flash,2.06,1.))[:,None]
  p=s0[:,:3]+rng.normal(0,.493,(n,3))*s0[:,3:]+age[:,None]*v
  # A second, sparse population drifting far beyond the disintegrating rim.
  loose=kind>.882
  p[loose]=np.array([-98.,-111.,2094.])+rng.normal(0,1,(loose.sum(),3))*[421.,529.,528.]+(tm-9.7)*v[loose]
  lc=(p-eye)@cam
  dp=-lc[:,2]
  dep=np.maximum(dp,8.)
  x=w*.5+lc[:,0]/dep*w/fov; y=h*.5-lc[:,1]/dep*w/fov
  mag=np.minimum(1.65,(1640./dep)**1.65)
  envelope=np.minimum(1.,np.maximum(0.,age*6.3))*np.maximum(0.,1.-age/(.8+life*3.91))**1.5
  radiance=(.126+5.39*hot**5.6)*envelope*np.where(flash,2.36,1.)*(.85+.29*np.sin(tm*17+phase*135.))
  radiance[loose]=(.085+1.75*hot[loose]**4)*(.57+.39*np.sin(tm*5.7+spin[loose]*23.))
  radiance*=mag*min(1.,(tm-6.48)*1.6)*np.clip((dp-31.)/111.,0.,1.)
  sel=(dp>32)&(x>1)&(x<w-1)&(y>1)&(y<h-1)&(radiance>.012)
  vel=v@cam
  dt=meta.get('shutter',.335)/43.*w/fov/dep**2
  dx=(vel[:,0]*dep+vel[:,2]*lc[:,0])*dt
  dy=-(vel[:,1]*dep+vel[:,2]*lc[:,1])*dt
  for i in np.flatnonzero(sel):
   if z[int(y[i]),int(x[i])]+.22<dp[i]:continue
   xi=round(16*x[i]);yi=round(16*y[i])
   weight=max(1,round(w/1920.*(.74+1.35*scale[i]**16)*min(1.,mag[i])))
   cv2.line(a,(xi,yi),(round(xi-32*dx[i]),round(yi-32*dy[i])),float(radiance[i]),weight,cv2.LINE_8,4)
  a=cv2.GaussianBlur(a,(0,0),max(.56,w/2920))

 # The slow outer skirt of fragmented metal expands from the break in ballistic paths.
 # Keep each highlight connected to a fixed shard as the camera pulls clear.
 if meta['scene']=='A' and tm>11.25:
  count=1624
  rng=np.random.default_rng(44215)
  idx=rng.integers(0,8,count)
  mass,speed,turn,phase,albedo,origin,fast=rng.uniform(size=(7,count))
  age=np.maximum(0.,tm-10.58-.93*origin)
  delta=rng.normal(0.,1.,(count,3))
  direction=ax[idx]+delta*[.52,.61,.43]
  velocity=direction*(32.+speed[:,None]**1.95*167.)
  off=rng.normal(0.,29.,(count,3))
  q=sites[idx,:3]+off+velocity*age[:,None]
  view=(q-eye)@cam
  dp=np.maximum(8.,-view[:,2])
  px=w*.5+view[:,0]/dp*w/fov
  py=h*.5-view[:,1]/dp*w/fov
  glint=(.37+.63*(.5+.5*np.cos(phase*6.28+tm*(.4+turn)))**4)
  value=(.04+1.71*mass**9)*glint*(.14+.86*albedo)*np.clip((tm-11.25)*.61,0.,1.)**2*np.clip((dp-135.)/980.,0.,1.)
  value*=np.minimum(1.,(6850./dp)**1.12)
  # Estimate shutter displacement from neighbouring camera samples, including the radial pull.
  xy0=np.stack((px,py),axis=1)
  vectors=[]
  for side,key in ((-1.,'beforeCam'),(1.,'afterCam')):
   d=meta.get(key,meta)
   rel=(q+side*velocity*meta.get('rate',1.)/24.-np.array(d['eye']))@np.array(d['basis'])
   vec=rel[:,:2]/np.maximum(-rel[:,2:],8.)*(d['lens']*w/36.)*np.array([1.,-1.])+np.array([w/2,h/2])
   vectors.append(vec)
  trail=(vectors[1]-vectors[0])*.25*meta['shutter']/max(.1,meta.get('rate',1.))
  trail/=np.maximum(1.,np.linalg.norm(trail,axis=1,keepdims=True)/28.)
  vlen=np.linalg.norm(trail,axis=1)
  value/=1.+vlen*.54
  pick=(px>=0)&(px<w)&(py>=0)&(py<h)&(dp>220.)&(value>.041)
  b=np.zeros_like(a)
  for k in np.flatnonzero(pick):
   if dp[k]>z[int(py[k]),int(px[k])]+1.:continue
   p1=tuple(np.rint((xy0[k]-trail[k])*16).astype(int))
   p2=tuple(np.rint((xy0[k]+trail[k])*16).astype(int))
   cv2.line(b,p1,p2,float(value[k]),2 if mass[k]>.974 and w>=3000 else 1,cv2.LINE_8,4)
  a+=cv2.GaussianBlur(b,(0,0),max(.49,w/4220.))
 return a.astype('f2')
def alloc(size,comp,dtype):
 t=ctx.texture(size,comp,dtype=dtype)
 t.repeat_x=t.repeat_y=False
 t.filter=(gl.LINEAR,gl.LINEAR)
 return t
from functools import lru_cache
@lru_cache(maxsize=1)
def d4depth():
 with OpenEXR.File(str(cache/'plates'/'solid_A097.exr')) as f:
  depth=next(iter(f.channels(1).values())).pixels.copy()
 # Fit the edge of the fixed camera bracket at the uncovered half-pixel.
 return depth,cv2.erode(depth,np.ones((5,5),np.uint8))
def rigid_depth(z,platepath):
 # The fixed D4 mount is in the camera reference frame. Its speed relative
 # to the lens stays zero even at peak acceleration of the carriage.
 ref,edge=d4depth()
 assert ref.shape==z.shape
 surface=(ref<7.8)&(z<9.)
 z[surface]=ref[surface]
 invalid=z<=0
 if invalid.any():
  close=invalid&(edge<7.8)
  z[close]=edge[close]
  if np.any(invalid&~close):
   from gatez16 import replace as centre_depth
   centre_depth(platepath,z,invalid&~close)
 assert np.isfinite(z).all() and z.min()>0
 return z
@lru_cache(maxsize=4)
def plate(p):
 from tumble16 import apply
 m,c,z=source_plate(p)
 return apply(m),c,z
def source_plate(p):
 meta=json.loads(p.with_suffix('.json').read_text())
 with OpenEXR.File(str(p)) as f:
  rgb=next(iter(f.channels(0).values())).pixels.copy()
  z=next(iter(f.channels(1).values())).pixels.copy()
 if meta.get('feed')=='D4-A':z=rigid_depth(z,p)
 else:z=lens_depth(p,meta,z)
 return meta,rgb,z
@lru_cache(maxsize=3)
def gas_frame(n):
 p=D/os.environ.get("GAS_FOLDER","sim3")/("%03d.smk"%n)
 data=p.read_bytes()
 return struct.unpack("3i",data[:12]),np.frombuffer(zlib.decompress(data[12:]),dtype=np.uint8)
def process(name):
 p=cache/'plates'/(name+'.exr')
 key=name.split('_',1)[1] if name.startswith('film_') else name
 if name.startswith('pre_A'):key='P'+name[-3:]
 meta,rgb,z=plate(p)
 h,w,k=rgb.shape
 size=(w,h)
 def upload(color,depth):
  raw=alloc(size,k,'f2');raw.write(np.ascontiguousarray(color,dtype='f2'))
  dep=alloc(size,1,'f4');dep.filter=(gl.NEAREST,gl.NEAREST)
  dep.write(np.ascontiguousarray(depth,dtype='f4'))
  return raw,dep
 raw,dep=upload(rgb,z)
 sec=(meta['source']-1)/24
 from timing import source
 k0=meta['scene'];n0=meta['frame']-meta.get('prelude',0)
 gate16=float(meta.get('gateRatio16',1.))
 if meta.get('handset'):assert 'gateRatio16' in meta, p
 if 'gateRatio16' in cloud:cloud['gateRatio16'].value=gate16
 if 'gateRatio16' in grade:grade['gateRatio16'].value=gate16
 cloud['planetCentre16'].value=tuple(meta.get('planetCentre',earth16[str(n0) if k0=='A' else '1']))
 ratio=(source(k0,n0+.5)-source(k0,n0-.5))
 meta=dict(meta,shutter=meta['shutter']*ratio,rate=ratio)
 fov=36./meta['lens']
 cam=np.asarray(meta['basis'],dtype='f4')
 sparks=alloc(size,1,'f2')

 local=dict(meta,shutter=meta['shutter']/ratio)
 from atmos15 import smoke
 adj=[smoke(cache,local,ctx,cloud,gl)]
 fg=None;visible=z
 if local.get('cutaway14'):
  from aero14 import read as load_flight
  fg,visible,meta['thrusters']=load_flight(cache,local,w,h,z)
 if fg is not None:
  fleet=alloc(size,4,'f2');fleet.write(fg.tobytes())
 else:fleet=ctx.texture((1,1),4,bytes(8),dtype='f2')
 fleet.use(16);cloud['flightMap'].value=16;adj.append(fleet)
 if meta['scene']=='B':
  from ice import ice_layer
  ice=alloc(size,4,'f2')
  ice.write(np.ascontiguousarray(ice_layer(meta,z,w,h,sec,cam,fov),dtype='f2'))
 else:ice=ctx.texture((1,1),4,bytes(8),dtype='f2')
 ice.use(11);cloud['iceMap'].value=11;adj.append(ice)
 if 'stream1' in cloud:
  for sid in ['1','2','3']:
   cloud['stream'+sid].value=tuple(meta.get('streams',{}).get(sid,[1e5]*3))
  cloud['ruin'].value=tuple(meta.get('wreck',[1e4]*3))
 temporal=name.startswith(('film_','aux_','pre_'))
 cloud['neighbours'].value=int(temporal)
 nearVents=[]
 for index,slug,inc in [(5,'prev',-1),(7,'next',1)]:
  n=max(1,min(480 if meta['scene']=='A' else 96,meta['frame']+inc))
  path=p.with_name(name[:-3]+str(n).zfill(3)+'.exr')
  if name=='pre_A072' and inc==1:path=path.with_name('film_A001.exr')
  if name=='film_A001' and inc==-1 and path.with_name('pre_A072.exr').is_file():path=path.with_name('pre_A072.exr')
  if temporal and path.is_file():
   a,c,d=plate(path);tx,ty=upload(c,d);adj.extend([tx,ty])
  else:a,tx,ty=meta,raw,dep
  if a is not meta:local['beforeCam' if inc<0 else 'afterCam']={k:a[k] for k in ('eye','lens','basis','origin')}
  if a.get('vents'):nearVents.append(a['vents'][0])
  tx.use(index);ty.use(index+1)
  cloud[slug+'Img'].value=index;cloud[slug+'Z'].value=index+1
  cloud[slug+'Eye'].value=tuple(a['eye'])
  cloud[slug+'Basis'].write(np.array(a['basis'],dtype='f4').T.copy().tobytes())
  cloud[slug+'Cam'].value=(36./a['lens'],a['origin'][2])
 if len(nearVents)==2 and not np.allclose(*nearVents):local['ventSpeed15']=12.*(np.array(nearVents[1])-nearVents[0])
 sparks.write(noiseTail(dict(local,shutter=meta['shutter']),z,w,h,sec,cam,fov))
 if meta['scene']=='A' and 3.72<sec<9.4:
  from fault import friction
  rub=alloc(size,1,'f2')
  rub.write(np.ascontiguousarray(friction(local,z,w,h,sec,cam,fov),dtype='f2'))
 elif meta['scene']=='A' and not meta.get('feed') and 194<=meta['frame']<=281:
  from shoe_sparks import sparks as brake_turnings
  rub=alloc(size,1,'f2')
  rub.write(np.ascontiguousarray(brake_turnings(local,z,w,h),dtype='f2'))
 else:rub=ctx.texture((1,1),1,bytes(2),dtype='f2')
 rub.use(12);cloud['frictionMap'].value=12;adj.append(rub)
 if meta['scene']=='B':
  frame_time=meta["source"]
  num=int(frame_time)
  dims,fluid=gas_frame(num)
  frac=frame_time-num
  if frac>.0001:
   _,other=gas_frame(min(120,num+1))
   fluid=cv2.addWeighted(fluid,1.-frac,other,frac,0.)
  mass=ctx.texture3d(dims,1,fluid,dtype="f1")
 else:mass=ctx.texture3d((1,1,1),1,bytes(1),dtype='f1')
 mass.repeat_x=mass.repeat_y=mass.repeat_z=False
 mass.filter=(gl.LINEAR,gl.LINEAR)
 cloud['mass'].value=10;mass.use(10);adj.append(mass)
 src=alloc(size,4,'f2');dst=alloc(size,4,'f2')
 planes=taps.heads(size,src,alloc,adj)
 fbo=ctx.framebuffer(planes);target=ctx.framebuffer([dst])
 for i,t in enumerate((raw,dep,lut,sparks)):t.use(i)
 for prog in [cloud,grade]:
  prog['seconds'].value=sec;prog['wh'].value=size;prog['ascent'].value=int(meta['scene']=='B')
 grade['downlink'].value=cloud['downlink'].value=int(bool(meta.get('feed')))
 if 'tugBasis' in cloud:
  cloud['tugOrigin'].value=tuple(meta.get('tug',[0.,0.,0.]))
  cloud['tugBasis'].write(np.asarray(meta.get('tugBasis',np.eye(3)),dtype='f4').T.copy().tobytes())
 if 'shortCount' in cloud:
  si=meta.get('thrusters',[])
  assert len(si)<=4
  cloud['shortCount'].value=len(si)
  if si:
   mat=np.zeros((4,4,4),'f')
   for index,(axis,up,unit,energy,start,end) in enumerate(si):
    mat[:,index,:]=[[*start,energy],[*end,unit],[*axis,0.],[*up,0.]]
   for channel,tag in enumerate(('shortOpen','shortShut','shortDir','shortSeam')):cloud[tag].write(mat[channel].tobytes())
 if 'padGlow' in cloud:
  from brake import power,shoe_z
  n=float(meta['frame'])
  relevant=meta['scene']=='A' and not meta.get('feed') and not meta.get('prelude') and 194<=n<=281
  cloud['padGlow'].value=tuple(power(n,j)/327. for j in range(4)) if relevant else (0.,)*4
  cloud['padZ'].value=shoe_z(n)-.79 if relevant else 0.
 cloud['basis'].write(cam.T.copy().tobytes())
 cloud['eye'].value=tuple(meta['eye']);cloud['fov'].value=fov;cloud['originZ'].value=meta['origin'][2]
 cloud['quality'].value=(1.42 if temporal else 1.65) if max(w,h)>2500 else 1.
 cloud['shutter'].value=meta.get('shutter',.335)
 vents=meta.get('vents',[[1e4]*3]*2)
 cloud['rupture'].value=tuple(vents[0]);cloud['auxRupture'].value=tuple(vents[1])
 if meta['scene']=='A'and -.99<sec<5.34:
  from tumble16 import vent_frame
  turn,bends=vent_frame(sec)
  cloud['turn07'].write(np.array(turn.T,dtype='f4',order='C').tobytes())
  cloud['tiltInner16'].value=tuple(bends[0]);cloud['tiltOuter16'].value=tuple(bends[1])
 if meta['scene']=='A':
  from flyby import dust
  flecks=alloc((w//2,h//2),4,'f2')
  flecks.write(dust(local,visible,w,h,sec,cam,fov))
 else:flecks=ctx.texture((1,1),4,bytes(8),dtype='f2')
 flecks.use(15);cloud['passMap'].value=15;adj.append(flecks)
 if HAS_JET:
  from jet.plume import bind_jet
  adj.append(bind_jet(ctx,cloud,Path(os.environ.get('XVI_FUEL',cache))/'jet',meta['frame'] if meta['scene']=='B' else 0))
 from chips15 import bind as exposure15
 if visible is not z:
  truePlane=alloc(size,1,'f4')
  truePlane.write(np.ascontiguousarray(visible,dtype='f4'))
  adj.append(truePlane)
 else:truePlane=dep
 adj.extend(exposure15(local,ctx,gl,truePlane,cloud,w,h,sec))
 dep.use(1)
 fbo.use();volume.render(vertices=3)
 src.build_mipmaps();src.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
 src.use(4)
 if local['scene']=='B':
  dressed=alloc(size,4,'f2')
  glass=ctx.framebuffer([dressed]);adj.extend([glass,dressed])
  dep.use(1);wet['padDepth'].value=1
  wet['negative'].value=4;wet['wh'].value=size
  wet['pod'].value=int(bool(local.get('feed')))
  wet['seconds'].value=sec;wet['shutter'].value=meta['shutter']
  glass.use();optics.render(vertices=3)
  dressed.build_mipmaps();dressed.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
  dressed.use(4)
 truePlane.use(13)
 grade["planeMap"].value=13
 grade["focalPlane"].value=meta["focus"]
 target.use();printFilm.render(vertices=3)
 pix=np.frombuffer(target.read(components=3,alignment=1,dtype='f2'),np.float16).reshape(h,w,3)
 pix=(np.clip(pix.astype(np.float32),0.,1.)*65535.+.5).astype(np.uint16)
 if taps.active:
  taps.record(ctx,gl,name,size,raw,dep,planes,alloc)
  taps.recovery(ctx,gl,name,size,raw,dep,planes,alloc,fbo,volume,cloud,fleet,fg)
 for t in (target,fbo,raw,dep,sparks,src,dst,*adj):t.release()
 from settle15 import reduce_hits
 reduce_hits(pix,meta)
 suffix='.tif' if temporal else '.png'
 opt=[cv2.IMWRITE_TIFF_COMPRESSION,1] if temporal else [cv2.IMWRITE_PNG_COMPRESSION,2]
 dest=out/(key+suffix)
 if dest.exists() and dest.stat().st_nlink>1:raise RuntimeError('Shared plate '+str(dest))
 from persist14 import pending,publish
 tmp=pending(dest)
 if not write_pixels(str(tmp),cv2.cvtColor(pix,cv2.COLOR_RGB2BGR),opt):raise IOError(key)
 publish(tmp,dest)
if __name__=='__main__':
 start=time.time()
 for arg in sys.argv[1:]:
  keys=[f'film_{shot}{i:03d}' for shot in 'BA' for i in range(1,481 if shot=='A' else 97)] if arg=='film' else [f'film_{arg}{i:03d}' for i in range(1,481 if arg=='A' else 97)] if arg in ('B','A') else ['hi_B055','hi_A295','hi_A194','hi_A404'] if arg=='hi' else [arg]
  for key in keys:
   process(key);print(key,round(time.time()-start,2),flush=True)
