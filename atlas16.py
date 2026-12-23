"""PDF drafting primitives and measured views."""
from pathlib import Path
import json,os,sys,math,hashlib,functools,subprocess as sp
from dataclasses import dataclass
import numpy as np
from PIL import Image,ImageFilter,ImageOps
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
D=Path(__file__).resolve().parent
work=D/'tmp/pdfs'
art=work/'plates'
art.mkdir(parents=True,exist_ok=True)
mech=json.loads((D/'design/facts.json').read_text('utf8'))
W,H=1296,810
black='#0B0B0B';ivory='#F1F0EA';orange='#FA5735';clay='#B52810';azure='#95BCC5'
families=dict(reg='LiftPrint-Text.ttf',b='LiftPrint-Heavy.ttf',cn='LiftPrint-Text.ttf',heavy='LiftPrint-Heavy.ttf',lt='LiftPrint-Text.ttf',mono='BarlowCondensed-Medium.ttf',sb='BarlowCondensed-Bold.ttf',latin='BarlowCondensed-Medium.ttf',hd='BarlowCondensed-Bold.ttf')
for k,name in families.items():fonts.registerFont(TTFont(k,str(D/'type'/name)))
def locate(m,x):
 q=(np.array(x)-np.array(m['eye']))@np.array(m['basis'])
 factor=m['lens']/(-q[...,2:]*36.) if m['lens'] else (1./m['span'])
 return q[...,:2]*factor*np.array([1.,-m['w']/m['h']])+.5
def rgb(c):return tuple(bytes.fromhex(c.lstrip('#')))
def cache_name(q,width,tag,bg):
 s=json.dumps([str(q),q.stat().st_mtime_ns,tag,width,bg],ensure_ascii=False)
 return art/(hashlib.blake2s(s.encode('utf8'),digest_size=13).hexdigest()+'.jpg')
def color(s):return HexColor(s)
def tw(text,size,family='reg',ls=0):return fonts.stringWidth(text,family,size)+max(0,len(text)-1)*ls
def clock(i):return f'00:{i//24:02}:{i%24:02}'
def scaleunit(n):return str(round(n,2)).rstrip('0').rstrip('.')
@dataclass
class Place:
 x:float;y:float;w:float;h:float
 m:dict=None
 def pix(self,u,v):return self.x+self.w*u,self.y+self.h*v
 def mark(self,pos):
  x,y=locate(self.m,pos);return self.pix(float(x),float(y))
 def at(self,*p):return self.mark(p)
 def unit(self,n=1.):return self.w*n/self.m['span']
 def bounds(self):return self.x,self.y,self.x+self.w,self.y+self.h
def fitted(srcw,srch,x,y,w,h,anchor=(.5,.5)):
 scale=min(w/srcw,h/srch);a,b=srcw*scale,srch*scale
 return Place(x+(w-a)*anchor[0],y+(h-b)*anchor[1],a,b)
def flatten(img,bg):
 if 'A' in img.mode:
  a=img.getchannel('A');base=Image.new('RGB',img.size,rgb(bg));base.paste(img.convert('RGB'),mask=a)
  return base
 return img.convert('RGB')
