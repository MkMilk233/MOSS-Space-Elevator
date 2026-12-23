"""Stereo printmaster. The score never enters the effects processing path."""
import json,os,re,sys,math,subprocess as sp
import numpy as np
from pacing16 import *
fs=SR
def load(path,af='anull'):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-threads','1','-i',str(path),'-af',af,'-ar',str(fs),'-ac','2','-f','f32le','-']),dtype='<f').reshape(-1,2)
def rms(x):return 10*np.log10(np.mean(x**2)+1e-15)
def write(x,p):
 sp.run(['ffmpeg','-hide_banner','-y','-loglevel','error','-f','f32le','-ar',str(fs),'-ac','2','-i','-','-c:a','pcm_s24le',str(p)],input=x.astype('<f').tobytes(),check=True)


def field(tag):return next((Path(os.getenv('XVI_AUDIO_ASSETS',D/'sound'))).rglob(tag+'.mp3'))
def gain(db):return 10.**(db/20.)
def levels(path):
 t=sp.run(['ffmpeg','-hide_banner','-nostats','-threads','1','-i',str(path),'-af','ebur128=peak=true','-f','null','-'],check=True,capture_output=True).stderr.decode(errors='ignore').split('Summary:')[-1]
 return {name:float(re.search(k+r':\s*([-0-9.]+)',t)[1]) for k,name in zip(['I','LRA','Peak'],['LUFS','LRA','dBTP'])}
def edge(x,sec1=.006,sec2=.018):
 x=x.copy()
 for q,dur in [(x,sec1),(x[::-1],sec2)]:
  w=round(dur*fs)
  if w:q[:w]*=(.5-.5*np.cos(np.linspace(0,np.pi,w)))[:,None]
 return x
def normalize(signal,target):
 return signal*(gain(target)/max(1e-9,np.abs(signal).max()))
def boards():
 # Isolated contacts from the same field recordings as the elevator. No oscillators.
 clips={n:load(field(n),'highpass=f=55,lowpass=f=2320,lowpass=f=3100').mean(1)for n in ['floor','impact','dome','haul']}
 loc={'floor':[8.60,13.88,16.31,17.73,23.51,26.74,33.75,35.92,38.19],'impact':[.15,.78],'dome':[.05,3.04,6.67,11.32],'haul':[.92,6.12,7.14]}
 out=np.zeros((END*TICK,2),'f')
 rand=random.Random(124)
 def hit(src,i,t,stretch,db,pan=0.,dist=.11):
  dur=round(fs*dist)
  pos=(loc[src][i]-.028)*fs+np.arange(dur)/stretch
  buf=np.interp(pos,np.arange(len(clips[src])),clips[src],left=0.,right=0.)
  v=normalize(edge(buf[:,None],.008,dist*.55),db)
  a=round((t-.028*stretch)*fs)
  for c,level in enumerate((.5-.5*pan,.5+.5*pan)):
   u=a+round((1-level)*21)
   out[u:u+dur,c]+=v[:,0]*np.sqrt(level)
 for start,src,n,st,db,l in [(27.0,'floor',5,1.77,-16,.54),(27.05,'dome',2,1.68,-21,.77),(28.981,'impact',0,1.45,-21,.37),(55.986,'haul',1,1.72,-26,1.31)]:
  hit(src,n,start,st,db,0,l)
 nx,ny,events=lattice(False)
 if events:
  for x,y,ax,s,b,d in events:
   pan=((x+.5)/nx-.5)*1.34
   st=(.78+rand.random()*.92)
   src=rand.choice(['floor','floor','impact','impact','dome'])
   n=rand.randrange(len(loc[src]))
   # A lighter latch as the square seats. The slower plate brings out the darker body.
   t=(CREDITS+b+d*.91)/FPS
   hit(src,n,t,st,-37.7-8*rand.random()+.92*math.sin(.5*x),pan,rand.uniform(.085,.16))
  hit('floor',4,(CREDITS+TURN-1)/FPS,2.58,-23.5,0,.68)
  hit('impact',1,(CREDITS+TURN-.25)/FPS,1.83,-27.7,.2,.36)
 # small internal reflection for the movement of the board only
 for m,boost in [(13,.16),(42,.13),(87,.080),(147,.068),(263,.038)]:
  dt=round(m*.001*fs);out[dt:]+=out[:-dt,::-1]*boost
 return out
def assemble(score=None):
 wr=ROOT/'mix';wr.mkdir(exist_ok=True,parents=True)
 fx=load(Path(os.getenv('XVI_EFFECTS',M/'mix27/fx.wav')))
 assert fx.shape==(REEL*TICK,2)
 clicks=boards()
 source=np.zeros((END*TICK,2),'f')
 source[:REEL*TICK]=fx
 source[VFX*TICK:CREDITS*TICK]=fx*gain(-1.65)
 fxmix=source+clicks
 if os.environ.get('LIFT_RADIO'):
  radio=load(os.environ['LIFT_RADIO'])
  assert radio.shape==(REEL*TICK,2)
  fxmix[:REEL*TICK]+=radio
 write(edge(fxmix[:REEL*TICK],0,.321),wr/'main-fx.wav')
 manifest={'fps':FPS,'in_sample':round(fs*MUSIC_START),'rate':fs,'channels':2,'samples':len(fxmix),'sample_per_frame':TICK,'frames':END,'breakdown_at':VFX*TICK,'turn':CREDITS*TICK,'wish':(CREDITS+TURN)*TICK}
 for path,buf in [('board',clicks),('fx',fxmix)]:
  assert np.abs(buf).max()<.9
  p=wr/(path+'.wav');write(buf,p);manifest[path]=levels(p)
 if score:
  # Decode once. One contiguous sample selection plus a fixed gain. The first 16 ms
  # only remove the arbitrary PCM jump at the head cut. The optional tail fade is set once for the full reel.
  music=load(score);off=round(fs*MUSIC_START)
  cut=music[off:off+END*TICK]
  if len(cut)<END*TICK:raise ValueError('Source too short at requested in-point')
  score_gain=float(os.getenv('XVI_SCORE_DB','-14.42'))
  cut=edge(cut,.016,float(os.getenv('LIFT_MUSIC_FADE','.182')))
  patch=cut*gain(score_gain)
  mix=patch+fxmix
  write(edge(mix[:REEL*TICK],0,.792),wr/'main-film.wav')
  p=wr/'film.wav'
  assert abs(mix).max()<.98
  write(mix,p)
  manifest.update({'score_gain':score_gain,'mix':levels(p),'fx_head':round(float(rms(source[:REEL*TICK])),3),'music_head':round(float(rms(patch[:REEL*TICK])),3)})
  assert manifest['mix']['dBTP']<=-1.
  diff=load(p)-load(wr/'fx.wav')-patch
  manifest['null_max_dB']=round(20*math.log10(abs(diff).max()+1.e-12),2)
  assert manifest['null_max_dB']<-123
  print('End RMS',rms(cut[-int(fs*.12):]))
 print(json.dumps(manifest,indent=1))
 (wr/'measure.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
if __name__=='__main__':assemble(sys.argv[1] if len(sys.argv)>1 else None)

