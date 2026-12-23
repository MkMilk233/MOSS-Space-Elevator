import bpy as B
import os,time,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector as V,Matrix as Mat
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from atlasviews16 import view,order,decals
from coverage16 import M
from clay16 import prepare_gpu
from negative15 import idle
from persist14 import seal
A=next(s for s in B.data.scenes if s.name.startswith('01'))
PAD=next(s for s in B.data.scenes if s.name.startswith('02'))
C=['01    /    SEV 03', '01    /    轿厢与导索', '01   偏轴装配坞 · 输送桥与机械臂', '01   破损外环与内侧货运坞', '02    /    发射塔与弹射架', '02    /    爬升环与张索', '02   环形泊区 · 月台与导向架', '02   连接桥与中轴', '03    /    喷口照明', '03    /    地球', '03   分叉轮辐 · 外露拉索与接合部', '03   灼烧和解体', '04    /    邻轨受损轿厢', '04   外廊 · 受损检修区', '04   采光翼 · 分区散热面', '04  /  平台下视 · 六段烟道和维修场', '05    /    断裂舱段与碎片', '05   双联装配船坞与负载分配架', '05   配重塔 · 收发机与遥测阵列', '06    /    应急无人机', '06   缆端检修井与外舱收放机构', '07    /    磁力驱动与沿索灯', '08    /    轨道故障与应急照明', '08   /   天港 · 轨道缆索锚站', '10   /   远地海上锚座', '11   /   前景 · 解体抛射带', '12    /    沿海重工区 · 组装与开挖', '13    /    断缆抢修编队', '14    /    进场 · 回收作业', '15  /  03 导索制动 · 锁钳与压力销', '15B  /  08 主环 · 03 检修泊位与测距头', '16   /   天港 · 上甲板与配重段', '17    /    星港救援 · 上行航道与回收艇', '18   /   XV · 轨道港分段设备与冷却回路', '19   /   XV · 北侧接泊座与压力防护', '20   /   XV · 事故段工作灯与地球弧光', '21   /   XV · 08 中继鼓与检修机构', 'SEV 03  ·  轨道轿厢', 'SEV 07  /  邻轨失压轿厢', 'XIII / 中间环 · 空心走道与测距标', 'XIII / 分流环 · 双圈三角桁架与中心鼓', 'XIII / 长距段 桁架', 'XIII / 长距段 走道', '三座主塔与十二组发射塔', '主索鞍 · 单层', '主索鞍 · 双层', '伴飞残片群 00', '伴飞残片群 01', '伴飞残片群 02', '伴飞残片群 03', '伴飞残片群 04', '加注臂 / 回收姿态', '回收区  /  断裂的环形舱段', '外围  /  斜拉锚座与近景支架', '天港 / 轮舱 0.0', '天港 / 轮舱 0.1', '天港 / 轮舱 0.2', '天港 / 轮舱 0.3', '天港 / 轮舱 1.0', '天港 / 轮舱 1.1', '天港 / 轮舱 1.2', '天港 / 轮舱 1.3', '天港 / 轮舱 2.0', '天港 / 轮舱 2.1', '天港 / 轮舱 2.2', '天港 / 轮舱 2.3', '弹射塔 / 滑道与承重框架', '救援  /  双尾梁轨道巡检机', '散件  /  受损电池阵', '散件  /  折断支架', '散件  /  撕裂隔热毯', '散件  /  泄压罐', '海上平台及外侧锚固', '环形连桥与导索', '破碎环舱 / 太阳翼散架', '破碎环舱 / 气密区段', '脱落的热控板 • 前奏', '装配艇 • 近距回收', '辅助设施  /  低温管线与检修步道', '近景漂移残骸  /  撕断的中空箱桁架', '近景漂移残骸  /  撕裂的电池翼', '近景漂移残骸  /  贮箱破片与阀组', '近景漂移残骸  /  隔热蒙皮与散热器', '远端  /  外环与能源区解体', '远航港务  /  拖曳无人机', '锚站 / 光伏翼', '锚站 / 输送桁架 0', '锚站 / 输送桁架 1', '锚站 / 输送桁架 2']
def col(id_):
 return B.data.collections[C[id_]]
