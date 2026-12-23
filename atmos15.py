"""Bind only the cache needed by this frame. Clear the binding across shots."""
from pathlib import Path
import struct,zlib,os,sys
import numpy as np
D=Path(__file__).resolve().parent
def smoke(cache,m,ctx,cloud,gl):
 root=Path(os.environ.get('SEV_SOURCE',cache))
 x=m['frame']
 live=m['scene']=='A' and x>=118 and not m.get('prelude') and not m.get('feed')
 # The port background is also in frame for the main shot after ignition.
 p=root/'breach'/os.environ.get('SEV_FLOW','final')/('%03d.se'%x)
 if live and not p.exists() and os.getenv('SEV_SKIP_FLOW')=='1':live=False
 if live:
  src=p.read_bytes()
  dims=struct.unpack('<3i',src[:12]);assert dims in [(384,352,256),(192,176,128)]
  f=ctx.texture3d(dims,4,zlib.decompress(src[12:]),dtype='f1')
  f.build_mipmaps(0,3)
  f.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
  f.repeat_x=f.repeat_y=f.repeat_z=False
 else:
  f=ctx.texture3d((1,1,1),4,bytes(4),dtype='f1')
 f.use(17);cloud['mass15'].value=17;cloud['haveMass15'].value=int(live)
 return f

def earth(cache,ctx,cloud,gl):
 from PIL import Image
 root=Path(os.environ.get('SEV_SOURCE',cache))
 assets=next((p for p in [D/'assets',root/'assets'] if (p/'8k_earth_nightmap.jpg').is_file()),None)
 assert assets is not None,'The three Solar System Scope geographic layers are required.'
 a=np.empty((4096,8192,3),'u1')
 for i,name in enumerate(('8k_earth_nightmap.jpg','8k_earth_clouds.jpg','8k_earth_specular_map.tif')):
  with Image.open(assets/name) as im:
   assert im.size==(8192,4096)
   a[:,:,i]=np.asarray(im.getchannel(0))
 # Use the actual coastlines to reject broad reflections from the sea. Do
 # the cut in the source grid, before prefiltering or camera reprojection.
 V=a[:,:,0].astype('f4')
 islands=(1.-(a[:,:,2].astype('f4')/255.)**1.8)
 hit=((V-56.)/197.).clip(0,1)**1.65
 keep=hit*islands
 # Throughout this short, the power loss is fixed to the source atlas,
 # not a flickering screen mask. Break up the brightest ribbon along the
 # Nile valley into surviving districts before the lens footprint is built.
 yy,xx=np.mgrid[1328:1616,4660:5020].astype('f')
 def blend(t):
  t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
 u=blend((xx-4694.)/83.)*blend((4992.-xx)/86.)
 v=blend((yy-1349.)/64.)*blend((1592.-yy)/63.)
 field=.43*np.sin(yy*.397+xx*.147)+.38*np.sin(yy*.179-xx*.073)+.22*np.sin(yy*.64+xx*.086)
 district=blend((field+.19)*1.64)
 keep[1328:1616,4660:5020]*=1.-u*v*(.988-.63*district)
 a[:,:,0]=np.uint8(np.rint(255.*keep))
 print('NIGHT ATLAS',int((V>56.).sum()),int((a[:,:,0]>36).sum()),'celestial texels',flush=True)
 q=ctx.texture((8192,4096),3,a.tobytes(),dtype='f1')
 q.build_mipmaps();q.repeat_y=False;q.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
 q.use(18);cloud['earthAtlas15'].value=18
 cloud['orientation15'].value=tuple(map(float,os.getenv('SEV_ANGLE','154 8.45 1.28 1.38').split()))
 return q
