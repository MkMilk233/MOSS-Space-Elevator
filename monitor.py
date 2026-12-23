"""SEV-03 / D4. 24p transport, colour-subsampled downlink and isolated receiver OSD.
Uses physical camera plates from the same frame as the movie. Offline, deterministic.
See render16.py --phase receiver.
"""
from persist14 import read_pixels,write_pixels
from pathlib import Path
import sys,os,time,math,json
from functools import lru_cache
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from timing import source
from tube15 import channel, scan, decoder, persistence, tear, phosphor
D=Path(__file__).resolve().parent
C=Path(os.environ.get('SEV13_CACHE',D))
F=C/'frames';RX=C/'rx'; RX.mkdir(exist_ok=True)
W=3840;H=1728;W1=1920;H1=864
N={'B':(1,96),'A':(82,145)}
cv2.setNumThreads(3)
@lru_cache(None)
def padz(n):
 p=C/'plates'/('film_B%03d.json'%n)
 if p.exists():return json.loads(p.read_text())['origin'][2]
 # Analytic preview if the base pass hasn't been rendered yet.
 t=(n-1)/95.
 return -27.+4.2*t+72.8*t*t+124.*t**3
def state(k,n):
 i=n-1 if k=='B' else n+167
 s=(source(k,n)-1)/24.
 if k=='B':
  # measured in units along the track, 1 scene unit = 1 m for this display.
  if n==1:speed=(-3*padz(1)+4*padz(2)-padz(3))*12.
  elif n==96:speed=(3*padz(96)-4*padz(95)+padz(94))*12.
  else:speed=(padz(n+1)-padz(n-1))*12.
 else:
  def z(j):
   f=C/'plates'/('aux_A%03d.json'%j)
   if f.exists():return json.loads(f.read_text())['origin'][2]
   raise FileNotFoundError('Missing a camera handle '+str(f))
  speed=(z(n+1)-z(n-1))*12.
 # Source seconds are non-uniform under the editorial speed ramp. Keep TC
 # in cut frames and compute along-rail VZ with the source-time derivative.
 f0=max(1,n-1); f1=min(96 if k=='B' else 480,n+1)
 speed/=((source(k,f1)-source(k,f0))/(f1-f0))
 return i,s,speed
def flare(s):
 def rise(t):return max(0,min(1,t))
 return max(rise((s-5.58)*6.8)*rise((6.68-s)*3.15),rise((s-7.17)*7.2)*rise((7.79-s)*3.9))
def gaussian(x,p,s):return math.exp(-((x-p)/s)**2)
@lru_cache(None)
def font(size,cn=False):
 path=D/'type'/('LiftPrint-Heavy.ttf' if cn else 'IBMPlexMono-SemiBold.ttf')
 return ImageFont.truetype(str(path),size)
