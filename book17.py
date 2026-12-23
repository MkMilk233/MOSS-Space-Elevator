"""14-page landscape art book. All type, dimensions, callouts and plate positions remain editable."""
from pathlib import Path
import numpy as np,sys,math,json,shutil
from PIL import Image
import atlas16 as ax
from atlas16 import Spread,Place,lanes,velocity_plot,clock,mech,fonts,tw,color,rgb,section_plate
from reportlab.pdfgen.canvas import Canvas
D=Path(__file__).resolve().parent
W,H=ax.W,ax.H
tmp=ax.work;asset=ax.art
BOOK=D/'out/Structures.pdf'
BOOK.parent.mkdir(exist_ok=True)
PRESS=D/'design/plates';EDGE=D/'design/lines';STILLS=D/'design/stills'
def js(p):return json.loads(p.read_text('utf-8-sig'))
def proofscale(src,name,lim=1720):
 f=asset/(name+str(lim)+'.png')
 if not f.exists():
  im=Image.open(src).convert('RGBA');im.thumbnail((lim,lim),Image.Resampling.LANCZOS);im.save(f,compress_level=2)
 return f
class Page(Spread):
 def __init__(self,cv,num,dark,section,slug,title,proof):
  super().__init__(cv,num,14,dark,section,slug,title,'',proof)
  self.base='#0D0F11' if dark else '#F1F0EB'
  self.ink='#F5F2E9' if dark else '#141719'
  self.sub='#D0D2CF' if dark else '#30373B'
  self.blue='#7CBED2'if dark else'#145166'
  self.acc='#F65835' if dark else '#B43119'
  self.bg(self.base)
 def head(self,small=False):
  self.rect(0,0,101,101,'#F0411E')
  self.mono(50.5,78,'%02d'%self.i,68,'#0C0E0F','m',-.6,'sb')
  self.txt(125,78,self.title,41 if not small else 36,self.ink,'heavy',ls=.72)
  self.mono(1245,59,self.slug,14.4,self.sub,'r',1.22,'sb')
  self.line(1136,74,1245,74,self.acc,1.42)
 def foot(self,caption=''):
  if caption:self.txt(48,780,caption,13.4,self.minor,'cn',ls=.18,limit=1008)
  self.txt(1245,780,self.section,13.3,self.minor,'heavy',anc='r',ls=1.01)
 def art(self,key,*box,**kw):
  fresh=D/'atlas/print'
  source=fresh if (fresh/(key+'.png')).is_file() else PRESS
  path=source/(key+'.png');meta=js(path.with_suffix('.json'))
  # Alpha is kept on the page so the linework can run underneath a view.
  if kw.get('cover',False) or kw.get('src_crop'):
   a=self.render(path,*box,**kw)
  else:
   place=ax.fitted(meta['w'],meta['h'],*box,kw.get('anchor',(.5,.5)))
   limit=int(max(place.w,place.h)*(1.34 if self.proof else 3.37))
   fn=proofscale(path,key+str(path.stat().st_mtime_ns),limit)
   self.cv.drawImage(str(fn),place.x,H-place.y-place.h,place.w,place.h,mask='auto')
   a=place
  a.m=meta;self.uses.append((key,a.bounds()));return a
 def lineart(self,key,x,y,w,ink=.22,clip=None):
  p=EDGE/(key+'.png')
  img=Image.open(p)
  hh=w*img.height/img.width
  u=asset/(key+'-%d-%d-'%(int(self.kind),round(255*ink))+'outline.png')
  if not u.exists() or u.stat().st_mtime_ns<p.stat().st_mtime_ns:
   mask=img.convert('L')
   mask=mask.point(lambda b:min(255,int(b*ink)))
   fill=Image.new('RGBA',mask.size,(186,212,224,255)if self.kind else(36,74,87,255));fill.putalpha(mask)
   fill.save(u,compress_level=2)
  if clip:self.cut(*clip)
  self.cv.drawImage(str(u),x,H-hh-y,w,hh,mask='auto')
  if clip:self.uncut()
 def meta(self,x,y,s):
  self.mono(x,y,s,14,self.acc,'l',.88,'sb')
 def explain(self,x,y,text,w=435,sz=16.3,col=None,lead=28):
  self.para(x,y,text.split('|'),sz,lead,col or self.sub,'reg',limit=w,ls=.05)
 def bar(self,x,y,w,h,c):
  self.rect(x,y,w,h,c)
 def photo(self,i,*box,**kw):
  return self.render(STILLS/('%04d.jpg'%i),*box,cover=True,**kw)
 def still(self,i,*box,cam=None,**kw):
  return self.render(STILLS/('%04d.jpg'%i),*box,**kw)
