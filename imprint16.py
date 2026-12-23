"""Typesetting, static and burned-in. All coordinates refer to the finished image."""
from pathlib import Path
from functools import lru_cache
import os,re
import numpy as np
from PIL import Image, ImageFont,ImageDraw, ImageOps
import cv2
D=Path(__file__).resolve().parent
def family():
 for base in (D/'type',Path(os.getenv('XVI_STUDIO',D))/'tribute/type',Path(os.getenv('XVI_PRESS',D))/'type'):
  if (base/'LiftPrint-Heavy.ttf').is_file():return base
 raise FileNotFoundError('type/LiftPrint-Heavy.ttf')
def family_files():
 return [p for p in sorted(family().iterdir()) if re.fullmatch(r'(LiftPrint-(Text|Heavy)|BarlowCondensed-(Medium|Bold|SemiBold|Regular))\.ttf|(NotoSansSC|Barlow)-OFL\.txt',p.name)]
RED=(238,54,22)
PAPER=(236,233,225)
INK=(17,16,15)
WHITE=(255,253,245)
NAMES={'b':'LiftPrint-Heavy.ttf','r':'LiftPrint-Text.ttf','n':'BarlowCondensed-Bold.ttf','t':'BarlowCondensed-Medium.ttf','s':'BarlowCondensed-SemiBold.ttf','l':'BarlowCondensed-Regular.ttf'}
@lru_cache(24)
def metal(size=512,style='b'):
 return ImageFont.truetype(str(family()/NAMES[style]),size)
def mask(content,style='b',gap=0.,size=540):
 f=metal(size,style)
 if not gap:
  bbox=f.getbbox(content)
  plate=Image.new('L',(bbox[2]-bbox[0]+6,bbox[3]-bbox[1]+6))
  ImageDraw.Draw(plate).text((3-bbox[0],3-bbox[1]),content,font=f,fill=255)
 else:
  pad=round(size*.2)
  plate=Image.new('L',(int(sum(f.getlength(g)+max(0,gap*size) for g in content)+pad*2),round(size*1.95)))
  d=ImageDraw.Draw(plate);x=pad
  for ch in content:
   d.text((round(x),pad),ch,font=f,fill=255)
   x+=f.getlength(ch)+gap*size
 return plate.crop(plate.getbbox())
def text(im,s,x,y,w=None,h=None,colour=INK,style='b',gap=0.,rotate=0,size=540):
 stamp=mask(s,style,gap,size)
 if rotate:stamp=stamp.rotate(rotate,expand=1)
 if w is None:w=stamp.width*h/stamp.height
 if h is None:h=stamp.height*w/stamp.width
 a,b,c,d=round(x),round(y),round(x+w),round(y+h)
 if min(c-a,d-b)<1:raise ValueError((s,x,y,w,h))
 stamp=stamp.resize((c-a,d-b),Image.Resampling.LANCZOS)
 im.paste(colour,(a,b,c,d),stamp)
 return c,d
def square(im,s,x,y,k,base=RED,ink=INK):
 assert len(s)==4 and type(s)==str
 a,b=round(x),round(y)
 im.paste(base,(a,b,round(x+k),round(y+k)))
 for j,char in enumerate(s):
  text(im,char,x+k*(.118+.4*(j%2)),y+k*(.106+.412*(j//2)),k*.361,k*.371,ink)
def finegrain(im,contrast=1.35,seed=725):
 y=np.array(im)
 a=np.random.default_rng(seed).standard_normal(y.shape[:2],dtype=np.float32)
 return Image.fromarray(np.uint8(np.clip(y+np.rint(contrast*a)[:,:,None],0,255)))
def silk(img,ink=INK,paper=PAPER):
 # A two-ink print from a supplied model photograph. Preserve the plate's alpha.
 a=np.arange(256)[:,None]/255.
 lut=np.uint8((1-a)*np.array(ink)[None,:]+a*np.array(paper)[None,:])
 q=img.convert('L')
 q=ImageOps.autocontrast(q,cutoff=(.5,.3),mask=img.getchannel('A') if 'A'in img.mode else None)
 paper=Image.fromarray(cv2.LUT(np.repeat(np.asarray(q)[:,:,None],3,axis=2),lut[None,:,:]))
 if 'A'in img.mode:paper.putalpha(img.getchannel('A'))
 return paper
def visible(plain):
 raw=np.asarray(plain)
 alpha=raw[:,:,3].astype('f')/255.
 # Contrast under the note only. The plate itself has solid printer's black.
 lum=alpha.copy()
 shadow=cv2.GaussianBlur(lum,(0,0),5.4,5.)
 spread=cv2.GaussianBlur(lum,(0,0),40.,38.)*3.96
 y,x=np.ogrid[:plain.height,:plain.width]
 u=np.clip(np.minimum(np.minimum(x,plain.width-1-x)/64.,np.minimum(y,plain.height-1-y)/64.),0,1)
 spread=np.clip(spread,0,.74)*u*u*(3.-2.*u)
 dark=(1.-(1.-shadow*.90)*(1.-spread))*(1.-alpha)
 opaque=alpha+dark
 rgb=raw[:,:,:3][:,:,::-1].astype('f')*alpha[:,:,None]+np.float32([12.,10.,9.])*dark[:,:,None]
 return np.dstack((rgb,opaque)).astype('f')
@lru_cache(24)
def label(title,note,tall=False):
 # A single sentence occupies a stable sightline. Nothing changes while it is on screen.
 im=Image.new('RGBA',(1248,328)if tall else(1550,322))
 left=96 if tall else 161
 stamp=mask(note,'r',.012,210)
 ht=56 if tall else 62
 w=min(round(stamp.width*ht/stamp.height),(1142 if tall else 1450)-left)
 assert w/len(note)>46
 text(im,note,left,(im.height-ht)*.5,w,ht,WHITE,'r',.012,size=210)
 return visible(im)
