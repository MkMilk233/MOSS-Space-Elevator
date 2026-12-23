"""D4 receiver. Progressive master, simulated field phase. No generative or learned filter.
NTSC-like luminance ringing, attenuated colour bandwidth, brief duration
horizontal unlocks, screen persistence, line sampling and a moving beam beat."""
import math,cv2,numpy as np
from functools import lru_cache
from persist14 import read_pixels
def gauss(x,p,d):
 return math.exp(-((x-p)/d)**2)
def channel(k,n):
 # Turbulent pressure against the bracket, timed to a support arm pass
 # and loss of gain at the hot restart. The data stream remains readable.
 if k=='B':
  return .84*gauss(n,11.,2.4)+.59*gauss(n,36.3,2.13)+.94*gauss(n,60.8,1.69)+.26*gauss(n,69.,3.6)
 return gauss(n,110.1,1.82)+.53*gauss(n,122.3,2.03)+.28*gauss(n,96.9,2.94)+.35*gauss(n,137.4,2.13)
def scan(k,n,h):
 f=n-1 if k=='B' else n+167
 y=np.arange(h,dtype='f')[:,None]
 # 432 lines on the wide receiver, 576 on the vertical scan. Fractional field bias, a travelling
 # interference beat. Even and odd fields never discard a source frame.
 p=y*(576. if h>2200 else 432.)/h
 phase=.117*math.sin(f*.48)+.042*(f%2)
 broad=.0062*np.sin(6.283185*(p*.0623-.0931*f))
 broad+=.018*np.cos(6.283185*(p*.00284-.0671*f))
 q=np.cos(6.283185*(p+phase))
 return 1.+broad+.092*q-.019*(2.*q*q-1.)
def tear(k,n,rows,seed):
 # Damped recovery of line phase, not free-running horizontal static.
 i=n-1 if k=='B' else n+167
 shock=channel(k,n)
 y=np.arange(rows,dtype='f').reshape(-1,1)/rows
 let=np.zeros_like(y);drop=np.zeros_like(y)
 settings=[(11.,.46,-.10,.8),(36.,.27,.088,.71),(61.,.764,-.112,1.12),(69.,.54,.034,.39)] if k=='B' else [(97.,.831,-.134,.49),(110.,.629,-.117,1.31),(122.,.162,.078,.86),(137.,.87,-.043,.68)]
 for timing,mid,vel,ratio in settings:
  d=n-timing
  if abs(d)>5:continue
  energy=gauss(n,timing,1.72)*ratio
  y0=mid+d*vel
  off=(y-y0)*rows
  mask=np.float32(off>=0)
  let+=mask*math.copysign(1.,vel)*energy*(26.*np.exp(-np.maximum(0.,off)/14.46)+6.1*np.sin(.532*off)*np.exp(-np.maximum(0.,off)/25.31))
  drop+=energy*(np.exp(-(off/5.34)**2)+.47*np.exp(-((off-13.1)/14.6)**2)+.24*np.exp(-((off+52.)/3.47)**2))
 time=seed.standard_normal((rows,1),dtype='f')
 let+=(.47+.97*shock)*np.sin(i*.684+17.4*y+.414*np.cos(y*146.+i))
 let+=drop*time*3.81
 return let.astype('f'),drop.clip(0.,1.).astype('f')
@lru_cache(3)
def lag_frame(name,w,h):
 a=read_pixels(name,-1)
 if a is None:return None
 small=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA)
 y=cv2.cvtColor(small,cv2.COLOR_BGR2GRAY).astype('f')/65535.
 return cv2.GaussianBlur(y,(9,7),sigmaX=1.72,sigmaY=.972)
def persistence(path,k,n,cur,x,y,boost,flash):
 if n<=(1 if k=='B' else 82):return cur
 name=path/('aux_%s%03d.tif'%(k,n-1))
 if not name.is_file():return cur
 h,w=cur.shape
 old=lag_frame(str(name),w,h)
 if old is None:return cur
 prev=cv2.remap(old,x+1.306,y+.91,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
 shock=channel(k,n)
 prev=np.clip((prev-.03)*boost+.04,.025,1.08)
 # A weak carry-over affects the alternating field, not the whole image.
 odd=np.arange(h,dtype='i')[:,None]%2==(n%2)
 cur=cur+(.025+.065*odd.astype('f')+.062*shock)*(prev-cur)
 glow=np.maximum(0.,prev-cur)
 cur+=glow*(.06+.11*shock)*np.clip(prev,.0,1.)
 return cur
def decoder(k,n,y,dropout,random):
 h,w=y.shape
 shock=channel(k,n)
 # A vertical error arriving a field late; amplifier drive then recovers
 # exponentially. No frame is held across either edit.
 if k=='A':
  loss=.257*gauss(n,111.47,2.04)+.122*gauss(n,124.1,2.22)
  focus=.58*gauss(n,108.74,1.286)+1.57*gauss(n,111.2,1.6)+.33*gauss(n,121.7,1.85)
 else:
  loss=.142*gauss(n,37.16,2.32)+.191*gauss(n,61.77,1.82)
  focus=1.17*gauss(n,35.61,2.44)+1.63*gauss(n,61.44,1.827)
 # Transient focus hunting, halo and group delay in a 4.7 MHz signal path.
 y0=cv2.GaussianBlur(y,(7,3),sigmaX=.957,sigmaY=.519)
 focus+=.171*(.5+.5*math.sin(n*.81))
 if focus>.082:y0=cv2.GaussianBlur(y0,(15,13),sigmaX=.467+1.216*focus,sigmaY=.464+.735*focus)
 y1=y0+.132*(y0-cv2.GaussianBlur(y0,(11,5),sigmaX=2.02,sigmaY=1.1))
 a=.123+.12*shock
 y1+=a*(np.roll(y0,4,axis=1)-np.roll(y0,9,axis=1))
 y1+=.063*(np.roll(y0,13,axis=1)-y0)
 y1*=1.-loss
 # Track impairment. A narrow horizontal luma skid and fading pinholes along a single field.
 if float(dropout.max())>.002:
  rowmean=y1.mean(1,keepdims=True)
  y1+=dropout*(rowmean*.637+.099-y1)*.69
  y1+=dropout*random.standard_normal((h,w),dtype='f')*.25
  y1+=dropout*random.standard_normal((h,1),dtype='f')*.048
 if shock>.08:
  for _ in range(3+int(25.*shock)):
   u=int(random.integers(1,h-2));x=int(random.integers(4,w-431));size=int(random.integers(51,416))
   signal=(random.random(size,dtype='f')-.5)*(np.hanning(size)**.384)*(.117+.446*shock)
   y1[u,x:x+size]+=signal
   if random.random()<.26:y1[u+1,x:x+size]-=signal*.28
 return y1
def phosphor(rgb,k,n):
 h,w,d=rgb.shape
 # Use vertical convolution of the field above and below a scanline. A small
 # stagger of the horizontal phosphors stays below the SDR quantisation noise
 # after downsampling without drawing a moire pattern across the lettering.
 lines=scan(k,n,h)
 # CRT blacks have a slight coolant reflection, amber highlights stay warm.
 luma=rgb[:,:,1]
 bmod=.723+.287*(1.-np.clip(luma,.0,1.))
 coeff=1.+(lines-1.)*bmod
 rgb*=coeff[:,:,None]
 tri=np.arange(w,dtype='f')*(np.pi*2./3.)
 for i in range(3):rgb[:,:,i]*=1.+.011*np.sin(tri+i*2.0944)[None,:]
 return rgb
