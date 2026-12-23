"""太空电梯 XII | 21 seconds of effects at 24 fps.
Python 3.12, NumPy, FFmpeg.  python sound_edit.py --check
The pad is heard across the shaft. In the second half, field
recordings drive delayed, dispersive returns and structural resonances.
Two measured IRs supply airborne reflections in the opening section.
"""
from pathlib import Path
from argparse import ArgumentParser
from functools import lru_cache
import csv, subprocess, hashlib, wave, re
import numpy as np

ROOT=Path(__file__).resolve().parent
SR=48000
FPS=24
N=SR*21
TIME=np.arange(N)/SR
TRACKS=('01_engines','02_gantry_and_ice','03_rails_and_rings','04_collision_and_brakes',
        '05_terminal_and_tether','06_frame_loads','07_reflections','08_structure','09_cables')
ASSETS={p.stem:p for p in (ROOT/'assets').iterdir() if p.suffix in ('.mp3','.ogg')}

def ffmpeg(args,payload=None):
    return subprocess.run(['ffmpeg','-hide_banner','-nostdin']+args,input=payload,
                          capture_output=True,check=True)

@lru_cache(None)
def load(name):
    args=['-loglevel','error','-i',str(ASSETS[name]),'-ar',str(SR),'-ac','2','-f','f32le','-']
    return np.frombuffer(ffmpeg(args).stdout,'<f4').reshape(-1,2)

def gain(db):
    return np.power(10.,db/20.)

def db(x):
    return 20*np.log10(np.maximum(1.e-12,x))

def ramp(t,a,b):
    z=np.clip((t-a)/(b-a),0.,1.)
    return z*z*(3.-2.*z)

def env(t,*keys):
    u,v=zip(*keys)
    return np.interp(t,u,v)

def gate(t,a,b,attack,release):
    return ramp(t,a,a+attack)*(1.-ramp(t,b-release,b))


# Gain in dB against log frequency. Smooth, broad shelves avoid resonant
# filtering of natural transients. Most short attacks play at source speed.
CURVES={
 'open':[(9,-90),(23,-12),(31,-2),(73,1),(175,0),(332,-2),(680,-1),(1750,0),(4700,0),(8000,0),(13500,-2),(17800,-15),(21600,-61)],
 'core':[(10,-72),(24,-7),(31,1),(57,2),(110,0),(248,-2),(605,-3),(1100,-1),(2590,1),(5100,3),(10900,4),(15700,-6),(20600,-53)],
 'fire':[(38,-61),(117,-14),(245,-6),(562,-4),(720,-5),(1410,1),(4600,4),(10000,5),(13800,1),(17500,-14),(21500,-61)],
 'force':[(12,-84),(20,-14),(28,1),(46,2),(68,1),(124,0),(271,-1),(467,-4),(1500,-7),(3000,-9),(8500,-17),(15700,-44)],
 'mass':[(10,-81),(19,-14),(27,0),(38,2),(68,0),(101,-4),(148,-10),(283,-22),(618,-42),(1600,-90)],
 'inside':[(11,-69),(24,-14),(37,1),(85,2),(182,0),(305,-3),(780,-2),(1255,-4),(2950,-10),(5900,-17),(10620,-31),(18000,-76)],
 'steel':[(17,-76),(40,-10),(81,2),(165,2),(254,1),(476,-1),(970,-2),(2150,-3),(4200,-3),(8450,-2),(12600,-5),(17300,-21),(21600,-76)],
 'grain':[(50,-75),(142,-19),(350,-4),(730,1),(1750,0),(3690,-2),(7120,-1),(13000,-1),(17500,-13),(21100,-60)],
 'foil':[(22,-61),(57,-7),(114,0),(190,0),(354,-3),(640,0),(1210,0),(2480,-4),(4200,-5),(6400,-4),(11500,-10),(19600,-42)],
 'far':[(11,-86),(20,-16),(30,-1),(51,0),(104,0),(219,-2),(500,-3),(1160,-6),(3400,-14),(6170,-25),(11900,-55)],
 'span':[(42,-90),(97,-43),(132,-9),(181,0),(231,-4),(290,1),(557,4),(1140,5),(3450,0),(6910,-15),(12150,-51)],
 'tether':[(10,-84),(22,-18),(35,-8),(46,-11),(58,-6),(92,0),(207,2),(490,2),(925,1),(1360,0),(2880,-6),(5570,-17),(13500,-41)],
 'pass':[(12,-83),(33,-17),(63,-1),(112,1),(295,0),(609,-1),(1220,-1),(2300,-3),(5700,-3),(10500,-5),(14340,-13),(19120,-54)],
 'rail':[(23,-71),(49,-6),(95,0),(190,-2),(375,-3),(615,-1),(1360,1),(2490,0),(5460,-3),(8650,-3),(13600,-9),(19500,-60)]
}
def equalize(x,curve):
    n=len(x)
    # Leave a guard interval to limit wrap-around.
    size=1<<(n+4095).bit_length()
    hz,level=zip(*(CURVES[curve] if isinstance(curve,str) else curve))
    f=np.fft.rfftfreq(size,1/SR)
    h=gain(np.interp(np.log2(np.maximum(.125,f)),np.log2(hz),level))
    h[0]=0.
    return np.fft.irfft(np.fft.rfft(x,n=size,axis=0)*h.reshape((-1,)+(1,)*(x.ndim-1)),n=size,axis=0)[:n]

def varispeed(raw,offset,n,speed):
    # Polyphase Blackman-windowed sinc, with a matching anti-alias cutoff.
    if speed==1:return raw[offset:offset+n].astype(float)
    phases=512
    taps=np.arange(-15,17)
    tau=taps[None,:]-np.arange(phases+1)[:,None]/phases
    kernel=np.sinc(.954*tau/max(1.,speed))*(.42+.5*np.cos(np.pi*tau/16)+.08*np.cos(np.pi*tau/8))
    kernel/=kernel.sum(axis=1,keepdims=True)
    out=np.empty((n,2))
    for m in range(0,n,8192):
        at=np.arange(m,min(m+8192,n))*speed
        whole=at.astype(int)
        weight=kernel[np.rint((at-whole)*phases).astype(int)]
        idx=np.clip(offset+whole[:,None]+taps[None,:],0,len(raw)-1)
        out[m:m+len(at)]=np.einsum('ij,ijk->ik',weight,raw[idx])
    return out

def max_rms(x):
    # Normalise the loudest 64 ms in each clip. No within-clip levelling.
    step=round(.064*SR)
    rms2=np.cumsum((x*x).mean(axis=1))
    return np.sqrt((rms2[step:]-rms2[:-step]).max()/step)

