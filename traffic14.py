"""Physical 3D foreground passes. Transparent film records fractional pixel coverage
during the shutter; the Cycles Z pass records only one instant. Use one new Blender
process for this shot. Layer selection is temporary and never saved to the artist file.
blender -b scene.blend --python-exit-code 1 -P traffic14.py -- 3840 228 327 480
"""
import bpy as B,math,sys,os,json
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from rcs14 import positions
def group(s):return next(g for g in s.collection.children if g.name.startswith('17 '))
def flights(s):
 return [o for o in group(s).objects if o.instance_collection and o.get('lockstart')]
def background(s):
 # Leave the broken hatch and loose metal on the station pass.
 g=group(s)
 ff=flights(s)
 for o in list(g.objects):
  if o in ff or o.parent in ff:g.objects.unlink(o)
 B.context.view_layer.update()
def objects(s):
 # Link only the fleet, flight lamps and key lights to the camera's active layer.
 g=group(s);ff=flights(s)
 for o in list(g.objects):
  if o not in ff and o.parent not in ff:g.objects.unlink(o)
 # Keep the two physical cameras referenced by an ending cut, even if the
 # initial bounds pass is made before the camera change.
 heads={s.camera}|{m.camera for m in s.timeline_markers if m.camera}
 for node in heads:
  if node.name not in s.collection.objects:s.collection.objects.link(node)
 for coll in list(s.collection.children):
  if coll!=g:
   for o in coll.all_objects:
    if o.type=='LIGHT' and o.data.type in ('AREA','SUN') and not o.parent and o.name not in s.collection.objects:
     s.collection.objects.link(o)
   s.collection.children.unlink(coll)
 for o in list(s.collection.objects):
  if o not in heads and (o.type!='LIGHT' or o.parent):s.collection.objects.unlink(o)
 B.context.view_layer.update()
 assert len(flights(s))==4
 assert all(node.name in s.objects for node in heads)
 assert not any(o.type=='MESH'for o in s.objects)
 return ff
def bounds(s,ff,n,w,h):
 # On an editorial cut, both ends of this exposure use the same physical head.
 head=s.camera
 data=[]
 # Conservative enclosing radii of evaluated meshes plus DOF and motion margins.
 for o in ff:
  if o.hide_render:continue
  r=13.*max(o.scale)+.85
  if o.get('mark')==411:r=11.4*max(o.scale)+.44
  points=[]
  for k in (-.51,0.,.51):
   offset=k*s.render.motion_blur_shutter if k!=0 else 0.
   t=n+72+offset;s.frame_set(int(t),subframe=t%1)
   c=head;depth=c.data.lens*w/36.
   pt=c.matrix_world.inverted()@o.matrix_world.translation
   x,y,z=pt.x,pt.y,-pt.z
   if z+r<=c.data.clip_start:continue
   den=max(1.,z-r)
   u=w/2+x*depth/max(z,1.);v=h/2-y*depth/max(z,1.)
   rx=(1.+(x/max(z,1.))**2)**.5*r*depth/den+12.
   ry=(1.+(y/max(z,1.))**2)**.5*r*depth/den+12.
   # Dismiss objects strictly outside the frustum even if passing behind the eye.
   fx=18./c.data.lens;fy=(h/w)*fx
   if abs(x)>max(0.,z)*fx+r*(1.+fx*fx)**.5+.56 or abs(y)>max(0.,z)*fy+r*(1.+fy*fy)**.5+.56:continue
   points.append((u,v,z,rx,ry))
  if points:
   x0=max(0,math.floor(min(u-rx for u,v,z,rx,ry in points)))
   x1=min(w,math.ceil(max(u+rx for u,v,z,rx,ry in points)))
   y0=max(0,math.floor(min(v-ry for u,v,z,rx,ry in points)))
   y1=min(h,math.ceil(max(v+ry for u,v,z,rx,ry in points)))
   if x0>=x1 or y0>=y1:continue
   mid=points[len(points)//2]
   data.append(dict(mark=int(o.get('mark')),name=o.name,rect=[x0,y0,x1,y1],center=mid[:3],sweep=[points[-1][i]-points[0][i] for i in range(2)],radius=r))
 s.frame_set(n+72)
 return data
def render():
 w,aa,lo,hi=map(int,sys.argv[sys.argv.index('--')+1:])
 h=int(os.environ.get("XVI_HEIGHT",round(w*.45)))
 s=next(x for x in B.data.scenes if x.name.startswith('01'));B.context.window.scene=s
 root=Path(os.environ.get('SEV13_CACHE',D))/'flight';root.mkdir(exist_ok=True)
 s.frame_set(72+348)
 ff=objects(s)
 try:
  prefs=B.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for dev in prefs.devices:dev.use=dev.type=='OPTIX'
  gpu=any(dev.use for dev in prefs.devices)
 except Exception:gpu=False
 s.cycles.device='GPU' if gpu and not os.getenv('SEV_FORCE_CPU') else 'CPU'
 if os.getenv('SEV_HIP_NAME'):
  from hip15 import enable
  enable(s)
 s.cycles.samples=aa;s.cycles.max_bounces=3
 s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.012;s.cycles.adaptive_min_samples=min(aa,62)
 s.cycles.use_denoising=False;s.cycles.use_preview_denoising=False
 r=s.render;r.film_transparent=True;r.use_persistent_data=True
 r.use_motion_blur=True;r.use_border=True;r.use_crop_to_border=False
 r.resolution_percentage=100;r.resolution_x=w;r.resolution_y=h
 r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER'
 r.image_settings.color_depth='16';r.image_settings.exr_codec='ZIP'
 s.view_layers[0].use_pass_z=True
 frames=os.getenv('STEPS','')
 for n in ([int(num) for num in frames.split(',')] if frames else range(lo,hi+1)):
  stem=root/f'A{n:03d}'
  p=stem.with_suffix('.json');out=stem.with_suffix('.exr')
  if p.is_file() and (not json.loads(p.read_text(encoding='utf8'))['render'] or out.exists()):continue
  s.frame_set(72+n)
  cams=s.camera
  actors=bounds(s,ff,n,w,h)
  hdr=dict(frame=n,eye=list(cams.matrix_world.translation),basis=[list(x)for x in cams.matrix_world.to_3x3()],lens=cams.data.lens,shutter=r.motion_blur_shutter,render=bool(actors),actors=actors,size=[w,h],thrusters=positions(s,cams,n))
  if actors:
   x0,y0=map(min,zip(*(x['rect'][:2]for x in actors)))
   x1,y1=map(max,zip(*(x['rect'][2:]for x in actors)))
   r.border_min_x=0.;r.border_max_x=1.;r.border_min_y=0.;r.border_max_y=1.
   r.border_min_x=x0/w;r.border_max_x=x1/w;r.border_min_y=1.-y1/h;r.border_max_y=1.-y0/h
   r.filepath=str(out)
   assert not out.exists() or out.stat().st_nlink==1
   print('FLIGHT',n,len(actors),x0,y0,x1,y1,len(hdr['thrusters']),flush=True)
   import time
   from negative15 import idle
   start=time.monotonic()
   B.ops.render.render(write_still=True,scene=s.name)
   idle(start)
   assert out.is_file()
  from persist14 import seal
  seal(p,hdr,render=hdr['render'])
 print('FLIGHT DONE',lo,hi,flush=True)
if __name__=='__main__':render()
