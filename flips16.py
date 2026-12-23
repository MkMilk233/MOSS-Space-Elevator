"""Orthographic shutter renderer for the flip display. One OpenGL 4.3 device.
Accepts an RGB opening photograph; pass --picture to use a local file.
"""
from pathlib import Path
import sys,time,os,math,argparse
import numpy as np,cv2,moderngl as gl
from PIL import Image
from pacing16 import ROOT,D,M,SHAPES,TAIL,TURN,dimensions,lattice,phase
cv2.setNumThreads(1)
VERT="""#version 430
void main(){
 vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
 gl_Position=vec4(p*2.-1.,0.,1.);
}
"""
def fetch(path):
 img=cv2.imdecode(np.fromfile(str(path),dtype='u1'),cv2.IMREAD_COLOR|cv2.IMREAD_ANYDEPTH)
 if img is None:raise IOError(path)
 return img
def initial(which,picture=None):
 if picture is not None:return fetch(Path(picture))
 p=M/'work'/('chase'if which=='wide'else'mobile')/'frames/A480.tif'
 if not p.exists():raise FileNotFoundError('Missing opening photograph. Set --picture')
 return fetch(p)
class Projector:
 def __init__(self,which,picture=None,scale=1,samples=10):
  w,h,nx,ny,edge=dimensions(which)
  self.w,self.h=round(w*scale),round(h*scale)
  self.samples=samples
  self.which=which
  self.events=lattice(which=='tall')[2]
  self.plates=[]
  self.ctx=gl.create_standalone_context(require=430)
  self.g=self.ctx.program(vertex_shader=VERT,fragment_shader=(D/'flips16.frag').read_text('utf-8-sig'))
  self.mesh=self.ctx.vertex_array(self.g,[])
  self.g['grid'].value=(nx,ny)
  self.g['pitch'].value=edge*scale
  self.g['resolution'].value=(self.w,self.h)
  self.g['frontInk'].value=0;self.g['backInk'].value=1
  self.g['weight'].value=1./samples
  self.fbo=self.ctx.simple_framebuffer((self.w,self.h),components=4,dtype='f4')
  self.fbo.use()
  self.ctx.enable(gl.BLEND);self.ctx.blend_func=(gl.ONE,gl.ONE)
  self.stills=[]
  for name in [None,'wish']:
   raw=initial(which,picture) if name is None else fetch(ROOT/'press'/which/(name+'.png'))
   if raw.shape[:2]!=(self.h,self.w):raw=cv2.resize(raw,(self.w,self.h),interpolation=cv2.INTER_AREA)
   if raw.dtype==np.uint8:raw=raw.astype('uint16')*np.uint16(257)
   self.stills.append(raw)
   arr=np.ascontiguousarray((raw[:,:,::-1].astype('f')/65535.).astype('f2'))
   z=self.ctx.texture((self.w,self.h),3,arr,dtype='f2',alignment=1)
   z.repeat_x=z.repeat_y=False;z.build_mipmaps(0,5)
   z.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
   self.plates.append(z)
  # A stratified sample pattern for the shutter, edges and area source.
  rng=np.random.default_rng(55007)
  self.pattern=np.array([((rng.permutation(samples)+.5)/samples-.5)for _ in range(4)]).T
 def expose(self,j):
  if j==0:return self.stills[0]
  if j>=TURN:return self.stills[1]
  self.plates[0].use(0);self.plates[1].use(1)
  self.g['lining'].value=(.57,.211,.095)
  self.fbo.clear()
  events=self.events;block=np.zeros((96,4),'f')
  for s,(dx,dy,lx,ly) in enumerate(self.pattern):
   stamp=j+((s+.5)/self.samples-.5)*.464
   for i,(x,y,a,k,b,d) in enumerate(events):
    f=phase(stamp,b,d)
    c,sn=(1.,0.)if f==0. else (-1.,0.)if f==1. else (math.cos(math.pi*f),k*math.sin(math.pi*f))
    block[i]=(c,sn,a,f)
   self.g['hinge'].write(block)
   self.g['jitter'].value=float(dx),float(dy)
   self.g['lampJitter'].value=float(lx),float(ly)
   self.mesh.render(gl.TRIANGLES,vertices=3)
  linear=np.frombuffer(self.fbo.read(components=3,dtype='f4'),dtype='f').reshape(self.h,self.w,3)
  return np.ascontiguousarray(np.uint16(np.sqrt(np.clip(linear,0.,1.))*65535.+.5)[:,:,::-1])
 def close(self):
  self.mesh.release();self.fbo.release()
  for t in self.plates:t.release()
  self.g.release();self.ctx.release()
def save(here,key,img,review):
 if review:
  name=here/(f'{key:03d}.jpg')
  pic=Image.fromarray(np.uint8(img[:,:,::-1]/257.+.5));pic.save(name,quality=97,subsampling=0)
 else:
  assert img.dtype==np.uint16
  name=here/f'{key:03d}.tif'
  ok,raw=cv2.imencode('.tif',img,[cv2.IMWRITE_TIFF_COMPRESSION,1])
  if not ok:raise IOError(name)
  tmp=name.with_suffix('.part');raw.tofile(tmp);tmp.replace(name)
def main():
 pa=argparse.ArgumentParser()
 pa.add_argument('which',choices=SHAPES)
 pa.add_argument('keys',type=int,nargs='*')
 pa.add_argument('--preview',action='store_true')
 pa.add_argument('--samples',default=10,type=int)
 pa.add_argument('--picture',type=Path)
 ar=pa.parse_args();ispr=ar.preview
 here=ROOT/('test' if ispr else 'display')/ar.which/'wish'
 here.mkdir(exist_ok=True,parents=True)
 t=time.monotonic()
 p=Projector(ar.which,ar.picture,.25 if ispr else 1.,ar.samples)
 try:
  for key in ar.keys or range(TURN+1):
   img=p.expose(key)
   save(here,key,img,ispr)
   print(ar.which,key,round(time.monotonic()-t,2),flush=True)
   if not ispr:time.sleep(float(os.getenv('XVI_REST_PRESS','.18')))
 finally:p.close()
if __name__=='__main__':main()
