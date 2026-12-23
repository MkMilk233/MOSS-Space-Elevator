"""Shutter-accurate service craft coverage, in linear light just before the lens pass."""
from pathlib import Path
import json,numpy as np,cv2,OpenEXR
def read(C,meta,w,h,z):
 p=C/'flight'/('A%03d'%meta['frame'])
 b=json.loads(p.with_suffix('.json').read_text(encoding='utf8'))
 assert b['size']==[w,h] and meta['frame']==b['frame']
 for k in ('eye','basis','lens','shutter'):
  assert np.max(np.abs(np.array(b[k])-np.array(meta[k])))<.002,(p,k,b[k],meta[k])
 if not b['render']:return None,z,[]
 with OpenEXR.File(str(p.with_suffix('.exr')))as f:
  pix=next(iter(f.channels(0).values())).pixels.copy()
  depth=next(iter(f.channels(1).values())).pixels.copy()
 assert np.isfinite(pix).all() and np.isfinite(depth).all() and depth.min()>=0
 assert pix.shape==(h,w,4) and depth.shape==(h,w)
 final=np.zeros_like(pix);used=np.zeros((h,w),dtype='?')
 mask=np.zeros_like(used)
 dz=z.copy()
 def blur(x,std):
  return cv2.GaussianBlur(x,(0,0),std,borderType=cv2.BORDER_REFLECT_101)
 for o in sorted(b['actors'],key=lambda a:a['center'][2]):
  left,top,right,bot=o['rect']
  sl=np.s_[top:bot,left:right]
  mask[sl]=True
  depth0=o['center'][2]
  r=o['radius'];layer=pix[sl].astype('f')
  if layer[:,:,3].max()<1e-5:continue
  tag=o['mark']
  v=np.linalg.norm(o['sweep'])/w
  scale=w/3840.
  sharp=1./(1.+(depth0/440.)**2)
  # Keep small lamps and subpixel workings. Average the Monte Carlo grain
  # of bright moving highlights without modifying their expected energy.
  sigma=max(.46,scale**.64*(.621+sharp*.402+min(1.,v*31.)*.652))
  layer=blur(layer,sigma)
  alpha=layer[:,:,3]
  rgb=layer[:,:,:3]
  y=rgb@np.array([.263,.636,.101],dtype='f')
  mag=y/np.maximum(.011,alpha)
  # The rim is in sunlight. Reserve the hottest accents for the ruptures.
  emissive=np.clip((mag-1.42)*.36,0.,1.)
  base=.273 if tag==346 else .394 if tag==411 else .374
  fade=1./(1.+.00037*max(depth0-150.,0.))
  color=np.array([.932,.959,.993],dtype='f')
  rgb*=color
  rgb*=(fade*(base+.124*emissive))[:,:,None]
  rgb+=np.array([.009,.014,.02],dtype='f')*alpha[:,:,None]
  if h>w and tag in (411,458):
   # Keep the solar rim of the tumbling panel and the paired hulls legible
   # at small screen sizes. Work on premultiplied linear pixels before the
   # lens. No screen-space glows or gain changes to the planet behind them.
   strength,knee=(.49,3.3) if tag==411 else (.71,.22)
   lit=(rgb@np.array([.263,.636,.101],dtype='f'))/np.maximum(.015,alpha)
   rgb*=(1.+strength/(1.+knee*lit))[:,:,None]
  # A background hit is valid only if in front of the entire craft.
  # Its own single-sample Z data is insufficient on the moving silhouette.
  q=depth[sl]
  near=np.where((q>depth0-2*r)&(q<depth0+2*r),q,depth0)
  vis=blur(np.float32(z[sl]>.983*near),max(.66,sigma))
  layer*=vis[:,:,None]
  a=(alpha>0.)&(~used[sl])
  final[sl][a]=layer[a].astype('f2')
  dz[sl][a&(alpha>.52)]=near[a&(alpha>.52)]
  used[sl]|=a
 # Any alpha outside the conservative bins indicates a cropped exposure.
 assert np.max(pix[:,:,3][~mask],initial=0)<.003,(p,pix[:,:,3][~mask].max())
 return final,dz,b['thrusters']