def frame(s,t):
 B.context.window.scene=s
 s.frame_set(int(t)+int(s.get('preroll_shift',0)));B.context.view_layer.update()
def studio(scene,method,proof):
 r=scene.render;r.engine='CYCLES'
 scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.
 cpu=method.startswith('cpu') or os.getenv('ATLAS_CPU')=='1'
 if cpu:
  scene.cycles.device='CPU';r.threads_mode='FIXED';r.threads=int(os.getenv('ATLAS_THREADS','3'))
 else:
  prepare_gpu(scene)
 r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER'
 r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16';r.image_settings.exr_codec='ZIP'
 r.resolution_percentage=100;r.use_motion_blur=False;r.film_transparent=True
 r.use_persistent_data=False;r.use_border=False
 lay=scene.view_layers[0]
 lay.use_pass_z=True;lay.use_pass_normal=True
 scene.cycles.samples=3 if cpu else 13 if proof else 249
 scene.cycles.use_adaptive_sampling=not proof
 scene.cycles.use_denoising=False;scene.cycles.use_preview_denoising=False
 scene.cycles.max_bounces=1 if proof else 5
 scene.cycles.diffuse_bounces=1 if proof else 3
 scene.cycles.glossy_bounces=1 if proof else 3
 scene.cycles.adaptive_threshold=.046 if proof else .0108
 scene.cycles.adaptive_min_samples=5 if proof else 86
 scene.cycles.sample_clamp_indirect=9.
 sky=B.data.worlds.new('XVI   Studio cyc');sky.use_nodes=True
 scene.world=sky
 n=sky.node_tree.nodes.get('Background')
 n.inputs[0].default_value=(.218,.255,.3,1.)
 n.inputs[1].default_value=.694
def sun(scene,tag,az,e,col,diameter):
 l=B.data.lights.new(tag,'SUN');l.energy=e;l.angle=math.radians(diameter);l.color=col
 ob=B.data.objects.new(tag,l);scene.collection.objects.link(ob)
 ob.location=az*390.;ob.rotation_euler=(-az).to_track_quat('-Z','Y').to_euler()
 return ob