def overlay(k,n):
 i,s,v=state(k,n)
 # 24p source timecode. This times the edit, never a fabricated orbital altitude.
 tc='%02d:%02d:%02d:%02d'%(i//86400,(i//1440)%60,(i//24)%60,i%24)
 a=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(a)
 white=(230,239,231,238);off=(203,217,209,215);amber=(251,186,105,236)
 def write(x,y,msg,sz=52,c=white,cn=False,align='lm'):
  d.text((x,y),msg,font=font(sz,cn),anchor=align,fill=c,stroke_width=4,stroke_fill=(6,11,13,159))
 def line(x,y,x1,y1,width=4,c=off):
  d.line((x,y,x1,y1),fill=(9,14,16,140),width=width+5)
  d.line((x,y,x1,y1),fill=c,width=width)
 # Modest alignment corners and an optical axis reticle, no aiming grid.
 for x,sx in ((123,1),(W-123,-1)):
  for y,sy in ((89,1),(H-89,-1)):
   line(x,y,x+sx*39,y,4);line(x,y,x,y+sy*40,4)
  x+=3*sx
  line(x,H//2,x+34*sx,H//2,4)
  for j in [-3,-2,-1,1,2,3]:line(x,H//2+104*j,x+16*sx,H//2+104*j,3,(213,229,207,163))
 for v1 in (-1,1):
  line(1920+15*v1,864,1920+42*v1,864,3,(208,224,213,157))
  line(1920,864+15*v1,1920,864+42*v1,3,(208,224,213,157))
 write(174,144,'SEV-03  D4',57);write(567,142,'尾舱下视',44,white,True)
 write(3665,144,'TC  '+tc,55,white,False,'rm')
 write(174,1581,'VZ  %+06.1f M/S'%v,54)
 # Data link framing register at the head end, four-bit Gray code and parity.
 gray=(i^(i>>1))&15
 a1=round(2.68*channel(k,n))
 for j in range(5):
  u=3520+j*30;base=1581
  on=(gray>>j)&1 if j<4 else (gray.bit_count()&1)
  d.rectangle((u-3,base-17,u+23,base+17),fill=(10,22,24,164))
  d.rectangle((u,base-14,u+20,base+14),outline=(194,209,201,200),fill=white if on else (26,35,37,197),width=3)
 write(3477,1581,'RX  0%d'%max(1,4-a1),48,off,False,'rm')
 if k=='A' and s>5.312:
  write(768,1579,'导靴 04',43,amber,True)
  write(960,1581,'TEMP',49,amber)
 # Discrete line-darkening also affects the character generator's green-phosphor white.
 if a1>=2:
  write(3222,1581,'H-SYNC',44,amber,False,'rm')
 rgba=np.array(a)
 beam=scan(k,n,H)
 for x0,y0,ww,hh in [(0,0,W,248),(0,H-257,W,257),(0,338,245,1061),(W-245,338,245,1061),(1850,782,141,165)]:
  data=rgba[y0:y0+hh,x0:x0+ww,:3]
  data[:]=np.uint8(np.clip(data.astype('f')*beam[y0:y0+hh,:,None],0,255))
 return Image.fromarray(rgba)
@lru_cache(None)
def receiver():
 y,x=np.indices((H1,W1),np.float32)
 scale=max(W1,H1)*.5
 u=(x-W1*.5)/scale;v=(y-H1*.5)/scale
 r2=u*u+v*v
 # Slight barrel distortion and chromatic displacement toward the corners.
 d=.954+.030*r2+.007*r2*r2
 return x,y,u,v,r2,x+(x-W1*.5)*(d-1),y+(y-H1*.5)*(d-1)
def plate(im,k,n):
 i,t,vel=state(k,n)
 i=i-72 if k=='A' else i
 r=np.random.default_rng(483401+i)
 x,y,u,v,r2,px,py=receiver()
 if k=='A':
  flash=flare(t);shock=gaussian(n,110.2,1.56)+.37*gaussian(n,122,2.9)+.39*gaussian(n,137,2.15)
  shake=.58+1.82*flash+shock*3.8
  boost=1.92-.97*flash
 else:
  flash=1.;shock=.67*gaussian(n,11.5,2.74)+.32*gaussian(n,62.5,1.88)
  shake=1.29+2.21*shock+.87*vel/130
  boost=1.034-.095*gaussian(n,10.8,5.0)+.071*n/96.
 # Angular vibration, rolling shutter and the time-base error of the analogue leg.
 p=.32*math.sin(i*2.181)+.9*math.cos(i*1.57)
 q=.74*math.sin(.98*i)+.39*math.cos(1.96*i)
 phi=.56*math.sin(i*2.73+.2)
 freq=.67+.42*math.sin(i*.78)
 slope=(np.arange(H1,dtype=np.float32)[:,None]/H1-.5)
 wobble=shake*(np.sin(6.28*freq*slope+i*1.627)*.48+.36*np.cos(i*2.384+7.54*slope))
 err=r.standard_normal((H1,1),dtype=np.float32)*(.104+shock*.24)
 if i in (10,60,61,204,205,206,231):
  row={10:269,60:716,61:701,204:376,205:357,206:334,231:608}[i]*H1/864.
  band=np.arange(H1,dtype=np.float32).reshape(-1,1)-row
  err+=np.where(band>=0,(-6.6 if i in (61,205) else 3.1)*np.exp(-np.abs(band)/11.8),0)
 lock,dropout=tear(k,n,H1,r)
 x2=px+err+shake*(p+v*phi)+wobble+lock
 y2=py+shake*(q-u*phi)+.15*wobble+.52*dropout
 m=cv2.resize(im,(W1,H1),interpolation=cv2.INTER_AREA).astype('f')/65535.
 m=cv2.remap(m,x2,y2,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
 b,g,r1=cv2.split(m)
 b=cv2.remap(b,x-.66*u*r2,y-.58*v*r2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
 r1=cv2.remap(r1,x+.65*u*r2,y+.6*v*r2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
 y0=.13*b+.65*g+.22*r1
 # Knee, stray light and an exposure lag after the arc triggers automatic gain control.
 y0=np.maximum(y0,.001)
 y1=np.maximum(.0,(y0-.024)*boost)
 y1=np.minimum(1,.989*y1/(.771+.221*y1))
 y1=.034+.956*np.power(y1,.924)
 y1+=np.where(y0>.735,.045*np.minimum(1.,(y0-.735)*6.5),.0)
 y1*=1.-.123*r2**1.39
 small=cv2.resize(np.maximum(0.,y0-.573), (W1//4,H1//4),interpolation=cv2.INTER_AREA)
 haze=cv2.GaussianBlur(small,(0,0),18.3)
 sm=cv2.GaussianBlur(small,(0,0),sigmaX=.93,sigmaY=14.)
 y1+=cv2.resize(.318*haze+.083*sm,(W1,H1),interpolation=cv2.INTER_LINEAR)
 y1=cv2.GaussianBlur(y1,(5,5),.645)
 y1+=.219*(y1-cv2.GaussianBlur(y1,(9,9),1.46))
 # Sensor and line noise. The moving line fault is gated to only a handful of fields.
 y1+=r.standard_normal(y1.shape,dtype=np.float32)*(.0067+.001*shake+.003*(k=='A'))
 y1+=r.standard_normal((H1,1),dtype=np.float32)*.0031
 y1*=1.-.011*np.sin(3.14159*(y+.45))+.006*np.cos(y*.059+i*.33)
 for j in range(1+int(shock>.34)*3):
  yo=int(r.uniform(0,H1-2));w=int(r.uniform(23,175));xo=int(r.uniform(10,W1-w-3))
  val=r.random((w,),dtype='f')-.5
  y1[yo,xo:xo+w]+=val*np.hanning(w)*(.065+.27*shock)
 y1=persistence(F,k,n,y1,x2,y2,boost,flash)
 y1=decoder(k,n,y1,dropout,r)
 def chroma(p,a):
  x0=cv2.resize((p-y0),(W1//3,H1//2),interpolation=cv2.INTER_AREA)
  x0=cv2.GaussianBlur(x0,(7,5),sigmaX=.913,sigmaY=.623)
  x0+=r.standard_normal(x0.shape,dtype=np.float32)*(.0035+.0027*shock)
  cb=np.roll(cv2.resize(x0,(W1,H1),interpolation=cv2.INTER_LINEAR),3+round(channel(k,n)*4.15),axis=1)
  return a*cb*(1.-.69*dropout-.15*channel(k,n))
 db=chroma(b,.605);dr=chroma(r1,.678)
 rgb=cv2.merge([y1+db+.004,y1-(.13*db+.22*dr)/.65+.014,y1+dr-.009])
 # Delivery is progressive. Retain a faint field structure at final scale.
 rgb=cv2.resize(rgb,(W,H),interpolation=cv2.INTER_CUBIC)
 rgb=phosphor(rgb,k,n)
 return (np.clip(rgb,0,1)*65535.+.5).astype('uint16')
def over(plate,gui):
 b=cv2.cvtColor(np.asarray(gui),cv2.COLOR_RGBA2BGRA)
 dest=plate.copy()
 for x,y,w,h in [(0,0,1000,260),(2740,0,1100,260),(0,H-262,1260,262),(2930,H-262,910,262),(0,332,262,1100),(W-262,332,262,1100),(1850,783,144,162)]:
  crop=b[y:y+h,x:x+w].astype('f')
  a=crop[:,:,3:4]/255.;p=crop[:,:,:3]*(257.*a)
  a=cv2.GaussianBlur(a,(7,5),sigmaX=1.17,sigmaY=.685)[:,:,None];p=cv2.GaussianBlur(p,(7,5),sigmaX=1.17,sigmaY=.685)
  box=dest[y:y+h,x:x+w];box[:]=(p+(1-a)*box+.5).clip(0,65535).astype('uint16')
 return dest
def one(k,n,test=False):
 x=f'{k}{n:03d}'
 inp=F/('D4-'+k+'pq_'+x+'.png') if test else F/('aux_'+x+'.tif')
 st=time.monotonic()
 im=read_pixels(str(inp),-1)
 assert im is not None and im.dtype==np.uint16 and im.ndim==3,inp
 rx=plate(im,k,n)
 osd=overlay(k,n);dest=over(rx,osd)
 if test:
  assert write_pixels(str(D/('rx'+x+'.jpg')),(cv2.resize(dest,(1640,738),interpolation=cv2.INTER_AREA)//257).astype('u1'),[1,95])
 else:
  from persist14 import pending,publish
  paths=[RX/('clean_'+x+'.tif'),RX/('osd_'+x+'.png'),RX/(x+'.tif')]
  raw,cap,end=map(pending,paths)
  assert write_pixels(raw,rx,[cv2.IMWRITE_TIFF_COMPRESSION,1])
  osd.save(cap,compress_level=2)
  assert write_pixels(end,dest,[cv2.IMWRITE_TIFF_COMPRESSION,1])
  for target,temporary in zip(paths,(raw,cap,end)):
   for retry in range(10):
    try:
     publish(temporary,target);break
    except PermissionError:
     if retry==9:raise
     time.sleep(.4+.18*retry)
 print(x,round(time.monotonic()-st,2),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='demo':
  for k,n in [('B',67),('A',108),('A',114),('B',42)]:one(k,n,True)
 elif sys.argv[1]=='render':
  for k in (sys.argv[2] if len(sys.argv)>2 else 'BA'):
   low,high=map(int,sys.argv[3:5]) if len(sys.argv)>4 else N[k]
   for n in range(low,high+1):one(k,n)
