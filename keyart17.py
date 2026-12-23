"""Rebuild frame 210's cover from 16-bit RGB, a holdout and separate typographic masks."""
from pathlib import Path
import sys,argparse,cv2,numpy as np,moderngl as gl
D=Path(__file__).resolve().parent
def read(f):
 a=cv2.imdecode(np.fromfile(f,dtype='u1'),-1)
 if a is None:raise FileNotFoundError(f)
 return a
def put(f,x):
 ok,data=cv2.imencode(f.suffix,x,[1,96,7,0x111111]if f.suffix=='.jpg'else[cv2.IMWRITE_TIFF_COMPRESSION,1])
 assert ok
 data.tofile(f)
vs="""#version 430 core
out vec2 st;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);st=p;gl_Position=vec4(2.*p-1.,0,1);}"""

def compose(suffix='',exposure=1.):
 art=D/'design/keyart'
 out=D/'out';out.mkdir(exist_ok=True)
 title=read(art/('type'+suffix+'.png'))[:,:,::-1]
 h,w=title.shape[:2]
 ctx=gl.create_standalone_context(require=430)
 p=ctx.program(vertex_shader=vs,fragment_shader=(D/'keyart17.frag').read_text('utf-8-sig'));v=ctx.vertex_array(p,[])
 def texture(idx,name,x,f='f1'):
  if name not in p:return
  a=ctx.texture((x.shape[1],x.shape[0]),x.shape[2],np.ascontiguousarray(x).tobytes(),dtype=f)
  a.build_mipmaps();a.repeat_x=a.repeat_y=False
  a.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
  a.use(idx);p[name].value=idx;return a
 t=ctx.texture((w,h),4,dtype='f2');f=ctx.framebuffer([t]);f.use();p['size'].value=(w,h)

 q=read(art/'camera.png')
 assert q.shape==(3072,4096,3)and q.dtype==np.uint16
 photograph=texture(0,'photograph',np.ascontiguousarray(q[:,:,::-1],dtype='f')/65535.,'f4')
 # The PNG maps blue to the foreground, green to the carriage.
 field=texture(2,'holdout',read(art/'hold.png'))
 shade=cv2.resize(q[:,:,1],(640,480),interpolation=cv2.INTER_AREA).astype('f')/20570.
 shade=cv2.GaussianBlur(shade,(0,0),5.2)
 smoke=texture(3,'density',np.uint8(np.minimum(shade*155.,255))[:,:,None])
 p['style'].value=0.
 p['exposure'].value=exposure
 y=max(0,round(.566*4096-h))
 p['gate'].value=(0,y/3072,1,h/3072)
 glyphs=texture(1,'letters',title)
 v.render(vertices=3)
 raw=np.frombuffer(f.read(components=3,dtype='f2',alignment=1),np.float16).reshape(h,w,3)
 frame=np.uint16(np.clip(raw[:,:,::-1].astype('f')*65535.+.46,0,65535))
 put(out/('Cover'+suffix+'.tif'),frame)
 thumb=cv2.resize(frame,(1920,round(h*1920/w)),interpolation=cv2.INTER_LANCZOS4)
 put(out/('Cover'+suffix+'.jpg'),np.uint8((np.float32(thumb)+128.)/257.))
 for obj in (photograph,field,smoke,glyphs,f,t,v,p,ctx):obj.release()
 print('Composited at',w,h)
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--crop',choices=['wide','book','43'],default='wide')
 a.add_argument('--exposure',type=float,default=1.)
 o=a.parse_args()
 compose({'wide':'','book':'-book','43':'-43'}[o.crop],o.exposure)
