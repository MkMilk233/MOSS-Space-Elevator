"""Typeset the editable vector titles. Requires fonttools only for re-export."""
from pathlib import Path
from functools import lru_cache
import xml.etree.ElementTree as xml
import html,sys,os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from letterpress16 import spr,mx,my,vector
from imprint16 import family
ROOT=Path(__file__).resolve().parent
INK='#11100f';PAPER='#ece9e1';RED='#ee3616';PLATE='#eb3514'
@lru_cache(None)
def font(t='han'):
 name='LiftPrint-Heavy.ttf' if t=='han'else'BarlowCondensed-Bold.ttf'
 return TTFont(family()/name)
def matrix(values):return 'matrix('+' '.join(f'{f:.8g}'for f in values)+')'
def group(key,data,transform=None):
 return '<g id="'+key+'"'+(' transform="'+matrix(transform)+'"'if transform else'')+'>'+data+'</g>\n'
def word(chars,box,t='han',gap=0.,color=INK,rotate=False):
 ft=font(t);glyphs=ft.getGlyphSet();cmap=ft.getBestCmap()
 w,h=box[2:]
 step=0.;parts=[];bounds=BoundsPen(glyphs)
 for c in chars:
  shape=glyphs[cmap[ord(c)]]
  shape.draw(TransformPen(bounds,(1,0,0,1,step,0)))
  d=SVGPathPen(glyphs);shape.draw(d)
  parts.append('<path transform="translate(%.4f 0)" d="%s"/>'%(step,d.getCommands()))
  step+=float(shape.width)+float(gap)*ft['head'].unitsPerEm
 a,b,c,d=bounds.bounds
 if rotate:
  sx=h/(c-a);sy=w/(d-b)
  mat=(0,sx,sy,0,box[0]-b*sy,box[1]-a*sx)
 else:
  sx=w/(c-a);sy=h/(d-b)
  mat=(sx,0,0,-sy,box[0]-a*sx,box[1]+d*sy)
 return '<g fill="'+color+'" transform="'+matrix(mat)+'">'+''.join(parts)+'</g>\n'
def seal(x,y,w,h,color=INK):
 parts=['<polygon points="'+' '.join('%.2f,%.2f'%v for v in poly)+'"/>'for poly in spr]
 return group('Title','<g fill="'+color+'">'+''.join(parts)+'</g>',(w/mx,0,0,h/my,x,y))
def bg(ink):
 return '<rect id="Paper" width="100%" height="100%" fill="'+ink+'"/>\n'
def save(f,sz,name,body):
 w,h=sz
 label=html.escape(name)
 text=f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{label}" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n<title>{label}</title>\n'+body+'</svg>\n'
 xml.fromstring(text);f.write_text(text,'utf-8',newline='\n')
 print(f.name,sz,len(text))
from dedication16 import DIES,WIDTH,HEIGHT,layout,AUTHORS
def linked(x,y,w,h,col):
 return group('MOSS','<g fill="'+col+'">'+''.join('<path d="'+d+'"/>'for d in DIES)+'</g>',(-w/WIDTH,0,0,-h/HEIGHT,x+w,y+h))
def wish(w,h):
 paper,entries=layout(w,h)
 from blueprint18 import vector_ground,vector_name
 res=vector_ground(w,h)
 for key,s,face,col,box,gap in entries:
  if face=='mark':res+=linked(*box,col)
  elif face=='serif':res+=vector_name(key,box)
  else:res+=group(key,word(s,box,'han',gap,col))
 return res
def draw(root):
 root.mkdir(parents=True,exist_ok=True)
 vector(root/'Title.svg')
 save(root/'MOSS.svg',(WIDTH*12,HEIGHT*12),'MOSS',linked(0,0,WIDTH*12,HEIGHT*12,'#f43e1a'))
 save(root/'Seal.svg',(1000,1000),'失序　太空电梯',bg(RED)+seal(65,103,860,509)+group('Subject',word('太空电梯',(93,707,806,176),gap=.085)))
 save(root/'Name.svg',(1000,963),'失序　太空电梯',seal(0,0,1000,636,RED)+group('Subject',word('太空电梯',(35,753,915,191),gap=.129,color=PAPER)))
 units=[group('Line'+str(j),word(c,(118+400*(j%2),106+412*(j//2),361,371)))for j,c in enumerate('幕后拆解')]
 save(root/'Chapter.svg',(1000,1000),'幕后拆解',bg(PLATE)+''.join(units))
 for tag,w,h in [('Wide',3840,1728),('Portrait',1440,2560)]:
  save(root/f'Wish-{tag}.svg',(w,h),'MOSS祝流浪地球3一切顺利　'+'　'.join(AUTHORS),wish(w,h))
if __name__=='__main__':
 draw(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'design')
