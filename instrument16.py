"""Optional photography taps for the 27-second breakdown.
Every layer is an output of the actual Cycles + GLSL film path. If the taps
are switched off the main shader and its single output are used as written.
The technical preview is compressed once with a neutral display shoulder.
"""
import os,json,math
from pathlib import Path
import numpy as np,cv2
from coverage16 import live,hidename,show
from persist14 import write_pixels,pending,publish
D=Path(__file__).resolve().parent
studio=Path(os.environ.get('XVI_STUDIO',D))
active=os.getenv('XVI_LAYERS','')=='1'
portrait=os.getenv('XVI_VERTICAL_VFX','')=='1'
if portrait and os.getenv('XVI_NATIVE','')!='1':
 studio=studio/'vertical'/os.getenv('XVI_PORTRAIT_SET','full')
index={live(i):i for i in range(648)}
passes={
 'metal':[(21,150)],
 'depth':[(96,151)],
 'deck':[(96,227),(291,379)],
 'gas':[(300,461)],
 'comp':[(21,95),(161,299),(365,586)],
 'harbor':[(502,523)],'craftmatte':[(502,523)]
}
def layers(i):
 return [k for k,r in passes.items() if any(a<=i<=b for a,b in r)]
def layerpath(i,kind):
 return studio/'layers16'/kind/('%04d.tif'%i)
def complete(name):
 i=index.get(name)
 return i is None or all(layerpath(i,k).is_file() for k in layers(i))
def instrument(st):
 if not active:return st
 for a,b in [
    ('out vec4 rgba;', '''layout(location=0) out vec4 rgba;
layout(location=1) out vec4 deck16;
layout(location=2) out vec4 gas16;
'''),
    (' if(s>6.4){\n  vec3 noPlume=col;', ''' deck16=vec4(col,1.);
 if(s>6.4){
  vec3 noPlume=col;'''),
    ('  if(s>4.78||downlink>0)col=space7(col,c0,rd,z,ground);','''  deck16=vec4(col,1.);
  if(s>4.78||downlink>0)col=space7(col,c0,rd,z,ground);
  gas16=vec4(col,1.);'''),
    (' vec3 total=col*trans+scatterCol;', ''' deck16=vec4(col,1.);
 gas16=vec4(scatterCol,1.-trans);
 vec3 total=col*trans+scatterCol;''')]:
  assert st.count(a)==1,a
  st=st.replace(a,b)
 return st
def heads(size,src,make,adj):
 result=[src]
 if active:
  for _ in range(2):
   t=make(size,4,'f2');adj.append(t);result.append(t)
 return result
vs="""#version 430 core
out vec2 uv;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}"""
fs="""#version 430 core
in vec2 uv;
layout(location=0) out vec4 outRGB;
uniform sampler2D plate;
uniform int depth16;
uniform float gain;
void main(){
 vec3 c=textureLod(plate,uv,0.).rgb;
 if(depth16>0){
  float x=1.-smoothstep(1.,4.1,log(max(c.r,1.))/log(10.));
  vec3 y=mix(vec3(.006,.034,.047),vec3(.465,.695,.74),x);
  y=mix(y,vec3(1.,.955,.879),pow(x,4.));
  outRGB=vec4(y,1.);
  return;
 }
 c=max(c*gain,vec3(.0));
 // Scene-referred intermediate preview. Keep neutral blacks, no lens, no final grade.
 vec3 q=c/(.52+c);
 vec3 srgb=mix(12.92*q,1.055*pow(q,vec3(1./2.4))-.055,step(.0031308,q));
 outRGB=vec4(clamp(srgb,0.,1.),1.);
}"""
unit=None
def record(ctx,gl,name,size,raw,dep,planes,make,clean=False):
 global unit
 i=index.get(name)
 if not active or i is None or not layers(i):return
 w,h=size
 if unit is None:
  q=ctx.program(vertex_shader=vs,fragment_shader=fs);q['plate'].value=0
  unit=(q,ctx.vertex_array(q,[]))
 q,vao=unit
 tmp=make(size,4,'f2')
 buf=ctx.framebuffer([tmp]);buf.use()
 for kind in (['harbor']if clean else [k for k in layers(i) if k not in ('harbor','craftmatte')]):
  t={'harbor':planes[0],'metal':raw,'depth':dep,'comp':planes[0],'deck':planes[1],'gas':planes[2]}[kind]
  q['depth16'].value=int(kind=='depth')
  q['gain'].value=(.742 if i<96 else .592) if kind=='metal' else (.656 if i<96 else .55)
  t.use(0)
  vao.render(vertices=3)
  x=buf.read(components=3,alignment=1,dtype='f2')
  pixels=np.frombuffer(x,dtype=np.float16).reshape(h,w,3)
  assert np.isfinite(pixels).all(),(kind,i)
  a=(np.float32(pixels)*65535.+.5).astype('uint16')
  p=layerpath(i,kind)
  p.parent.mkdir(exist_ok=True,parents=True)
  temp=pending(p)
  if not write_pixels(str(temp),cv2.cvtColor(a,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_TIFF_COMPRESSION,1]):
   raise OSError(p)
  publish(temp,p)
 buf.release();tmp.release()


def recovery(ctx,gl,name,size,raw,dep,planes,make,fbo,volume,cloud,fleet,fg):
 # The finishing pass and its encoded pixel buffer have already been read.
 # Replay the terminal exposure without the craft and its reaction jets.
 # Unrelated surfaces retain the exact same noise, daylight and exposure.
 i=index.get(name)
 if not active or i is None or 'harbor'not in layers(i):return
 w,h=size
 alpha=np.zeros((h,w),'u2') if fg is None else np.uint16(np.clip(np.float32(fg[:,:,3])*65535.+.5,0.,65535.))
 assert alpha.shape==(h,w)
 p=layerpath(i,'craftmatte');p.parent.mkdir(exist_ok=True,parents=True);temp=pending(p)
 assert write_pixels(str(temp),cv2.cvtColor(alpha,cv2.COLOR_GRAY2BGR),[cv2.IMWRITE_TIFF_COMPRESSION,1])
 publish(temp,p)
 if fg is None:
  # Nothing in front of the station. Evaluate with the original plane so that
  # exposure identity is exact at both ends of the editorial transition.
  record(ctx,gl,name,size,raw,dep,planes,make,True)
  return
 black=ctx.texture((1,1),4,bytes(8),dtype='f2')
 count=cloud['shortCount'].value if 'shortCount'in cloud else 0
 try:
  black.use(16)
  if 'shortCount' in cloud:cloud['shortCount'].value=0
  raw.use(0);dep.use(1)
  fbo.use();volume.render(vertices=3)
  record(ctx,gl,name,size,raw,dep,planes,make,True)
 finally:
  fleet.use(16);black.release()
  if 'shortCount'in cloud:cloud['shortCount'].value=count
 print('REPLAY',i,int(np.count_nonzero(alpha)),flush=True)
