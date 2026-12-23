"""XV. Inferno cache using moving pressure jets, transported density/heat and a solid station mask."""
from pathlib import Path
import sys,time,os,struct,zlib,argparse,math
from breaches15 import *
import moderngl as gl
D=Path(__file__).resolve().parent
C=Path(os.environ.get('SEV13_CACHE',D))
def save(dest,data):
 tmp=dest.with_suffix('.writing')
 if tmp.is_symlink() or (tmp.exists() and tmp.stat().st_nlink!=1):raise RuntimeError(tmp)
 with tmp.open('wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.replace(tmp,dest)
def run(scale,first,last,select,delay):
 ctx=gl.create_standalone_context(require=430)
 folder=C/'breach'
 target=folder/('final' if scale==1 else 'look');target.mkdir(parents=True,exist_ok=True)
 mask=(folder/f'blocks{scale}.map').read_bytes()
 shape=struct.unpack('<3i',mask[:12]);assert shape==tuple(q//scale for q in dims)
 groups=tuple(d//t for d,t in zip(shape,(8,4,4)))
 cells=int(np.prod(shape))
 def field(n,dt='f2',init=None):
  t=ctx.texture3d(shape,n,init,dtype=dt);t.filter=(gl.LINEAR,gl.LINEAR)
  t.repeat_x=t.repeat_y=t.repeat_z=False
  return t
 state=field(4,init=bytes(cells*8));pred=field(4);corrected=field(4);div=field(4)
 warm=[field(1,init=bytes(cells*2)),field(1)]
 press=[field(1,init=bytes(cells*2)),field(1)]
 blocks=field(1,'f1',np.uint8(np.frombuffer(zlib.decompress(mask[12:]),np.uint8)*255).tobytes())
 noise=ctx.texture3d((64,64,64),3,np.random.default_rng(71271).integers(0,256,(64,64,64,3),dtype='u1').tobytes(),dtype='f1')
 noise.filter=gl.LINEAR,gl.LINEAR
 noise.use(4);blocks.use(5);ex=field(4,'f1')
 text=(D/'blow15.glsl').read_text(encoding='utf-8-sig')
 sub=2 if scale==1 else 1;iters=18 if scale==1 else 12
 def build(mode):
  p=ctx.compute_shader('#version 430 core\n#define '+mode+'\n'+text)
  for k,v in [('h',scale*pitch),('dt',1/(24*sub)),('lo',tuple(origin)),('inv',tuple(1./d for d in shape)),('incident',key)]:
   if k in p:p[k].value=v
  if 'site' in p:p['site'].write(columns().tobytes())
  return p
 adv,correct,diverge,relax,project,scatter=[build(v)for v in 'PREDICT CORRECT DIV RELAX PROJECT SCATTER'.split()]
 def step(p,dst=None):
  if dst is not None:dst.bind_to_image(0,read=False,write=True)
  p.run(*groups);ctx.memory_barrier()
 print('PRESSURE GRID',ctx.info['GL_RENDERER'],shape,sub,iters,flush=True)
 t0=time.perf_counter()
 for n in range(first,last+1):
  for i in range(sub):
   nt=n-1+(1+i)/sub
   state.use(0);step(adv,pred)
   pred.use(1);warm[0].use(6);warm[1].bind_to_image(1,read=False,write=True)
   correct['on'].write(rates(nt).tobytes());correct['sec'].value=nt/24.
   step(correct,corrected)
   corrected.use(0);step(diverge,div);div.use(2)
   for j in range(iters):
    press[j%2].use(3);press[1-j%2].bind_to_image(1,read=False,write=True)
    step(relax)
    if j%6==5 and scale==1:
     ctx.finish()
     if delay>0:time.sleep(delay*.16)
   press[0].use(3);step(project,state)
   warm.reverse();ctx.finish()
   if delay>0:time.sleep(delay*.5)
  if n>=118 and (not select or n in select):
   state.use(0);warm[0].use(6);scatter['on'].write(rates(n).tobytes())
   ex.bind_to_image(2,read=False,write=True);step(scatter)
   buf=ex.read()
   raw=struct.pack('<3i',*shape)+zlib.compress(buf,1)
   save(target/f'{n:03d}.se',raw)
   if n%12==0 or select or n in [118,194,378,480]:
    a=np.frombuffer(buf,np.uint8).reshape(-1,4)
    d=a[:,0];print('WRITE',n,round(time.perf_counter()-t0,1),len(raw),int(d.max()),int((d>12).sum()),int(a[:,1].max()),flush=True)
  elif n%24==0:
   a=np.frombuffer(state.read(),'<f2').reshape(-1,4)[::107]
   assert np.isfinite(a).all()
   print('STEP',n,round(time.perf_counter()-t0,2),np.round(a.astype('f4').max(0),3),flush=True)
 ctx.release()
 print('SOLVE COMPLETE',first,last,round(time.perf_counter()-t0,2),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 a.add_argument('--scale',type=int,default=1)
 a.add_argument('--first',type=int,default=-47);a.add_argument('--last',type=int,default=480)
 a.add_argument('--frames',type=int,nargs='+');a.add_argument('--delay',type=float,default=.026)
 opt=a.parse_args()
 run(opt.scale,opt.first,opt.last,opt.frames,opt.delay)
