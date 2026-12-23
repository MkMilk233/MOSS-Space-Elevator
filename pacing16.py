"""Editorial clock. All published frame numbers use zero as the first frame."""
from pathlib import Path
import os,random,math
D=Path(__file__).resolve().parent
M=Path(os.environ.get('XVI_STUDIO',D))
ROOT=Path(os.environ.get('XVI_PRESS',M/'tribute'))
DELIVERY=M/'media'
OUT=Path(os.environ.get('XVI_ONLINE',M/'out'))
FPS=24
SR=48000
TICK=SR//FPS
REEL=648
DIVIDER=48
VFX=REEL+DIVIDER
CREDITS=VFX+REEL
TAIL=162
TURN=38
END=CREDITS+TAIL
MUSIC_START=float(os.environ.get('LIFT_MUSIC_START','0'))
GREETING='MOSS祝流浪地球3一切顺利'
SHAPES={'wide':(3840,1728),'tall':(1440,2560)}
def clock(i):return f'{i//1440:02d}:{i//24%60:02d}:{i%24:02d}'
def lattice(tall):
 """Clockwise rotation axis, direction, trigger and duration per plate in local frames."""
 nx,ny=((6,11) if tall else (14,6))
 rand=random.Random(87033)
 out=[]
 for j in range(ny):
  for i in range(nx):
   x,y=(i+.5)/nx,(j+.5)/ny
   r=math.hypot(x-.5,y-.5)
   # A wave from the outer rim encloses the terminal at centre.
   delay=(.71-r)*18.4+4*(1.-x)+rand.random()*6
   axis=rand.choice((0,0,0,1,1))
   sign=rand.choice((-1,1))
   out.append((i,j,axis,sign,delay,rand.uniform(7.1,10.65)))
 # lock the editorial endpoints even for different aspect ratios
 length=TURN
 lo=min(t[4] for t in out)
 hi=max(t[4]+t[5] for t in out)
 k=(length-1)/(hi-lo)
 base=.5
 return nx,ny,[(i,j,a,s,(w-lo)*k+base,d*k)for i,j,a,s,w,d in out]
def phase(stamp,at,duration):
 t=(stamp-at)/duration
 if t<=0.:return 0.
 if t>=1.:return 1.
 return .5-.5*math.cos(math.pi*t)
def dimensions(which):
 if which not in SHAPES:raise ValueError(which)
 w,h=SHAPES[which]
 nx,ny,_=lattice(which=='tall')
 edge=max(w/nx,h/ny)
 return w,h,nx,ny,edge
if __name__=='__main__':
 print([clock(i)for i in [0,REEL,VFX,CREDITS,CREDITS+TURN,END]])
