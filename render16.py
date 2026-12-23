"""Rebuild any range from a released XVI scene on a fresh local drive.
Examples
  python render16.py chase 209-212 --blender "blender"
  python render16.py mobile 286-295 --blender "blender"
  python render16.py chase all --phase post --preview
Render inputs and authored camera measurements are local. See README for building the three simulation grids first.
"""
from pathlib import Path
import sys,os,argparse,json,hashlib,subprocess as sp,gzip
D=Path(__file__).resolve().parent
def name(i):return 'film_B%03d'%(i+1) if i<96 else 'pre_A%03d'%(i-95)if i<168 else'film_A%03d'%(i-167)
def target(i):return name(i).replace('film_','').replace('pre_A','P')
def feed(i):return 26<=i<80 or 249<=i<313
def frames(s):
 f=set()
 if s=='all':return list(range(648))
 for q in s.split(','):
  r=q.split('-');assert len(r)<3
  a,b=int(r[0]),int(r[-1])
  assert 0<=a<=b<648
  f.update(range(a,b+1))
 return sorted(f)
def select(seq,cut):
 movie=set(seq);aux=set();receiver=[]
 for i in seq:
  if cut and feed(i):
   aux.update([i-1,i])
   receiver.append(i)
 exposed=set(movie)
 for i in seq:
  if i not in (0,96):exposed.add(i-1)
  if i not in (95,647):exposed.add(i+1)
 handles=set(aux)
 for i in aux:handles.update((i-1,i+1))
 base=[name(i)for i in sorted(exposed)]
 side=['aux_'+target(i)for i in sorted(handles)]
 takes=base+side+(['solid_A097'] if any(i>=251 for i in handles)else[])
 images=[name(i)for i in seq]+['aux_'+target(i)for i in sorted(aux)]
 return takes,images,receiver
def arguments():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('camera',choices=['main','chase','haven','mobile'])
 ap.add_argument('frames',help='Zero based, e.g. 28-49,209-210 or all')
 ap.add_argument('--blender',default=os.getenv('BLENDER','blender'))
 ap.add_argument('--scene',type=Path)
 ap.add_argument('--root',type=Path,default=D/'work')
 ap.add_argument('--assets',type=Path,default=D)
 ap.add_argument('--phase',choices=['all','inspect','negative','post','plan','receiver'],default='all')
 ap.add_argument('--engine',choices=['optix','hip','cpu'],default='optix')
 ap.add_argument('--hip-name',default='Radeon')
 ap.add_argument('--depth',action='store_true',help='Repeat the aperture ray as an independent reference for orbit frames. Automatic on HIP.')
 ap.add_argument('--preview',action='store_true',help='Create a contiguous time range in H.264. Uses fx.wav if present.')
 ap.add_argument('--continuous',action='store_true')
 ap.add_argument('--breakdown',action='store_true',help='Matched independent clay, passes, no-title and titled VFX sequence for chase or mobile.')
 ap.add_argument('--layers',action='store_true',help='Also record the breakdown passes required for this range.')
 return ap.parse_args()
