"""Portable exposure unit. Open native scene, preserve animation, record EXR + camera.
Runs under Blender 5.1 with scripts disabled except for this explicit entry point.
"""
from pathlib import Path
import os,sys,hashlib,json,time,gzip,bpy as b,numpy as np
from mathutils import Vector as V
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from retake16 import tune
from coverage16 import M,hidename,label,show,isfeed
from negative15 import expose,idle
from persist14 import seal
from timing import source
from tumble16 import nozzles
def shutter_curves(s):
 if not s.animation_data or not s.animation_data.action:return
 for layer in s.animation_data.action.layers:
  for strip in layer.strips:
   for slot in strip.channelbags:
    for f in slot.fcurves:
     if f.data_path=='render.motion_blur_shutter':yield f
def pose(camera,seq,feed,solid):
 if feed:
  cam=b.data.objects[seq['D4V']]if camera=='mobile'else b.data.objects['CAM  /  '+feed]
  seq.camera=cam
  seq.render.motion_blur_shutter=.289
 else:cam=seq.camera
 seq.render.use_motion_blur=not solid
 b.context.view_layer.update()
 return cam
def main(camera,request):
 with gzip.open(D/'camera16.json.gz','rt',encoding='utf8')as file:notes=json.load(file)
 probe=os.getenv('XVI_INSPECT')=='1';tested={}
 plan=json.loads(Path(request).read_text('utf-8-sig'))
 assert all(t in notes['main']or t=='solid_A097'for t in plan)
 root=M/'plates';root.mkdir(exist_ok=True,parents=True)
 tall=camera=='mobile';w,h=(1440,2560)if tall else(3840,1728)
 for k,sc in [('B','02'),('A','01')]:
  seq=next(s for s in b.data.scenes if s.name.startswith(sc))
  b.context.window.scene=seq
  lamp=tune(seq,k,w,h)
  cabin=next(o for o in seq.objects if o.instance_collection and o.instance_collection.name.startswith('SEV 03'))
  r=seq.render
  r.use_border=False;r.use_crop_to_border=False;r.film_transparent=False;r.use_persistent_data=False
  fleet=False
  for alt in (False,True):
   if alt:
    # A bound camera marker can retake control during shutter evaluation.
    # For these last passes only the physical D4 head is used.
    for marker in list(seq.timeline_markers):
     if marker.camera:seq.timeline_markers.remove(marker)
   for curve in shutter_curves(seq):curve.mute=alt
   for name in plan:
    if name[-4]!=k or name.startswith(('aux_','solid_'))!=alt:continue
    path=root/(name+'.exr')
    if not probe and path.exists()and path.with_suffix('.json').exists():
     meta=json.loads(path.with_suffix('.json').read_text('utf8'))
     assert meta['sha256']==hashlib.sha256(path.read_bytes()).hexdigest(),path
     continue
    assert not path.exists() or path.stat().st_nlink==1
    n=int(name[-3:])-(72 if name.startswith('pre_')else 0)
    solid=name.startswith('solid_')
    feed=('D4-'+k) if alt else ''
    if k=='A'and n>=291 and not fleet:
     from traffic14 import background
     background(seq);fleet=True
    base='chase' if tall else camera
    source_name=name if not solid else 'aux_A097'
    meta=notes[base].get(source_name,notes['main'][source_name]).copy()
    seq.frame_set(n+int(seq.get('preroll_shift',0)))
    cam=pose(camera,seq,feed,solid)
    if camera=='haven' and k=='A' and not alt:
     assert (cam.name!=seq['XV_MAIN'])==(n>=421),(n,cam.name)
    assert abs(meta['source']-source(k,n))<1.e-5
    if k=='A':
     expose(seq,n,feed)
     rock=next(o for o in seq.objects if o.get('rupture'))
     meta['wreck']=list(rock.matrix_world.translation)
     meta['vents']=[list(rock.matrix_world@V(q))for q in nozzles]
     meta['planetCentre']=list(b.data.objects['地球  /  R 6371 km'].matrix_world.translation)
     if n>=327:meta['cutaway14']=True
    elif tall:
     seq.cycles.samples=136 if alt else 156
     seq.cycles.adaptive_min_samples=36 if alt else 52
     seq.cycles.adaptive_threshold=.021
    seq.cycles.use_adaptive_sampling=not solid
    if solid:seq.cycles.samples=1
    if probe:old=meta.copy()
    if tall:meta.update(handset=True,gateRatio16=float(meta['lens']/cam.data.lens))
    meta.update(gate=[w,h],eye=list(cam.matrix_world.translation),origin=list(cabin.matrix_world.translation),
                basis=[list(v)for v in cam.matrix_world.to_3x3()],lens=cam.data.lens,focus=cam.data.dof.focus_distance,
                ns=int(seq.cycles.samples),shutter=r.motion_blur_shutter,feed=feed,solid=solid,XVI=True)
    if probe:
     eps={'eye':2.,'origin':2.,'shutter':.0002,'focus':3.}
     if not tall:eps.update(lens=.0003,basis=.0004)
     for field,tol in eps.items():
      error=float(abs(np.array(old[field])-np.array(meta[field])).max())
      assert error<tol,(name,field,error)
     if k=='A':
      from flightclock16 import subframe
      from tumble16 import apply
      h,v=subframe(n)
      assert abs(h-meta['origin'][2])<.009,(name,h,meta['origin'])
      if 'wreck'in meta:
       cm=apply(meta.copy())
       assert np.linalg.norm(np.array(cm['wreck'])-meta['wreck'])<.09,(name,cm['wreck'],meta['wreck'])
       assert np.max(abs(np.array(cm['vents'])-meta['vents']))<.1,(name,cm['vents'],meta['vents'])
     tested[name]=dict(eye=meta['eye'],basis=meta['basis'],origin=meta['origin'],lens=meta['lens'],shutter=meta['shutter'])
     continue
    r.filepath=str(path)
    print('PLATE',name,seq.name,cam.name,flush=True)
    start=time.monotonic();b.ops.render.render(write_still=True,scene=seq.name)
    meta['bytes']=path.stat().st_size;meta['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    seal(path.with_suffix('.json'),meta)
    idle(start)
  for lamp_node,energy in lamp:lamp_node.inputs[1].default_value=energy
 if probe:
  assert len(tested)==len(plan)
  (M/'camera-check.json').write_text(json.dumps(tested),encoding='utf8')
  print('POSES OK',len(tested),flush=True)
 print('CAMERA WRAPPED',camera,len(plan),flush=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
