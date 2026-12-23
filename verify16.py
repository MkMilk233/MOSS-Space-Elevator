"""Offline integrity check for the transport folder. Requires Python 3.11+."""
from pathlib import Path
from importlib import metadata
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,os,sys,json,subprocess as sp
D=Path(__file__).resolve().parent
def identity():
 entries=(D/'CHECKSUMS.sha256').read_text('utf8').splitlines()
 paths=set()
 def verify(path):
  p=(D/path[1]).resolve()
  if not p.is_relative_to(D) or not p.is_file():return (path[1],'missing')
  with p.open('rb') as fd:digest=hashlib.file_digest(fd,'sha256').hexdigest()
  if path[0]!=digest:return (path[1],'changed')
 pairs=[v.split('  ',1)for v in entries if v.strip()]
 for sig,path in pairs:
  if len(sig)!=64 or path.casefold() in paths:raise ValueError('Bad manifest at '+path)
  paths.add(path.casefold())
 with ThreadPoolExecutor(max_workers=2)as pool:
  errors=[v for v in pool.map(verify,pairs)if v]
 if errors:
  for p,v in errors:print(v,p)
  raise SystemExit(f'{len(errors)} checks failed. Review local changes or start from a fresh copy.')
 print('Verified files',len(paths),flush=True)
def tools(blender):
 missing=[]
 for line in (D/'requirements.txt').read_text('utf8').splitlines():
  if not line.strip():continue
  key,version=line.split('==')
  try:
   value=metadata.version(key)
   print(key,value,'(tested with '+version+')'if value!=version else'')
  except metadata.PackageNotFoundError:missing.append(key)
 for key,arg in [(blender,'--version'),('ffmpeg','-version'),('ffprobe','-version')]:
  try:
   info=sp.check_output([key,arg],stderr=sp.STDOUT).decode('utf8','replace').splitlines()[0]
   print(info)
  except (FileNotFoundError,sp.CalledProcessError,IndexError):missing.append(key)
 if missing:raise SystemExit('Missing tools or libraries: '+', '.join(missing))
 import moderngl
 gl=moderngl.create_standalone_context(require=430)
 try:print('OpenGL',gl.info['GL_VERSION'],gl.info['GL_RENDERER'])
 finally:gl.release()
def motion():
 import numpy as np,flightclock16 as track
 from tumble16 import data
 t=data()
 assert len(t['f'])==2213 and np.allclose(t['f'][::4],np.arange(-72,482))
 assert np.min(np.diff(t['t']))>0 and float(t['err'])<1.e-8
 assert np.allclose(np.linalg.norm(t['Q'],axis=1),1.,rtol=1e-10)
 j=int(np.argmin(abs(t['f']-43)))
 v=float(track.subframe(43)[1])
 rel=v-float(t['v'][j,2])
 assert abs(v-206.876)<.01 and abs(rel-256.976)<.01
 a,b=track.subframe(188),track.subframe(274)
 assert abs(a[1]-94.192)<.02 and b[1]==0. and abs(b[0]-1796.)<.001
 elapsed=float(track.seconds(274)-track.seconds(188))
 assert abs(elapsed-5.44172)<.001
 print('Closing speed %.2f m/s'%rel)
 print('Final braking %.2f m over %.2f source seconds'%(b[0]-a[0],elapsed))
 print('Quaternion samples',len(t['Q']),'relative kinetic energy error',float(t['err']))
def gates():
 # Camera, timeline number, image stem, (x,y,w,h) on the reference sheet.
 return [
  ('chase',31,'B032',(0,0,960,432)),('chase',210,'A043',(0,440,960,432)),
  ('chase',647,'A480',(0,880,960,432)),('mobile',287,'A120',(968,0,738,1312))]
def downsample(path,w,h):
 import cv2,numpy as np
 cv2.setNumThreads(2)
 img=cv2.imdecode(np.fromfile(path,dtype='u1'),cv2.IMREAD_COLOR|cv2.IMREAD_ANYDEPTH)
 dims=(2560,1440) if h>w else (1728,3840)
 if img is None or img.dtype!=np.uint16 or img.shape[:2]!=dims:raise ValueError('Expected a full resolution 16-bit frame at '+str(path))
 return np.rint(cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA).astype('f')/257.).astype('u1')
def reference(folder):
 """Compare any finished camera frame on hand with the supplied four views."""
 import numpy as np,cv2
 board=cv2.imdecode(np.fromfile(D/'design/Camera.png',dtype='u1'),cv2.IMREAD_COLOR)
 if board is None or board.shape!=(1312,1706,3):raise ValueError('Missing or invalid design/Camera.png')
 count=0
 for cam,i,label,(x,y,w,h) in gates():
  p=folder/cam/'frames'/(label+'.tif')
  if not p.is_file():continue
  a=downsample(p,w,h)
  b=board[y:y+h,x:x+w]
  err=np.abs(a.astype('f')-b)
  print('%s %d  mean difference %.3f  p99 %.2f  mean brightness %.2f vs %.2f  (0..255)'%(cam,i,err.mean(),np.percentile(err,99),a.mean(),b.mean()))
  count+=1
 if count==0:raise SystemExit('No matching frames. Render one of chase 31, 210, 647 or mobile 287 first.')
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--blender',default=os.getenv('BLENDER','blender'))
 p.add_argument('--tools',action='store_true',help='Check runtime packages, media tools and the active OpenGL device')
 p.add_argument('--motion',action='store_true',help='Verify the analytical track, crossover and final stop')
 p.add_argument('--skip-hash',action='store_true',help='Permit local changes')
 p.add_argument('--compare',type=Path,metavar='ROOT',help='Compare any matching 16-bit frames in a render root with the camera sheet')
 a=p.parse_args()
 if not a.skip_hash:identity()
 if a.tools:tools(a.blender)
 if a.motion:motion()
 if a.compare is not None:reference(a.compare)
if __name__=='__main__':main()
