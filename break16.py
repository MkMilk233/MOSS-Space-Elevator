"""A frame-locked VFX breakdown. The edit, including the two D4 cuts, never moves.
Native clay is a separate Cycles exposure. The neutral technical taps are computed
during the actual linear-light composite. End on the exact unmarked release frames.
"""
from pathlib import Path
from functools import lru_cache
import os,sys,math,json,time,hashlib
import numpy as np,cv2,OpenEXR
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from coverage16 import M,live,hidename,show,isfeed
from instrument16 import layerpath,index,layers,portrait,studio as gate
from persist14 import pending,publish,read_pixels,write_pixels
D=Path(__file__).resolve().parent
root=gate/'breakdown'
W,H=(1440,2560) if portrait else (3840,1728)
def height(w):return round(w*H/W)
cv2.setNumThreads(int(os.getenv('XVI_PAPER_THREADS',2)))
if hasattr(OpenEXR,'set_global_thread_count'):OpenEXR.set_global_thread_count(int(os.getenv('XVI_PAPER_THREADS',2)))
def rect(a,s,t):return min(1.,max(0.,(a-s)/(t-s)))
def smooth(x):return x*x*(3.-2.*x)
def ramp(x,a,b):return smooth(rect(x,a,b))
def material(i):
 return M/'clay'/'record'/f'{i:04d}.exr'