def head(scene,spec,method,proof):
 target=V(spec['at']);normal=V(spec['direction']).normalized()
 vert=V(spec['up']).normalized()
 right=vert.cross(normal).normalized();vert=normal.cross(right).normalized()
 r=Mat.Rotation(math.radians(spec['roll']),3,normal)
 right,vert=r@right,r@vert
 basis=Mat([right,vert,normal]).transposed()
 # Fit all directly visible hull vertices including the offset assembly wheel.
 # Sensor placement is baked into the metadata used for the callouts.
 if spec['key'] in ['station','stationrise','stationtop','stationface','rescue','rescue2','tug','inspect','explode','skid','saddle','junction','half','pan','underside','seven']:
  points=[]
  dg=B.context.evaluated_depsgraph_get()
  for item in dg.object_instances:
   obj=item.object
   if obj.type!='MESH' or not len(obj.data.vertices) or obj.hide_render:continue
   m=item.matrix_world.copy()
   inv=basis.transposed()@(m.translation-target)
   p=np.empty((len(obj.data.vertices),3),'f')
   obj.data.vertices.foreach_get('co',p.ravel())
   pts=p@np.array((basis.transposed()@m.to_3x3()).transposed(),dtype='f')+np.array(inv,dtype='f')
   points.append((np.min(pts,axis=0),np.max(pts,axis=0)))
  lo,hi=np.min(np.array(points)[:,0],axis=0),np.max(np.array(points)[:,1],axis=0)
  pad=1.135 if spec['key'].startswith('station') else 1.107
  span=pad*max(float(hi[0]-lo[0]),float(hi[1]-lo[1])*spec['aspect'])
  centre=(lo+hi)*.5
  target+=right*centre.item(0)+vert*centre.item(1)
  spec=dict(spec,span=span,at=list(target))
  print('ENVELOPE',spec['key'],lo.round(2),hi.round(2),round(span,2),'m',flush=True)
 data=B.data.cameras.new('XVI • '+spec['key'])
 cam=B.data.objects.new('XVI • '+spec['key'],data)
 scene.collection.objects.link(cam)
 scene.camera=cam;data.sensor_fit='HORIZONTAL';data.sensor_width=36.;data.clip_start=.01;data.clip_end=100000.
 if spec['lens']:
  data.type='PERSP';data.lens=spec['lens']
  distance=(spec['span']*spec['lens']/36.)
 else:
  data.type='ORTHO';data.ortho_scale=spec['span']
  distance=spec['distance'] or max(41.,spec['span']*2.55)
 cam.matrix_world=Mat.Translation(target+normal*distance)@basis.to_4x4()
 data.dof.use_dof=False
 # broad cool fill, narrow warm key and a skimming specular strip
 sun(scene,'key',basis@V((-.576,.972,.973)),3.43,(1.,.958,.897),12.3)
 sun(scene,'return',basis@V((.9,-.58,.535)),.755,(.737,.856,1.),24.)
 sun(scene,'rim',basis@V((.852,.384,-.412)),4.15,(.812,.923,1.),6.3)
 sun(scene,'lower',basis@V((-.91,-.4,-.819)),1.08,(1.,.783,.592),6.1)
 scene.render.resolution_x=w=int(os.getenv('ATLAS_WIDTH',420 if method.startswith('cpu') else 875 if proof else spec['size']))
 scene.render.resolution_y=h=int(round(w/spec['aspect']))
 B.context.view_layer.update()
 return dict(eye=list(cam.matrix_world.translation),basis=[list(x) for x in basis],dist=distance,w=w,h=h,**spec)
def spawn(stage,o,m,name=None):
 q=o.copy();q.animation_data_clear()
 q.name='Art   / '+(name or o.name)
 q.parent=None
 q.delta_location=(0.,0.,0.);q.delta_rotation_euler=(0.,0.,0.);q.delta_rotation_quaternion=(1.,0.,0.,0.)
 q.delta_scale=(1.,1.,1.)
 q.hide_render=False;q.hide_viewport=False
 for constraint in list(q.constraints):q.constraints.remove(constraint)
 stage.collection.objects.link(q);q.matrix_world=m
 return q
def expand(stage):
 # Separate genuine assembly meshes. Each disconnected pod receives one rigid offset.
 for o in list(col(37).all_objects):
  if not o or o.hide_render:continue
  m=o.matrix_world.copy()
  if o.type=='FONT':
   c=m.translation
   if abs(c.x)>16.:v=V((math.copysign(8.35,c.x),math.copysign(5.96,c.y),.0))
   elif c.z>6.7:v=V((0.,0.,8.25))
   else:v=V()
   spawn(stage,o,Mat.Translation(v)@m)
   continue
  if o.type!='MESH':continue
  i=int(o.name[:2]);offsets={35:8.25,12:-6.81,13:-6.81,18:-6.81,14:-13.81,15:-13.81,29:-6.81}
  v=V((0,0,offsets.get(i,.0)))
  ob=spawn(stage,o,Mat.Translation(v)@m)
  if i not in [5,6,7,8,9,10,11,19,20,30,31,36,37,40]:continue
  ob.data=ob.data.copy();mesh=ob.data
  n=len(mesh.vertices);points=np.empty((n,3),'f')
  mesh.vertices.foreach_get('co',points.ravel())
  links=np.empty((len(mesh.edges),2),'i')
  mesh.edges.foreach_get('vertices',links.ravel())
  # Find connected solids, including detached clips and heat tiles.
  ids=np.arange(n,dtype='i')
  u,v=links.T
  for _ in range(154):
   p=ids.copy()
   np.minimum.at(ids,u,p[v]);np.minimum.at(ids,v,p[u]);ids=ids[ids]
   if np.array_equal(ids,p):break
  counts=np.maximum(1,np.bincount(ids,minlength=n))
  mx,my=[(np.bincount(ids,weights=x,minlength=n)/counts)[ids] for x in points[:,:2].T]
  keep=((abs(mx)>14.5)&(abs(my)>6.45))
  if i in (5,6,7,8,9,10,11,20,30,31,36,40):keep[:]=True
  points[:,0]+=np.sign(mx)*8.35*keep
  points[:,1]+=np.sign(my)*5.96*keep
  mesh.vertices.foreach_set('co',points.ravel());mesh.update()
