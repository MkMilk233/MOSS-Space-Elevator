"""The final ten stems. Chassis, brake calipers and low-frequency structural returns."""
from pathlib import Path
from sound import sound_edit as e
import rattle15
from brake import heat,speed,END
import numpy as np, os,sys,wave,json,math
D=Path(__file__).parent.resolve()
C=Path(os.getenv('SEV13_CACHE',D))
P=Path(os.getenv('SEV_BASE_MIX',D/'base24'))
A=C/'mix27';A.mkdir(exist_ok=True)
F=48000;N=F*27;time=np.arange(N)/F
names=tuple(e.TRACKS)+('10_brake_lock',)
offset=10
def T(n):return (n+167)/24.
def wav(p):
 with wave.open(str(p),'rb')as f:
  assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(F,2,3)
  b=np.frombuffer(f.readframes(f.getnframes()),'u1').astype('i4').reshape(-1,3)
 return (((b[:,2]<<24)+(b[:,1]<<16)+(b[:,0]<<8))>>8).reshape(-1,2)
def read(p):return wav(p).astype('f8')/8388608.
def peak(a):return round(float(e.db(np.max(abs(a))+1.e-10)),2)
def gain(d):return e.gain(d)
def rms(a):return np.sqrt(np.mean(a**2))
def plan():
 e.TRACKS=names
 edit=e.Edit()
 def cue(bus,src,at,take,dur,rate,lev,pan,eq,att,end,width,title,shape=None):
  edit.cue(bus,src,at-offset,take,dur,rate,lev,pan,eq,att,end,width,shape,title)
 def response(bus,member,tap,at,stop,level,release,decay,lag=0.):
  a,b=[round((f-offset)*F) for f in (at,stop)]
  x=edit.tracks[tap-1,a:b].mean(axis=1,keepdims=True)*e.gate(e.TIME[a:b],at-offset,stop-offset,.011,.036)[:,None]
  e.ret(edit,bus,at-offset+lag,x,e.transfer(member),level,end=release-offset,fade=decay)
 def put(bus,pos,y,level,pan):
  wet=y*gain(level)/max(e.max_rms(y),1.e-9)
  wet*=np.column_stack([np.sqrt(1.-pan),np.sqrt(1.+pan)])
  i=round((pos-offset)*F)
  edit.tracks[bus-1,i:i+len(wet)]+=wet
 def coast(name,take,at,stop,r1,r2,level,curve,wobble,tilt,label):
  # Continuously varying sample rate, Blackman-windowed sinc reconstruction.
  # Follow the velocity of the cable relative to the guide. No loop point.
  n=round((stop-at)*F)
  t=np.arange(n)/F;frame=(t+at)*24.-167
  ns=np.arange(187.,278.,.125)
  v=np.interp(frame,ns,[speed(f) for f in ns])
  drag=np.interp(frame,ns,[.61*heat(f,0)+.39*heat(f,1) for f in ns])
  av=np.clip(v/132.,0.,1.)
  scale=r2+(r1-r2)*np.sqrt(av)
  address=take*F+np.cumsum(scale)
  raw=e.load(name)
  assert address.min()>17 and address.max()<len(raw)-18,(name,address.max()/F,len(raw)/F)
  taps=np.arange(-15,17)[None,:]
  y=np.zeros((n,2),'d')
  for k in range(0,n,6144):
   p=address[k:k+6144,None];whole=np.floor(p).astype(int);taps_at=whole+taps
   phase=taps_at-p
   weights=np.sinc(phase*.924)*(.42+.5*np.cos(np.pi*phase/16)+.08*np.cos(np.pi*phase/8))
   y[k:k+len(p)]=np.einsum('ij,ijk->ik',weights/weights.sum(axis=1,keepdims=True),raw[taps_at])
  amp=e.gate(t,0,t[-1],.118,.216)*(.87+.13*av)*((1.-wobble)+wobble*drag)
  amp*=np.interp(frame,[187,204,217,227,240,253,266,272,277],[.03,.45,.73,1.,1.21,1.46,.89,.55,.0])
  y*=amp[:,None]
  y=e.equalize(y,curve)
  # Narrow stereo, modest offset towards the car on screen right.
  y=.72*y.mean(axis=1,keepdims=True)+.28*y
  y*=e.gate(t,0,t[-1],.014,.056)[:,None]
  put(10,at,y,level,tilt)
  edit.log.append([names[9],label,name,at-offset,round((at-offset)*F),take,stop-at,[r1,r2],level,0.,tilt,.28,curve,.118,.216,'speed + shoe pressure'])
 friction=[(24,-72),(58,-21),(94,-7),(171,0),(290,1.3),(460,-1),(610,-5),(952,-8),(1310,-13),(1930,-23),(3200,-36),(5200,-59),(9000,-96)]
 shoe=[(15,-90),(32,-19),(58,-4),(123,0),(182,1.8),(294,1.2),(475,-1),(610,-4),(863,-10),(1350,-21),(2100,-36),(3200,-60),(8100,-99)]
 coast('wheels',8.252,T(193),T(275),.88,.258,-28.6,shoe,.61,.079,'负载导轮 · 接触式传振')
 coast('rust',.087,T(200),T(274),.568,.189,-33.6,friction,.82,.196,'夹瓦与导索 · 变速')
 coast('drag',6.03,T(219),T(274),.635,.226,-33.,shoe,.66,.095,'导轨擦痕')
 # Two real lifts. Use the movement and snub before any bell or door cycle.
 snub=[(21,-73),(44,-25),(90,-4),(161,1),(298,3),(431,1),(593,-3),(860,-6),(1200,-11),(1740,-18),(2540,-30),(4096,-55),(11025,-91)]
 cue(10,'lift',15.352,80.241,3.709,.726,-31.6,(.03,.14),snub,.29,.357,.59,'老电梯 · 运转到停靠',
       [(0,.29),(.74,.73),(1.41,.58),(2.55,1.06),(3.072,1.18),(3.29,.79),(3.56,.28)])
 cue(10,'old',16.781,3.842,1.616,.794,-35.4,.114,friction,.14,.369,.26,'制动器收紧 · 弹性回位',
       [(0.,.09),(.46,.72),(1.1,.98),(1.42,.53),(1.616,.21)])
 whine=[(18,-102),(129,-68),(318,-27),(489,-9),(588,0),(801,-.7),(1037,-6),(1392,-16),(2060,-32),(3740,-66),(6210,-91)]
 coast('braketrain',215.256,T(230),T(274),.265,.117,-40.1,whine,.24,.104,'列车停车 · 短暂摩擦谐波')
 cue(10,'impact',T(198)-.04,.003,.381,.767,-35.4,.15,'rib',.014,.227,.45,'建立夹紧力')
 cue(10,'floor',T(242)-.126,26.629,.634,.711,-33.6,-.056,'rib',.031,.449,.33,'液压座卸载')
 cue(10,'floor',T(274)-.194,23.405,.723,.689,-29.1,.104,'rib',.009,.521,.44,'抱闸止动')
 cue(10,'dome',T(274)-.065,6.648,.854,.617,-32.7,.04,'weight',.012,.64,.43,'接触面回弹')
 cue(10,'impact',T(274)+.029,.027,.442,.783,-35.1,.234,shoe,.006,.288,.28,'棘爪复位')
 response(10,'rail',10,15.213,18.695,-33.4,19.377,.577,.034)
 response(10,'hub',10,18.229,18.668,-34.,19.748,.93,.049)
 # The camera traverses the brace (19.57s), ascending traffic (21.35s);
 # gantry and shadow pass between the lens and the spire at 22.45–23.08s.
 cue(3,'train',19.105,4.95,.92,.782,-28.9,(-.64,.45),'weight',.21,.433,.52,'主环横越')
 cue(6,'floor',19.373,10.897,1.11,.513,-38.3,.17,'rib',.09,.511,.6,'止挡梁回传')
 cue(9,'wheels',19.513,15.372,3.95,.64,-25.2,(-.156,.19),'weight',.588,1.702,.65,'结构传振沿主索上行')
 cue(3,'osaka',21.017,5.286,.819,.726,-32.1,(-.55,.21),'rib',.251,.374,.66,'接近检修艇')
 cue(5,'thunder',20.413,4.681,4.568,.719,-24.2,-.093,'foot',1.418,2.,.81,'站内低频')
 cue(6,'rail',21.312,28.731,3.053,.716,-22.8,(-.26,.381),'weight',.667,1.474,.81,'沿周向传来的承力架扭曲')
 cue(6,'train',21.93,4.852,1.329,.682,-26.7,(-.45,.52),'rib',.36,.657,.721,'侧桥扫过')
 cue(5,'rumbles',22.165,6.838,3.972,.704,-22.4,(-.19,.086),'mass',.456,2.298,.43,'越顶 · 配重段')
 cue(5,'bolt',22.289,11.75,2.68,.598,-24.8,-.051,'weight',.27,1.96,.61,'压强损失传入')
 cue(8,'haul',22.506,5.707,2.456,.604,-32.9,.174,'mass',.477,1.548,.49,'支座拖曳')
 cue(9,'bridge',22.203,6.712,3.7,.641,-30.4,.093,'weight',.579,1.698,.496,'索道弯曲')
 cue(9,'cable',22.614,25.479,4.226,.692,-31.8,(.21,.043),'rib',.731,1.86,.61,'配重塔信号缆')
 cue(5,'rumbles',23.324,16.613,3.659,.748,-28.7,-.034,'foot',.394,2.499,.491,'地平线后余震')
 cue(6,'rail',23.721,18.342,1.46,.662,-30.1,(.66,.14),'rib',.447,.75,.72,'游离翼片')
 response(8,'tower',5,20.09,24.834,-26.,26.937,1.657,.09)
 response(8,'line',6,21.314,24.43,-26.8,26.967,1.96,.112)
 response(8,'hub',6,21.93,23.664,-24.9,26.866,1.217,.025)
 response(9,'rail',3,19.414,21.813,-30.8,23.77,1.185,.057)
 response(9,'line',5,22.42,25.432,-28.3,26.933,1.721,.128)
 log=[]
 for r in edit.log:
  rec=list(r);rec[3]+=offset;rec[4]+=offset*F;log.append(rec)
 (A/'sound14.json').write_text(json.dumps(rattle15.notes()+log,ensure_ascii=False,indent=1),encoding='utf8')
 y=np.zeros((len(names),N,2))
 for j,track in enumerate(edit.tracks):
  if not track.any():continue
  print('track',j+1,'pre',peak(track),flush=True)
  e.printmaster(track)
  y[j,offset*F:]=track[:N-offset*F]
 return y