def cover(p):
 src=STILLS/'cover.jpg'
 p.cv.drawImage(str(src),0,0,W,H)
 p.rect(49,720,117,45,'#E83C1A')
 p.mono(107,752,'FAN ART',27,'#101112','m',.6,'sb')
 p.txt(183,757,'设定集',37,'#F8F5E6','heavy',ls=2.)
 p.txt(1244,727,'《流浪地球 2》影迷创作',16.5,'#F5F1E9','heavy',anc='r',ls=.91)
 p.txt(1244,757,'为验证模型的推理性能，我们没有选择一比一复刻',15.4,'#E8E7DF','cn',anc='r',ls=.27)
def maincar(p):
 p.lineart('profile',-138,309,567,.185)
 p.lineart('face',893,568,767,.199)
 q=p.art('pan',84,80,1130,660)
 p.head()
 for point,end,word,align,b in [((1,1,7.16),(277,157),'顶部耦合座','l',418),((-12.4,-9.15,4.25),(50,272),'分叉翼梁','l',245),((-2.3,-11.39,-1.03),(50,583),'滑移舱门','l',330),((17.31,12.42,7.79),(1248,175),'开口导套','r',1052),((21.53,15.58,.7),(1248,499),'推力短舱','r',1102),((20.8,-14.6,-9.11),(1248,681),'下舵板','r',1042)]:
  p.lead(q.at(*point),end,word,align=align,bend=b)
 p.meta(49,646,'SEV 03')
 p.explain(49,681,'四根翼梁从气密舱向外伸出，|每根翼梁末端各装一座推力短舱',390)
 p.foot('上图为 03 号舱，舱门设在气密舱前侧')
def orthos(p):
 p.lineart('plan',1040,520,548,.112,clip=(1150,467,150,299))
 a=p.art('plan',67,132,648,497);b=p.art('face',765,131,465,212);p.art('profile',767,413,463,264)
 p.head()
 l,t=a.at(-23.8787,17.997,0);r,bottom=a.at(23.8787,-17.997,0)
 p.dim(l,bottom,r,bottom,'47.76 m',23);p.dim(l,t,l,bottom,'35.99 m',-24,True)
 l,t=b.at(-23.879,0,8.113);r,h=b.at(23.879,0,-12.104)
 p.dim(l,t,l,h,'20.22 m',-21,True)
 p.caption(79,697,'A','俯视图');p.caption(765,374,'B','正视图');p.caption(766,703,'C','右视图')
 p.scalebar(512,698,a.unit(10),10,5);p.scalebar(1072,375,b.unit(10),10,5);p.scalebar(1072,703,5*463/38.,5,5)
 p.foot('总宽和总高均按外轮廓测量，包括短舱与舵板')
def exploded(p):
 p.lineart('bottom',-204,169,611,.183,clip=(0,188,287,388))
 p.lineart('plan',920,40,747,.185,clip=(909,97,389,362))
 q=p.art('explode',63,47,1160,711)
 p.head()
 for k,at,xy,align,b in [('上层翼梁',(-8.8,4.2,13.72),(49,160),'l',397),('推力短舱',(-27.56,-19.45,3.4),(49,299),'l',174),('隔热板',(-9.68,-7.26,-11.63),(49,550),'l',292),('冰盾盖板',(1.,-2.2,-20.9),(49,684),'l',406),('耦合座',(1.22,.2,15.27),(1248,167),'r',842),('气密舱',(12.74,2.7,.14),(1248,494),'r',913)]:p.lead(q.at(*at),xy,k,align=align,bend=b)
 p.explain(956,629,'隔热板紧贴气密舱底部，|下方的四块冰盾盖板向内合拢，|遮住舱底',298,16.)
 p.foot()
