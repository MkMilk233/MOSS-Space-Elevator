"""Matched maquette unit. Blender -b <chase> -P clay16.py -- proof|film
External proxies, electric lighting, planet and emissive glyphs are excluded from clay.
Frame names use film time starting at 0, including both reversible inserts.
"""
import bpy as b,sys,os,time,json,math,hashlib
from pathlib import Path
from mathutils import Vector as V
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
C=Path(os.environ.get('SEV13_CACHE',D))
def prepare_gpu(s):
 if os.getenv('SEV_FORCE_CPU'):
  s.cycles.device='CPU';return
 if os.getenv('SEV_HIP_NAME'):
  from hip15 import enable
  enable(s)
 else:
  p=b.context.preferences.addons['cycles'].preferences
  p.compute_device_type='OPTIX';p.get_devices()
  for d in p.devices:d.use=d.type=='OPTIX'
  assert any(d.use for d in p.devices)
  s.cycles.device='GPU'
def override(s,exp=1.,contrast=1.):
 from math import radians
 b.context.window.scene=s
 m=b.data.materials.new('XVI / Chalk • clay inspection');m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(.672,.695,.713,1.)
 p.inputs['Roughness'].default_value=.71
 p.inputs['Specular IOR Level'].default_value=.186
 s.view_layers[0].material_override=m
 for o in s.objects:
  if o.type=='LIGHT' or o.name.startswith('地球  /  R'):o.hide_render=True
 # Direct occlusion comes from the same geometry and instances as the finish.
 sky=b.data.worlds.new('XVI / cool studio')
 s.world=sky;sky.use_nodes=True
 N,L=sky.node_tree.nodes,sky.node_tree.links
 a=N.get('Background');a.inputs[0].default_value=(.328*exp,.382*exp,.46*exp,1.)
 z=N.new('ShaderNodeLightPath')
 mix=N.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.335*exp,.384*exp,.449*exp,1.)
 mix.inputs[2].default_value=(.025,.039,.057,1.)
 L.new(z.outputs['Is Camera Ray'],mix.inputs[0]);L.new(mix.outputs[0],a.inputs[0])
 def sun(name,vec,r,energy,color):
  light=b.data.lights.new(name,'SUN');light.angle=radians(r)
  light.energy=energy*contrast;light.color=color;light.use_shadow=True
  ob=b.data.objects.new(name,light);s.collection.objects.link(ob)
  ob.location=V(vec)*170
  ob.rotation_euler=(-V(vec)).to_track_quat('-Z','Y').to_euler()
 sun('Key',(.65,-.86,1.55),10.5,2.15,(1.,.945,.865))
 sun('Strip',(-.525,.796,.14),3.9,1.32,(.87,.916,1.))
 sun('Bounce',(-.853,-.254,-.984),21.3,.55,(.88,.946,1.))
 return m
def setup(s,w,proof):
 b.context.window.scene=s;s.render.engine='CYCLES'
 prepare_gpu(s); override(s,.68,1.035)
 s.render.image_settings.media_type='IMAGE'
 s.render.image_settings.file_format='OPEN_EXR'
 s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16';s.render.image_settings.exr_codec='PIZ'
 s.render.resolution_percentage=100;s.render.resolution_x=w;s.render.resolution_y=round(w*16/9) if s.get('XVI_PHONE') else round(w*.45)
 s.render.use_persistent_data=True
 s.render.film_transparent=False
 s.render.use_motion_blur=True
 s.cycles.use_denoising=False
 s.cycles.use_preview_denoising=False;s.cycles.use_adaptive_sampling=True
 s.cycles.adaptive_threshold=.027 if proof else .022
 s.cycles.adaptive_min_samples=22 if proof else 32;s.cycles.max_bounces=1
 s.cycles.samples=48 if proof else 94
 s.view_layers[0].use_pass_z=False
 if s.animation_data and s.animation_data.action:
  for layer in s.animation_data.action.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for fc in bag.fcurves:
      if fc.data_path=='render.motion_blur_shutter':fc.mute=True
 if s.camera.data.dof.use_dof:s.camera.data.dof.use_dof=False
 return s.camera
def shot(i):
 k='B' if i<96 else 'A'
 f=i+1 if k=='B' else i-167
 feed=(26<=i<80 or 249<=i<313)
 return k,f,feed
def take(i,first,w,proof,root):
 k,n,feed=shot(i)
 seq=first[k]
 s=seq[0]
 if len(seq)==1:seq.append(setup(s,w,proof))
 b.context.window.scene=s
 if (root/f'{i:04d}.json').exists() and (root/f'{i:04d}.exr').exists():return
 s.frame_set(n+int(s.get('preroll_shift',0)))
 cam=(b.data.objects[s['D4V']] if s.get('XVI_PHONE') else next(o for o in s.objects if o.name=='CAM  /  D4-'+k)) if feed else seq[1]
 cam.data.dof.use_dof=False;s.camera=cam
 from timing import shutter
 # Half the show shutter for clay, enough to read a bevel during a close crossing.
 dur=(.289 if feed else shutter(k,n))*.47
 s.render.motion_blur_shutter=dur
 b.context.view_layer.update()
 data=dict(i=i,k=k,n=n,feed=feed,w=w,h=s.render.resolution_y,shutter=dur,eye=list(cam.matrix_world.translation),basis=[list(r) for r in cam.matrix_world.to_3x3()],lens=cam.data.lens)
 dest=root/f'{i:04d}.exr'
 s.render.filepath=str(dest)
 print('MAQUETTE',i,k,n,feed,flush=True)
 t=time.monotonic()
 b.ops.render.render(write_still=True,scene=s.name)
 data['bytes']=dest.stat().st_size
 data['sha256']=hashlib.sha256(dest.read_bytes()).hexdigest()
 tmp=dest.with_suffix('.json.part')
 tmp.write_text(json.dumps(data),encoding='utf8')
 tmp.replace(dest.with_suffix('.json'))
 from negative15 import idle
 idle(t)
 print('READY',i,round(time.monotonic()-t,2),flush=True)
def main():
 mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
 proof=mode.startswith('proof')
 root=C/mode;root.mkdir(exist_ok=True,parents=True)
 tall=any(s.get('XVI_PHONE') for s in b.data.scenes)
 w=int(os.getenv('CLAY_WIDTH',(540 if proof else 1440) if tall else (1280 if proof else 3840)))
 if tall:assert w%9==0
 # Remove keyed practicals before adding the maquette rig. Run in memory only.
 for ob in list(b.data.objects):
  if ob.type=='LIGHT':b.data.objects.remove(ob,do_unlink=True)
 first={k:[next(s for s in b.data.scenes if s.name.startswith(prefix))] for k,prefix in [('B','02'),('A','01')]}
 steps=[0,21,38,69,77,96,152,188,210,251,271,290,303,350,394,494,536,546,577,611,640,647] if proof else list(range(648))
 if os.getenv('STEPS'):steps=list(map(int,os.environ['STEPS'].split(',')))
 for i in steps:
  if (C.parent/'hold.txt').exists():raise RuntimeError('Render requested hold')
  take(i,first,w,proof,root)
 print('CLAY FINISHED',mode,len(steps),flush=True)
if __name__=='__main__':main()
