"""Colour the original linear Cycles plates with a neutral shoulder, graphite from
the actual surface normals, and unassociated alpha for layout."""
import json,os,sys,math,cv2,OpenEXR,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from coverage16 import M
from atlasviews16 import view,order
cv2.setNumThreads(2)
if hasattr(OpenEXR,'set_global_thread_count'):OpenEXR.set_global_thread_count(2)
def data(name,mode='print'):
 return M/'atlas'/mode/name
def descriptor(name,mode='print'):
 return json.loads(data(name,mode).with_suffix('.json').read_text('utf8'))
def locate(m,x):
 q=(np.array(x)-np.array(m['eye']))@np.array(m['basis'])
 factor=m['lens']/(-q[...,2:]*36.) if m['lens'] else (1./m['span'])
 return q[...,:2]*factor*np.array([1.,-m['w']/m['h']])+.5
def convert(name,mode='print',force=False):
 path=data(name,mode)
 p=path.with_suffix('.png')
 if p.exists() and not force:return p
 m=descriptor(name,mode)
 q=path.with_suffix('.exr')
 assert q.stat().st_size==m['bytes']
 with OpenEXR.File(str(q)) as f:
  get=lambda i:next(iter(f.channels(i).values())).pixels
  pix=get(0).copy();z=get(1).copy()
  normals=np.dstack([a.pixels for k,a in sorted(f.channels(2).items())])
 h,w=pix.shape[:2]
 assert pix.shape==(m['h'],m['w'],4) and np.isfinite(pix).all(),(w,h,m['key'])
 img=np.empty((h,w,4),'u1')
 scale=w/m['span']
 ink=(.51 if w>2550 else .165)
 if name in ('station','stationtop','stationface','stationrise','junction','rimtop','half'):ink*=.67
 if name.startswith('mark') or name in ['guide','d4','duct','valve','liner','hatch']:ink*=.46
 for j in range(0,h,256):
  a=max(0,j-10);b=min(h,j+266)
  sl=np.s_[a:b]
  rows=np.s_[j:min(j+256,h)]
  crop=np.s_[j-a:j-a+min(256,h-j)]
  alpha=np.float32(pix[sl][:,:,3:4])
  rgb=np.float32(pix[sl][:,:,:3])/np.maximum(.031,alpha)
  rgb=np.maximum(.0,rgb*(2.**m.get('ev',0.)))
  # Keep the colour of lacquer and rubber separate even in deep occlusion.
  y=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)[:,:,None]
  c=rgb*.817+y*.183
  c=.825*c+np.minimum(.472*c,.016)
  c=c*(1.81*c+.19)/(c*(1.726*c+.548)+.142)
  c=np.clip(c,.0,1.)**.448
  n=normals[sl]
  hi=np.max(cv2.dilate(n,None)-cv2.erode(n,None),axis=2)
  # front side of a silhouette receives the engraved line, rear remains untouched
  depth=z[sl];dz=np.maximum(cv2.dilate(depth,None)-depth,0.)
  edge=np.clip(hi*1.55-.244,0.,1.)*.54+np.clip(np.minimum(dz,1e9)*scale*.135-.416,.0,1.)*.46
  edge=cv2.GaussianBlur(np.float32(edge.clip(0,1)),(3,3),.636)
  c*=1.-(edge*ink)[:,:,None]
  out=img[rows];out[:,:,:3]=np.uint8(np.round(c[crop]*255.).clip(0,255))
  out[:,:,3:4]=np.uint8(np.round(alpha[crop]*255.).clip(0,255))
 y,x=np.where(img[:,:,3]>48)
 bound=[int(x.min()),int(y.min()),int(x.max()),int(y.max())]
 print(name,w,h,bound,'coverage %.3f'%(len(x)/(w*h)),flush=True)
 Image.fromarray(img).save(p,compress_level=2)
 return p
if __name__=='__main__':
 for name in sys.argv[1:] or order():convert(name,'print',True)