def section(p):
 p.lineart('guide',-104,112,725,.152,clip=(0,121,576,441))
 p.art('guide',46,135,471,418,cover=True,anchor=(.53,.54))
 p.head();p.caption(49,583,'A','右前短舱')
 p.explain(49,623,'两根主导索从导套中央穿过，两根细索分列两侧。|轿厢升降时，导套沿主导索滑动',496,16.3)
 p.explain(49,714,'每座短舱对应 4 根导索，整辆轿厢共 16 根',476,15.9,p.blue)
 p.line(550,139,550,722,p.hair,.55)
 rx,ry,rw,rh=584,142,658,461;p.rect(rx,ry,rw,rh,'#E6E7E2')
 for y in range(ry+17,ry+rh,34):
  for x in range(rx+17,rx+rw,34):p.circ(x,y,.56,fill='#A7B1B2')
 scale=68.
 xy=section_plate(p,'car',np.array((16.11,-11.53)),rx,ry,rw,rh,scale,2.621,highlight=(9,30,31,36))
 guides=np.array(mech['lines'][1][1])[4:8,:2]+[127,110]
 for j,v in enumerate(guides):
  x,y=xy(v);r=(.21 if j%2==0 else .08)*scale
  p.circ(x,y,r,p.blue,.79,fill='#6EABC4');p.tick(x,y,min(r*.8,6),p.base)
 p.scalebar(599,579,scale,1,5)
 p.caption(584,636,'B','横剖面    +2.62 m')
 p.line(584,670,614,670,p.acc,2.1);p.txt(624,675,'导向机构',14.5,p.sub,'cn')
 p.circ(781,670,4.,fill=p.blue);p.txt(795,675,'导索截面',14.5,p.sub,'cn')
 p.line(927,670,957,670,p.ink,1.38);p.txt(967,675,'承力框',14.5,p.sub,'cn')
 p.foot('未受力时，细索离短舱外壳最近处约 31 毫米')
def d4(p):
 p.art('duct',47,138,425,306,cover=True,anchor=(.5,.67))
 p.art('d4',490,138,434,306,cover=True)
 p.still(287,953,137,296,526,cam='phone',cover=True)
 p.still(31,47,502,425,195,cover=True)
 p.head()
 p.caption(48,473,'A','双喷管与舵板');p.caption(490,473,'B','镜头支架')
 p.caption(48,726,'C','离开发射台');p.caption(954,699,'D','高空复燃')
 p.lineart('face',486,481,572,.14,clip=(490,501,443,206))
 p.explain(491,536,'D4 摄像机装在两只喷管旁，镜头朝向地面。|轿厢升空时，发射台和环架依次退出画面',441,16.)
 p.explain(491,652,'画面左下角的 VZ 显示上行速度。推进器短暂复燃时，|可以看到导靴温度警报 TEMP 亮起',449,15.6)
 p.foot()
def rings(p):
 p.lineart('rimtop',-210,94,950,.18,clip=(0,97,819,640))
 a=p.art('junction',24,131,824,562)
 p.art('half',855,177,408,253);p.head()
 p.lead(a.at(0,158,19.45),(309,145),'承力索鞍',bend=519);p.lead(a.at(-77,-79,7),(50,641),'三角弦梁',bend=223)
 p.lead(a.at(0,0,15.23),(831,644),'中继鼓',align='r',bend=618)
 p.caption(49,715,'A','分流主环');p.scalebar(451,717,a.unit(100),100)
 p.caption(880,144,'B','中间环');p.line(880,433,1248,433)
 p.numeral(883,487,'10','分流主环',unit='',large=36);p.numeral(1068,487,'28','中间环',unit='',large=36)
 p.explain(882,573,'弦梁将主环上的三座索鞍连成三角形，|辐条从索鞍伸向中央的中继鼓。|两座主环之间设有中间环，|只保留外围走道和索鞍',371,16.3)
 p.foot('数量按镜头覆盖的缆段统计')
def lanesheet(p):
 a=p.art('rimtop',44,86,674,652);p.head();xy=lanes(p,a)
 x,y=xy(-55.,-128.9);u,v=xy(0.,-128.9)
 p.dim(x,y,u,v,'55 m',82);xm,ym=xy(0,0);xu,yu=xy(0,-110);p.dim(xm,ym,xu,yu,'110 m',a.unit(27.5),True,lift=9)
 p.scalebar(54,724,a.unit(50),50,5)
 p.lineart('saddle',967,365,491,.19,clip=(805,400,490,316))
 p.txt(761,189,'九条通道',27,p.ink,'heavy',ls=.52)
 p.explain(761,240,'主环分成三个扇区，每个扇区有三条通道。|轿厢从弦梁与外环之间穿过，避开中央的中继鼓',483,17.3,lead=30)
 p.line(761,305,1246,305,p.hair,.71)
 p.txt(762,355,'邻轨交会',21.4,p.ink,'heavy')
 p.explain(761,399,'俯视图下方的蓝框内，03 号舱正沿导索上行。|失控的 07 号舱从左侧红框内坠落',487,16.4)
 p.numeral(761,532,'55','相邻通道中心距',large=40)
 p.numeral(761,647,'110','中间通道距环心',large=40)
 p.foot('每条通道为轿厢预留的空间宽 49.8 米，深 38 米')
