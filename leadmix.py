"""Add the three-second approach to the mechanical sound bed."""
from pathlib import Path
import json,os,sys,numpy as np
from sound import sound_edit as e
from sound.sound_edit import SR,ramp,gate,transfer,db,gain,measure,read24,wav24,level
D=Path(__file__).resolve().parent; C=Path(os.environ.get('SEV13_CACHE',D))
A=C/'mix24';A.mkdir(exist_ok=True)
def new():
 ed=e.Edit()
 c=ed.cue
 # Times follow the frame of the pass, not the lens position. 96 frames on pad,
 # R6 at 108–111, the other panel at 116–118, main truss at 146–148.
 c(3,'rail',4.039,36.624,3.666,.747,-29.7,.075,'inside',.57,.71,.876,
     [(0,.4),(1.05,.77),(2.16,.86),(2.92,1.),(3.33,.67)],'远端索道底噪')
 c(3,'wheels',4.18,44.871,3.442,.648,-27.4,(-.057,.123),'far',.65,.74,.97,
     [(0,.44),(1.456,.67),(1.88,.56),(2.23,.886),(2.75,1.)],'导轮加压')
 c(9,'cable',4.342,8.61,3.524,.789,-30.,(.23,-.13),'tether',.381,.726,.82,
     [(0,.77),(1.38,.68),(1.975,1.),(2.95,.875)],'下段张索')
 c(6,'rumbles',3.917,11.758,3.653,.744,-24.7,-.04,'mass',.449,.793,1.07,
     [(0,.7),(.534,.78),(1.56,.61),(2.24,1.09),(2.93,.93)],'重梁压底')
 c(1,'shuttle',4.071,18.06,.627,.781,-28.,(-.37,-.62),'inside',.186,.27,.73,label='R6 姿控短脉冲')
 c(4,'osaka',4.141,5.103,.689,1.012,-23.6,(-.19,-.89),'far',.393,.215,1.17,label='左侧抢修艇擦过')
 c(4,'train',4.348,5.068,.518,.794,-22.6,(-.39,-.72),'mass',.251,.191,.72,label='左侧近场')
 c(4,'rust',4.582,.236,.358,.87,-34.,(-.21,-.81),'inside',.041,.26,label='艇尾回声')
 c(4,'haul',4.526,4.936,.791,.869,-29.1,(.26,.81),'inside',.268,.384,1.12,label='散热板旋转')
 c(4,'osaka',4.597,5.364,.568,.917,-28.7,(.43,.85),'far',.269,.27,1.05,label='右侧掠过')
 c(6,'bridge',4.791,24.557,2.573,.643,-26.4,.03,'inside',.651,.883,.88,label='外环顺转')
 c(6,'haul',5.264,5.775,1.84,.659,-27.5,(-.61,-.03),'inside',.287,.946,1.12,label='中继节扭矩')
 c(3,'wheels',5.354,17.431,1.701,.744,-24.5,(.28,.18),'inside',.395,.694,.786,label='导靴穿环')
 c(6,'train',5.541,5.089,.853,.711,-21.3,(.18,.02),'mass',.492,.291,label='穿环加速')
 c(6,'bolt',6.031,11.604,1.612,.68,-20.8,-.068,'mass',.059,.82,1.03,label='主梁受力')
 c(3,'floor',6.037,23.484,.92,.72,-25.2,.208,'inside',.028,.674,.82,label='主环连接锁')
 c(3,'dome',6.16,6.621,.936,.633,-30.4,-.147,'inside',.099,.611,.84,label='梁端震动')
 c(9,'wheels',6.279,12.229,1.724,.696,-27.1,.08,'far',.342,.693,1.02,label='收回轨侧')
 # Measured performances excite overlapping structural modes and staggered support paths.
 def echo(kind,bus,track,a,b,vol,end,tail):
  mono=ed.tracks[track-1,round(a*SR):round(b*SR)].mean(axis=1,keepdims=True)
  tt=np.arange(len(mono))/SR
  amp=gate(tt,0.,tt[-1],.012,.044)
  e.ret(ed,bus,a,mono*amp[:,None],transfer(kind),vol,end,tail)
 echo('rail',8,3,4.3,6.929,-28.1,7.72,.69)
 echo('line',9,6,5.338,6.257,-31.,7.913,.88)
 echo('hub',8,6,5.81,6.625,-24.7,8.016,.997)
 echo('tower',7,4,4.136,5.181,-30.9,6.903,.88)
 for track in ed.tracks:
  if track.any():e.printmaster(track)
 tt=e.TIME;ed.tracks*=gate(tt,3.904,8.12,.025,.278)[None,:,None]
 assigned=np.zeros((9,24*SR,2),'f8');assigned[:,:e.N]=ed.tracks
 (A/'新增音效剪辑.json').write_text(json.dumps(ed.log,indent=2,ensure_ascii=False),encoding='utf8')
 print('new',len(ed.log),flush=True)
 return assigned
def h(x):
 return np.round(db(np.sqrt(np.mean(x.reshape(-1,12000,2)**2,axis=(1,2)))),1)
def printmix():
 base=np.stack([read24(C/'sound'/'stems'/(k+'.wav')) for k in e.TRACKS]).astype('i4')
 baseline=read24(C/'sound'/'mix.wav')
 assert np.array_equal(base.sum(axis=0),baseline)
 src=base.astype('f8')/8388608.
 # Use the original launch tail and the later approach. The two sound cuts are staggered by track.
 track=new()
 t=e.TIME
 for j,v in enumerate(src):
  a,b=(4.02,4.45) if j in (2,3,4,8) else (4.14,5.156)
  l,r=(4.031,4.499) if j in (2,3,4,8) else (4.133,4.712)
  track[j,:e.N]+=v*(1.-ramp(t,a,b))[:,None]
  track[j,SR*3:]+=v*ramp(t,l,r)[:,None]
 # Leave both sides of the splice unaltered, link all track gains on the new bridge.
 secs=np.arange(SR*24)/SR
 trim=-.2*gate(secs,4.,7.84,.39,.56)
 x=track.sum(axis=0)*gain(trim[:,None])
 hold=e.TIME
 e.TIME=secs
 att,delta=e.ride(x,0.,-3.67)
 e.TIME=hold
 g=gain(trim)*(1.-(1.-att)*gate(secs,3.93,8.08,.2,.273))
 track*=g[None,:,None]
 pcm=np.rint(track*8388608.).astype('i4')
 summed=pcm.sum(axis=0,dtype='i8')
 assert np.array_equal(summed[:SR*3],baseline[:SR*3])
 assert np.array_equal(summed[SR*9:],baseline[SR*6:])
 for j,k in enumerate(e.TRACKS):wav24(A/(k+'.wav'),pcm[j])
 wav24(A/'fx.wav',summed)
 fx=summed/8388608.
 print('24s FX',measure(fx),'bridge',measure(fx[4*SR:7*SR]),'quarter sec',h(fx[3*SR:9*SR]))
 print('global peak gain reduction',round(np.max(delta),2))
 assert measure(fx)[2]<-2.1
 print('MIX24 PASS',flush=True)
if __name__=='__main__':printmix()
