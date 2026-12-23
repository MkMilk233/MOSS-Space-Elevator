"""Process two locally supplied recordings. Sources and cue sheet in docs/Sound.md."""
from pathlib import Path
import sys,numpy as np,math
from layback16 import load,write,gain,rms,edge
SR=48000
def norm(x,db):return x*gain(db-rms(x))
def air(base,out):
 # Actor's radio call recorded for sound design. Remove marine callsign. The recorder's own AGC remains.
 voice=load(base/'520327.mp3','highpass=f=297,highpass=f=335,equalizer=f=2020:t=o:w=1.2:g=-2.6,lowpass=f=2600,lowpass=f=2760,aresample=48000').mean(1)
 static=load(base/'524204.mp3','highpass=f=370,lowpass=f=2910,equalizer=f=2170:t=o:w=1:g=-2.4,aresample=48000').mean(1)
 signal=np.zeros_like(out)
 def tx(cue,sound,begin,end,db,pan,off,on=.021,tail=.031,speed=1.,dim=False):
  index=np.arange(begin*SR,end*SR,speed)
  buf=norm(np.interp(index,np.arange(len(sound)),sound),db)
  t=np.arange(len(buf))/SR
  if dim:
   buf*=1.-.64*np.exp(-((t-.777)/.02)**2)-.47*np.exp(-((t-.164)/.007)**2)
   buf*=1.-.122*np.sin(t*9.8+1.)**6
  mono=edge(buf[:,None],on,tail)[:,0]
  pos=int(round(cue*SR))
  for ch,p in enumerate((1.-pan,1.+pan)):
   offset=int(pos+(1-p)*off+off)
   signal[offset:offset+len(mono),ch]+=mono*math.sqrt(p)
 # Only one live distress call. A broken carrier spans the two passages.
 tx(6.694,static,.397,2.27,-43.4,-.13,9,.012,.058,.956)
 tx(6.704,static,.0,.083,-36.4,-.18,7,.006,.051)
 tx(6.928,voice,2.272,3.634,-31.3,-.126,13,.031,.061,.974,True)
 tx(8.372,static,4.59,4.82,-39.4,-.13,7,.033,.13)
 tx(9.516,static,2.79,4.72,-44.2,.06,8,.064,.123,1.023)
 tx(9.789,voice,4.796,5.816,-32.7,.03,10,.033,.054,.974,True)
 tx(10.802,static,5.39,5.76,-39.,-.08,7,.073,.144,1.09)
 tx(16.153,static,5.10,5.53,-47.7,-.11,13,.08,.219,1.078)
 # Short cabin reflections only, tail ends before the following scene.
 for sec,amount in [(0.0071,.069),(.023,.115),(.037,.109),(.063,.071),(.095,.049)]:
  n=round(sec*SR);signal[n:]+=signal[:-n,::-1]*amount
 return signal
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('python radio17.py AUDIO_FOLDER OUTPUT.wav')
 out=Path(sys.argv[2])
 if out.exists():raise FileExistsError(out)
 out.parent.mkdir(exist_ok=True,parents=True)
 write(air(Path(sys.argv[1]),np.zeros((648*2000,2),'f')),out)