class Edit:
    def __init__(self):
        self.tracks=np.zeros((len(TRACKS),N,2))
        self.log=[]
    def cue(self,track,name,at,take,length,rate,level,pan=0.,eq='open',attack=.006,tail=.074,
            width=.84,keys=None,label=''):
        assert 0<=at<21 and length>.065 and 0<tail<=length and 0<attack<=length, (name,at,length)
        i0=round(at*SR)
        n=round(length*SR)
        p0=round(take*SR)
        raw=load(name)
        assert 0<=p0 and p0+n*rate<=len(raw),(name,take,length,rate,len(raw)/SR)
        t=np.arange(n)/SR
        src=varispeed(raw,p0,n,rate)
        amp=gate(t,0,t[-1],attack,tail)
        if keys:amp*=env(t,*keys)
        src*=amp[:,None]
        x=equalize(src,eq)
        x*=gate(t,0,t[-1],min(.001,attack),min(.005,tail))[:,None]
        if isinstance(pan,tuple): p=pan[0]+(pan[1]-pan[0])*ramp(t,0,length)
        else:p=pan
        mid=(x[:,0]+x[:,1])*.5
        side=(x[:,0]-x[:,1])*.5*width
        y=np.column_stack(((mid+side)*np.sqrt(1.-p),(mid-side)*np.sqrt(1.+p)))
        g=gain(level)/max_rms(y)
        x=y*g
        end=min(i0+n,N)
        self.tracks[track-1,i0:end]+=x[:end-i0]
        self.log.append((TRACKS[track-1],label,name,round(at,5),i0,round(take,5),round(length,5),rate,
                         level,round(db(g),3),pan,width,eq,attack,tail,keys or ''))


def launch(edit):
    c=edit.cue
    c(1,'shuttle',0,16.165,.666,1,-24.3,.04,'inside',.018,.24,label='推力室起压')
    c(1,'shuttle',0,21.243,.52,1,-33.6,.14,'fire',.015,.29,label='喷口')
    c(1,'shuttle',.073,.016,3.93,.964,-16.8,-.02,'core',.253,.053,1.15,
      [(0,.1),(.29,.72),(.45,.89),(.75,.95),(1.,1.),(1.4,.95),(1.95,1.21),(2.53,.88),(3.,.89),(3.93,.55)],'双喷口燃烧')
    c(1,'shuttle',.183,8.197,3.817,1.024,-24,.1,'fire',.23,.038,1.25,
      [(0,.14),(.21,.72),(.53,.86),(.92,.57),(1.52,.93),(2.14,.78),(2.64,1.),(3.817,.73)],'喷束外层')
    c(1,'rumbles',.34,3.188,1.47,.916,-16.5,-.06,'force',.011,.83,1.03,label='主压力波')
    c(1,'bolt',.83,7.826,2.98,.893,-20,.03,'mass',.067,1.52,label='回压')
    # At this distance the relief arms are heard through the launch structure.
    # The individual contacts and ice grains do not reach the camera microphone.
    c(2,'haul',1.236,5.214,2.731,.861,-33.2,(-.07,.08),'weight',.462,.896,.62,label='井架低频共振')
    # Mask the loudest crackle as the pressure curtain crosses the lens.
    j=edit.tracks[0,:4*SR]
    soft=equalize(j,[(9,-23),(29,0),(850,0),(1900,-1.1),(3900,-3.7),(8200,-5.2),(14000,-5.9),(21600,-29)])
    j+=(soft-j)*gate(TIME[:len(j)],.733,2.971,.647,.4)[:,None]
    c(1,'shuttle',.754,18.497,3.173,.939,-25.6,-.089,'open',.601,.773,1.19,label='低层喷流')
    edit.tracks[:2]*=(1-ramp(TIME,3.976,4.003))[None,:,None]

def rails(edit):
    c=edit.cue
    # The view cuts across the shaft. Its long, enclosed return carries over
    # the edit, overlapped by contact sound from the incoming rails.
    c(3,'wheels',3.838,22.906,2.251,.844,-25.7,.043,'inside',.314,.649,
        keys=[(0,.52),(.42,.94),(.81,1.),(1.24,.88),(1.92,.48)],label='竖井内侧轮轴')
    c(3,'bolt',3.742,20.02,2.148,.874,-25.9,-.042,'mass',.326,.509,1.12,label='竖井低频折返')
    c(3,'dome',3.975,.011,1.831,.784,-29.6,.17,'inside',.158,1.22,label='内壁回弹')
    c(3,'wheels',3.965,6.914,6.8,.78,-23.5,.012,'inside',.197,1.35,
        keys=[(0,.34),(.29,.79),(1.19,.82),(1.71,.68),(2.41,1.),(3.8,1.03),(4.6,.81),(6.8,.42)],label='轨头传振')
    c(3,'rail',3.978,12.492,6.734,.937,-25.5,-.022,'rail',.26,1.18,1.22,
       [(0,.4),(1.52,1.),(2.66,.72),(3.54,.91),(4.6,.85),(5.8,.66)],'轨旁滚动')
    c(9,'cable',4.05,2.22,4.77,.968,-29.5,.11,'tether',.436,1.62,label='导向索')
    hits=(4.4418,5.0153,5.4758,6.1062,6.6754,7.298,7.7111)
    # Each passing span has a moving air front and one separately timed
    # contact-microphone strike. The first three are closest to the camera.
    for i,(t,side,vol,dur,src,metal,rate) in enumerate(zip(hits,
      (-.55,.61,-.64,.53,-.57,.48,-.49),(-22.7,-22.3,-22.9,-25.6,-26.3,-27.4,-28.1),
      (.424,.38,.366,.433,.369,.328,.31),(4.098,5.622,6.122,7.117,8.028,9.219,11.334),
      (6.086,8.578,11.043,13.809,16.217,17.658,0),(.842,.875,.925,.949,.86,.97,.946))):
        c(3,'train',t-.49*dur,src,dur,rate,vol,(side*.16,side),'pass',.43*dur,.53*dur,.88,label='过环 %d'%(i+1))
        c(3,'floor',t-.015,metal,.712,rate,vol-2.8,side*.53,'steel',.003,.42,label='轮组过缝')
    for a,b,depth in ((5.486,6.16,.78),(8.234,8.92,.66),(9.403,9.97,.51)):
        edit.tracks[2]*=(1-depth*gate(TIME,a,b,.143,.181))[:,None]

