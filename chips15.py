"""Debris from the fluid source points, tiny pressure flakes from the counter-car,
and entrained water droplets at the launch cradle. A particle is exposed only
where its projected trail is in front of the true foreground depth."""
from pathlib import Path
from functools import lru_cache
from breaches15 import V,ramp,rates
import numpy as np
import math,os
D=Path(__file__).resolve().parent
@lru_cache(None)
def stock(seed,n):
 r=np.random.default_rng(seed)
 return r.random((11,n),dtype=np.float32),r.normal(0.,1.,size=(n,3)).astype('f'),r.normal(0.,1.,size=(n,3)).astype('f')
def join(q,v,color,size,intensity,alpha,spark):
 k=intensity>.0004
 return np.column_stack((q[k],v[k],color[k],size[k],intensity[k],np.broadcast_to(alpha,len(k))[k],np.broadcast_to(spark,len(k))[k])).astype('f')
@lru_cache(maxsize=1)
def supply():
 # Sample the breach at emission. A detached chip retains its launch
 # state when a valve closes or another service line flashes.
 return np.stack([rates(j)[:,:2] for j in range(-48,483)])
def leak(n):
 count=42480
 idx=np.arange(count)%len(V)
 path=V[idx]
 t=n/24.
 seed,off,axis=stock(144063,count)
 age,spin,mass,power,r,kind,ttl,hue,side,angle,bubble=seed
 burst=(kind<.323)&np.isin(idx,[0,5,1,8,11,7])
 begin=np.choose(idx,[194.,195.,190.,189.,200.,194.,212.,184.,381.,387.,356.,397.,409.,350.,333.])
 time=np.where(burst,(n-begin)/24.-.54*age*age,(age*6.43+t)%6.43).astype('f')
 cool=kind>.70
 plume=.89*path[:,4:7]+axis*(.137+side*.467)[:,None]
 speed=(.29+.91*r**2)*path[:,7]*np.where(burst,1.41,1.)*np.where(cool,1.32,1.)
 v=plume*speed[:,None]
 q=path[:,:3]+(.51*path[:,3:4])*off+v*time[:,None]
 birth=np.clip(n-time*24.+48.,.0,529.)
 base=birth.astype(np.int32)
 f=(birth-base).astype('f')[:,None]
 src=supply()
 first=src[base,idx]*(1.-f)+src[base+1,idx]*f
 gain=first[:,0]*np.clip(1.+.5*first[:,1],.0,1.63)
 life=.43+ttl**1.6*5.69
 f=ramp(time/.136)*(1.-ramp((time-.16)/life))*ramp((n-126.)/28.)
 f*=gain*np.where(burst,1.29,.87)
 turn=spin*5.124+time*(.56+2.21*angle)
 flare=(.5+.5*np.cos(turn))**11.
 thermal=np.where((idx==10)|(idx==9)|(idx==12),.08,path[:,9])
 hot=(mass>.42)&(bubble<thermal)&(~cool)
 heat=(.58+5.94*power**4.3)*np.exp(-np.clip(time,0.,17.)/(.281+1.6*mass))*(1.+.763*flare)
 heat*=np.where(burst,3.6,1.)
 silver=(.016+(.09+1.121*power**2.1)*(.07+flare))*np.where(side>.7,.761,1.)
 color=np.where(hot[:,None],np.column_stack([heat,heat*(.18+.33*hue),heat*(.023+.129*hue)]),silver[:,None]*np.array([.702,.862,1.]))
 size=np.where(cool,.12+.892*mass**6,.142+.461*mass**5)
 return join(q,v/24.,color,size,f,np.where(hot,.132,.84),np.where(hot,.982,.15))
def outer(n):
 # Cloud of passive fragments beyond the arms. This volume accelerates through
 # the picture when the camera passes the docking towers and turns past the limb.
 N=10033
 seed,r,p=stock(274921,N)
 epoch,speed,u,x,y,hue,angle,spin,heat,s,fast=seed
 k=np.arange(N)%5
 origins=np.array([[-596.,449.,3363.],[-269.,450.,3230.],[-825.,310.,3143.],[-333.,178.,3606.],[185.,543.,3283.]],'f')[k]
 bias=np.array([[-42.,58.,42.],[-33.,64.,10.],[-72.,6.,-22.],[-18.,37.,65.],[24.,77.,22.]],'f')[k]
 v=(bias+r*[21.,17.,20.])*(.17+.98*speed*speed)[:,None]
 t=n/24.-(4.68+epoch*11.6)
 xyz=origins+v*t[:,None]+p*[62.,37.,58.]
 size=.071+.411*s**2+.74*s**12.
 phase=t*(.281+.872*spin)+angle*6.283
 align=(np.sin(phase)*.5+.5)**9.3
 key=(.034+.208*y+.83*y**7.)*(.158+1.91*align)*(.29+1.72*x)
 fire=(heat>.847)*(.47+1.54*y**4.)*np.exp(-np.maximum(0.,t-4.72)*.306)
 c=key[:,None]*np.array([.686,.831,.964])+fire[:,None]*np.array([1.,.211,.044])
 f=ramp(t*.68)*ramp((n-183.)/83.)*(.64+.51*u)
 return join(xyz,v/24.,c,size,f,.83,.274)
