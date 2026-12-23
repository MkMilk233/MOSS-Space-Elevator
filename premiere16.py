"""Finish the 62.75 second landscape edit or the 27 second upright main reel.
Monitor shots replace only the picture on two exact frame intervals.
Use --continuous to play the uninterrupted camera underneath those shots.
"""
import argparse,os,subprocess as sp,json,time
from pathlib import Path
import cv2,numpy as np
from pacing16 import D,ROOT,OUT,REEL,VFX,CREDITS,END,TICK,SR,FPS,SHAPES
from render16 import target,feed
from print17 import ring,fade
from flips16 import Projector,fetch
from encode import decor,fast,clock,prtag
def arguments():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('camera',choices=('chase','mobile'))
 p.add_argument('--root',type=Path,default=D/'work',help='Same folder as render16.py --root')
 p.add_argument('--art',type=Path,help='Directory with explode.png for the intertitle')
 p.add_argument('--sound',type=Path,help='An authorized stereo printmaster, 48 kHz, 27 s for main reels or 62.75 s for the long edit. Omit for silent.')

 p.add_argument('--continuous',action='store_true')
 p.add_argument('--main-only',action='store_true')
 p.add_argument('--frames',default=None,help='Zero based. Both ends included, e.g. 1339-1505.')
 p.add_argument('--samples',default=16,type=int,help='Shutter samples for the mechanical tiles')
 p.add_argument('--codec',choices=['hevc','h264','prores'],default='h264')
 p.add_argument('--out',type=Path,help='Output .mp4 (.mov for ProRes)')
 p.add_argument('--check',action='store_true',help='Check all inputs required by the selected range, then stop')
 a=p.parse_args()
 a.short=a.camera=='mobile' or a.main_only
 a.end=REEL if a.short else END
 a.frames=a.frames or f'0-{a.end-1}'
 q=a.frames.split('-')
 if not (len(q)<=2 and all(t.isdecimal()for t in q)):p.error('Bad frame range')
 a.lo,a.hi=int(q[0]),int(q[-1])
 if not 0<=a.lo<=a.hi<a.end:p.error(f'Use 0-{a.end-1}')
 if not 1<=a.samples<=96:p.error('Use 1-96 samples')
 a.size='wide'if a.camera=='chase'else'tall'
 a.roll=(a.root/a.camera).resolve()
 if not a.art:
  a.art=D/'atlas/print'
  if not (a.art/'explode.png').is_file():a.art=D/'design'
 ext='.mov'if a.codec=='prores'else'.mp4'
 if not a.out:a.out=OUT/(a.camera+('-continuous'if a.continuous else'')+'-'+a.frames+'-'+a.codec+ext)
 if a.out.suffix.lower()!=ext:p.error('Output name must end in '+ext)
 return a
def plate(a,j):
 if j<REEL:return a.roll/('rx' if feed(j) and not a.continuous else 'frames')/(target(j)+'.tif')
 if j<VFX:return a.art/'explode.png'
 if j<CREDITS:return a.roll/'breakdown/notes'/f'{j-VFX:04d}.tif'
 return a.roll/'frames'/('A480.tif')
def preflight(a):
 files={plate(a,j)for j in range(a.lo,a.hi+1)}
 missing=[p for p in sorted(files) if not p.is_file()]
 if missing:raise FileNotFoundError(f'Missing {len(missing)} input(s). First is {missing[0]}. See README.')
 if a.sound:
  v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=channels,sample_rate,duration_ts,time_base','-of','json',a.sound]))['streams'][0]
  if (int(v['sample_rate']),v['channels'],v['duration_ts'],v['time_base'])!=(SR,2,TICK*a.end,'1/48000'):raise ValueError(f'Use {TICK*a.end} stereo samples per channel at 48 kHz')
 print(a.camera,a.frames,len(files),'images',a.sound or 'silent',flush=True)
def graphics(a):
 import bill16
 dest=ROOT/'press'/a.size
 dest.mkdir(parents=True,exist_ok=True)
 os.environ['XVI_ART']=str(a.art)
 if a.lo<VFX and a.hi>=REEL:
  bill16.finegrain(bill16.chapter(a.size),1.09).save(dest/'chapter.png',compress_level=1)
 if a.hi>=CREDITS:
  bill16.greeting(a.size).save(dest/'wish.png',compress_level=1)
 return dest