def collision(edit):
    c=edit.cue
    t=5.743
    c(4,'osaka',t-.812,5.058,.903,1.081,-20.8,(-.09,-.89),'pass',.693,.137,.83,label='邻轨交会')
    c(4,'train',t-.493,5.096,.621,.983,-20.6,(-.13,-.53),'mass',.416,.19,label='近侧车体')
    c(4,'rust',t-.327,.241,.403,.883,-27.4,(-.31,-.68),'foil',.222,.094,label='挤压')
    c(4,'floor',t-.012,23.498,1.49,.788,-17.8,-.27,'steel',.003,.76,label='导轨止挡')
    c(4,'crash',t-.006,.177,.978,.941,-24.5,-.56,'steel',.005,.56,label='碰撞断口')
    c(4,'bolt',t-.028,11.635,1.857,.863,-17.5,-.031,'force',.019,1.28,1.24,label='车体回挫')
    c(4,'dome',5.819,6.649,1.953,.76,-22.6,.39,'steel',.003,1.19,label='连接件崩裂')
    c(4,'haul',5.854,5.673,1.905,.791,-23.7,(.43,.17),'foil',.087,1.14,1.2,label='车架挫动')
    c(4,'glass',5.941,.176,.523,1,-32.9,.54,'grain',.007,.29,label='内层断裂')
    c(4,'ice',6.177,7.011,.432,.963,-34,-.38,'grain',.003,.204,label='碎粒')
    for i,(a,b,drag,rust,rate,p,v) in enumerate((
       (7.1294,7.4647,6.402,.094,.872,.49,-23.3),
       (7.8233,8.0362,9.195,.739,.961,-.39,-23.8),
       (8.2684,8.6327,7.502,.859,.824,.42,-22.8),
       (9.0311,9.2007,5.026,.337,.92,-.42,-26.4),
       (9.628,9.8463,23.872,.501,.88,.35,-27.3))):
        dur=b-a
        c(4,'drag',a-.034,drag,dur+.2,rate,v,(p,.52*p),'foil',.057,.163,label='擦轨 %d'%(i+1))
        c(4,'rust',a-.018,rust,dur+.093,rate,v-5,p*.88,'grain',.035,.087,label='刮擦前缘')
    for at,p,v in ((6.893,.33,-34.),(7.701,-.29,-33.),(9.26,-.22,-36.)):
        c(4,'impact',at-.02,.083,.312,1,v,p,'steel',.005,.124,label='保险脱扣')
        c(4,'impact',at+.093,.709,.35,.959,v-1.,p*.69,'steel',.004,.176,label='保险回跳')
    for i,(at,dur,take,pressure,p,lev) in enumerate(((8.475,.592,6.074,5.62,.42,-17.6),(9.6,.282,13.96,8.787,-.38,-20.))):
        c(4,'floor',at-.073,(33.713,35.892)[i],.718,.827,lev-8,p*.61,'steel',.006,.39,label='开阀')
        c(1,'rumbles',at-.022,pressure,dur+.375,.934,lev-.25,p*.18,'force',.01,.68*dur+.28,1.12,label='复燃起压')
        c(1,'shuttle',at-.01,take,dur+.26,.98,lev,(p,.01-.31*i),'core',.046,.265,1.19,label='复燃')
        c(1,'shuttle',at-.06,15.62+2*i,dur+.5,1.04,lev-6,(p*.56,-.26),'fire',.121,.46,1.04,label='泄压')

def pickup(edit):
    # Preserve the edit through 10.000 s. Retain the full
    # take lengths here because they set the 64 ms clip gain. Duck the
    # tails together on the old print bus before switching perspective.
    c=edit.cue
    c(9,'cable',9.047,8.19,11.953,.982,-27.6,-.08,'tether',1.498,1.762,.91,
        [(0,.25),(1.33,.53),(1.96,.68),(2.57,.85),(2.784,.045),(3.09,.56),(3.98,1.),
         (5.31,.83),(6.36,.72),(7.93,.46),(9.54,.58),(11.95,.17)],'主索接触传振')
    c(9,'bridge',9.628,12.75,11.372,.882,-29.7,.03,'span',1.285,1.746,.64,
        [(0,.21),(1.13,.83),(1.73,1.),(2.114,.14),(2.445,.17),(3.864,1.),
         (5.52,.86),(7.56,.47),(9.25,.34),(11.37,.2)],'桥梁风振')
    c(5,'wheels',9.918,18.13,1.907,.836,-24.9,(-.13,.22),'inside',.398,.398,label='抬头')

# Transfer functions of four differently loaded members. The source is the
# original mechanical impulse. No free-running tones, noise bed or pitch glide.
# Each row gives modal centres (Hz), nominal low-frequency RT60, and distinct path lengths
# expressed as travel time (s), amplitude, and projection onto the stereo pair.
MEMBERS={
 'tower':([29.7,33.2,38.8,43.4,49.9,54.7,62.1,73.8,83.4,91.3,104.4,119.5,
           132,157,176,195,216,264,294,331,358,405,457,520,565,624,742,863,988],
          2.7,[(.024,1,.11),(.086,-.82,-.52),(.189,.51,.62),(.297,.39,-.3),(.474,-.25,.39)]),
 'rail':([39.3,46.8,55.1,61.9,69.7,79.2,90.6,103.9,116.1,134.2,148.3,161.2,
          177,211,232,253,293,357,378,411,441,486,539,597,633,757,843,962,1103,1247],
         1.69,[(.018,1.,-.24),(.053,-.68,.66),(.116,.46,-.51),(.224,.28,.37)]),
 'hub':([27.7,32.1,35.7,39.7,42.5,46.3,51.1,56.8,61.3,65.2,71.4,76.5,81.9,
        88.6,96.8,105.9,119.4,128.2,139,153,164,182,204,221,258,270,334,393,420,546,665,735,821],
        4.08,[(.046,1.,-.21),(.153,-.74,.68),(.288,.63,-.64),(.513,.56,.58),(.762,-.31,-.34),(.994,.23,.59)]),
 'line':([31.3,35.7,43.1,46.3,51.7,59.6,65.4,74.2,81.4,87.4,97.2,108.9,116.3,
          124,136,142,159,174,189,206,219,237,258,281,315,354,400,447,495,566,668,734,855,1042,1213],
         4.98,[(.123,1,.33),(.29,.73,-.66),(.456,-.55,.42),(.715,.45,-.51),(1.117,.27,.49),(1.372,-.16,-.45)])}

