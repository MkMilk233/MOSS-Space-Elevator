"""Receiver holds, selective negative fill, and three short subtitles."""
import cv2,numpy as np,OpenEXR
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
from imprint16 import family,NAMES
def ramp(i,a,b):
 t=min(1,max(0,(i-a)/(b-a)));return t*t*(3-2*t)
TEXT=[
 (13,95,'点火时，低温管路外壁的积冰被震落，随气流卷向地面'),
 (151,249,'两舱交会时，沿导索方向的相对速度约为每秒 257 米'),
 (354,456,'轿厢开始制动后，脱落的金属碎屑仍在上升，逐渐越过舱顶')]
# units are the 3840 x 1728 delivery gate
@lru_cache(None)
def overlay(j):
 s=TEXT[j][2];S=3;size=67
 font=ImageFont.truetype(str(family()/NAMES['r']),size*S)
 bbox=font.getbbox(s);w=int(round((bbox[2]-bbox[0])/S));pad=184
 assert w<=2560
 img=Image.new('L',((w+pad*2)*S,198*S))
 ImageDraw.Draw(img).text((pad*S-bbox[0],(96*S-(bbox[3]+bbox[1]))//2),s,font=font,fill=255,stroke_width=2,stroke_fill=255)
 ink=np.float32(img.resize((w+pad*2,198),Image.Resampling.LANCZOS))/255
 sm=cv2.GaussianBlur(np.roll(cv2.dilate(ink,np.ones((5,5),'u1')),3,axis=0),(0,0),2.1)
 fog=cv2.GaussianBlur(ink,(0,0),11.)
 y,x=np.ogrid[:198,:ink.shape[1]]
 fade=np.clip(np.minimum(x,ink.shape[1]-x)/pad,0,1).astype('f')
 shade=(.36*fade*fade*(3.-2.*fade)*(np.sin(np.pi*y/198.)**2)).astype('f')
 ff=1.-(1.-shade)*(1.-.47*sm)*(1.-np.minimum(.52,fog*.77))
 g=(1.-(1.-ff)*(1.-ink))[:,:,None]
 color=np.float32([.875,.921,.936])*ink[:,:,None]+(1.-ink[:,:,None])*ff[:,:,None]*np.float32([.044,.035,.027])
 return g,color*65535.
def showtype(q,i):
 for j,(a,b,s)in enumerate(TEXT):
  if not a<=i<b:continue
  k=min(ramp(i,a,a+9),ramp(i,b-1,b-10))
  if k==0:return q
  mask,base=overlay(j);h,w=mask.shape[:2]
  x=(q.shape[1]-w)//2;y=1454
  region=q[y:y+h,x:x+w];region[:]=np.uint16(np.clip(region*(1.-mask*k)+base*k+.5,0.,65535.))
 return q

def ring(aa,root,i,v):
 if not 96<=i<187:return aa
 f=root/'holds'/('%04d.exr'%i)
 if not f.exists():raise FileNotFoundError('Render the ring hold with render16.py for frame '+str(i))
 with OpenEXR.File(str(f)) as src:
  x=next(iter(src.channels().values())).pixels.copy()
 h,w=aa.shape[:2]
 k=2 if i<155 else 1
 assert x.shape[:2]==(h//k,w//k)
 b=x[:,:,2].astype('f');r=x[:,:,0].astype('f');g=x[:,:,1].astype('f')
 a0=np.clip(r-.927*np.minimum(b,r)-.69*g,0,1)
 p=cv2.GaussianBlur(cv2.dilate(a0,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))),(0,0),1.43)
 p=(.634*p+.46*a0)*(1.-.86*g)
 if k!=1:p=cv2.resize(p,(w,h),interpolation=cv2.INTER_LINEAR)
 # Luminous amber breakers and warning lamps retain their colour and intensity.
 level=(.425 if not v else .445)*(1.-ramp(i,150,187))
 for r0 in range(0,h,224):
  t0=slice(r0,r0+224);y=aa[t0].astype('f')
  lamp=np.clip((y[:,:,2]-y[:,:,0]*1.06-3600)/11700,0,1)
  hn=np.clip((np.maximum(y[:,:,2],y[:,:,1])-39800.)/17500.,0,1)
  d=p[t0]*level*(1.-np.maximum(lamp,hn)*.88)
  aa[t0]=np.uint16(y-(np.maximum(y-1350,0)*d[:,:,None])+.5)
 return aa
def fade(a,i):
 g=1.
 if 635<=i<648:g=ramp(i,647,635)
 if 648<=i<696:g=min(ramp(i,647,660),ramp(i,696,683))
 if 696<=i<710:g=ramp(i,695,709)
 return a if g>=.99999 else cv2.addWeighted(a,g,a,0.,0.)