def passby(p):
 p.lineart('profile',-30,100,721,.166,clip=(0,125,705,357))
 p.art('seven',36,112,737,395);p.head()
 p.meta(796,167,'00:08:18')
 p.txt(796,227,'03 上行，07 下坠',29.8,p.ink,'heavy',ls=.52)
 p.explain(796,282,'07 号舱一角的翼梁被撕开。导索断裂后，|失去约束的舱体在下坠中翻滚',456,16.3)
 p.explain(796,382,'两舱处在同一高度时，沿导索方向的|相对速度约为每秒 257 米',456,16.3)
 for j,(i,name)in enumerate([(203,'接近'),(210,'交会'),(216,'分离')]):
  x=48+j*405;p.photo(i,x,523,390,175.5);p.caption(x,728,clock(i),name)
 p.foot('时码依次为分、秒、帧，每秒 24 帧')
def brakes(p):
 p.lineart('guide',-184,468,529,.16,clip=(0,506,380,231))
 p.art('skid',23,125,228,352,cover=True,anchor=(.5,.46));p.art('liner',260,139,357,326,cover=True)
 p.art('drive',664,134,582,262,cover=True,anchor=(.50,.48));p.head()
 p.caption(47,504,'A','夹瓦与压力销');p.caption(260,504,'B','导向套下缘');p.caption(665,430,'C','03 号舱在主环下方锁止')
 p.numeral(48,584,'242.69','末段制动距离',large=34);p.numeral(281,584,'5.44','制动用时',unit='s',large=34)
 p.numeral(461,584,'3.58','镜头时长',unit='s',large=34)
 p.explain(48,668,'驱动系统先减速，夹瓦随后压紧导轨。速度归零后，|夹瓦保持锁止，03 号舱停在 08 号主环下方',588,16.)
 velocity_plot(p,710,506,504,186);p.foot('剪辑时将 5.44 秒的制动过程压缩到 3.58 秒，曲线横轴为影片时码，纵轴为轿厢的上行速度')
def station(p):
 p.lineart('stationtop',673,-201,957,.21,clip=(534,3,762,675))
 a=p.art('station',18,-1,1260,811);p.head()
 for k,at,xy,align,b in [('装配坞',(1064.1,-629.,3618.6),(48,254),'l',193),('配重塔',(-119.,9.3,4082.6),(1248,146),'r',973),('外环',(-710.4,553.7,3259.),(1248,279),'r',1144),('接泊座',(-325.6,930.4,3255.2),(1248,689),'r',1084),('主轴缆头',(-49.1,97.,2791.7),(520,700),'l',709)]:p.lead(a.at(*at),xy,k,align=align,bend=b)
 p.numeral(49,616,'2.54','空间站总宽，含装配坞',unit='km',large=39)
 p.explain(49,682,'缆束从下方汇入中轴。装配坞由两道桁架|支撑，悬在外环之外，便于大型作业艇进出',395,15.6)
 p.foot()
def dock(p):
 p.lineart('stationface',679,-6,843,.18,clip=(620,112,676,236))
 p.art('stationface',34,103,605,358)
 p.head();p.caption(49,456,'A','空间站正视图')
 p.txt(681,175,'外环接泊区',27,p.ink,'heavy')
 p.explain(681,224,'作业艇靠近外环时，先用冷气喷口修正姿态，|再将艇身对准接泊座的导向框',558,17.)
 p.explain(681,358,'外廊的管线沿桁架铺设，绕开接泊口。|散热板向外展开，与进出航道保持距离',560,17.)
 for i,(key,lbl)in enumerate([('mast','配重塔与测距梁'),('dock','接泊座'),('hatch','外廊管线')]):
  x=48+405*i;p.art(key,x,489,389,215,cover=True);p.caption(x,733,'BCD'[i],lbl)
 p.foot()