def run():
 a=arguments()
 items=frames(a.frames);cut=not a.continuous
 cp=a.camera
 if a.breakdown:
  if cp not in ('chase','mobile') or not cut:raise ValueError('Breakdown uses the chase or mobile camera with the insert cut.')
  a.layers=True
 cache=(a.root/cp).resolve();assets=a.assets.resolve()
 cache.mkdir(exist_ok=True,parents=True)
 tall=cp=='mobile'
 w,h=(1440,2560) if tall else(3840,1728)
 for sub in ('plates','flight','frames','rx','scratch'):(cache/sub).mkdir(exist_ok=True)
 scene=(a.scene or D/'scenes'/(cp+'16.blend')).resolve()
 if not scene.exists():raise FileNotFoundError(scene)
 exposed,output,receive=select(items,cut)
 plan=cache/'shots16.json'
 plan.write_text(json.dumps(exposed),encoding='utf8')
 signature=hashlib.sha256(scene.read_bytes()).hexdigest()
 control=cache/'identity.json'
 if control.exists():
  old=json.loads(control.read_text())
  if old['digest']!=signature:raise RuntimeError('Scene changed. Select a fresh --root to retain the previous take.')
 else:control.write_text(json.dumps(dict(digest=signature,camera=cp)))
 fleet=[int(s[-3:])for s in output if s.startswith('film_A') and int(s[-3:])>=327]
 print('PLAN',cp,len(exposed),'camera plates',len(fleet),'fleet exposures',len(output),'composites',len(receive),'inserts',flush=True)
 if a.phase=='plan':return
 # Ignore production machine environment variables when using a copied package.
 for var in list(os.environ):
  if var.startswith(('SEV_','XVI_'))or var in ('STEPS','FEED_ID'):del os.environ[var]
 os.environ.update(SEV13_CACHE=str(cache),XVI_STUDIO=str(cache),SEV_SOURCE=str(assets),
  XVI_FUEL=str(assets),XVI_MODE=cp,XVI_NATIVE='1',XVI_VERTICAL_VFX=str(int(tall)),XVI_OUTPUT=str(cache),XVI_HEIGHT=str(h),
  XVI_LAYERS='1'if a.layers else'0',GAS_FOLDER=str(assets/'sim3'),
  OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',SEV_REST='.171',
  TEMP=str(cache/'scratch'),TMP=str(cache/'scratch'))
 os.environ.pop('SEV13_EXPORT',None)
 if a.engine=='hip':os.environ.update(SEV_HIP_NAME=a.hip_name,SEV_HIP_RT='0')
 if a.engine=='cpu':os.environ['SEV_FORCE_CPU']='1'
 if a.phase in ('all','negative','inspect'):
  if a.phase=='inspect':os.environ['XVI_INSPECT']='1'
  def camera(script,*args):
   sp.run([a.blender,'-b','--factory-startup','--disable-autoexec','-t','3',str(scene),'--python-exit-code','1','-P',str(D/script),'--',*map(str,args)],check=True,cwd=D)
  camera('native16.py',cp,plan)
  if a.phase=='inspect':return
  d4=[n for n in exposed if n.startswith('aux_A')]
  if d4:
   from gatez16 import prepare
   zplan,required=prepare(cache,d4)
   if required:camera('gatez16.py',zplan)
  if fleet:
   os.environ['STEPS']=','.join(map(str,fleet))
   camera('traffic14.py',w,276 if tall else 228,327,480)
   os.environ.pop('STEPS',None)
  from zfix15 import missing
  names=[n for n in exposed if n.startswith(('pre_A','film_A'))]
  requested=a.depth or a.engine=='hip'
  orbital=([int(n[-3:])-(72 if n.startswith('pre') else 0)for n in names] if requested else missing(cache,names))
  if orbital:
   if not requested:os.environ['XVI_PATCH_Z']='1'
   os.environ['STEPS']=','.join(map(str,orbital))
   camera('optical16.py',-71,480)
   keys=[('pre_A%03d'%(n+72)if n<=0 else 'film_A%03d'%n)for n in orbital]
   frozen=missing(cache,keys,reference=True)
   if frozen:
    os.environ.update(STEPS=','.join(map(str,frozen)),XVI_CENTER_Z='1')
    camera('optical16.py',-71,480)
    os.environ.pop('XVI_CENTER_Z',None)
   os.environ.pop('STEPS',None)
   os.environ.pop('XVI_PATCH_Z',None)
  band=[str(i) for i in items if 96<=i<187]
  if band and cp in ('chase','mobile'):camera('bands17.py',cp,','.join(band))
  if a.breakdown:
   os.environ['STEPS']=','.join(map(str,items))
   os.environ['SEV13_CACHE']=str(cache/'clay')
   camera('clay16.py','record')
   os.environ['SEV13_CACHE']=str(cache)
   os.environ.pop('STEPS',None)
 if a.phase in ('all','post'):
  import cv2,OpenEXR
  if hasattr(OpenEXR,'set_global_thread_count'):OpenEXR.set_global_thread_count(2)
  import finish
  cv2.setNumThreads(2)
  for label in output:
   finish.process(label)
 if receive and a.phase in ('all','post','receiver'):
  import monitor as m
  if tall:
   import handfeed16 as hv
   hv.install(cache)
  for i in receive:
   n=target(i)
   if tall:hv.frame(n[0],int(n[1:]))
   else:m.one(n[0],int(n[1:]))
 if a.breakdown and a.phase in ('post','all'):
  import break16
  import itertools
  for k,x in itertools.groupby(enumerate(items),lambda z:z[1]-z[0]):
   group=[j for i,j in x]
   break16.clay(group[0],group[-1]+1,force=True)
   break16.compose(group[0],group[-1]+1,force=True)
 if a.preview:
  if a.phase=='negative':raise ValueError('Use --preview when running post or all.')
  if max(items)-min(items)+1!=len(items):raise ValueError('Choose a single contiguous frame range for the movie.')
  import encode as en
  file=cache/'range.ffconcat'
  def source(i):
   if a.breakdown:return 'breakdown/notes/%04d.tif'%i
   return ('rx/'if i in receive else'frames/')+target(i)+'.tif'
  en.joinlist(file,((source(i),1)for i in items))
  audio=assets/'mix27'/'fx.wav'
  if audio.is_file():
   au=['-ss',str(min(items)/24),'-t',str(len(items)/24),'-i',audio,'-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','320k']
  else:au=['-map','0:v:0','-an']
  kind='vfx' if a.breakdown else 'take' if cut else 'continuous'
  dest=cache/('%s-%04d-%04d.mp4'%(kind,items[0],items[-1]))
  scale='1080:1920'if tall else'1920:864'
  en.run('-f','concat','-safe','1','-i',file,*au,'-filter_threads','2','-vf','settb=1/24,setpts=N,scale='+scale+':in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-threads','3','-crf','12','-r','24',*en.decor,*en.fast,'-movie_timescale','48000',dest)
  en.clock(dest,len(items))
 print('SEV XVI',a.phase,cp,'READY',cache,flush=True)
if __name__=='__main__':run()
