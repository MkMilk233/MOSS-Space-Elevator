"""Flush the plate first. Publish the frame metadata only after a successful write."""
from pathlib import Path
import os,json
def flush_file(p):
 if p.stat().st_nlink!=1:raise RuntimeError('Shared frame '+str(p))
 with p.open('rb+') as disk:
  disk.flush();os.fsync(disk.fileno())
def seal(hdr,data,render=True):
 if render:flush_file(hdr.with_suffix('.exr'))
 tmp=hdr.with_suffix('.writing')
 if hdr.exists() and hdr.stat().st_nlink!=1:raise RuntimeError('Shared frame metadata')
 with tmp.open('w',encoding='utf8') as stream:
  json.dump(data,stream,ensure_ascii=False);stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,hdr)

def pending(dest):
 """Keep the same extension so that OpenCV and FFmpeg choose the correct writer."""
 t=dest.with_name(dest.stem+'.writing'+dest.suffix)
 for path in (dest,t):
  if path.is_symlink() or (path.exists() and path.stat().st_nlink!=1):
   raise RuntimeError('Refusing to overwrite shared output '+str(path))
 return t
def publish(t,dest):
 assert t==pending(dest) and t.is_file() and t.stat().st_size
 flush_file(t)
 os.replace(t,dest)
def read_pixels(file,mode=1):
 # Windows OpenCV can treat UTF-8 filenames as the local system code page.
 # Decode from memory in that case; keep the fast direct path for ASCII.
 import cv2,numpy as np
 name=os.fspath(file)
 if name.isascii():return cv2.imread(name,mode)
 return cv2.imdecode(np.fromfile(name,dtype=np.uint8),mode)
def write_pixels(file,pixels,options):
 import cv2
 name=os.fspath(file)
 if name.isascii():return cv2.imwrite(name,pixels,options)
 ok,buf=cv2.imencode(Path(name).suffix,pixels,options)
 if ok:buf.tofile(name)
 return ok
