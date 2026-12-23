"""Render the carriage and ring holds in the exact release shutter."""
from pathlib import Path
import os,sys,bpy as b,time,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
def emit(n,c,tree=None):
 m=tree or b.data.materials.new(n)
 m.use_nodes=True
 t=m.node_tree
 if not tree:t.nodes.clear()
 e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1.)
 out=next((a for a in t.nodes if a.type=='OUTPUT_MATERIAL'),None) or t.nodes.new('ShaderNodeOutputMaterial')
 t.links.new(e.outputs[0],out.inputs[0])
 return m,e
def materials(s):
 mb=emit('BLACK',(0.,0.,0.))[0];mg=emit('CAR',(0.,1.,0.))[0];mr=emit('STRUCTURE',(1.,0.,0.))[0];mw=emit('GUIDES',(1.,0.,1.))[0]
 grp=lambda n:next(a for a in b.data.collections if a.name.startswith(n))
 cab=list(grp('SEV 03').all_objects)
 ring=list(grp('XIII / 分流环').all_objects)+list(grp('XIII / 中间环').all_objects)
 done=set()
 for o in sorted(list(b.data.objects),key=lambda x:0 if x in cab else (1 if x in ring else 2)):
  if o.type=='LIGHT':o.hide_render=True;continue
  if o.type!='MESH':continue
  a=o.data
  if a in done:continue
  done.add(a)
  mat=mg if o in cab else mr if o in ring else mw if ('索' in o.name and ('细索' in o.name or '导索' in o.name or '承力索' in o.name))else mb
  if not len(a.materials):a.materials.append(mat)
  for j in range(len(a.materials)):
   a.materials[j]=mat
 for c in b.data.materials:
  if hasattr(c,'cycles') and hasattr(c.cycles,'emission_sampling'):c.cycles.emission_sampling='NONE'
 sky=b.data.worlds.new('Black');s.world=sky;sky.use_nodes=True
 sky.node_tree.nodes.get('Background').inputs[1].default_value=0.
 print('GATES',len(cab),len(ring),len(done),flush=True)
def configure(s):
 from clay16 import prepare_gpu
 b.context.window.scene=s;s.render.engine='CYCLES'
 prepare_gpu(s)
 r=s.render;r.resolution_percentage=100
 r.use_persistent_data=True;r.use_motion_blur=True;r.film_transparent=False
 r.image_settings.media_type='IMAGE';r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGB';r.image_settings.color_depth='16';r.image_settings.exr_codec='RLE'
 r.use_compositing=False;r.use_sequencer=False
 s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.026;s.cycles.adaptive_min_samples=8;s.cycles.max_bounces=0
 s.view_layers[0].use_pass_z=False
 for m in list(s.timeline_markers):
  if m.camera:s.timeline_markers.remove(m)

def run(mode,indices):
 s=next(s for s in b.data.scenes if s.name.startswith('01'))
 b.context.window.scene=s
 materials(s)
 configure(s)
 w,h=(1440,2560) if mode=='mobile' else (3840,1728)
 r=s.render
 out=Path(os.environ['XVI_STUDIO'])/'holds';out.mkdir(exist_ok=True)
 for i in map(int,indices.split(',')):
  assert 96<=i<187
  f=out/('%04d.exr'%i)
  scale=2 if i<155 else 1
  s.frame_set(i-167+int(s.get('preroll_shift',0)))
  r.resolution_x=w//scale;r.resolution_y=h//scale
  r.use_border=False;r.use_crop_to_border=False
  s.cycles.samples=48;s.cycles.adaptive_min_samples=12
  r.filepath=str(f)
  b.ops.render.render(write_still=True,scene=s.name)
if __name__=='__main__':run(*sys.argv[sys.argv.index('--')+1:])