def pictures(a):
 desk=None if a.short else graphics(a)
 proj=None;slate=None
 try:
  for i in range(a.lo,a.hi+1):
   if REEL<=i<VFX:
    if slate is None:slate=fetch(desk/'chapter.png').astype('u2')*np.uint16(257)
    q=slate
   elif i>=CREDITS:
    if proj is None:proj=Projector(a.size,plate(a,i),samples=a.samples)
    q=proj.expose(i-CREDITS)
   else:q=fetch(plate(a,i))
   if q.dtype!=np.uint16 or q.shape[:2]!=SHAPES[a.size][::-1]:
    raise ValueError(f'Expected native 16-bit BGR at {i}, got {q.shape}, {q.dtype}')
   if 96<=i<187:q=ring(q,a.roll,i,a.size=='tall')
   if not a.short:q=fade(q,i)
   yield np.ascontiguousarray(q)
 finally:
  if proj is not None:proj.close()
def run():
 a=arguments()
 preflight(a)
 if a.check:return
 W,H=SHAPES[a.size];w,h=W,H
 if a.codec=='h264':w,h=(1920,864)if W>H else(1080,1920)
 a.out.parent.mkdir(exist_ok=True,parents=True)
 tmp=a.out.with_suffix('.writing'+a.out.suffix)
 duration=a.hi-a.lo+1
 opts={
 'h264':['-c:v','libx264','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-crf','13','-pix_fmt','yuv420p','-preset','slow','-threads','3','-g','24'],
 'prores':['-c:v','prores_ks',*prtag,'-profile:v','3','-pix_fmt','yuv422p10le','-threads','3','-timecode','00:00:00:00'],
 'hevc':['-c:v','libx265','-pix_fmt','yuv420p10le','-tag:v','hvc1','-crf','13','-x265-params','pools=3:frame-threads=2:log-level=error:aq-mode=3:colorprim=bt709:transfer=bt709:colormatrix=bt709:keyint=48:open-gop=0']
 }[a.codec]
 af=['-map','0:v:0','-an']
 if a.sound:
  af=['-i',a.sound,'-map','0:v:0','-map','1:a:0','-af',f'atrim=start_sample={a.lo*TICK}:end_sample={(a.hi+1)*TICK},asetpts=PTS-STARTPTS']
  af+=['-c:a','pcm_s24le']if a.codec=='prores'else['-c:a','aac','-b:a','320k']
 filt=f'scale={w}:{h}:in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
 note='Earth Night, Clouds and Specular maps by Solar System Scope https://www.solarsystemscope.com/textures/ under CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ | Night-light density, colour, opacity, reflectance and projection adjusted for this film.'
 argv=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','bgr48le','-s',f'{W}x{H}','-framerate',str(FPS),'-i','-',*af,'-filter_threads','2','-vf',filt,*opts,*decor,*fast,'-metadata','comment='+note,'-movie_timescale',str(SR),tmp]
 tick=time.monotonic()
 proc=sp.Popen(argv,stdin=sp.PIPE)
 try:
  for i,img in enumerate(pictures(a),a.lo):
   proc.stdin.write(memoryview(img))
   if i%24==0:print('picture',i,'elapsed',round(time.monotonic()-tick,2),flush=True)
 finally:
  proc.stdin.close();code=proc.wait()
 if code:raise RuntimeError('FFmpeg exited with code '+str(code))
 clock(tmp,duration)
 # Validate the decoded bitstream tags as well as the container clock.
 info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=color_range,color_space,color_primaries,color_transfer','-of','json',tmp]))['streams'][0]
 if info.get('color_range')!='tv' or any(info.get(k)!='bt709'for k in ('color_space','color_primaries','color_transfer')):
  raise RuntimeError('Incomplete BT.709 tags '+str(info))
 if a.sound:
  info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=duration_ts,start_pts','-of','json',tmp]))['streams'][0]
  assert int(info['duration_ts'])==duration*TICK and info['start_pts']==0,info
 tmp.replace(a.out)
 print('READY',a.out,flush=True)
if __name__=='__main__':run()