@lru_cache(None)
def transfer(kind):
    modes,rt,paths=MEMBERS[kind]
    rnd=np.random.default_rng(416+list(MEMBERS).index(kind))
    # A damped oscillator excited by a point load has an impulse response
    # proportional to exp(-alpha*t)*sin(omega*t). Work at 4 kHz while
    # solving the modal IR and interpolate to 48 kHz after anti-aliasing.
    sr=4000
    n=round((rt*1.25+paths[-1][0])*sr)
    pulse=np.zeros((n,2))
    for j,(offset,amp,x) in enumerate(paths):
        for k,f in enumerate(modes):
            # Nearby members have split modes. Losses increase in the
            # supports and above the 2nd octave. Two ears share the bass.
            freq=f*rnd.uniform(.978,1.023)
            decay=rt*rnd.uniform(.68,1.18)/(1+(freq/155)**1.21)
            lag=offset+rnd.uniform(-.004,.005)*(1+.33*j)+.013*(62/freq)**.5
            i=round(lag*sr)
            t=np.arange(min(n-i,round(1.09*decay*sr)))/sr
            w=np.exp(-6.908*t/decay)*np.sin(2*np.pi*freq*t)
            w*=amp*rnd.choice([-1.,1.])*rnd.uniform(.55,1.25)
            w*=min(1.,(freq/58)**.58)/(1+(freq/854)**1.65)
            pan=np.clip(x+rnd.uniform(-.41,.41),-.95,.95)*ramp(freq,57,169)
            pulse[i:i+len(t)]+=w[:,None]*np.sqrt([1-pan,1+pan])
    f=np.fft.rfftfreq(n,1/sr)
    h=np.fft.rfft(pulse,axis=0)
    h*=((1-ramp(f,1350,1750))*ramp(f,15,27))[:,None]
    return np.fft.irfft(h,n=n*12,axis=0)*12

def convolve(x,h):
    size=1<<(len(x)+len(h)-2).bit_length()
    a=np.fft.rfft(x,n=size,axis=0)
    b=np.fft.rfft(h,n=size,axis=0)
    return np.fft.irfft(a*b,n=size,axis=0)[:len(x)+len(h)-1]

def ret(edit,track,start,x,h,vol,end=21,fade=.2):
    y=convolve(x,h)
    rms=max_rms(y)
    if rms<1.e-12:return
    y*=gain(vol)/rms
    a,b=round(start*SR),round(end*SR)
    b=min(a+len(y),b)
    edit.tracks[track-1,a:b]+=y[:b-a]*(1-ramp(TIME[a:b],end-fade,end))[:,None]

def structure(edit):
    jet,gantry,rail,crash=edit.tracks[:4]
    # Force is distributed via the rigidity of each junction. Include some
    # distant events as return paths traveling up the lines of the same hub.
    def send(kind,bus,a,b,x,vol,end=21,fade=.44):
        i,j=round(a*SR),round(b*SR)
        dry=x if len(x)==j-i else x[i:j]
        mono=dry.mean(axis=1,keepdims=True)*gate(TIME[i:j],a,b,.012,.063)[:,None]
        ret(edit,bus,a,mono,transfer(kind),vol,end,fade)
    send('tower',8,.034,4.,jet*.42+gantry,-21.9,4.93,.92)
    send('tower',8,3.87,5.55,rail,-23.5,7.9)
    send('line',9,3.98,5.35,rail,-27.4,7.93)
    send('rail',8,4.,7.974,rail,-26.8,10.)
    send('hub',8,5.55,6.636,crash,-21.5,10.)
    send('rail',8,7.026,10.88,crash+.3*jet,-24.2,12.039,.41)
    send('line',9,5.675,7.184,crash,-25.9,11.858)
    send('line',9,8.327,10.38,jet,-27.5,11.955)

@lru_cache(None)
def response(asset,rate,lo,hi,delay):
    src=load(asset)
    ir=varispeed(src,0,int((len(src)-1)/rate),rate)
    t=np.arange(len(ir))/SR
    # Remove the direct pulse before the send. Match broad spectral slope
    # of the tails to a damped field without flattening measured fine detail.
    ir*=gate(t,0,t[-1],(.011 if asset=='chimney' else .094)/rate,.11)[:,None]
    ir[:round((.005 if asset=='chimney' else .029)/rate*SR)]=0
    if asset=='wall':
        ir=equalize(ir,[(10,-99),(lo*.57,-16),(lo,1),(131,1),(378,1),(953,-1),
                    (1600,-2),(hi,-6),(hi*1.92,-15),(hi*4,-35),(23000,-91)])
    else:
        ir=equalize(ir,[(12,-71),(lo,-1),(287,0),(701,0),(1220,2),(hi,-3),(hi*2,-28),(21600,-91)])
    return np.pad(ir,((round(delay*SR),0),(0,0)))

def space(edit):
    jet,gantry,rail,crash=edit.tracks[:4]
    body=edit.tracks[7]
    # Early reflections come from the measured bottom of an industrial
    # chimney. A long hall supplies the later, decorrelated stereo arrivals.
    def room(a,b,send,ir,v,stop=21,fade=.41):
        i,j=round(a*SR),round(b*SR)
        raw=send[i:j]
        x=(raw*.33+raw.mean(axis=1,keepdims=True)*.67)*gate(TIME[i:j],a,b,.007,.021)[:,None]
        ret(edit,7,a,x,response(*ir),v,stop,fade)
    room(0,4.,jet*.59+gantry,('chimney',.83,93,3510,.032),-27.7,4.052,.09)
    room(0,4.,jet*.72+gantry,('wall',.805,81,4100,.047),-23.7,4.447,.64)
    room(3.732,5.535,rail+.21*body,('wall',.751,78,2300,.081),-27.8,7.53,1.2)
    room(4.,11.756,rail*.78+crash+.51*jet,('chimney',1.,108,4660,.013),-28.7,12.,.24)
    room(4.,11.736,rail*.52+jet*.44+crash+.31*body,('wall',1.,94,4780,.017),-26.8,12.,.32)

# The orbit mix begins on a separate bus. Broad low-end recordings provide
# the irregular forcing function. The contact takes carry the grain of each
# member, even when their recorded upper octaves would be out of perspective.
CURVES.update({
 'foot':[(9,-99),(18,-21),(24,-3),(33,2),(57,0),(75,-2),(110,-11),(173,-22),
         (290,-38),(470,-53),(1300,-89)],
 'weight':[(9,-100),(18,-22),(25,-3),(41,2),(79,1),(106,-1),(155,-4),(217,-9),
           (323,-13),(450,-17),(744,-23),(1410,-32),(3500,-54),(9000,-84)],
 'rib':[(16,-89),(37,-16),(54,-5),(92,1),(139,1),(202,-1),(262,-3),(340,-6),
        (471,-10),(640,-13),(995,-19),(1650,-25),(3270,-37),(6200,-59),(9600,-88)],
 'fold':[(13,-91),(49,-21),(73,-9),(102,-2),(145,0),(233,1),(334,-1),(465,-4),
         (618,-8),(891,-12),(1350,-17),(2450,-24),(4600,-32),(8050,-52),(14100,-88)],
 # Give the two guy-wire pickups the same low-octave trim as the
 # original contact balance. Remove hard taps from the upper octaves.
 'guy':[(13,-91),(49,-21),(73,-9),(102,-2),(145,0),(198,.6),(233,-.4),
         (289,-5),(334,-9),(465,-18),(618,-26),(891,-33),(1350,-39),
         (2450,-47),(4600,-55),(8050,-77),(14100,-94)],
 'bone':[(13,-89),(24,-14),(37,-1),(56,0),(108,1),(158,-1),(244,-5),(370,-12),
         (594,-20),(995,-26),(2050,-39),(5400,-69),(12200,-91)]
})