def dump(path,y):
 assert peak(y)<0.
 e.wav24(A/path,np.rint(y*8388608.).astype('i4'))
def stat(x):
 def segments(y):return np.round(e.db(1e-9+np.sqrt(np.mean(y.reshape(-1,12000,2)**2,axis=(1,2)))),1).tolist()
 print('rms 14.0 to 27',segments(x[14*F:]),flush=True)
def report(x):
 for a,b in [(15.05,15.65),(16.01,18.23),(18.32,18.83),(19.14,20.10),(21.26,22.17),(22.21,23.28),(23.68,25.5),(25.5,27.)]:
  y=x[round(a*F):round(b*F)]
  ps=(abs(np.fft.rfft(y*np.hanning(len(y))[:,None],axis=0))**2).sum(axis=1)
  f=np.fft.rfftfreq(len(y),1/F)
  print('spectrum',a,b,round(e.db(rms(y)),2),np.round(np.array([ps[(f>=q)&(f<w)].sum() for q,w in [(0,20),(20,160),(160,560),(560,2500),(2500,24000)]])*100/ps.sum(),3).tolist(),flush=True)
def main():
 if '--fresh' in sys.argv or not (C/'mix'/'buses.npy').exists():
  extra=plan()
  (C/'mix').mkdir(exist_ok=True)
  np.save(C/'mix'/'buses.npy',extra)
 else:extra=np.load(C/'mix'/'buses.npy')
 # A little space under the brake. Keep the previous explosion and its onset undisturbed.
 base=np.zeros_like(extra)
 for ix,key in enumerate(names[:9]):base[ix,:F*24]=read(P/(key+'.wav'))
 clean=base.sum(axis=0)
 assert np.array_equal(clean[:24*F],read(P/'fx.wav'))
 x=base.copy()
 fade=np.interp(time,[0.,15.46,16.113,17.85,18.298,18.38,18.66,19.19,19.71,20.86,21.4,22.45,24,27],[0,0,-1.,-3.2,-7.,-8.2,-11.9,-8.4,-5.3,-5.91,-6.56,-12.0,-22.,-22.])
 x*=gain(fade)[None,:,None]
 # All extra sounds go to their own original stem, brake inclusive of its reflections.
 extra[9]*=gain(-1.13)
 extra[:9]*=gain(1.17+1.45*e.ramp(time,20.09,21.38))[None,:,None]
 x+=extra
 x*= (1.-e.ramp(time,26.322,26.955))[None,:,None]
 x[:,:14*F]=base[:,:14*F]
 rattle15.add(x)
 raw=x.sum(axis=0)
 print('raw',e.measure(raw),'peak',peak(raw),'brake',peak(x[9]),flush=True)
 pre=raw
 # Common, smooth gain ride for large peaks. No change before 14s.
 old=e.TIME;e.TIME=time
 att,red=e.ride(pre,0.,-3.55)
 e.TIME=old
 att=1.-(1.-att)*e.ramp(time,14.1,14.5)
 x*=att[None,:,None]
 fx=np.zeros_like(clean,dtype='i8')
 for i,key in enumerate(names):
  q=np.rint(x[i]*8388608.).astype('i4');fx+=q
  e.wav24(A/(key+'.wav'),q)
 assert abs(fx).max()<8388608
 e.wav24(A/'fx.wav',fx)
 comp=fx/8388608.
 y=comp
 dump('mix.wav',y);dump('long.wav',y[4*F:])
 print('stereo',e.measure(y),'FX',e.measure(comp),'brake active',e.measure(x[9,15*F:19*F]),'brake relative dB',round(e.db(rms(x[9,15*F:19*F])/rms(y[15*F:19*F])),2),'ride',np.round(e.db(att.min()),2),flush=True)
 stat(y);report(comp);stat(x[9])
 print('Verify WAV:',flush=True)
 assert np.array_equal(sum(wav(A/(key+'.wav')) for key in names),wav(A/'fx.wav'))
 assert np.array_equal(wav(A/'mix.wav')[4*F:],wav(A/'long.wav'))
 assert e.measure(comp)[2]<-2.1 and e.measure(y)[2]<-2.1
 print('SOUND 27 PASS',flush=True)
if __name__=='__main__':main()