def place(scene,spec):
 group=spec['which']
 donor=PAD if group=='launch' else A
 frame(donor,19 if group=='launch' else spec.get('frame',265))
 source={'car':[37],'wreck':[38],'rim':[40],'light':[39],'saddle':[45],'rescue':[77],'inspect':[67],'tug':[84],
         'terminal':[23,31,33,34,35],'launch':[1,4,15],
         'hold':[0,5,21,29,30,36],'rig':[29]}
 if group=='expanded':expand(scene)
 else:
  seen=set()
  for id_ in source[group]:
   for ob in list(col(id_).all_objects):
    if not ob or ob.hide_render or ob.name in seen:continue
    if ob.type not in ('MESH','CURVE','FONT') and not ob.instance_collection:continue
    if group=='rig' and not (ob.name.startswith('夹瓦 2 /') or ob.name.endswith('阀 2')):continue
    if group=='hold':
     if ob.name.startswith('R13') and ob.name!='R13 08':continue
    seen.add(ob.name)
    spawn(scene,ob,ob.matrix_world.copy())
 B.context.window.scene=scene
 scene.frame_set(1);B.context.view_layer.update()
def take(spec,out,method):
 name=spec['key'];file=out/(name+'.exr')
 if file.is_file() and file.with_suffix('.json').is_file() and not os.getenv('ATLAS_FORCE'):return
 if (M/'hold16.txt').exists():raise RuntimeError('User hold')
 proof=method!='print'
 scene=B.data.scenes.new('ATLAS    /   '+name)
 B.context.window.scene=scene
 studio(scene,method,proof)
 place(scene,spec)
 meta=head(scene,spec,method,proof)
 if not proof and name in ('station','stationtop','stationrise','junction','rimtop','pan','explode'):
  scene.cycles.samples=304;scene.cycles.adaptive_min_samples=98
 if not proof and os.environ.get('ATLAS_SPP'):
  scene.cycles.adaptive_min_samples=max(4,min(20,int(os.environ['ATLAS_SPP'])//3))
  scene.cycles.samples=int(os.environ['ATLAS_SPP'])
  scene.cycles.adaptive_min_samples=min(scene.cycles.adaptive_min_samples,scene.cycles.samples)
 scene.render.filepath=str(file)
 print('GALLERY',name,meta['w'],meta['h'],len(scene.objects),'assembly objects',flush=True)
 ts=time.monotonic()
 B.ops.render.render(write_still=True,scene=scene.name)
 meta['bytes']=file.stat().st_size;meta['sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
 seal(file.with_suffix('.json'),meta);idle(ts)
 print('READBACK',name,round(time.monotonic()-ts,3),flush=True)
 B.context.window.scene=A
 # Only disposable duplicates are unlinked. Artist data is never saved over.
 for ob in list(scene.collection.objects):
  B.data.objects.remove(ob,do_unlink=True)
 B.data.scenes.remove(scene)
def run(method,*args):
 out=M/'atlas'/method;out.mkdir(exist_ok=True,parents=True)
 for name in list(args) or order():take(view[name],out,method)
 print('GALLERY READY',method,flush=True)
if __name__=='__main__':run(*sys.argv[sys.argv.index('--')+1:])