def preload(edit):
    c=edit.cue
    # The last scrape is felt in the rail. A second much shorter contact
    # arrives through a guy wire as the station fills the upper left.
    c(9,'cable',10.008,17.36,2.63,.913,-30.5,-.09,'bone',.39,.92,.74,
        [(0,.5),(.55,.81),(1.2,.7),(1.62,1.),(1.94,.48),(2.63,.54)],'主缆低振')
    c(8,'wheels',10.019,15.001,1.839,.692,-25.2,(-.11,.21),'weight',.338,.603,
        label='轨道载荷传入')
    c(4,'drag',10.423,4.502,.584,.582,-33.4,.28,'fold',.09,.258,label='第六次擦轨')
    c(4,'wheels',10.374,12.284,.96,.655,-26.7,.15,'rib',.161,.542,label='轨脚摩擦')
    c(9,'bridge',10.109,36.978,1.729,.559,-32.7,(.16,-.11),'rib',.521,.521,.87,
        label='悬架受力')
    c(5,'bolt',10.088,7.672,2.106,.844,-23.9,-.02,'foot',.394,.565,.57,
        [(0,.2),(.389,.78),(.7,.49),(1.27,1.),(1.6,.79),(1.939,.2)],'基座载荷积聚')
    c(5,'haul',10.651,5.713,1.311,.476,-29.9,-.21,'rib',.44,.346,label='深梁扭转')
    c(9,'cable',11.161,13.422,.82,.62,-34.793,.21,'guy',.187,.437,label='张紧时索夹挪动')
    c(8,'rail',11.154,40.462,.941,.661,-24.4,-.03,'weight',.22,.338,.63,label='轨道回震')

def fracture(edit):
    c=edit.cue
    # No instant full-band hit. Shear travels through the adjacent mount,
    # the massive centre and the ring in staggered, overlapping arrivals.
    c(5,'floor',12.047,26.717,2.773,.522,-25.3,-.19,'rib',.094,1.87,label='轴座失稳')
    c(5,'rumbles',12.059,11.084,1.565,.894,-18.5,-.06,'foot',.112,1.176,.81,
        label='中心座下沉')
    c(5,'thunder',12.093,2.012,6.092,.762,-17.4,.04,'weight',.176,3.336,.98,
        [(0,.73),(.184,1.),(.64,.93),(1.1,.68),(1.9,.87),(3.09,.55),(4.58,.48),(6.,.31)],
        '主承力件低频传振')
    c(5,'rail',12.023,40.486,3.246,.633,-23.,(-.12,.28),'bone',.272,1.527,1.08,
        [(0,.2),(.315,1.),(.747,.84),(1.3,.72),(1.73,.61),(2.5,.57)],'外圈卸载')
    c(5,'bolt',12.273,7.708,6.438,.716,-21.,(-.15,.09),'weight',.267,2.409,1.13,
        [(0,.49),(.3,1.),(1.,.61),(1.756,.55),(2.734,.78),(3.479,.53),(4.12,.66),(5.92,.25)],
        '分段塌落经梁体回传')
    c(5,'haul',12.276,5.863,4.008,.433,-29.,(-.27,.14),'rib',.343,2.033,1.04,
        label='舱段受扭')
    c(8,'wheels',12.194,13.173,5.715,.518,-25.6,(-.23,.19),'rib',.256,2.841,.89,
        [(0,.65),(.58,1.),(1.469,.78),(2.34,.86),(3.,.59),(4.,.87),(5.72,.22)],'主梁纵向颤动')
    c(9,'cable',12.219,11.415,5.991,.643,-36.241,(-.31,.17),'guy',.154,1.968,.86,
        [(0,.3),(.47,.73),(1.,.72),(2.735,1.),(3.23,.8),(4.24,.68)],'第一组钢索偏摆')
    c(9,'bridge',12.356,38.512,7.182,.514,-32.,(.28,-.22),'rib',.413,3.117,1.16,
        label='侧跨低鸣')
    c(9,'cable',12.143,20.527,8.857,.793,-31.3,.03,'bone',.751,2.238,.93,
        [(0,.4),(1.5,.73),(2.37,.62),(3.33,1.),(4.76,.95),(6.,.56),(7.7,.27),(8.857,.12)],
        '外段主缆')
    # The passing pieces have no wind tracks. A joint yields in the
    # connected frame, then an uneven low roll arrives through the beam.
    parts=(
        (13.397,.53,14.376,.492,1.29,-26.2,39.28,.649,1.71,-22.3,'蒙皮'),
        (15.208,-.64,16.467,.548,1.36,-25.4,15.63,.766,1.92,-21.7,'承力框架'),
        (16.429,.51,10.456,.445,1.68,-27.3,43.17,.608,2.13,-23.2,'残翼'),
        (17.673,-.35,8.644,.631,1.26,-34.7,28.22,.742,2.12,-30.4,'远端裂片'))
    for at,side,take,rate,dur,vol,src,speed,length,level,name in parts:
        c(6,'wheels',at-dur*.28,take-.28*dur*rate,dur,rate,vol,(-.29*side,side),
          'rib',.264*dur,.683*dur,.9,label=name+'脱离时的载荷转移')
        c(6,'rail',at-length*.293,src-.293*length*speed,length,speed,level,(-.08*side,.52*side),
          'weight',.316*length,.666*length,.85,label=name+'低频回震')
    c(5,'rumbles',14.687,14.021,5.496,.796,-24.1,-.092,'bone',.392,2.459,1.18,
        [(0,.36),(.49,1.),(1.17,.69),(2.28,.56),(3.36,.64),(4.83,.33)],'塔根反射')
    c(9,'bolt',15.695,14.683,5.305,.681,-28.1,.03,'weight',.711,2.435,.93,
        [(0,.42),(.833,1.),(1.969,.68),(2.526,.47),(3.42,.38),(4.57,.23)],'主索末端回传')

