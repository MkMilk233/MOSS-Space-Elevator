"""Optional independent lens-depth exposure on a reference backend.
Pass one (the Z ray) uses the exact motion, aperture, sample sequence and seed of the
full exposure. It never replaces the beauty layer. The original plates stay immutable.
blender -b chase16.blend -t 3 --python-exit-code 1 -P optical16.py -- -71 290
"""
import bpy as B
import sys,os,json,time,shutil,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from negative15 import expose,idle
from persist14 import publish,pending
C=Path(os.environ.get('SEV13_CACHE',D))
args=sys.argv[sys.argv.index('--')+1:]
pilot=args[0]=='pilot'
if pilot:
 series=[-71,-70,-69,-34,0,17,43,84,158,180,224,273]
else:
 lo,hi=map(int,args[:2]);assert -71<=lo<=hi<=480
 series=list(range(lo,hi+1))
if os.getenv('STEPS'):series=[int(n) for n in os.environ['STEPS'].split(',')]
center=os.getenv('XVI_CENTER_Z')=='1'
folder=C/('zpilot'if pilot else 'lens_static' if center else 'lens')
folder.mkdir(parents=True,exist_ok=True)
s=next(i for i in B.data.scenes if i.name.startswith('01'))
B.context.window.scene=s
camera=s.camera
cabin=next(o for o in s.objects if o.instance_collection and o.instance_collection.name.startswith('SEV 03'))
engine='CPU'
try:
 prefs=B.context.preferences.addons['cycles'].preferences
 prefs.compute_device_type='OPTIX';prefs.get_devices()
 for dev in prefs.devices:dev.use=dev.type=='OPTIX'and not os.getenv('SEV_FORCE_CPU')
 if any(dev.use for dev in prefs.devices):engine='OPTIX'
except Exception:pass
s.cycles.device='GPU' if engine=='OPTIX'else 'CPU'
s.render.resolution_percentage=100
tall=bool(s.get('XVI_PHONE')) or os.getenv('XVI_MODE')=='mobile'
s.render.resolution_x=1440 if tall else 3840
s.render.resolution_y=2560 if tall else 1728
settings=s.render.image_settings
settings.media_type='MULTI_LAYER_IMAGE'
settings.file_format='OPEN_EXR_MULTILAYER'
settings.color_depth='16'
settings.exr_codec='PIZ'
s.view_layers[0].use_pass_z=True
s.cycles.use_adaptive_sampling=True
s.cycles.use_sample_subset=True
s.cycles.sample_offset=0;s.cycles.sample_subset_length=1
print('DEPTH CAMERA',engine,camera.name,series[:2],series[-1],flush=True)
if '--test' in args:series=series[:3]+series[-2:]
split=False
for n in series:
 if n>=291 and not split:
  import traffic14
  traffic14.background(s);split=True
 name='pre_A%03d'%(n+72)if n<=0 else 'film_A%03d'%n
 dest=folder/(name+'.exr')
 hdr=dest.with_suffix('.json')
 source=C/'plates'/(name+'.json')
 if hdr.exists()and dest.exists():
  keep=json.loads(hdr.read_text(encoding='utf-8-sig'))
  if dest.stat().st_size==keep['bytes'] and ('input' not in keep or (keep['input']==json.loads(source.read_text(encoding='utf-8-sig'))['sha256'] and keep['sha256']==hashlib.sha256(dest.read_bytes()).hexdigest())):continue
 if shutil.disk_usage(C).free<28*(1<<30):raise RuntimeError('Check available working space')
 t=time.monotonic()
 s.render.use_persistent_data=False
 s.frame_set(n+int(s.get('preroll_shift',0)))
 camera=s.camera
 expose(s,n,'',0)
 B.context.view_layer.update()
 assert s.render.use_motion_blur and camera==s.camera and camera.data.dof.use_dof
 if center:s.render.use_motion_blur=False
 assert s.cycles.sample_offset==0 and s.cycles.sample_subset_length==1 and s.cycles.use_sample_subset
 info=dict(backend=engine,gate=[s.render.resolution_x,s.render.resolution_y],samples=s.cycles.samples,count=s.cycles.sample_subset_length,offset=s.cycles.sample_offset,
           scene='A',shot=n,shutter=s.render.motion_blur_shutter,focus=camera.data.dof.focus_distance,
           aperture=camera.data.dof.aperture_fstop,eye=list(camera.matrix_world.translation),
           basis=[list(row)for row in camera.matrix_world.to_3x3()],lens=camera.data.lens,origin=list(cabin.matrix_world.translation))
 tmp=pending(dest)
 s.render.filepath=str(tmp)
 B.ops.render.render(write_still=True,scene=s.name)
 assert tmp.stat().st_size>1000000 and not hdr.is_symlink()
 info['bytes']=tmp.stat().st_size
 if center:
  info['frozen']=True
  s.render.use_motion_blur=True
 if (tall or center or os.getenv('XVI_PATCH_Z')) and source.is_file():
  origin=json.loads(source.read_text(encoding='utf-8-sig'))
  assert origin['ns']==info['samples'],name
  info.update(input=origin['sha256'],sha256=hashlib.sha256(tmp.read_bytes()).hexdigest(),invalid_only=True)
 j=pending(hdr);j.write_text(json.dumps(info),encoding='utf8')
 publish(tmp,dest);publish(j,hdr)
 print('LENS RAY',name,engine,info['bytes'],flush=True)
 idle(t)
print('LENS DONE',len(series),flush=True)
