"""Cycles film-gate, adaptive sampling and lamp settings."""
import bpy as B
from clay16 import prepare_gpu
def tune(s,k,width,height,scale=1.):
 B.context.window.scene=s
 s.render.engine='CYCLES'
 prepare_gpu(s)
 r=s.render
 r.resolution_percentage=100;r.resolution_x=width;r.resolution_y=height
 r.pixel_aspect_x=1.;r.pixel_aspect_y=1.
 r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER'
 r.image_settings.color_depth='16';r.image_settings.exr_codec='ZIP'
 s.view_layers[0].use_pass_z=True
 s.cycles.max_bounces=2;s.cycles.use_adaptive_sampling=True
 s.cycles.use_denoising=False;s.cycles.use_preview_denoising=False
 lamps=[]
 if k=='B':
  for tag,pad,ascent in [('11  •  Red beacons',10.,11.),('12  •  Cold worklight',4.8,7.),('13  •  Sodium',3.6,6.),('SEV VII   /   航向小灯',3.75,2.71)]:
   m=B.data.materials.get(tag)
   if m and m.node_tree:
    for n in m.node_tree.nodes:
     if n.type=='EMISSION' and abs(n.inputs[1].default_value-pad)<.001:
      lamps.append((n,pad));n.inputs[1].default_value=ascent
  s.cycles.samples=80;s.cycles.adaptive_min_samples=20;s.cycles.adaptive_threshold=.031
 return lamps