# A bend travels by several paths. Phase lag proportional to sqrt(f)
# approximates a flexural wave. Its group delay at 100 Hz is 'bend'.
# Each return has its own losses, support delay and polarization. The
# low octaves remain mostly central. No swept or free-running sources.
def conducted(edit,track,a,b,source,level,paths,stop=21.,fade=.72):
    i,j=round(a*SR),round(b*SR)
    n=1<<(j-i+round((paths[-1][0]+1.36)*SR)).bit_length()
    mono=source[i:j].mean(axis=1)*gate(TIME[i:j],a,b,.024,.113)
    spec=np.fft.rfft(mono,n=n)
    f=np.fft.rfftfreq(n,1/SR)
    band=ramp(f,15.,28.)*(1.-ramp(f,740.,1340.))
    h=np.zeros((len(f),2),complex)
    for delay,bend,amp,pan,loss in paths:
        phase=delay*f+2*bend*np.sqrt(f*100.)
        decay=band*amp/(1+(f/loss)**1.79)
        width=pan*ramp(f,46,138)
        h+=(decay*np.exp(-2j*np.pi*phase))[:,None]*np.sqrt(np.stack([1-width,1+width],axis=1))
    k=min(round(stop*SR),i+n)
    x=np.fft.irfft(spec[:,None]*h,n=n,axis=0)[:k-i]
    x*=gate(TIME[i:k],a,TIME[k-1],paths[0][0]*.98,fade)[:,None]
    edit.tracks[track-1,i:k]+=x*(gain(level)/max_rms(x))

def returns(edit):
    _,_,_,_,station,loads,_,span,line=edit.tracks
    # Read independent copies for each send. The returns are summed in
    # parallel before the upper-bass pass.
    force=station+.72*span+.31*line
    secondary=loads+.37*span+.44*line
    joint=station*.34+span+.75*line+.54*loads
    conducted(edit,8,12.025,16.74,force,-23.2,
        [(.047,.008,1.,.19,257),(.138,.018,-.77,-.65,218),(.239,.022,.62,.78,197),
         (.424,.013,.53,-.58,164),(.658,.036,-.44,.34,128),(.948,.052,.28,-.37,96)])
    conducted(edit,9,12.031,18.655,joint,-25.2,
        [(.184,.013,-.94,-.67,279),(.328,.023,.76,.67,226),(.573,.042,-.7,.68,175),
         (.873,.038,.55,-.58,136),(1.334,.053,.41,-.34,112),(1.852,.076,-.34,.53,91)],fade=1.937)
    conducted(edit,8,12.897,18.98,secondary,-25.9,
        [(.093,.013,1.,.38,196),(.254,.018,-.86,-.78,163),(.459,.035,.65,.72,139),
         (.748,.031,-.51,-.31,115),(1.097,.047,.36,.46,96)],fade=1.723)
    # The supporting members also store energy. These broad resonances
    # are beneath the moving contact texture, with longer decay in the line.
    for kind,bus,a,b,src,lvl,fade in [
      ('hub',8,10.42,11.809,force,-32.9,.6),
      ('hub',8,12.034,15.49,joint,-26.3,1.17),
      ('line',9,12.013,17.73,force,-24.5,1.44),
      ('line',9,14.71,18.83,secondary,-29.2,1.95)]:
        i,j=round(a*SR),round(b*SR)
        sound=src[i:j].mean(axis=1,keepdims=True)*gate(TIME[i:j],a,b,.022,.085)[:,None]
        ret(edit,bus,a,sound,transfer(kind),lvl,21.,fade)

def flexion(edit):
    # Model slight joint play with harmonics of each contact take. Limit
    # the result to low mids for audibility on small monitors.
    # Two contact points use different mixtures and different polarities.
    a=round(11.963*SR)
    station,loads,span,line=edit.tracks[[4,5,7,8],a:]
    support=span+.69*station+.35*line+.22*loads
    brace=line+.81*loads+.51*station
    for src,track,v,pol in [(support,7,-30.5,1.),(brace,8,-32.4,-1.)]:
        dry=equalize(src,[(9,-99),(26,-17),(43,-4),(86,0),(122,2),(152,-1),
                         (214,-13),(315,-34),(638,-78),(1200,-99)])
        hot=dry*(.72/max_rms(dry))
        # Remove most linear feedthrough, then retain only upper bass.
        residue=(np.tanh(hot)-hot*.68)+pol*.23*(np.tanh(hot)**2)
        upper=equalize(residue,[(16,-99),(67,-48),(104,-13),(139,-2),(187,1.8),
                               (256,0),(325,-4),(420,-10),(562,-19),(868,-39),(1530,-85)])
        upper*=gate(TIME[a:],12.048,19.69,.132,2.97)[:,None]
        edit.tracks[track,a:]+=upper*(gain(v)/max_rms(upper))

def late_loads(edit):
    # A wider return from the remote end precedes the frame. The last
    # large load starts in the near rail and resolves into the outer cable.
    # Print these as a separate send to avoid rebalancing the hub modes.
    extra=Edit()
    c=extra.cue
    c(5,'rumbles',14.016,8.598,1.517,.701,-21.2,-.06,'foot',.299,.876,.72,
        label='主塔根部回震')
    c(8,'rail',13.976,27.84,1.577,.776,-23.8,(-.17,.25),'rib',.359,.994,1.19,
        label='跨梁挠曲回弹')
    c(6,'thunder',15.936,3.962,1.927,.719,-20.5,.07,'weight',.334,1.268,.91,
        label='末段载荷传入')
    c(6,'wheels',15.931,21.809,1.44,.73,-24.,(-.02,.37),'rib',.367,.945,.95,
        label='残翼脱开后的框架振动')
    source=extra.tracks[4]+extra.tracks[5]+extra.tracks[7]
    conducted(extra,9,13.976,17.647,source,-28.7,
        [(.128,.016,-1.,-.57,223),(.285,.039,.83,.66,182),(.472,.033,.55,-.49,168),
         (.67,.028,-.61,.46,143),(1.015,.041,.29,-.37,109)],stop=19.2,fade=.91)
    edit.log.extend(extra.log)
    edit.tracks+=extra.tracks

def printmaster(x):
    # Mono-compatible below 70 Hz. No hard crossover at the transition.
    mid=equalize(.5*(x[:,0]+x[:,1]),[(6,-96),(14,-57),(18,-24),(22,-9),(26,-2),
        (34,1.6),(52,.7),(95,.0),(180,-.8),(291,-1.3),(418,-.53),(877,0),
        (1500,-.48),(2710,-.21),(4290,.65),(7200,1.28),(10800,1.6),(14900,.2),(18400,-13),(22200,-60)])
    side=equalize(.5*(x[:,0]-x[:,1]),[(7,-90),(42,-76),(58,-38),(72,-21),(93,-7),
        (139,-1.1),(205,.58),(462,1.9),(950,1.62),(1650,1.2),(3100,1.4),(5500,2.07),
        (8100,2.63),(11400,2.21),(14900,-.4),(18400,-14),(22200,-60)])
    x[:,0]=mid+side
    x[:,1]=mid-side
