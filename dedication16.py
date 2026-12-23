"""The closing line. One drawing for the print plate, the video and editable paths."""
from functools import lru_cache
import re
from PIL import Image,ImageDraw,ImageColor
from imprint16 import text
from blueprint18 import ground,plate,credits
from pacing16 import GREETING,SHAPES
# Linked pen strokes, drawn in the orientation that reads as a machine number.
# The double curve and the shared diagonal survive the 180 degree rotation.
DIES=(
 'M0 76 L14 69 C21 86 42 89 51 72 L60 86 C39 112 7 98 0 76 Z',
 'M9 2 L60 2 L57 17 L23 17 C16 40 62 20 71 60 C78 86 102 90 117 71 L126 85 C105 110 65 102 56 65 C50 38 2 54 5 25 C6 17 7 9 9 2 Z',
 'M76 2 L127 2 L124 17 L90 17 C83 40 129 20 138 60 C143 81 167 89 190 80 L195 95 C160 108 130 94 123 65 C117 38 69 54 72 25 C73 17 74 9 76 2 Z',
 'M129 29 C139 9 154 0 177 1 L186 1 L221 98 L203 98 L174 17 C160 17 147 25 141 40 Z',
 'M194 4 C214 10 226 23 229 44 L211 74 C218 50 213 30 200 23 Z',
 'M203 98 L234 2 L250 2 L272 69 L294 2 L311 2 L280 98 L264 98 L242 32 L220 98 Z'
)
WIDTH=311
HEIGHT=100
AUTHORS=('喵车王CartLord','GPT 6.3 Astra制作')
SCHEMES=[('#090c10','#eeeae1','#f43e1a')]
SCHEME=0
@lru_cache(None)
def polygons():
 curves=[]
 for part in DIES:
  it=iter(re.findall('[MLCZ]|-?\\d+(?:\\.\\d+)?',part))
  def pt():return complex(float(next(it)),float(next(it)))
  poly=[]
  for op in it:
   if op=='Z':break
   if op in 'ML':poly.append(pt())
   elif op=='C':
    a=poly[-1];b,c,d=pt(),pt(),pt()
    for j in range(1,65):
     t=j/64.
     poly.append(a*(1.-t)**3+3*b*t*(1.-t)**2+3*c*t*t*(1.-t)+d*t*t*t)
   else:raise ValueError(op)
  curves.append(tuple((1.-z.real/WIDTH,1.-z.imag/HEIGHT)for z in poly))
 return tuple(curves)
def sign(width,height,quality=5):
 w=width*quality;h=height*quality
 im=Image.new('L',(w,h));draw=ImageDraw.Draw(im)
 for poly in polygons():draw.polygon([(round(x*(w-1)),round(y*(h-1)))for x,y in poly],255)
 return im.resize((width,height),Image.Resampling.LANCZOS)
def layout(w,h,scheme=SCHEME):
 assert GREETING=='MOSS祝流浪地球3一切顺利'
 paper,ink,sig=SCHEMES[scheme][:3]
 tall=h>w;out=[]
 # Each text run has its own optical bounds. Preserve the loop and centre bar in 3.
 def entry(key,string,face,col,x,y,ww,hh,tracking=0):
  out.append((key,string,face,col,(x,y,ww,hh),tracking))
 def row(words,y,wide):
  a=['MOSS']+list(words[4:])if words.startswith('MOSS')else list(words)
  metrics={'MOSS':(3.13,1.00),'3':(.66,.93),'一':(.966,.144)}
  glyph=[metrics.get(t,(.95,1.))for t in a]
  spaces=[(.31 if t in ('MOSS','3')else .214 if t=='祝'else .09 if t=='球'else .071)for t in a[:-1]]
  u=wide/(sum(p[0]for p in glyph)+sum(spaces))
  x=(w-wide)*.5
  for t,(ww,hh),sep in zip(a,glyph,spaces+[0.]):
   fam=('mark'if t=='MOSS'else'b')
   entry('Mark'if t=='MOSS'else'Line'+str(len(out)),t,fam,sig if t=='MOSS'else ink,x,y+(1.-hh)*u*.5,ww*u,hh*u)
   x+=(ww+sep)*u
  return u
 if tall:
  y=.287*h
  a=row('MOSS祝',y,w*.682)
  b=row('流浪地球3',y+a+w*.034,w*.720)
  c=row('一切顺利',y+a+b+w*.066,w*.664)
 else:
  y=h*.383
  u=row(GREETING,y,w*.8)
 out.extend(credits(w,h,AUTHORS))
 assert ''.join(a[1]for a in out[:-2])==GREETING
 return paper,out
def greeting(which,scheme=SCHEME):
 w,h=SHAPES[which]
 bg,entries=layout(w,h,scheme)
 board=ground(w,h)
 for key,s,face,col,box,gap in entries:
  x,y,ww,hh=box
  a,b,c,d=round(x),round(y),round(x+ww),round(y+hh)
  assert a>=0 and b>=0 and c<=w and d<=h
  color=ImageColor.getrgb(col)
  if face=='mark':board.paste(color,(a,b,c,d),sign(c-a,d-b))
  elif face=='serif':board.paste(color,(a,b,c,d),plate(key,(c-a,d-b)))
  else:text(board,s,*box,color,face,gap)
 return board