def boats(p):
 p.lineart('rescue',-109,105,870,.18,clip=(0,101,742,642))
 p.art('rescue',16,105,702,393)
 p.art('rescue2',38,490,355,215);p.art('tug',798,100,422,273);p.art('inspect',809,421,419,222)
 p.head()
 for y,a,b,c in [(500,'A','近距回收艇','19.88 m'),(379,'B','港务拖曳机','14.86 m'),(655,'C','双尾梁巡检机','9.12 m')]:
  p.caption(49 if a=='A'else 794,y,a,b);p.mono(723 if a=='A'else 1248,y-1,c,13.6,p.acc,'r',.4)
 p.line(756,132,756,730)
 p.explain(400,563,'艇腹装有卷扬机和抓具。靠近缆索时，|艇背的机械臂收拢，避免钩住导索',345,15.5)
 p.explain(795,410,'机身两端的冷气喷口用于小幅调整朝向',455,15.6)
 p.explain(795,693,'巡检机先飞入碎片区，检查主环和缆索',460,15.6)
 p.foot('机身宽度包括展开的翼梁')
def finish(p):
 p.still(647,0,0,1296,583.2,cover=True)
 p.lineart('stationface',887,535,535,.31,clip=(818,583,480,227))
 p.rect(0,581,196,5,'#EF421D')
 p.txt(48,657,'太空电梯',39,p.ink,'heavy',ls=.58)
 p.txt(49,708,'喵车王CartLord    /    GPT 6.3 Astra制作',17.1,p.ink,'heavy',ls=.21)
 p.txt(49,756,'《流浪地球 2》影迷创作，图中尺寸取自本片模型',14.5,p.sub)
 p.txt(635,652,'美术参考',15.4,p.minor,'heavy')
 p.link(738,652,'刘伟《流浪地球 2》联合地球政府视觉设计','https://www.gcores.com/articles/162106',14.9)
 p.txt(635,700,'地球贴图',15.4,p.minor,'heavy')
 p.link(738,700,'Solar System Scope','https://www.solarsystemscope.com/textures/',15.)
 p.link(909,700,'CC BY 4.0','https://creativecommons.org/licenses/by/4.0/',14.4)
 p.txt(738,731,'调整了夜光密度、云层透明度和反射强度',14.,p.sub)
 p.mono(1245,780,'14',15,p.sub,'r',.55,'sb')
PAGES=[
 (cover,1,'封面','FAN ART','太空电梯'),
 (maincar,1,'轿厢','CARRIAGE  03','上行轿厢'),
 (orthos,0,'轿厢','ORTHOGRAPHIC  VIEWS','外形尺寸'),
 (exploded,1,'轿厢','EXPLODED  VIEW','轿厢分解'),
 (section,0,'轿厢','GUIDE  SLEEVE','导索与导套'),
 (d4,0,'起飞','D4  /  DOWNLINK','喷管旁的监控机位'),
 (rings,1,'缆系','LOAD  DISTRIBUTION','两种环架'),
 (lanesheet,0,'缆系','LANE  LAYOUT','主环俯视图'),
 (passby,1,'事故','CROSSING','失去导向的 07 号舱'),
 (brakes,0,'事故','EMERGENCY  BRAKING','紧急制动'),
 (station,1,'空间站','ORBITAL  TERMINAL','天港空间站'),
 (dock,0,'空间站','BERTHING','接泊与管线'),
 (boats,0,'空间站','RECOVERY  FLEET','抢修编队'),
 (finish,1,'封底','','越过空间站')]
def make(proof=False):
 dst=tmp/('layout.pdf' if proof else 'master.pdf')
 b=Canvas(str(dst),pagesize=(W,H),pageCompression=1,lang='zh-CN',pdfVersion=(1,6),initialFontName='reg',initialFontSize=12)
 b.setTitle('太空电梯  /  影迷设定集');b.setAuthor('喵车王CartLord  /  GPT 6.3 Astra制作');b.setSubject('《流浪地球 2》影迷创作')
 b.setCreator('太空电梯 · 设定集');records=[]
 for i,(fn,*args)in enumerate(PAGES,1):
  print('PAGE',i,fn.__name__,flush=True)
  p=Page(b,i,*args,proof);fn(p);records.append(p.lines)
  if i not in(1,14):
   b.linkRect('返回封面','atlas01',(0,H-101,101,H),relative=0,thickness=0)
  b.showPage()
 b.save()
 if not proof:shutil.copy2(dst,BOOK)
 print(dst,dst.stat().st_size,flush=True)
if __name__=='__main__':make('proof'in sys.argv)