class Spread:
 def __init__(self,cv,num,total,dark,section,slug,title,deck='',proof=False):
  self.cv=cv;self.i=num;self.n=total;self.proof=proof;self.kind=dark
  self.base=black if dark else ivory;self.ink='#F3F2EB' if dark else '#181C20'
  self.sub='#C6C5C1' if dark else '#3F403D'
  self.minor='#A7A7A2'if dark else '#555553'
  self.hair='#4A555B'if dark else '#A5ACA9'
  self.soft='#242B2F'if dark else '#CFD1CB'
  self.acc=orange if dark else clay
  self.blue=azure if dark else '#225775'
  self.bg(self.base)
  self.slug=slug
  self.section=section
  self.title=title
  self.deck=deck
  self.uses=[]
  self.lines=[]
  self.outlines=[]
  self.cv.bookmarkPage('atlas%02d'%num)
  self.cv.addOutlineEntry(f'{num:02}    {title or section}','atlas%02d'%num,level=0,closed=False)
 def bg(self,c):self.rect(0,0,W,H,c)
 def rect(self,x,y,w,h,fill=None,stroke=None,weight=.7):
  self.cv.saveState();self.cv.setLineWidth(weight)
  if stroke:self.cv.setStrokeColor(color(stroke))
  if fill:self.cv.setFillColor(color(fill))
  self.cv.rect(x,H-y-h,w,h,stroke=int(bool(stroke)),fill=int(bool(fill)))
  self.cv.restoreState()
 def cut(self,x,y,w,h):
  self.cv.saveState();p=self.cv.beginPath()
  p.rect(x,H-y-h,w,h);self.cv.clipPath(p,stroke=0)
 def uncut(self):self.cv.restoreState()
 def path(self,pts,c=None,t=.6,dash=None,fill=None,closed=False):
  if len(pts)<2:return
  b=self.cv;b.saveState();p=b.beginPath();p.moveTo(pts[0][0],H-pts[0][1])
  for x,y in pts[1:]:p.lineTo(x,H-y)
  if closed:p.close()
  if c:b.setStrokeColor(color(c));b.setLineWidth(t)
  if fill:b.setFillColor(color(fill))
  if dash:b.setDash(dash)
  b.setLineJoin(1);b.setLineCap(1)
  b.drawPath(p,stroke=int(bool(c)),fill=int(bool(fill)));b.restoreState()
 def line(self,x1,y1,x2,y2,c=None,w=.65,dash=None):self.path([(x1,y1),(x2,y2)],c or self.hair,w,dash)
 def circ(self,x,y,r,c=None,w=.6,fill=None,dash=None):
  b=self.cv;b.saveState()
  if c:b.setStrokeColor(color(c));b.setLineWidth(w)
  if fill:b.setFillColor(color(fill))
  if dash:b.setDash(dash)
  b.circle(x,H-y,r,stroke=int(bool(c)),fill=int(bool(fill)));b.restoreState()
 def tick(self,x,y,s=4,c=None):
  self.line(x-s,y,x+s,y,c);self.line(x,y-s,x,y+s,c)
 def txt(self,x,y,s,z=15,c=None,f='reg',anc='l',ls=0.,limit=None):
  b=self.cv;s=str(s)
  if f in ('mono','sb','latin','hd')and any(ord(c) not in fonts.getFont(f).face.charToGlyph for c in s):f='heavy' if f in ('sb','hd')else'cn'
  width=tw(s,z,f,ls)
  if limit and width>limit+.1:raise ValueError((self.i,s,round(width,2),limit))
  x-=width*{'r':1,'m':.5,'l':0}[anc]
  assert x>=-2. and x+width<W+2. and 0<y<H,(self.i,s,x,y,x+width)
  missing=set(j for j in s if ord(j)not in fonts.getFont(f).face.charToGlyph)
  if missing:raise ValueError((self.i,f,missing,s))
  self.lines.append([s,x,y,width,z])
  b.saveState()
  t=b.beginText(x,H-y);t.setFont(f,z);t.setFillColor(color(c or self.ink))
  t.setCharSpace(ls);t.textOut(s);t.setCharSpace(0)
  b.drawText(t);b.restoreState()
  return x+width
 def mono(self,x,y,s,z=11.5,c=None,anc='l',ls=.5,f='mono',limit=None):
  return self.txt(x,y,s,z,c or self.minor,f,anc,ls,limit)
 def para(self,x,y,lines,z=15.5,lead=27,c=None,f='reg',limit=None,ls=0.):
  if isinstance(lines,str):lines=lines.split('\n')
  for line in lines:
   if line:self.txt(x,y,line,z,c or self.sub,f,ls=ls,limit=limit)
   y+=lead
  return y
 def link(self,x,y,s,url,z=12.2,c=None,f='cn',limit=None):
  end=self.txt(x,y,s,z,c or self.blue,f,limit=limit)
  self.line(x,y+3,end,y+3,c or self.blue,.39)
  self.cv.linkURL(url,(x,H-y-5,end,H-y+z+1),relative=0,thickness=0)
 def caption(self,x,y,code,s,detail='',z=15.,w=None):
  u=self.mono(x,y,code,12.5,self.acc,f='sb')
  self.txt(u+13,y,s,z,self.ink,'heavy',ls=.32,limit=w)
  if detail:self.txt(x,y+23,detail,13.6,self.sub,'cn',ls=.12,limit=w)
 def numeral(self,x,y,value,tag,desc='',unit='m',large=33):
  end=self.txt(x,y,value,large,self.ink,'hd',ls=-.65)
  if unit:self.mono(end+7,y,unit,14.4,self.acc,ls=.12)
  self.txt(x+1,y+25,tag,14.5,self.sub,'cn',ls=.46)
  if desc:self.txt(x+1,y+45,desc,12.5,self.minor,'cn',ls=.26)
 def lead(self,point,end,label,sub='',align='l',bend=None,reverse=False,dot=True):
  x,y=point;a,b=end
  left=align=='l'
  u=a if not reverse else a
  side=1 if left else -1
  xe=a+side*(tw(label,15.5,'heavy',.4)+13)
  if bend is None:bend=xe+side*max(10,min(65,abs(x-xe)*.42))
  pts=[(xe,b-3),(bend,b-3),(x,y)]
  self.path(pts,self.base,2.52)
  self.path(pts,self.sub,.65)
  if dot:
   self.rect(x-3.3,y-3.3,6.6,6.6,self.acc,self.base,.7)
  self.txt(a,b,label,15.5,self.ink,'heavy',anc=align,ls=.4)
  if sub and not sub.isascii():self.txt(a,b+18,sub,12.,self.minor,'cn',align,.08)
 def dim(self,x0,y0,x1,y1,label,offset=0,vert=False,tick=6,lift=7):
  a,b=(y0,y1)if vert else(x0,x1)
  c=(x0 if vert else y0)+offset
  if vert:
   self.line(c,a,c,b,self.minor)
   for u,g in [(a,x0),(b,x1)]:
    self.line(c-tick,u,c+tick,u,self.minor)
    if abs(offset)>tick+5:self.line(g,u,c,u,self.hair,.4)
    self.line(c-3,u+3,c+3,u-3,self.acc,1.)
   self.cv.saveState();self.cv.translate(c-lift,H-(a+b)/2.);self.cv.rotate(90)
   self.cv.setFillColor(color(self.sub));self.cv.setFont('mono',12.8);self.cv.drawCentredString(0,0,label);self.cv.restoreState()
  else:
   self.line(a,c,b,c,self.minor)
   for u,g in [(a,y0),(b,y1)]:
    self.line(u,c-tick,u,c+tick,self.minor)
    if abs(offset)>tick+5:self.line(u,g,u,c,self.hair,.4)
    self.line(u-3,c+3,u+3,c-3,self.acc,1.)
   self.mono((a+b)*.5,c-lift,label,12.8,self.sub,'m',.18)
 def scalebar(self,x,y,l,m,steps=4):
  for i in range(steps):self.rect(x+i*l/steps,y,l/steps,3.1,self.minor if i%2==0 else self.soft)
  self.mono(x,y-7,'0',10.4)
  self.mono(x+l,y-7,str(m)+' m',10.4,self.sub,'r')
 def render(self,q,x,y,w,h,cover=False,anchor=(.5,.5),bg=None,src_crop=None,sharp=False):
  # Crop only in print space. Every photograph refers to a reviewed native camera.
  bg=bg or self.base
  if q.suffix=='.tif':
   from PIL import Image
   import cv2
   cv2.setNumThreads(1)
   raise ValueError('Use PNG or JPEG')
  from PIL import Image
  with Image.open(q)as raw:
   iw,ih=raw.size
   crop=(0,0,iw,ih) if not src_crop else tuple(int(k) for k in np.round(np.array(src_crop)*[iw,ih,iw,ih]))
   x0,y0,x1,y1=crop;iw,ih=x1-x0,y1-y0
   if cover:
    left=max(0.,iw-ih*w/h);top=max(0.,ih-iw*h/w)
    x0+=round(left*anchor[0]);x1-=round(left*(1-anchor[0]))
    y0+=round(top*anchor[1]);y1-=round(top*(1-anchor[1]))
    a=Place(x,y,w,h)
   else:a=fitted(iw,ih,x,y,w,h,anchor)
   factor=1.17 if self.proof else 4.27
   ww=min(int(math.ceil(a.w*factor)),x1-x0)
   fn=cache_name(q,ww,(x0,y0,x1,y1,sharp),bg)
   if not fn.exists():
    img=raw.crop((x0,y0,x1,y1))
    if ww<img.width:img=img.resize((ww,round(img.height*ww/img.width)),Image.Resampling.LANCZOS)
    img=flatten(img,bg)
    if sharp:img=img.filter(ImageFilter.UnsharpMask(radius=.8,percent=31,threshold=4))
    img.save(fn,quality=97 if self.proof else 96,subsampling=0,optimize=False,dpi=(300,300))
  self.cv.drawImage(str(fn),a.x,H-a.y-a.h,a.w,a.h,mask=None)
  return a
