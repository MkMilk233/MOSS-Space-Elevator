"""Independent D4 depth sample at shutter centre, when motion sampling returns a
nonpositive range away from the fixed mounting rail. Never touch a beauty layer.
Call from the render script, or run directly with the directory of the plate set.
"""
from pathlib import Path
import os,sys,json,hashlib,time
import numpy as np
D=Path(__file__).parent.resolve()
sys.path.insert(0,str(D))
def depth(p):
 import OpenEXR
 with OpenEXR.File(str(p))as f:
  z=next(iter(f.channels(1).values())).pixels.copy()
 assert np.isfinite(z).all()
 return z
def prepare(root,ids=None):
 import cv2,OpenEXR
 cv2.setNumThreads(1)
 if hasattr(OpenEXR,'set_global_thread_count'):OpenEXR.set_global_thread_count(2)
 d=root/'gatez16';r=root/'plates';d.mkdir(exist_ok=True)
 still=depth(r/'solid_A097.exr')
 assert still.min()>0.
 fixed=cv2.erode(still,np.ones((5,5),'u1'))<7.8
 jobs={}
 for f in sorted(r.glob('aux_A???.exr')):
  if ids is not None and f.stem not in ids:continue
  z=depth(f)
  bad=(z<=0.)&~fixed
  if np.any(bad):
   rec=json.loads(f.with_suffix('.json').read_text('utf8'))
   assert z.shape==still.shape and rec['frame']==int(f.stem[-3:])
   jobs[f.stem]=[rec['sha256'],int(bad.sum())]
 assert ids is None or all((r/(s+'.exr')).is_file()for s in ids)
 plan=d/'plan.json'
 plan.write_text(json.dumps(jobs),encoding='utf8')
 print('D4 DEPTH PLAN',len(jobs),'independent plates',sum(n for _,n in jobs.values()),'pixels',flush=True)
 return plan,bool(jobs)
def shoot(plan):
 import bpy as B
 from mathutils import Matrix
 from retake16 import tune
 from negative15 import idle
 from persist14 import seal
 folder=plan.parent
 shots=json.loads(plan.read_text('utf8'))
 if not shots:return
 s=next(x for x in B.data.scenes if x.name.startswith('01'));B.context.window.scene=s
 for marker in list(s.timeline_markers):
  if marker.camera:s.timeline_markers.remove(marker)
 s.camera=B.data.objects[s['D4V']] if s.get('XVI_PHONE') else B.data.objects['CAM  /  D4-A']
 cam=s.camera
 for label,(digest,cnt) in shots.items():
  src=folder.parent/'plates'/(label+'.json')
  data=json.loads(src.read_text('utf8'))
  assert data['sha256']==digest
  out=folder/(label+'.exr')
  if out.is_file() and out.with_suffix('.json').is_file():
   meta=json.loads(out.with_suffix('.json').read_text('utf8'))
   if meta['input']==digest and meta['sha256']==hashlib.sha256(out.read_bytes()).hexdigest():continue
  w,h=data.get('gate',[3840,1728])
  tune(s,'A',w,h)
  s.render.use_motion_blur=False
  s.render.use_persistent_data=False
  s.render.use_crop_to_border=False;s.render.use_border=False
  s.render.film_transparent=False
  s.cycles.samples=1;s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=False;s.cycles.max_bounces=0
  s.frame_set(int(data['frame'])+int(s.get('preroll_shift',0)))
  B.context.view_layer.update()
  if os.getenv('XVI_POD_TRIAL')=='1':
   v=Matrix(data['basis']).to_4x4();v.translation=cam.matrix_world.translation.copy()
   cam.matrix_world=v;cam.data.lens=float(data['lens'])
   B.context.view_layer.update()
  for q,r in [('eye',cam.matrix_world.translation),('basis',cam.matrix_world.to_3x3()),('lens',cam.data.lens)]:
   error=np.max(abs(np.array(r)-data[q]))
   assert error<(.009 if q=='eye'else .00021),(label,q,error)
  s.render.filepath=str(out);t=time.monotonic()
  B.ops.render.render(write_still=True,scene=s.name)
  record={'n':data['frame'],'pixels':cnt,'input':digest,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
  seal(out.with_suffix('.json'),record);idle(t)
  print('RE-EXPOSED',label,cnt,flush=True)
def replace(path,z,mask):
 f=path.parent.parent/'gatez16'/path.name
 ref=json.loads(path.with_suffix('.json').read_text('utf8'));pair=json.loads(f.with_suffix('.json').read_text('utf8'))
 assert pair['input']==ref['sha256'] and pair['sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
 q=depth(f)
 assert q.shape==z.shape and int(mask.sum())==pair['pixels'] and q[mask].min()>0
 z[mask]=q[mask]
if __name__=='__main__':
 if '--'in sys.argv:shoot(Path(sys.argv[sys.argv.index('--')+1]))
 else:prepare(Path(sys.argv[1]))
