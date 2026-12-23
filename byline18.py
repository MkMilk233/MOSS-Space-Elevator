"""Credit artwork. Supply a local Source Han Serif font only when changing names."""
from pathlib import Path
import sys,json
from PIL import Image,ImageFont,ImageDraw
from dedication16 import AUTHORS
D=Path(__file__).resolve().parent/'design'/'byline'
def make(path):
 from fontTools.ttLib import TTFont
 from fontTools.pens.svgPathPen import SVGPathPen
 from fontTools.pens.transformPen import TransformPen
 from fontTools.pens.boundsPen import BoundsPen
 font=TTFont(str(path))
 face=font.getGlyphSet()
 mapping=font.getBestCmap()
 units=font['head'].unitsPerEm
 scale=320/units
 ft=ImageFont.truetype(str(path),320)
 D.mkdir(exist_ok=True,parents=True)
 metrics={}
 for idx,run in enumerate(AUTHORS):
  x=0; parts=[]; bb=BoundsPen(face); items=[]
  for j,c in enumerate(run):
   if j and c.isascii()!=run[j-1].isascii():x+=units*.095
   glyph=face[mapping[ord(c)]]
   glyph.draw(TransformPen(bb,(1,0,0,1,x,0)))
   pen=SVGPathPen(face);glyph.draw(pen)
   if pen.getCommands():parts.append(f'<path transform="translate({x:.3f} 0)" d="{pen.getCommands()}"/>')
   items.append((x,c))
   x+=glyph.width+units*.016
  a,b,c,d=bb.bounds
  # Both runs share ascenders and baseline even with mixed Chinese and Latin.
  top=units*.90;bottom=-units*.13
  width,height=round((c-a)*scale+8),round((top-bottom)*scale+8)
  plate=Image.new('L',(width,height));draw=ImageDraw.Draw(plate)
  for pos,ch in items:
   draw.text((4+(pos-a)*scale,4+top*scale),ch,font=ft,fill=255,anchor='ls')
  k='By'+str(idx+1)
  plate.save(D/(k+'.png'),optimize=True)
  svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}"><g fill="#ffffff" transform="matrix({scale} 0 0 {-scale} {4-a*scale:.4f} {4+top*scale:.4f})">'+''.join(parts)+'</g></svg>'
  (D/(k+'.svg')).write_text(svg,encoding='utf8')
  metrics[k]=dict(name=run,w=width,h=height)
  print(k,run,ft.getname(),plate.size)
 (D/'layout.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: python byline18.py SourceHanSerifCN-SemiBold.otf')
 make(Path(sys.argv[1]))