def lanes(p,r,showdot=True):
 from math import cos,sin,pi
 loc=lambda x,y:r.at(x,y,0)
 for j in range(3):
  a=j*math.tau/3
  R=np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
  for k,x in enumerate([0.,-55.,55.]):
   xy=np.array([x,-110.])
   corners=np.array([[-24.9,-19.],[24.9,-19.],[24.9,19.],[-24.9,19.]])
   pts=[loc(*(R@q))for q in corners+xy]
   col=p.acc if j==0 and k==1 else (p.blue if j==0 and k==0 else p.minor)
   p.path(pts,c=col,t=1.0 if j==0 else .73,dash=None if (j==0 and k==0)else [3,2],closed=True)
   x0,y0=loc(*(R@xy))
   if j==0 and k in (0,1):
    p.mono(x0,y0+4,('03','07')[k],16.,col,'m',.3,'sb')
   else:p.tick(x0,y0,3.3,p.minor)
 if showdot:
  for ix,(_,xyz)in enumerate(mech['lines']):
   for x,y,z in xyz:
    a,b=loc(x+127,y)
    rr=[1.31,1.7,1.11,1.7][ix]
    p.circ(a,b,rr,fill=[p.acc,p.blue,p.minor,p.acc][ix])
 return loc
def velocity_plot(p,x,y,w,h):
 from flightclock16 import seconds,subframe
 def xt(n):return x+w*(n-188)/(274-188)
 def yt(v):return y+h*(1.-v/100)
 for j in [0,25,50,75,100]:
  p.line(x,yt(j),x+w,yt(j),p.hair if not j else p.soft,.82)
  p.mono(x-12,yt(j)+4,str(j),11.4,p.minor,'r')
 for n in [188,215,240,274]:
  j=xt(n);p.line(j,y,j,y+h+4,p.hair,.47,[2,3])
  p.mono(j,y+h+23,clock(167+n),12.6,p.sub,'m',.1)
 frames=np.linspace(188,274,300);z,v=subframe(frames)
 pts=[(xt(n),yt(a))for n,a in zip(frames,v)]
 p.path(pts,p.acc,2.1)
 for j,n in enumerate([188,215,240,274]):
  u,a=subframe(n)
  p.circ(xt(n),yt(a),3,p.base,.55,p.acc)
  p.mono(xt(n)+(14 if j==0 else -8),yt(a)+(-6 if j==0 else -15),f'{a:.1f}',13.3,p.ink,'l'if j==0 else'r',.05,'sb')
 p.mono(x,y-21,'VZ    /    m/s',11.9,p.minor)
 p.mono(x+w,y-21,'TC    /    24 FPS',11.9,p.minor,'r')
