"""D4-V field receiver for a tall monitor. Camera and clocks are locked to D4.
Framing register at the head end is four-bit Gray + parity. The character generator
is drawn after RF capture, leaving room for controls of portrait media players.
"""
import numpy as np,math,os,time,sys,cv2
from PIL import Image,ImageDraw
from pathlib import Path
from coverage16 import M
from persist14 import read_pixels,write_pixels,pending,publish
import monitor as rx
from tube15 import scan,channel
W,H=1440,2560
def install(root):
 rx.C=M
 rx.F=root/'frames';rx.RX=root/'rx'
 rx.RX.mkdir(exist_ok=True,parents=True)
 rx.W=W;rx.H=H
 rx.W1=864;rx.H1=1536
 rx.receiver.cache_clear()
 cv2.setNumThreads(2)
def osd(k,n):
 i,s,v=rx.state(k,n)
 raw=Image.new('RGBA',(W,H));d=ImageDraw.Draw(raw)
 white=(233,239,232,240);grey=(198,219,210,208)
 soft=(199,212,206,162);amber=(251,188,109,236)
 ink=(4,10,11,157)
 load=round(2.68*channel(k,n))
 def text(x,y,value,z=48,color=white,cn=False,align='lm'):
  d.text((x,y),value,anchor=align,fill=color,font=rx.font(z,cn),stroke_width=3,stroke_fill=ink)
 def line(x,y,r,b,width=4,color=grey):
  d.line((x,y,r,b),fill=ink,width=width+5)
  d.line((x,y,r,b),fill=color,width=width)
 # The two rows of information stay outside the central nozzle and away
 # from the lower caption zone and the right-hand column of player icons.
 for x,a in [(87,1),(W-87,-1)]:
  for y,b in [(232,1),(2024,-1)]:
   line(x,y,x+a*41,y);line(x,y,x,y+b*43)
  for j in range(-3,4):
   yy=H//2+j*127
   line(x,yy,x+(19 if j else 34)*a,yy,3,soft)
 for u in (-1,1):
  line(W//2+13*u,H//2,W//2+35*u,H//2,3,soft)
  line(W//2,H//2+13*u,W//2,H//2+35*u,3,soft)
 text(132,285,'SEV-03  D4',54)
 text(132,348,'尾舱下视',38,grey,True)
 tc='%02d:%02d:%02d:%02d'%(i//86400,(i//1440)%60,(i//24)%60,i%24)
 text(1310,286,'TC '+tc,49,white,False,'rm')
 text(132,1968,'VZ  %+06.1f M/S'%v,52)
 if k=='A' and s>5.312:
  text(132,1896,'导靴 04',39,amber,True)
  text(312,1899,'TEMP',45,amber)
 gray=(i^(i>>1))&15
 for j in range(5):
  u=1062+j*28;y=1969
  lit=(gray>>j)&1 if j<4 else (gray.bit_count()&1)
  d.rectangle((u-3,y-17,u+23,y+17),fill=ink)
  d.rectangle((u,y-13,u+18,y+13),outline=grey,fill=white if lit else ink,width=3)
 text(1028,1969,'RX 0%d'%max(1,4-load),44,grey,False,'rm')
 if load>=2:text(1188,1898,'H-SYNC',42,amber,False,'rm')
 p=np.array(raw);beam=scan(k,n,H)
 for a,b in ((200,401),(847,1707),(1834,2058)):
  p[a:b,:,:3]=np.uint8(np.clip(p[a:b,:,:3].astype('f')*beam[a:b,:,None],0,255))
 return p
def merge(back,p):
 dest=back.copy()
 gui=cv2.cvtColor(p,cv2.COLOR_RGBA2BGRA)
 for x,y,u,b in [(52,189,W-52,403),(52,1820,W-51,2065),(61,807,168,1740),(W-168,807,W-61,1740),(650,1208,790,1354)]:
  crop=gui[y:b,x:u].astype('f')
  a=crop[:,:,3:4]/255.;col=crop[:,:,:3]*(257.*a)
  a=cv2.GaussianBlur(a,(7,5),sigmaX=1.13,sigmaY=.69)[:,:,None]
  col=cv2.GaussianBlur(col,(7,5),sigmaX=1.13,sigmaY=.69)
  box=dest[y:b,x:u];box[:]=np.uint16((col+(1.-a)*box+.5).clip(0,65535))
 return dest
def write(p,m):
 tmp=pending(p);opts=[cv2.IMWRITE_TIFF_COMPRESSION,1] if p.suffix=='.tif' else [cv2.IMWRITE_PNG_COMPRESSION,2]
 assert write_pixels(str(tmp),m,opts)
 publish(tmp,p)
def frame(k,n,test=False):
 f=k+'%03d'%n
 a=read_pixels(rx.F/('aux_'+f+'.tif'),-1)
 assert a.dtype==np.uint16 and a.ndim==3 and a.shape[1]*16==a.shape[0]*9
 if not test:assert a.shape==(H,W,3),a.shape
 clean=rx.plate(a,k,n)
 ui=osd(k,n)
 comp=merge(clean,ui)
 write(rx.RX/(f+'.tif'),comp)
 write(rx.RX/('osd_'+f+'.png'),cv2.cvtColor(ui,cv2.COLOR_RGBA2BGRA))
 write(rx.RX/('clean_'+f+'.tif'),clean)
 print('RECEIVED',f,np.round(rx.state(k,n),3),flush=True)
def deliver(unit='full',*only):
 root=M/'vertical'/unit;install(root)
 tests=unit!='full'
 tasks=list(only) or (['B%03d'%n for n in range(32,78)]+['A%03d'%n for n in range(84,134)])
 for key in tasks:frame(key[0],int(key[1:]),tests)
 print('RECEIVER READY',unit,len(tasks),flush=True)
if __name__=='__main__':deliver(*sys.argv[1:])