def measure(x):
    result=ffmpeg(['-f','f32le','-ar',str(SR),'-ac','2','-i','-',
                    '-af','ebur128=peak=true:framelog=verbose','-f','null','-'],x.astype('<f4').tobytes())
    report=result.stderr.decode('utf8',errors='replace').split('Summary:')[-1]
    return tuple(float(re.search(label+r':\s*(-?[0-9.]+|-inf)',report)[1]) for label in ('I','LRA','Peak'))

def ride(x,net,ceiling):
    # Gain reduction is shared by all tracks and both channels. Work in
    # milliseconds with 7 ms lookahead and 72 ms exponential recovery.
    peak=abs(x).reshape(-1,48,2).max(axis=(1,2))
    excess=db(peak)+net-ceiling
    needed=np.where(excess>1.,excess,np.maximum(excess+1.,0.)**2*.25)
    value=needed.copy()
    for k in range(1,10):
        value[:-k]=np.maximum(value[:-k],needed[k:]*(1.-ramp(k,2.,10.)))
    for k in range(1,len(value)):
        value[k]=max(value[k],value[k-1]*.986207)
    value[1:]=np.maximum(value[1:],needed[:-1])
    value=np.convolve(np.pad(value,(2,2),mode='edge'),[.048,.17,.564,.17,.048],mode='valid')
    att=np.interp(TIME*1000-.5,np.arange(len(value)),value)
    return gain(net-att),att

def master(edit,tail_gain,ceiling):
    for track in edit.tracks:printmaster(track)
    # The separate stage keeps the new reactions out of the old space.
    edit.tracks[:7]*=(1.-ramp(TIME,10.,10.47))[None,:,None]
    edit.tracks[7:]*=(1.-ramp(TIME,10.02,10.67))[None,:,None]
    lower=Edit()
    for fn in [preload,fracture,returns,flexion,late_loads]:
        print('Rendering',fn.__name__,flush=True)
        fn(lower)
    i=10*SR
    t=TIME[i:]
    # Let the line draw taut, release for a moment, then bear the load.
    # Keep the second and third tremors just beneath the first one.
    load_db=env(t,(10.,0.),(10.79,1.),(11.52,.2),(11.73,-1.),(11.92,-5.6),
                 (12.034,-5.6),(12.112,3.3),(12.345,2.8),(12.736,2.3),
                 (13.36,2.43),(13.96,1.86),(14.27,1.13),(14.64,1.54),(15.17,2.82),
                 (15.77,1.68),(16.4,3.38),(16.79,1.68),(17.66,1.77),
                 (18.41,1.34),(19.73,.7),(20.86,0.))
    bus=gain(tail_gain+load_db)*ramp(t,10.,10.244)
    for k,x in enumerate(lower.tracks):
        if not x[i:].any():continue
        printmaster(x[i:])
        y=x[i:]
        side=.5*(y[:,0]-y[:,1])
        y+=side[:,None]*np.array([.59,-.59])[None,:]
        edit.tracks[k,i:]+=y*bus[:,None]
    edit.log.extend(lower.log)
    edit.tracks*=gate(TIME,0,TIME[-1],.005,.243)[None,:,None]
    premix=edit.tracks.sum(axis=0)
    for i in range(4):
        applied,att=ride(premix,0.,ceiling-.24)
        integrated,lra,tp=measure(premix*applied[:,None])
        print('Pass',i+1,'LUFS',integrated,'LRA',lra,'dBTP',tp,
             'reduction (max, p95)',round(att.max(),3),round(np.percentile(att,95),3))
        if tp>ceiling:ceiling-=tp-ceiling+.1
        else:break
    edit.tracks*=applied[None,:,None]
    edit.limit=(att.max(),np.percentile(att,95))


def wav24(path,data):
    assert data.min()>=-8388608 and data.max()<8388608
    pcm=data.astype('<i4').view('u1').reshape(-1,4)[:,:3]
    with wave.open(str(path),'wb') as w:
        w.setparams((2,3,SR,len(data),'NONE','not compressed'))
        w.writeframes(pcm.tobytes())

def read24(path):
    with wave.open(str(path),'rb') as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(2,3,SR,N)
        u=np.frombuffer(w.readframes(N),'u1').reshape(-1,3).astype(np.int32)
    return ((u[:,0]|(u[:,1]<<8)|(u[:,2]<<16))<<8>>8).reshape(-1,2)

def spectrum(z):
    freq=np.fft.rfftfreq(len(z),1./SR)
    power=(abs(np.fft.rfft(z,axis=0))**2).mean(axis=1)*2./len(z)**2
    power[0]*=.5
    if len(z)%2==0:power[-1]*=.5
    return freq,power

def level(z):
    return db(np.sqrt(np.mean(z*z)))

def verify_loads(x):
    report=['','Structural mix. Band percentages use the total 20 Hz to 20 kHz power.',
            'Seconds            RMS    Peak     20-160 Hz    160-320 Hz    320-20000 Hz']
    for t0,t1 in [(11.45,11.72),(11.85,12.04),(12.05,12.65),(12.65,14.0),
                  (14.,14.8),(15.,15.65),(16.23,16.85),(17.5,18.55),(18.55,20.75),(12.05,21.)]:
        z=x[round(t0*SR):round(t1*SR)]
        f,p=spectrum(z)
        e=np.array([p[(f>=a)&(f<b)].sum() for a,b in [(20,160),(160,320),(320,20000)]])
        if not e.sum():continue
        report.append('%5.2f - %5.2f   %6.2f  %6.2f '%(t0,t1,level(z),db(abs(z).max()))+
                      '  '.join('%10.3f %%'%v for v in e*(100./e.sum())))
    z=x[round(12.05*SR):]
    # Inspect the mono sum without counting bass from the first shot.
    f,p=spectrum(z)
    _,mid=spectrum(z.mean(axis=1,keepdims=True))
    low=(f>=20.)&(f<160.)
    if not p[low].sum():return report
    report.append('Mono fold-down, average of L and R. Change in 20-160 Hz RMS after 12.05 s is %.3f dB.'%
                  db(np.sqrt(mid[low].sum()/p[low].sum())))
    report.append('Peak of the 64 ms RMS envelope after 12.05 s is %.2f dBFS.'%db(max_rms(z)))
    return report

