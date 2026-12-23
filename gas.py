"""Pressure projected grid simulation of launch deluge. python gas.py [draft]"""
import sys,time,zlib,struct,os
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'deps'))
import moderngl as gl
import numpy as np
from concurrent.futures import ThreadPoolExecutor
draft='draft' in sys.argv
start=time.perf_counter()
ctx=gl.create_standalone_context(require=430)
folder=Path(os.getenv('FLOW_ROOT',D))/('simtest' if draft else 'sim3')
folder.mkdir(exist_ok=True)
dims=(224,140,112) if draft else (448,280,224)
scale=224/dims[0]
sub=1 if draft else 2
iters=14 if draft else 22
dt=1/(24*sub)
groups=tuple(k//j for k,j in zip(dims,(8,4,4)))
def field(k,dt='f2'):
 obj=ctx.texture3d(dims,k,dtype=dt)
 obj.repeat_x=obj.repeat_y=obj.repeat_z=False
 obj.filter=gl.LINEAR,gl.LINEAR
 return obj
state=field(4);tmp=field(4);correct=field(4);deriv=field(4)
press=[field(1),field(1)];smoke=field(1,'f1')
rand=ctx.texture3d((64,64,64),3,np.random.default_rng(3127).integers(0,256,(64,64,64,3),dtype=np.uint8).tobytes(),dtype='f1')
rand.filter=(gl.LINEAR,gl.LINEAR)
rand.use(4)
source=(D/'solve.glsl').read_text(encoding='utf-8-sig')
def make(step):
 c=ctx.compute_shader('#version 430 core\n#define '+step+'\n'+source)
 for k,v in [('dt',dt),('h',scale),('inv',tuple(1./n for n in dims))]:
  if k in c:c[k].value=v
 return c
pred,adv,curl,jac,proj,output=map(make,'PREDICT CORRECT CURLDIV RELAX PROJECT OUTPUT'.split())
def run(c,target=None,t=None):
 if target is not None:target.bind_to_image(0,read=False,write=True)
 if t is not None:c['sec'].value=t
 c.run(*groups)
 ctx.memory_barrier()
def save(data,frame):
 data=struct.pack('3i',*dims)+zlib.compress(data,1)
 (folder/('%03d.smk'%frame)).write_bytes(data)
# Explicitly initialise state and warm-start pressure.
state.write(bytes(np.prod(dims).item()*8))
press[0].write(bytes(np.prod(dims).item()*2))
writer=ThreadPoolExecutor(5)
jobs=[]
print(ctx.info['GL_RENDERER'],dims,dt,iters,flush=True)
first=-40
if os.getenv('FLOW_PROOF')=='1':first=-1
for frame in range(first,3 if os.getenv('FLOW_PROOF')=='1' else 121):
 for j in range(sub):
  t=(frame-1-(sub-1-j)/sub)/24.
  state.use(0);run(pred,tmp)
  tmp.use(1);run(adv,correct,t)
  correct.use(0);run(curl,deriv)
  deriv.use(2)
  for k in range(iters):
   press[k%2].use(3)
   press[1-k%2].bind_to_image(1,read=False,write=True)
   run(jac)
  press[0].use(3)
  run(proj,state)
 if os.getenv('FLOW_REST'):
  ctx.finish();time.sleep(float(os.getenv('FLOW_REST')))
 if frame>0:
  state.use(0);smoke.bind_to_image(2,read=False,write=True);run(output)
  data=smoke.read()
  jobs.append(writer.submit(save,data,frame))
 if frame%10==0 or frame==1:
  ctx.finish()
  print(frame,'t',round(time.perf_counter()-start,2),'dens',round(np.frombuffer(data,np.uint8).mean(),3) if frame>0 else '-',flush=True)
for j in jobs:j.result()
writer.shutdown()