def scrape(m,n):
 # Detachment point is sampled from the moving wreck's port-side radiator.
 seed,r,p=stock(9145,3528)
 birth,heat,u,x,y,hue,angle,spin,dirn,s,fast=seed
 from tumble16 import debris
 from flightclock16 import seconds
 t0=float((m['source']-1)/24.)
 t=t0-seconds(34.9+13.88*birth)
 dv=np.array([11.,8.,23.])+r*np.array([17.,14.,37.])
 # Continuity of translation and local angular velocity at release.
 xyz,v=debris(t0,t,dv)
 xyz+=p*[2.4,3.1,4.6]
 phase=spin*6.28+t*(1.71+hue*8.1)
 glint=(np.cos(phase)*.5+.5)**4
 size=.011+.108*s**3.
 col=(.048+glint*(.76+4.21*y**4))[:,None]*np.array([.686,.817,1.])
 c=np.where((heat>.59)[:,None],col*np.array([3.4,1.28,.26]),col)
 f=ramp(t/.064)*(1.-ramp(t/(.165+.72*fast)))
 return join(xyz,v*(m.get('rate',1.)/24.),c,size,f*.825,.71,.52)
def blackbox(m,n):
 parts=[]
 if not m.get('prelude') and not m.get('feed'):
  if 34<=n<70 and 'vents' in m:parts.append(scrape(m,n))
  if n>126:parts.append(leak(n))
  if n>183:parts.append(outer(n))
 return parts
def launch(m,n,tm):
 # Suppression manifolds on three sides of each well. Coarse globules have
 # ballistic inertia. Fine drops decelerate in the sheared air under the deck.
 N=31967
 seed,r,p=stock(754813,N)
 birth,well,side,alpha,flow,rad,spin,speed,x,y,shape=seed
 idx=np.arange(N)%4
 base=np.asarray(m['jets'])[idx]
 az=side*2.*np.pi
 d=np.column_stack((np.cos(az),np.sin(az),np.zeros(N)))
 center=base+d*(8.+2.4*well)[:,None];center[:,2]=-49.+3.*p[:,2]
 a=(birth*1.84+tm)%1.84
 start=tm-a
 flash=ramp((start-.053)*4.3)*(1.-ramp((start-1.281)*.71))
 v=(d*(6.91+18.61*speed)[:,None]+r*[4.2,3.3,3.45])+np.array([.0,-4.4,3.6])
 v[:,2]+=1.9+13.9*flow**2+flash*7.22
 drag=.318+2.416*(1.-rad)**2
 t=(1.-np.exp(-np.maximum(0.,a)*drag))/drag
 xyz=center+v*t[:,None]
 xyz[:,2]-=4.905*(a-t)*2./drag
 vel=v*np.exp(-a*drag)[:,None];vel[:,2]-=9.81*t
 size=.008+.036*rad**5.
 life=.428+1.29*shape
 g=ramp(a/.056)*(1.-ramp(a/life))*(.096+.663*flash)
 scale=.031+(.121+2.86*alpha**10.)*(.727+.291*np.sin(spin*52.+tm*11.))
 color=scale[:,None]*(np.array([.721,.876,1.])+flash[:,None]*np.array([2.06,.637,.023]))
 return [join(xyz,vel*m.get('rate',1.)/24.,color,size,g,.56,.443)] if tm<3.83 else []
def bind(m,ctx,gl,tex,cloud,w,h,tm):
 n=m['frame']
 batches=blackbox(m,n) if m['scene']=='A' else launch(m,n,tm)
 extra=[]
 if batches:
  if not hasattr(bind,'prog'):
   bind.prog=ctx.program(vertex_shader=(D/'shard15.vert').read_text(encoding='utf-8-sig'),fragment_shader=(D/'shard15.frag').read_text(encoding='utf-8-sig'))
  pr=bind.prog
  depth=tex
  a=m.get('beforeCam',m);b=m.get('afterCam',m)
  for suffix,data in [('',m),('0',a),('1',b)]:
   pr['eye'+suffix].value=tuple(data['eye'])
   pr['cam'+suffix].write(np.array(data['basis'],'f').T.copy().tobytes())
  pr['lens'].value=(a['lens'],m['lens'],b['lens'])
  pr['zbuf'].value=1
  pr['wh'].value=(w,h)
  pr['shutter'].value=m['shutter'];pr['wide'].value=1.15 if m['scene']=='A' else 1.23
  pr['focal'].value=m['focus']
  particles=np.concatenate(batches)
  # Alpha compositing of dark solid fragments is back to front.
  dp=(np.array(m['eye'])-particles[:,:3])@np.asarray(m['basis'])[:,2]
  idx=np.argsort(-dp)
  particles=particles[idx[dp[idx]>2.3]]
  q=ctx.texture((w,h),4,dtype='f2')
  fbo=ctx.framebuffer([q])
  fbo.use();fbo.clear(0,0,0,0);depth.use(1)
  if len(particles)>0:
   buf=ctx.buffer(np.ascontiguousarray(particles,dtype='f4'))
   vao=ctx.vertex_array(pr,[(buf,'3f 3f 3f 4f /i','pt','vel','radiance','mode')])
   ctx.enable(gl.BLEND);ctx.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA
   vao.render(gl.TRIANGLES,vertices=6,instances=len(particles))
   ctx.disable(gl.BLEND);vao.release();buf.release()
  extra.append(fbo)
 else:q=ctx.texture((1,1),4,bytes(8),dtype='f2')
 q.use(19);q.repeat_x=q.repeat_y=False
 cloud['shardMap'].value=19;extra.append(q)
 return extra