def checkclay(p,i):
 m=json.loads(p.with_suffix('.json').read_text(encoding='utf8'))
 assert m['i']==i and m['w']==W and m['h']==H and m['feed']==isfeed(i)
 ref=json.loads((M/'plates'/(live(i)+'.json')).read_text('utf8'))
 for key in ('basis','eye','lens'):
  margin=.006 if key=='eye' else .00025
  gap=np.abs(np.array(ref[key])-np.array(m[key])).max()
  assert gap<margin,(i,key,gap)
 assert p.stat().st_size==m['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
def film(i,proof=False):
 return M/('rx'if isfeed(i)else'frames')/(hidename(i)+'.tif')
def clay_tone(p,w=W):
 with OpenEXR.File(str(p))as f:
  rgb=next(iter(f.channels(0).values())).pixels.copy()
  assert rgb.shape[2]==3
 h=height(w)
 if (w,h)!=rgb.shape[1::-1]:
  rgb=cv2.resize(np.float32(rgb),(w,h),interpolation=cv2.INTER_AREA)
 sheet=np.empty((h,w,3),'u2')
 for y in range(0,h,300):
  sl=slice(y,y+300)
  t=rgb[sl].astype('f')
  assert np.isfinite(t).all()
  # Keep occlusion neutral even as the maquette passes a hot broken pipe.
  # The studio key, cool negative fill and back-light remain distinct.
  mono=t@np.float32([.22,.69,.09])
  mono=mono.clip(0,4)
  c=np.minimum(t,(mono*1.068+.014)[:,:,None])
  c=c*.438+mono[:,:,None]*np.float32([.525,.56,.6])
  c=(np.maximum(.0,c-.0088)*1.314)**.708
  c*=1.356/(1.+.51*c)
  sheet[sl]=np.uint16(np.clip(c[:,:,::-1]*65535.+.5,0.,65535.))
 return sheet
def stillpath(kind,i):return root/kind/f'{i:04d}.tif'
def save(dest,pic):
 dest.parent.mkdir(exist_ok=True,parents=True)
 tmp=pending(dest)
 assert pic.dtype==np.uint16 and pic.shape==(H,W,3),dest
 assert write_pixels(tmp,pic,[cv2.IMWRITE_TIFF_COMPRESSION,1])
 assert tmp.stat().st_size>=W*H*6
 publish(tmp,dest)
def clay(lo=0,hi=648,force=False,available=False):
 start=time.monotonic()
 for i in range(lo,hi):
  p=material(i);dest=stillpath('model',i)
  if available and not p.with_suffix('.json').is_file():continue
  if dest.is_file() and not force and dest.stat().st_size>=W*H*6 and dest.stat().st_mtime>p.stat().st_mtime:continue
  if (M/'hold16.txt').exists():raise RuntimeError('Local hold')
  checkclay(p,i)
  sheet=clay_tone(p)
  save(dest,sheet)
  if i%6==0:print('CLAY PRINT',i,round(time.monotonic()-start,2),flush=True)
 print('CLAY PRINTED',lo,hi,flush=True)
def get(kind,i,w=W,proof=False):
 if kind=='model':
  p=stillpath(kind,i)
  if not p.exists() and proof:return clay_tone(material(i),w)
 elif kind=='film':p=film(i,proof)
 else:p=layerpath(i,kind)
 assert p.exists(),p
 t=read_pixels(p,-1)
 assert t is not None and t.dtype==np.uint16 and t.shape==(H,W,3),p
 return t if w==W else cv2.resize(t,(w,height(w)),interpolation=cv2.INTER_AREA)
from print17 import TEXT,showtype
textcues=TEXT
def design(i):
 # Returns the outgoing and incoming stage names and the wipe position.
 # A second, narrower edge exposes the actual depth pass, not a colour key.
 if i<23:return ('model',)
 if i<55:return ('model','metal',23,54,'x',.075)
 if i<58:return ('metal',)
 if i<91:return ('metal','comp',58,90,'y',-.066)
 if i<96:return ('comp',)
 if i<100:return ('metal',)
 if i<150:return ('metal','deck',100,149,'x',-.108,'depth')
 if i<166:return ('deck',)
 if i<218:return ('deck','comp',166,217,'X',.119)
 if i<255:return ('comp',)
 if i<285:return ('comp','film',255,284,'y',0.)
 if i<300:return ('film',)
 if i<307:return ('deck',)
 if i<359:return ('deck','gas',307,358,'x',.115)
 if i<372:return ('gas',)
 if i<428:return ('gas','comp',372,427,'Y',-.048)
 if i<502:return ('comp',)
 if i<524:return ('harbor','comp',502,523,'y' if portrait else 'x',.039 if portrait else -.031,'craftmatte')
 if i<581:return ('comp','film',524,580,'x',-.062)
 return ('film',)
def validate():
 for i in range(648):
  row=design(i)
  item=[row[0]] if len(row)==1 else [row[0],row[1]]+list(row[6:])
  for kind in item:
   if kind not in ('model','film'):assert kind in layers(i),(i,kind)
  assert not any(a<=i<b and i>=586 for a,b,*_ in textcues)
 assert all(design(i)==('film',) for i in range(581,648))
 assert all(design(i)==('model',) for i in range(0,23))
 assert sum(b-a-2 for a,b,*_ in textcues)==276
 print('648 FRAME MATCH | 3 notes, 372 clear frames',flush=True)
def wipe(values,i,row):
 kind,second,first,last,axis,bias,*middle=row
 a,b=values[:2]
 h,w=a.shape[:2]
 line=axis.lower()=='x'
 span=w if line else h
 v=rect(i,first,last);t=.643*v+.357*smooth(v)
 swath=.174 if middle else 0.
 pos=-(abs(bias)*.5+swath*.5+.038)+(1.+abs(bias)+swath+.076)*t
 if middle==['craftmatte']:
  # Follow the approaching tug's alpha for six frames. Allow it to pass
  # through the far boundary into the illuminated layer before it exits.
  # A counter-moving line only caught the silhouette for one frame.
  swath=.172*ramp(i,505,509)*ramp(i,521,517)
  dt=max(0.,min(4.,i-512.))
  pos=.175+.069*(i-511.)+.009*dt*dt+.072*max(0.,i-516.)
  if portrait:
   # The portrait head is rolled past the transverse axis. Its port appears
   # at the top left and sweeps down the screen over the station instead.
   dt=max(0.,min(4.,i-513.))
   swath=.205*ramp(i,508,511)*ramp(i,521,518)
   pos=.056+.074*(i-511.)+.014*dt*dt+.076*max(0.,i-517.)
 if pos<-(abs(bias)*.5+swath*.5+.02):return a.copy()
 if pos>1.+abs(bias)*.5+swath*.5+.02:return b.copy()
 y,x=np.arange(h,dtype='f')[:,None],np.arange(w,dtype='f')[None,:]
 u,v=(x/w,y/h) if line else (y/h,x/w)
 if axis.isupper():u=1.-u
 shift=pos+bias*(v-.5)-u
 # Compact sub-pixel feather surrounding a double dark/bright survey line.
 if middle:
  c=values[-1]
  if middle==['craftmatte']:
   # Positive mask at full scale over dim context. The isolated coverage
   # plane stays black-and-white without overlays in the darkroom viewer.
   w0=1.-c[:,:,0:1].astype('f')/65535.
   c=np.uint16(np.clip(c+a*(w0*.258),0.,65535.))
  base=np.where((shift>swath*.5)[:,:,None],b,np.where((shift<-swath*.5)[:,:,None],a,c))
  dist=np.abs(np.abs(shift)-swath*.5)*span
 else:
  base=np.where((shift>0.)[:,:,None],b,a)
  dist=np.abs(shift)*span
 blend=smooth(rect(i,first,first+4))*smooth(rect(last-i,0.,4.))
 s=w/W*(1.225 if portrait else 1.)
 ids=np.nonzero(dist<max(4.,12.*s))
 if len(ids[0]) and blend>.0:
  q=dist[ids]
  shade=np.exp(-q*q/(max(1.,s*5.)**2))*.72*blend
  strength=np.clip((s*2.19+.53-q),0.,1.)*blend
  covered=smooth(np.clip((.32-ids[1]/w)*14.,0,1))*smooth(np.clip((ids[0]/h-(.65 if 254<=i<283 else .817))*23.,0.,1.))
  if portrait:
   anchor=card_anchor(i)
   my=ids[0]/h
   covered=smooth(np.clip((.79-ids[1]/w)*18.,0,1))*smooth(np.clip((.055-np.abs(my-(anchor+158.)/H))*56.,0.,1.))
  strength*=1.-.904*covered
  shade*=1.-.71*covered
  hue=np.float32([.84,.931,.982]) if not middle else np.float32([.413,.755,.975])
  base[ids]=np.uint16(np.clip(base[ids].astype('f')*((1.-shade)*(1.-strength))[:,None]+strength[:,None]*hue*65535.+.5,0,65535))
 return base
def negative(i,w=W,proof=False):
 spec=design(i)
 if len(spec)==1:return get(spec[0],i,w,proof)
 return wipe([get(k,i,w,proof) for k in (list(spec[:2])+list(spec[6:]))],i,spec)

def card_anchor(i):return 187
def titled(img,i,export_png=False):
 if portrait:return img
 if img.shape[1]==W:return showtype(img,i)
 # Apply type at the native raster before returning a smaller proof.
 full=cv2.resize(img,(W,H),interpolation=cv2.INTER_LINEAR)
 return cv2.resize(showtype(full,i),img.shape[1::-1],interpolation=cv2.INTER_AREA)
def compose(first=0,last=648,force=False):
 validate()
 started=time.monotonic()
 for i in range(first,last):
  clean=stillpath('plain',i)
  labelled=stillpath('notes',i)
  if not force and all(p.is_file() and p.stat().st_size>=W*H*6 for p in (clean,labelled)):continue
  if (M/'hold16.txt').exists():raise RuntimeError('Local hold')
  img=negative(i)
  save(clean,img)
  titled(img,i)
  save(labelled,img)
  if i%16==0:print('VFX PRINT',i,round(time.monotonic()-started,2),flush=True)
 print('BREAKDOWN WRAPPED',first,last,flush=True)
def example(entries,w=1012,cols=1,tag='studytitles'):
 grid=[]
 for j,(i,name,n2,kind) in enumerate(entries):
  x=get(name,n2,w,True)
  if kind!='':
   params=design(i)
   mixed=[x,get(kind,n2,w,True)]+[get(other,n2,w,True) for other in params[6:]]
   x=wipe(mixed,i,params)
  grid.append(np.uint8(np.minimum(255,(titled(x,i).astype('f')+.5)/257.)))
 sheet=np.vstack([np.hstack(grid[k:k+cols]) for k in range(0,len(grid),cols)])
 assert write_pixels(M/'check'/(tag+'.jpg'),sheet,[cv2.IMWRITE_JPEG_QUALITY,97])
def main():
 a=sys.argv[1:]
 if a[0]=='check':validate()
 elif a[0]=='clay':
  first,last=(int(a[1]),int(a[2])) if len(a)>2 and not a[1].startswith('-') else (0,648)
  clay(first,last,'--force'in a,'--available'in a)
 elif a[0]=='make':
  first,last=(int(a[1]),int(a[2])) if len(a)>2 and not a[1].startswith('-') else (0,648)
  compose(first,last,'--force'in a)
if __name__=='__main__':main()