def comparison(x,reference):
    previous=read24(reference)/8388608.
    residual=x[:10*SR]-previous[:10*SR]
    report=['','Optional comparison with the previous effects-only mix.',
            'Reference SHA-256 '+hashlib.sha256(reference.read_bytes()).hexdigest(),
            '0-10 s residual %.3f dBFS RMS, %.3f dBFS peak.'%(level(residual),db(abs(residual).max())),
            'Change in band RMS in dB. Positive values indicate higher levels in the new mix.',
            'Seconds               20-160   160-320   320-1250  1250-5000  320-20000']
    for a,b in [(12.05,12.65),(12.65,14.7),(14.9,15.5),(15.8,17.2),(12.05,21.)]:
        segment=slice(round(a*SR),round(b*SR))
        f,new=spectrum(x[segment])
        _,old=spectrum(previous[segment])
        delta=[]
        for lo,hi in [(20,160),(160,320),(320,1250),(1250,5000),(320,20000)]:
            band=(f>=lo)&(f<hi)
            delta.append(db(np.sqrt(new[band].sum()/old[band].sum())))
        report.append('%5.2f - %5.2f   '%(a,b)+''.join('%10.2f'%v for v in delta))
    return report


def verify_bands(x):
    # Average unweighted stereo power, integrated within each frequency
    # interval using a DFT of the entire selection. Values in dBFS RMS.
    bands=[20,40,80,160,320,1250,5000,10000,16000]
    report=['', 'Band RMS (dBFS, unweighted). The upper edge of each band is excluded.',
            'Seconds           '+'  '.join('%5d-%-5d'%(a,b) for a,b in zip(bands,bands[1:]))]
    for start,stop in [(0,21),(0,4),(4,5.6),(5.74,6.75),(8.48,9.12),(10.5,11.5),(11.5,11.8),(11.78,12.03),
                       (12.05,12.65),(12.65,14.7),(14.9,15.5),(15.8,17.2),(18,20),(12.05,21.)]:
        z=x[round(start*SR):round(stop*SR)]
        f,power=spectrum(z)
        rms=[db(np.sqrt(power[(f>=a)&(f<b)].sum())) for a,b in zip(bands,bands[1:])]
        report.append('%5.2f - %5.2f    '%(start,stop)+'  '.join('%8.2f   '%n for n in rms).rstrip())
    return report

def deliver(edit,folder,check,ceiling,reference):
    d=folder/'stems'
    d.mkdir(parents=True,exist_ok=True)
    def field(x):
        if isinstance(x,tuple):return tuple(map(field,x))
        if isinstance(x,list):return list(map(field,x))
        return round(x,7) if isinstance(x,float) else x
    with (folder/'cues.csv').open('w',newline='',encoding='utf-8-sig') as file:
        rows=csv.writer(file)
        rows.writerow(('track','cue','asset','onset_s','onset_sample','source_in_s','duration_s','rate',
           'peak64ms_db','trim_db','pan','width','eq','fade_in_s','fade_out_s','envelope','bus','dry_stop_s'))
        for row in sorted(edit.log,key=lambda v:v[4]):
            lead=row[4]<10*SR
            stop=10.67 if row[0] in TRACKS[7:] else 10.47
            end=min(row[3]+row[6],stop if lead else 21.)
            rows.writerow((*field(row),'opening' if lead else 'loads',round(end,5)))
    mix=np.zeros((N,2),np.int32)
    rng=np.random.default_rng(730482)
    reports=[]
    for name,x in zip(TRACKS,edit.tracks):
        noise=rng.random(x.shape)-rng.random(x.shape)
        samples=np.rint(x*8388608+noise*(abs(x)>1.e-10)).astype(np.int32)
        samples[[0,-1]]=0
        mix+=samples
        wav24(d/(name+'.wav'),samples)
        reports.append('%s    %.2f dBFS'%(name,db(abs(samples).max()/8388608)))
    wav24(folder/'mix.wav',mix)
    if check:
        actual=read24(folder/'mix.wav')
        assert np.array_equal(actual,mix)
        assert np.array_equal(actual,sum(read24(d/(v+'.wav')) for v in TRACKS))
        reports.append('PCM 24 bit, 48000 Hz, 2 channels, 1008000 frames. Stem sum residual 0 LSB.')
        used={v[2] for v in edit.log}
        ir={'wall','chimney'}
        assert (used|ir)<=ASSETS.keys()
        rates=[v[7] for v in edit.log]
        reports.append(f'{len(edit.log)} edits, {len(used)} source recordings and {len(ir)} measured IRs. Total {len(used|ir)} assets used.')
        reports.append('Source playback rates %.3fx to %.3fx. Measured IRs have separate time scaling.'%(min(rates),max(rates)))
        reports.append('Stereo gain reduction, max %.3f dB, p95 %.3f dB.'%edit.limit)
        assert not np.any(actual[[0,-1]])
        reports.append('First and last samples are zero. Mix SHA-256 '+hashlib.sha256((folder/'mix.wav').read_bytes()).hexdigest())
        for name,piece in [('all',mix),('launch',mix[:4*SR]),('orbit',mix[4*SR:]),('opening',mix[:10*SR]),('rupture',mix[round(12.05*SR):])]:
            y=piece/8388608.
            integrated,lra,tp=measure(y)
            assert tp<=ceiling
            reports.append('%s    %d samples/ch    %.1f LUFS-I    %.1f LU LRA    %.1f dBTP    %.3f L/R correlation'%
                           (name,len(y),integrated,lra,tp,np.corrcoef(y.T)[0,1]))
        y=actual/8388608.
        reports.extend(verify_bands(y))
        reports.extend(verify_loads(y))
        if reference:reports.extend(comparison(y,reference))
    print('\n'.join(reports))
    (folder/'QC.txt').write_text('\n'.join(reports)+'\n',encoding='utf8')

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT)
    p.add_argument('--tail-gain',type=float,default=0.,help='Trim the new structural mix in dB.')
    p.add_argument('--ceiling',type=float,default=-3.5)
    p.add_argument('--check',action='store_true')
    p.add_argument('--reference',type=Path,help='Optional previous SFX mix WAV to compare in QC.txt.')
    args=p.parse_args()
    if args.reference:
        if args.reference.resolve()==(args.output/'mix.wav').resolve():
            p.error('Please choose an output folder separate from the reference mix.')
        args.check=True
    if args.check:
        for line in (ROOT/'assets.sha256').read_text().splitlines():
            expected,filename=line.split('  ')
            assert hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()==expected,filename
    edit=Edit()
    for fn in [launch,rails,collision,pickup,structure,space]:
        print('Rendering',fn.__name__,flush=True)
        fn(edit)
    master(edit,args.tail_gain,args.ceiling)
    load.cache_clear()
    deliver(edit,args.output,args.check,args.ceiling,args.reference)

if __name__=='__main__':
    main()


