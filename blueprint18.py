"""The closing dedication, drawn with the same orthographic views as the art book."""
from pathlib import Path
import json,base64,io,math
import cv2
import numpy as np
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent/'design'
def credits(w,h,authors):
 data=json.loads((D/'byline/layout.json').read_text(encoding='utf8'))
 if tuple(r['name'] for r in data.values())!=tuple(authors):
  raise ValueError('Regenerate the nameplates using byline18.py after editing AUTHORS')
 tall=h>w
 scale=(w*.047 if tall else w/48)/320.
 widths=[a['w']*scale for a in data.values()]
 height=data['By1']['h']*scale
 space=1.60*320*scale
 x=(w-sum(widths)-space)/2
 for i,(key,r) in enumerate(data.items()):
  px=(w-widths[i])/2 if tall else x
  py=(.648*h+i*height*1.46) if tall else h*.576
  yield key,r['name'],'serif','#ffffff',(px,py,widths[i],height),0
  x+=widths[i]+space
def vector_name(key,box):
 a,b,w,h=box;root=D/'byline'
 raw=(root/(key+'.svg')).read_text('utf8').split('>',1)[1].rsplit('</svg>',1)[0]
 with Image.open(root/(key+'.png')) as m:sw,sh=m.size
 return f'<g id="{key}" transform="translate({a:.3f} {b:.3f}) scale({w/sw:.8f} {h/sh:.8f})">{raw}</g>\n'
def plate(key,wh):
 return Image.open(D/'byline'/(key+'.png')).resize(wh,Image.Resampling.LANCZOS)
def smooth(x):
 x=np.clip(x,0,1)
 return x*x*(3.-2.*x)
def drawing(name,px):
 im=Image.open(D/'drawings'/(name+'.png'))
 im=im.crop(im.getbbox())
 k=px/im.width
 im=im.resize((round(px),round(im.height*k)),Image.Resampling.LANCZOS)
 return im
def field(w,h):
 tall=h>w
 y,x=np.ogrid[0:h,0:w]
 x=x.astype('f')/w;y=y.astype('f')/h
 # The centre stays unprinted. The larger mechanical views bleed off the sheet.
 if tall:
  center=.44
  fade=np.broadcast_to(.10+.90*smooth((abs(y-center)-.205)/.12),(h,w))
  views=[('stationtop',152,42,1570,.57),('tower',1268,2180,1290,.68),('face',314,2330,1250,.54)]
  hub=(-53,1,517)
 else:
  fade=.06+.94*smooth((abs(y-.49)-.09)/.21)+(1-smooth((.5-abs(x-.5))/.085))*.60
  views=[('stationtop',2990,74,2640,.61),('tower',138,793,1810,.63),('profile',2385,1583,1540,.7)]
  hub=(2621,-9,691)
 paper=Image.new('RGB',(w,h),(9,12,16))
 lift=(np.exp(-((x-.108)**2+(y-.075)**2)*7)+np.exp(-((x-.93)**2+(y-.926)**2)*7))
 lift*=.3+.7*np.clip(fade,0,1)
 paper.paste((23,32,42),(0,0,w,h),Image.fromarray(np.uint8(np.minimum(1,lift)*255)))
 yield 'Paper',paper,(0,0)
 # Each orthographic view has its own layer and local contrast.
 for name,cx,cy,width,strength in views:
  im=drawing(name,width)
  a=round(cx-im.width/2);b=round(cy-im.height/2)
  left,top,right,bot=max(a,0),max(b,0),min(w,a+im.width),min(h,b+im.height)
  raster=np.asarray(im.crop((left-a,top-b,right-a,bot-b)),'f')/255.
  sharp=np.maximum(raster,.36*cv2.dilate(raster,np.ones((3,3),'u1')))
  alpha=(.80*sharp**.74+.33*cv2.GaussianBlur(raster,(0,0),1.4))*np.clip(fade[top:bot,left:right],0,1)*strength
  piece=Image.new('RGBA',(right-left,bot-top),(175,196,206,0))
  piece.putalpha(Image.fromarray(np.uint8(np.minimum(alpha,1.)*255.+.5)))
  yield name,piece,(left,top)
 line=Image.new('L',(w,h));rust=Image.new('L',(w,h))
 g=ImageDraw.Draw(line);r=ImageDraw.Draw(rust)
 a,b,rad=hub
 def arc(p,k,i,j,col,n=1):
  u=round(rad*k)
  p.arc((a-u,b-u,a+u,b+u),i,j,col,width=n)
 for k in [1.20,1.26,1.76,2.51]:arc(g,k,0,360,54 if k<1.3 else 37,1)
 for k in range(0,360,1):
  c=math.cos(math.radians(k));s=math.sin(math.radians(k))
  r1=rad*1.26-2;r2=r1+(26 if k%15==0 else 14 if k%5==0 else 6)
  g.line((a+r1*c,b+r1*s,a+r2*c,b+r2*s),74 if k%5==0 else 50,2 if k%15==0 else 1)
 for i,j in ((13,22),(46,49),(100,107),(152,171),(190,195),(225,236),(320,322)):
  arc(r,1.26,i,j,179,4)
 # Projection lines run through key mechanical axes, never across the letterforms.
 xs=([149,1290] if tall else [148,737,1740,2376,2621,3040,3526])
 ys=([202,2310] if tall else [189,415,1328,1553])
 for x1 in xs:g.line((x1,0,x1,h),33)
 for y1 in ys:g.line((0,y1,w,y1),34)
 for i,j in ((0,0),(1,1),(-1,-1),(-2,-2),(0,-1),(-1,0)):
  p=xs[i];q=ys[j]
  g.line((p-23,q,p+23,q),108,2);g.line((p,q-23,p,q+23),108,2)
  if i in (1,-2):r.rectangle((p-4,q-4,p+4,q+4),177)
 for x1,y1,x2 in ([(270,2396,1070)] if tall else [(737,1328,1740),(2621,189,3526)]):
  g.line((x1,y1,x2,y1),68,1)
  for px in [x1,x2]:
   g.line((px-10,y1+10,px+10,y1-10),144,2)
   r.line((px+7,y1+12,px+7,y1+32),143,3)
 for key,layer,ink in [('Projection',(line),(151,176,199)),('Vermilion',rust,(231,77,38))]:
  paint=Image.new('RGBA',(w,h),ink)
  paint.putalpha(Image.fromarray(np.uint8(np.asarray(layer)*np.clip(fade,0,1))))
  yield key,paint,(0,0)
def ground(w,h):
 parts=field(w,h)
 im=next(parts)[1]
 for name,layer,pos in parts:im.paste(layer,pos,layer.getchannel('A'))
 return im
def vector_ground(w,h):
 data=[]
 for name,pic,(x,y) in field(w,h):
  stream=io.BytesIO()
  pic.save(stream,format='PNG',compress_level=6)
  url=base64.b64encode(stream.getvalue()).decode('ascii')
  data.append(f'<image id="{name}" x="{x}" y="{y}" width="{pic.width}" height="{pic.height}" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,{url}"/>\n')
 return ''.join(data)
