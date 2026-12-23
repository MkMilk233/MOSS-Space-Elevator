"""Chapter card and closing dedication."""
from dedication16 import greeting
from imprint16 import *
from pacing16 import GREETING,ROOT,M,SHAPES
from PIL import Image
import sys
cv2.setNumThreads(1)
PIGMENT=(235,53,20)
def chapter(which):
 w,h=SHAPES[which];tall=h>w
 im=Image.new('RGB',(w,h),INK)
 # The same three-dimensional exploded view that describes the four pod joints in print.
 src=Path(os.getenv('XVI_ART',M/'atlas/print'))/'explode.png'
 if not src.is_file():src=Path(__file__).resolve().parent/'design'/'explode.png'
 with Image.open(src)as raw:
  box=raw.getchannel('A').getbbox()
  pic=raw.crop(box)
  scale=(1.77 if tall else .856)*w/pic.width
  pic=pic.resize((round(pic.width*scale),round(pic.height*scale)),Image.Resampling.LANCZOS)
  pic=silk(pic,(14,14,13),(252,241,220))
  x=round((w-pic.width)*.5 if tall else w*.232)
  y=round((h-pic.height)*.918 if tall else (h-pic.height)*.47)
  im.paste(pic,(x,y),pic)
 if tall:
  side=w*.509
  square(im,'幕后拆解',w*.093,h*.114,side,PIGMENT)
 else:
  side=h*.718
  square(im,'幕后拆解',h*.115,h*.15,side,PIGMENT)
 return im
def printplates(which):
 target=ROOT/'press'/which
 target.mkdir(exist_ok=True,parents=True)
 for key,b in [('wish',greeting(which)),('chapter',chapter(which))]:
  pic=b if key=="wish" else finegrain(b,1.09)
  pic.save(target/(key+'.png'),compress_level=1)
  pic.thumbnail((1100,436)if which=='wide'else(445,790))
  pic.save(target/(key+'.jpg'),quality=97,subsampling=0)
  print(which,key,flush=True)
if __name__=='__main__':
 for shape in sys.argv[1:] or SHAPES:printplates(shape)