def section_plate(p,group,center,x,y,w,h,scale,level,co=2,highlight=(9,30,31,36),faint=False):
 x0=x+w*.5;y0=y+h*.5
 def pt(a):return (np.array(a)-center)*[scale,-scale]+[x0,y0]
 p.cut(x,y,w,h)
 for name,segs in json.loads((D/'design/lines/section.json').read_text('utf8')):
  if not len(segs):continue
  u=pt(segs);good=((u.min(axis=1)<[x+w,y+h])&(u.max(axis=1)>[x,y])).all(1)
  u=u[good]
  if not len(u):continue
  try:part=int(name[:2])
  except ValueError:part=-1
  swatch=p.minor if faint else p.acc if part in highlight else (p.ink if part in(5,6,32,33)else p.minor)
  weight=.42 if faint else (.86 if part in highlight else .61)
  k=p.cv;k.saveState()
  from reportlab.lib.colors import HexColor
  k.setStrokeColor(HexColor(swatch));k.setLineWidth(weight);k.setLineCap(1)
  H=k._pagesize[1]
  a=k.beginPath()
  for ((a1,a2),(b1,b2))in u:
   a.moveTo(a1,H-a2);a.lineTo(b1,H-b2)
  k.drawPath(a,stroke=1,fill=0);k.restoreState()
 p.uncut()
 return pt
